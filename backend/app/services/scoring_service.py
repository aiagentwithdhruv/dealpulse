"""Heuristic deal and lead scoring — weighted signals, no ML required for MVP."""

from __future__ import annotations

import logging
from datetime import datetime, timezone, timedelta
from uuid import UUID

from app.integrations.supabase_client import get_supabase_client

logger = logging.getLogger("dealpulse.service.scoring")

# Default scoring weights (overridable per org in tenant settings)
DEFAULT_WEIGHTS = {
    "objection_resolution": 0.25,
    "engagement": 0.20,
    "sentiment": 0.15,
    "stage_progression": 0.15,
    "recency": 0.15,
    "stakeholder_count": 0.10,
}

STAGE_BASE_SCORES = {
    "prospecting": 15,
    "qualification": 25,
    "discovery": 40,
    "demo": 55,
    "proposal": 70,
    "negotiation": 85,
    "closed_won": 100,
    "closed_lost": 0,
}


class ScoringService:
    def __init__(self) -> None:
        self.db = get_supabase_client()

    async def compute_deal_score(self, deal_id: UUID, org_id: UUID) -> dict:
        """Compute heuristic deal score from weighted signals."""
        deal = (
            self.db.table("deals")
            .select("*")
            .eq("id", str(deal_id))
            .eq("organization_id", str(org_id))
            .execute()
        )
        if not deal.data:
            return {"deal_id": str(deal_id), "current_score": 0, "factors": {}}

        d = deal.data[0]
        factors = {}

        # 1. Stage progression score
        stage_score = STAGE_BASE_SCORES.get(d["stage"], 30)
        factors["stage_progression"] = {
            "score": stage_score,
            "weight": DEFAULT_WEIGHTS["stage_progression"],
            "signals": [f"Current stage: {d['stage']}"],
        }

        # 2. Objection resolution rate
        objections = (
            self.db.table("objection_detections")
            .select("resolved")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(org_id))
            .execute()
        )
        obj_list = objections.data or []
        total_obj = len(obj_list)
        resolved_obj = sum(1 for o in obj_list if o.get("resolved"))
        resolution_rate = (resolved_obj / total_obj * 100) if total_obj > 0 else 70
        factors["objection_resolution"] = {
            "score": min(round(resolution_rate), 100),
            "weight": DEFAULT_WEIGHTS["objection_resolution"],
            "signals": [f"{resolved_obj}/{total_obj} objections resolved"] if total_obj > 0 else ["No objections yet"],
        }

        # 3. Engagement (based on call count and recency)
        calls = (
            self.db.table("calls")
            .select("started_at, duration_seconds, status")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(org_id))
            .eq("status", "completed")
            .order("started_at", desc=True)
            .limit(10)
            .execute()
        )
        call_list = calls.data or []
        call_count = len(call_list)
        engagement_score = min(call_count * 20, 100) if call_count > 0 else 20
        factors["engagement"] = {
            "score": engagement_score,
            "weight": DEFAULT_WEIGHTS["engagement"],
            "signals": [f"{call_count} completed calls"],
        }

        # 4. Recency
        now = datetime.now(timezone.utc)
        last_call_at = d.get("last_call_at")
        recency_score = 50
        recency_signals = ["No calls recorded"]
        if last_call_at:
            try:
                from dateutil.parser import parse as parse_dt
                last_dt = parse_dt(last_call_at)
                days_since = (now - last_dt).days
                if days_since <= 3:
                    recency_score = 95
                elif days_since <= 7:
                    recency_score = 80
                elif days_since <= 14:
                    recency_score = 60
                elif days_since <= 30:
                    recency_score = 35
                else:
                    recency_score = 10
                recency_signals = [f"Last call {days_since} days ago"]
            except Exception:
                pass
        factors["recency"] = {
            "score": recency_score,
            "weight": DEFAULT_WEIGHTS["recency"],
            "signals": recency_signals,
        }

        # 5. Sentiment (placeholder — would come from call analysis)
        factors["sentiment"] = {
            "score": 65,
            "weight": DEFAULT_WEIGHTS["sentiment"],
            "signals": ["Sentiment analysis pending"],
        }

        # 6. Stakeholder count (placeholder)
        factors["stakeholder_count"] = {
            "score": 50,
            "weight": DEFAULT_WEIGHTS["stakeholder_count"],
            "signals": ["Stakeholder detection pending"],
        }

        # Compute weighted score
        total_score = sum(
            f["score"] * f["weight"] for f in factors.values()
        )
        final_score = max(0, min(100, round(total_score)))

        # Determine trend
        previous_score = d.get("current_score", 0)
        if final_score > previous_score + 3:
            trend = "improving"
        elif final_score < previous_score - 3:
            trend = "declining"
        else:
            trend = "stable"

        # Risk factors
        risk_factors = []
        if resolution_rate < 50 and total_obj > 0:
            risk_factors.append("Unresolved objections")
        if recency_score < 40:
            risk_factors.append("Going cold — no recent activity")
        if stage_score < 30:
            risk_factors.append("Early stage — high uncertainty")

        # Persist score
        self.db.table("deal_scores").insert({
            "organization_id": str(org_id),
            "deal_id": str(deal_id),
            "score": final_score,
            "previous_score": previous_score,
            "factors": factors,
            "risk_factors": risk_factors,
            "model_version": "heuristic_v1",
        }).execute()

        # Update deal record
        self.db.table("deals").update({
            "current_score": final_score,
            "score_trend": trend,
            "risk_factors": risk_factors,
        }).eq("id", str(deal_id)).execute()

        score_data = {
            "deal_id": str(deal_id),
            "current_score": final_score,
            "previous_score": previous_score,
            "trend": trend,
            "factors": factors,
            "risk_factors": risk_factors,
            "model_version": "heuristic_v1",
            "last_updated_at": now.isoformat(),
        }

        # Log AI decision
        self.db.table("ai_decision_logs").insert({
            "organization_id": str(org_id),
            "deal_id": str(deal_id),
            "decision_type": "deal_scoring",
            "model": "heuristic_v1",
            "decision": score_data,
            "confidence": final_score / 100.0,
            "cost_usd": 0,
            "latency_ms": 0,
        }).execute()

        return score_data

    async def compute_lead_score(self, lead_id: UUID, org_id: UUID) -> dict:
        """Compute lead score from ICP match, engagement, intent, recency."""
        lead = (
            self.db.table("leads")
            .select("*")
            .eq("id", str(lead_id))
            .eq("organization_id", str(org_id))
            .execute()
        )
        if not lead.data:
            return {"lead_id": str(lead_id), "score": 0, "factors": {}}

        l = lead.data[0]
        factors = {}

        # ICP match (company size, industry, title)
        icp_score = 50
        icp_signals = []
        if l.get("company_size"):
            icp_score += 10
            icp_signals.append(f"Company size: {l['company_size']}")
        if l.get("industry"):
            icp_score += 10
            icp_signals.append(f"Industry: {l['industry']}")
        if l.get("title"):
            title_lower = l["title"].lower()
            if any(k in title_lower for k in ["vp", "director", "head", "chief", "cto", "ceo"]):
                icp_score += 15
                icp_signals.append(f"Senior title: {l['title']}")
            else:
                icp_score += 5
        factors["icp_match"] = {"score": min(icp_score, 100), "weight": 0.30, "signals": icp_signals or ["Basic profile"]}

        # Engagement
        interactions = (
            self.db.table("contact_interactions")
            .select("id")
            .eq("contact_id", str(l.get("contact_id", "")))
            .eq("organization_id", str(org_id))
            .execute()
        )
        interaction_count = len(interactions.data or [])
        engagement_score = min(interaction_count * 25, 100) if interaction_count > 0 else 20
        factors["engagement"] = {"score": engagement_score, "weight": 0.25, "signals": [f"{interaction_count} interactions"]}

        # Intent (placeholder)
        factors["intent"] = {"score": 50, "weight": 0.25, "signals": ["Intent analysis pending"]}

        # Recency
        now = datetime.now(timezone.utc)
        last_at = l.get("last_interaction_at")
        recency_score = 30
        if last_at:
            try:
                from dateutil.parser import parse as parse_dt
                days = (now - parse_dt(last_at)).days
                recency_score = max(10, 100 - days * 5)
            except Exception:
                pass
        factors["recency"] = {"score": min(recency_score, 100), "weight": 0.20, "signals": [f"Last interaction: {last_at or 'never'}"]}

        total = sum(f["score"] * f["weight"] for f in factors.values())
        final = max(0, min(100, round(total)))
        is_hot = final >= 80

        # Update lead
        self.db.table("leads").update({
            "score": final,
            "score_factors": factors,
        }).eq("id", str(lead_id)).execute()

        # Store history
        self.db.table("lead_scores").insert({
            "organization_id": str(org_id),
            "lead_id": str(lead_id),
            "score": final,
            "previous_score": l.get("score", 0),
            "factors": factors,
            "model_version": "heuristic_v1",
        }).execute()

        return {
            "lead_id": str(lead_id),
            "score": final,
            "factors": factors,
            "is_hot": is_hot,
            "decay_applied": False,
            "last_updated_at": now.isoformat(),
        }
