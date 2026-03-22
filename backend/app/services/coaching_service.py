"""AI coaching — objection detection (Haiku), suggestion generation (GPT-4o), call analysis."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from uuid import UUID

from app.integrations.openai_client import get_openai_client
from app.integrations.redis_client import get_redis
from app.integrations.supabase_client import get_supabase_client
from app.services.scoring_service import ScoringService

logger = logging.getLogger("dealpulse.service.coaching")

OBJECTION_TYPES = ["pricing", "timing", "authority", "need", "competition", "risk", "status_quo", "integration"]

OBJECTION_DETECTION_PROMPT = """You are an AI sales call analyst. Analyze the following transcript excerpt and identify any objections raised by the prospect.

For each objection found, return:
- type: one of {types}
- text: the exact quote or paraphrase
- confidence: 0.0 to 1.0

Return JSON array. If no objections found, return empty array [].

Transcript:
{text}"""

COACHING_SUGGESTION_PROMPT = """You are an expert sales coach. A prospect has raised a "{objection_type}" objection during a sales call.

Objection: "{objection_text}"

Deal context:
- Stage: {stage}
- Value: ${value}
- Previous objections: {previous_objections}

Generate a concise, natural-sounding response suggestion that the sales rep can use. 
Focus on empathy, value reframing, and next steps.
Keep it under 3 sentences.

Return JSON: {{"suggested_response": "...", "confidence": 0.0-1.0}}"""


class CoachingService:
    def __init__(self) -> None:
        self.db = get_supabase_client()
        self.redis = get_redis()
        self.scoring = ScoringService()

    async def detect_objections(self, text: str, org_id: UUID) -> list[dict]:
        """Run objection detection on text using OpenAI (Haiku-equivalent model)."""
        start = time.perf_counter()
        client = get_openai_client()

        prompt = OBJECTION_DETECTION_PROMPT.format(
            types=", ".join(OBJECTION_TYPES),
            text=text,
        )

        try:
            llm_resp = await client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                model="gpt-4o-mini",
                temperature=0.1,
                max_tokens=500,
            )
            response = {"content": llm_resp.content, "input_tokens": llm_resp.usage.input_tokens, "output_tokens": llm_resp.usage.output_tokens, "cost_usd": llm_resp.usage.cost_usd}
            content = response.get("content", "[]")
            # Parse JSON from response
            try:
                objections = json.loads(content)
            except json.JSONDecodeError:
                # Try to extract JSON from markdown code blocks
                if "```" in content:
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                    objections = json.loads(content.strip())
                else:
                    objections = []

            latency = round((time.perf_counter() - start) * 1000)

            # Log AI decision
            self.db.table("ai_decision_logs").insert({
                "organization_id": str(org_id),
                "decision_type": "objection_detection",
                "model": "gpt-4o-mini",
                "input_tokens": response.get("input_tokens", 0),
                "output_tokens": response.get("output_tokens", 0),
                "decision": {"objections": objections},
                "confidence": max((o.get("confidence", 0) for o in objections), default=0) if objections else 0,
                "cost_usd": response.get("cost_usd", 0.001),
                "latency_ms": latency,
            }).execute()

            return objections

        except Exception as e:
            logger.error("Objection detection failed: %s", e)
            return []

    async def generate_suggestion(
        self,
        organization_id: UUID,
        call_id: UUID,
        objection_text: str,
        objection_type: str,
    ) -> dict:
        """Generate a coaching suggestion for a detected objection."""
        start = time.perf_counter()

        # Check Redis cache
        context_hash = hashlib.md5(f"{objection_type}:{objection_text[:100]}".encode()).hexdigest()
        cache_key = f"coaching:{context_hash}"
        cached = await self.redis.get_json(cache_key)
        if cached:
            return cached

        # Get deal context
        call = (
            self.db.table("calls")
            .select("deal_id")
            .eq("id", str(call_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        deal_context = {"stage": "unknown", "value": 0, "previous_objections": []}
        if call.data and call.data[0].get("deal_id"):
            deal = (
                self.db.table("deals")
                .select("stage, value")
                .eq("id", call.data[0]["deal_id"])
                .execute()
            )
            if deal.data:
                deal_context["stage"] = deal.data[0].get("stage", "unknown")
                deal_context["value"] = deal.data[0].get("value", 0)

        # Generate suggestion via GPT-4o
        client = get_openai_client()
        prompt = COACHING_SUGGESTION_PROMPT.format(
            objection_type=objection_type,
            objection_text=objection_text,
            stage=deal_context["stage"],
            value=deal_context["value"],
            previous_objections=deal_context["previous_objections"],
        )

        try:
            llm_resp = await client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                model="gpt-4o",
                temperature=0.7,
                max_tokens=300,
            )
            response = {"content": llm_resp.content, "input_tokens": llm_resp.usage.input_tokens, "output_tokens": llm_resp.usage.output_tokens, "cost_usd": llm_resp.usage.cost_usd}
            content = response.get("content", "{}")
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                parsed = {"suggested_response": content, "confidence": 0.7}

            latency = round((time.perf_counter() - start) * 1000)
            cost = response.get("cost_usd", 0.025)

            suggestion = {
                "suggestion_id": None,
                "suggested_response": parsed.get("suggested_response", content),
                "objection_type": objection_type,
                "confidence": parsed.get("confidence", 0.7),
                "model": "gpt-4o",
                "cost_usd": cost,
                "latency_ms": latency,
            }

            # Store in DB
            stored = self.db.table("coaching_suggestions").insert({
                "organization_id": str(organization_id),
                "call_id": str(call_id),
                "objection_id": None,
                "coaching_type": "objection_response",
                "text": suggestion["suggested_response"],
                "model_used": "gpt-4o",
                "input_tokens": response.get("input_tokens", 0),
                "output_tokens": response.get("output_tokens", 0),
                "cost_usd": cost,
                "latency_ms": latency,
            }).execute()
            if stored.data:
                suggestion["suggestion_id"] = stored.data[0]["id"]

            # Cache for 1 hour
            await self.redis.set_json(cache_key, suggestion, ttl_seconds=3600)

            # Log AI decision
            self.db.table("ai_decision_logs").insert({
                "organization_id": str(organization_id),
                "call_id": str(call_id),
                "decision_type": "coaching_suggestion",
                "model": "gpt-4o",
                "input_tokens": response.get("input_tokens", 0),
                "output_tokens": response.get("output_tokens", 0),
                "decision": suggestion,
                "confidence": suggestion["confidence"],
                "cost_usd": cost,
                "latency_ms": latency,
            }).execute()

            return suggestion

        except Exception as e:
            logger.error("Coaching suggestion generation failed: %s", e)
            return {
                "suggested_response": "I understand your concern. Could you tell me more about what's driving that?",
                "confidence": 0.5,
                "model": "fallback",
                "cost_usd": 0,
            }

    async def analyze_call(self, call_id: UUID, org_id: UUID) -> dict:
        """Trigger or retrieve call analysis (post-call summary via GPT-4o)."""
        # Check if analysis already exists
        existing = (
            self.db.table("analytics_snapshots")
            .select("data")
            .eq("organization_id", str(org_id))
            .eq("snapshot_type", "call_analytics")
            .execute()
        )
        for snap in (existing.data or []):
            if snap.get("data", {}).get("call_id") == str(call_id):
                return snap["data"]

        # Generate analysis
        transcripts = (
            self.db.table("call_transcripts")
            .select("text, speaker, timestamp_start")
            .eq("call_id", str(call_id))
            .eq("organization_id", str(org_id))
            .order("chunk_index")
            .execute()
        )
        if not transcripts.data:
            return {"call_id": str(call_id), "summary": "No transcript available for analysis."}

        full_text = "\n".join(
            f"[{t['speaker']}] {t['text']}" for t in transcripts.data
        )

        client = get_openai_client()
        prompt = f"""Analyze this sales call transcript and provide:
