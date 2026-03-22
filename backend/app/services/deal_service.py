"""Deal management — CRUD, scoring, pipeline, forecast, timeline."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import UUID

from app.integrations.redis_client import get_redis
from app.integrations.supabase_client import get_supabase_client
from app.repositories.deal_repo import DealRepository
from app.services.scoring_service import ScoringService

logger = logging.getLogger("dealpulse.service.deal")

# Stage win probability defaults (heuristic)
STAGE_PROBABILITIES = {
    "prospecting": 0.10,
    "qualification": 0.20,
    "discovery": 0.35,
    "demo": 0.50,
    "proposal": 0.65,
    "negotiation": 0.80,
    "closed_won": 1.0,
    "closed_lost": 0.0,
}


class DealService:
    def __init__(self) -> None:
        db = get_supabase_client()
        self.deal_repo = DealRepository(db)
        self.db = db
        self.redis = get_redis()
        self.scoring = ScoringService()

    async def list_deals(self, org_id: UUID, filters: dict, cursor: str | None, limit: int) -> dict:
        rows, total, next_cursor, has_more = await self.deal_repo.list_with_pagination(
            org_id, filters=filters, cursor=cursor, limit=limit,
        )
        return {"data": rows, "total": total, "next_cursor": next_cursor, "has_more": has_more}

    async def get_deal(self, deal_id: UUID, org_id: UUID) -> dict:
        return await self.deal_repo.get_by_id(deal_id, org_id)

    async def create_deal(self, org_id: UUID, owner_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        data["owner_id"] = str(owner_id)
        data["stage"] = data.get("stage", "prospecting")
        if "contact_id" in data and data["contact_id"]:
            data["contact_id"] = str(data["contact_id"])
        if "value" in data and data["value"] is not None:
            data["value"] = float(data["value"])
        result = await self.deal_repo.create(org_id, data)

        # Record history event
        self.db.table("deal_history").insert({
            "organization_id": str(org_id),
            "deal_id": result["id"],
            "event_type": "stage_change",
            "new_value": data["stage"],
            "actor_id": str(owner_id),
        }).execute()

        return result

    async def update_deal(self, deal_id: UUID, org_id: UUID, payload) -> dict:
        old = await self.deal_repo.get_by_id(deal_id, org_id)
        data = payload.model_dump(exclude_unset=True)

        if "value" in data and data["value"] is not None:
            data["value"] = float(data["value"])

        result = await self.deal_repo.update(deal_id, org_id, data)

        # Track stage changes
        if "stage" in data and data["stage"] != old.get("stage"):
            self.db.table("deal_history").insert({
                "organization_id": str(org_id),
                "deal_id": str(deal_id),
                "event_type": "stage_change",
                "previous_value": old.get("stage"),
                "new_value": data["stage"],
            }).execute()

            if data["stage"] in ("closed_won", "closed_lost"):
                self.db.table("deals").update({
                    "closed_at": datetime.now(timezone.utc).isoformat(),
                }).eq("id", str(deal_id)).execute()

        return result

    async def delete_deal(self, deal_id: UUID, org_id: UUID) -> None:
        await self.deal_repo.soft_delete(deal_id, org_id)

    async def get_deal_score(self, deal_id: UUID, org_id: UUID) -> dict:
        """Get current deal score with factor breakdown."""
        cache_key = f"deal:{deal_id}:score"
        cached = await self.redis.get_json(cache_key)
        if cached:
            return cached

        score_data = await self.scoring.compute_deal_score(deal_id, org_id)
        await self.redis.set_json(cache_key, score_data, ttl_seconds=300)
        return score_data

    async def get_score_history(self, deal_id: UUID, org_id: UUID) -> list:
        result = (
            self.db.table("deal_scores")
            .select("*")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        )
        return result.data or []

    async def refresh_score(self, deal_id: UUID, org_id: UUID) -> dict:
        score_data = await self.scoring.compute_deal_score(deal_id, org_id)
        # Invalidate cache
        await self.redis.delete(f"deal:{deal_id}:score")
        return score_data

    async def get_deal_calls(self, deal_id: UUID, org_id: UUID) -> list:
        result = (
            self.db.table("calls")
            .select("*")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []

    async def get_deal_timeline(self, deal_id: UUID, org_id: UUID) -> list:
        """Unified timeline — calls, score changes, stage changes, notes."""
        events = []

        # Deal history events
        history = (
            self.db.table("deal_history")
            .select("*")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        )
        for h in (history.data or []):
            events.append({
                "type": "history",
                "event_type": h["event_type"],
                "previous_value": h.get("previous_value"),
                "new_value": h.get("new_value"),
                "timestamp": h["created_at"],
            })

        # Calls
        calls = (
            self.db.table("calls")
            .select("id, status, started_at, duration_seconds, objection_count")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .limit(20)
            .execute()
        )
        for c in (calls.data or []):
            events.append({
                "type": "call",
                "call_id": c["id"],
                "status": c["status"],
                "duration_seconds": c.get("duration_seconds"),
                "timestamp": c.get("started_at") or c.get("created_at", ""),
            })

        # Score changes
        scores = (
            self.db.table("deal_scores")
            .select("score, previous_score, created_at")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .limit(20)
            .execute()
        )
        for s in (scores.data or []):
            events.append({
                "type": "score_change",
                "score": s["score"],
                "previous_score": s.get("previous_score"),
                "timestamp": s["created_at"],
            })

        # Sort by timestamp desc
        events.sort(key=lambda e: e.get("timestamp", ""), reverse=True)
        return events

    async def get_risk_factors(self, deal_id: UUID, org_id: UUID) -> dict:
        deal = await self.deal_repo.get_by_id(deal_id, org_id)
        return {
            "deal_id": str(deal_id),
            "risk_factors": deal.get("risk_factors", []),
            "current_score": deal.get("current_score", 0),
            "score_trend": deal.get("score_trend", "stable"),
        }

    async def get_pipeline(self, org_id: UUID) -> dict:
        """Pipeline view — deals grouped by stage with aggregate stats."""
        result = (
            self.db.table("deals")
            .select("id, title, company_name, value, stage, current_score, owner_id, expected_close_date")
            .eq("organization_id", str(org_id))
            .is_("deleted_at", "null")
            .neq("stage", "closed_won")
            .neq("stage", "closed_lost")
            .order("created_at", desc=True)
            .execute()
        )
        deals = result.data or []
        stages: dict = {}
        for d in deals:
            stage = d["stage"]
            if stage not in stages:
                stages[stage] = {"deals": [], "count": 0, "total_value": 0}
            stages[stage]["deals"].append(d)
            stages[stage]["count"] += 1
            stages[stage]["total_value"] += float(d.get("value") or 0)

        return {"stages": stages, "total_deals": len(deals)}

    async def get_forecast(self, org_id: UUID) -> dict:
        """Revenue forecast based on weighted pipeline."""
        result = (
            self.db.table("deals")
            .select("value, stage, current_score")
            .eq("organization_id", str(org_id))
            .is_("deleted_at", "null")
            .neq("stage", "closed_won")
            .neq("stage", "closed_lost")
            .execute()
        )
        deals = result.data or []

        expected = 0.0
        best_case = 0.0
        worst_case = 0.0

        for d in deals:
            value = float(d.get("value") or 0)
            prob = STAGE_PROBABILITIES.get(d["stage"], 0.3)
            score_factor = (d.get("current_score") or 50) / 100.0

            weighted = value * prob * score_factor
            expected += weighted
            best_case += value * min(prob + 0.2, 1.0)
            worst_case += value * max(prob - 0.2, 0.0)

        return {
            "expected_revenue": round(expected, 2),
            "best_case": round(best_case, 2),
            "worst_case": round(worst_case, 2),
            "deal_count": len(deals),
        }

    async def get_at_risk_deals(self, org_id: UUID) -> list:
        result = (
            self.db.table("deals")
            .select("*")
            .eq("organization_id", str(org_id))
            .is_("deleted_at", "null")
            .lt("current_score", 30)
            .neq("stage", "closed_won")
            .neq("stage", "closed_lost")
            .order("current_score")
            .limit(20)
            .execute()
        )
        return result.data or []
