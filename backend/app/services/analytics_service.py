"""Analytics aggregation — dashboard, pipeline, rep performance, forecast."""

from __future__ import annotations
from uuid import UUID
from app.integrations.redis_client import get_redis
from app.integrations.supabase_client import get_supabase_client


class AnalyticsService:
    def __init__(self) -> None:
        self.db = get_supabase_client()
        self.redis = get_redis()

    async def get_dashboard(self, org_id: UUID, period: str) -> dict:
        cache_key = f"analytics:dashboard:{org_id}:{period}"
        cached = await self.redis.get_json(cache_key)
        if cached:
            return cached

        # Pipeline summary
        deals = self.db.table("deals").select("id, value, stage, current_score").eq(
            "organization_id", str(org_id)).is_("deleted_at", "null").execute()
        deal_list = deals.data or []
        open_deals = [d for d in deal_list if d["stage"] not in ("closed_won", "closed_lost")]
        total_value = sum(float(d.get("value") or 0) for d in open_deals)
        at_risk = sum(1 for d in open_deals if (d.get("current_score") or 0) < 30)
        deals_by_stage: dict = {}
        for d in open_deals:
            deals_by_stage[d["stage"]] = deals_by_stage.get(d["stage"], 0) + 1

        # Call stats
        calls = self.db.table("calls").select("id, duration_seconds, objection_count, suggestions_delivered, suggestions_accepted").eq(
            "organization_id", str(org_id)).eq("status", "completed").execute()
        call_list = calls.data or []
        total_calls = len(call_list)
        avg_duration = (sum(c.get("duration_seconds") or 0 for c in call_list) / total_calls / 60) if total_calls else 0
        avg_objections = (sum(c.get("objection_count") or 0 for c in call_list) / total_calls) if total_calls else 0
        total_suggestions = sum(c.get("suggestions_delivered") or 0 for c in call_list)
        accepted = sum(c.get("suggestions_accepted") or 0 for c in call_list)
        acceptance_rate = (accepted / total_suggestions) if total_suggestions > 0 else 0

        # Scores
        scores = [d.get("current_score") or 0 for d in open_deals]
        avg_score = (sum(scores) / len(scores)) if scores else 0

        data = {
            "period": period,
            "pipeline": {
                "total_deals": len(open_deals),
                "total_value": round(total_value, 2),
                "deals_by_stage": deals_by_stage,
                "at_risk_count": at_risk,
            },
            "calls": {
                "total_calls": total_calls,
                "avg_duration_minutes": round(avg_duration, 1),
                "avg_objections_per_call": round(avg_objections, 1),
                "coaching_suggestions_delivered": total_suggestions,
                "suggestion_acceptance_rate": round(acceptance_rate, 2),
            },
            "scores": {
                "avg_deal_score": round(avg_score),
            },
        }

        await self.redis.set_json(cache_key, data, ttl_seconds=300)
        return data

    async def get_pipeline_analytics(self, org_id: UUID, period: str) -> dict:
        deals = self.db.table("deals").select("stage, value, current_score, created_at").eq(
            "organization_id", str(org_id)).is_("deleted_at", "null").execute()
        deal_list = deals.data or []
        stages: dict = {}
        for d in deal_list:
            s = d["stage"]
            if s not in stages:
                stages[s] = {"count": 0, "total_value": 0, "avg_score": 0, "scores": []}
            stages[s]["count"] += 1
            stages[s]["total_value"] += float(d.get("value") or 0)
            stages[s]["scores"].append(d.get("current_score") or 0)
        for s in stages:
            stages[s]["avg_score"] = round(sum(stages[s]["scores"]) / len(stages[s]["scores"])) if stages[s]["scores"] else 0
            del stages[s]["scores"]
        return {"stages": stages}

    async def get_reps_performance(self, org_id: UUID, period: str) -> list:
        users = self.db.table("users").select("id, display_name, role").eq(
            "organization_id", str(org_id)).eq("role", "rep").execute()
        reps = []
        for u in (users.data or []):
            calls = self.db.table("calls").select("id").eq("rep_id", u["id"]).eq(
                "organization_id", str(org_id)).eq("status", "completed").execute()
            deals = self.db.table("deals").select("stage, value").eq("owner_id", u["id"]).eq(
                "organization_id", str(org_id)).is_("deleted_at", "null").execute()
            won = sum(1 for d in (deals.data or []) if d["stage"] == "closed_won")
            total_d = len(deals.data or [])
            reps.append({
                "id": u["id"],
                "name": u["display_name"],
                "calls_made": len(calls.data or []),
                "total_deals": total_d,
                "win_rate": round(won / total_d, 2) if total_d > 0 else 0,
            })
        return reps

    async def get_rep_detail(self, rep_id: UUID, org_id: UUID, period: str) -> dict:
        user = self.db.table("users").select("*").eq("id", str(rep_id)).eq(
            "organization_id", str(org_id)).execute()
        if not user.data:
            return {}
        u = user.data[0]
        calls = self.db.table("calls").select("*").eq("rep_id", str(rep_id)).eq(
            "organization_id", str(org_id)).execute()
        deals = self.db.table("deals").select("*").eq("owner_id", str(rep_id)).eq(
            "organization_id", str(org_id)).is_("deleted_at", "null").execute()
        return {
            "rep": {"id": u["id"], "name": u["display_name"]},
            "calls": len(calls.data or []),
            "deals": len(deals.data or []),
        }

    async def get_call_analytics(self, org_id: UUID, period: str) -> dict:
        calls = self.db.table("calls").select("duration_seconds, status, created_at").eq(
            "organization_id", str(org_id)).execute()
        return {"total": len(calls.data or []), "calls": calls.data or []}

    async def get_objection_analytics(self, org_id: UUID, period: str) -> dict:
        objections = self.db.table("objection_detections").select("objection_type, resolved, confidence").eq(
            "organization_id", str(org_id)).execute()
        by_type: dict = {}
        for o in (objections.data or []):
            t = o["objection_type"]
            if t not in by_type:
                by_type[t] = {"count": 0, "resolved": 0}
            by_type[t]["count"] += 1
            if o.get("resolved"):
                by_type[t]["resolved"] += 1
        return {"by_type": by_type, "total": len(objections.data or [])}

    async def get_forecast(self, org_id: UUID) -> dict:
        from app.services.deal_service import DealService
        svc = DealService()
        return await svc.get_forecast(org_id)