1. A 2-3 sentence summary
2. Key moments (objections, commitments, questions) with timestamps
3. Action items with owners
4. Talk-to-listen ratio assessment

Transcript:
{full_text[:8000]}

Return JSON with keys: summary, key_moments (array), action_items (array), metrics (object)."""

        try:
            llm_resp = await client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                model="gpt-4o",
                temperature=0.3,
                max_tokens=1000,
            )
            content = llm_resp.content or "{}"
            try:
                analysis = json.loads(content)
            except json.JSONDecodeError:
                analysis = {"summary": content}

            analysis["call_id"] = str(call_id)
            analysis["model_used"] = "gpt-4o"

            # Store as analytics snapshot
            self.db.table("analytics_snapshots").insert({
                "organization_id": str(org_id),
                "snapshot_type": "call_analytics",
                "period_start": "2026-01-01",
                "period_end": "2026-12-31",
                "data": analysis,
            }).execute()

            return analysis

        except Exception as e:
            logger.error("Call analysis failed: %s", e)
            return {"call_id": str(call_id), "summary": "Analysis generation failed.", "error": str(e)}

    async def score_deal(self, deal_id: UUID, org_id: UUID) -> dict:
        return await self.scoring.compute_deal_score(deal_id, org_id)

    async def score_lead(self, lead_id: UUID, org_id: UUID) -> dict:
        return await self.scoring.compute_lead_score(lead_id, org_id)

    async def list_decision_logs(self, org_id: UUID, decision_type: str | None, call_id: UUID | None, cursor: str | None, limit: int) -> dict:
        query = (
            self.db.table("ai_decision_logs")
            .select("*", count="exact")
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .limit(limit)
        )
        if decision_type:
            query = query.eq("decision_type", decision_type)
        if call_id:
            query = query.eq("call_id", str(call_id))
        result = query.execute()
        return {"data": result.data or [], "total": result.count or 0}

    async def get_costs(self, org_id: UUID) -> dict:
        result = (
            self.db.table("ai_decision_logs")
            .select("decision_type, model, cost_usd")
            .eq("organization_id", str(org_id))
            .execute()
        )
        logs = result.data or []
        total_cost = sum(float(l.get("cost_usd") or 0) for l in logs)
        by_type: dict = {}
        for l in logs:
            dt = l["decision_type"]
            if dt not in by_type:
                by_type[dt] = 0
            by_type[dt] += float(l.get("cost_usd") or 0)

        return {"total_cost_usd": round(total_cost, 4), "by_type": by_type, "total_decisions": len(logs)}
