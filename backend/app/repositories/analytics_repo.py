"""Analytics repository — snapshots and dashboard metric queries."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from app.repositories.base_repo import BaseRepository


class AnalyticsRepository(BaseRepository):
    table_name = "analytics_snapshots"

    async def create_snapshot(
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        data["organization_id"] = str(organization_id)
        response = self._table().insert(data).execute()
        return self._first_or_raise(response, resource="AnalyticsSnapshot")

    async def get_latest_snapshot(
        self,
        organization_id: UUID,
        snapshot_type: str,
    ) -> dict[str, Any] | None:
        response = (
            self._table()
            .select("*")
            .eq("organization_id", str(organization_id))
            .eq("snapshot_type", snapshot_type)
            .order("created_at", desc=True)
            .limit(1)
            .maybe_single()
            .execute()
        )
        return response.data

    async def get_call_analytics(
        self,
        call_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any] | None:
        """Get the analytics snapshot associated with a specific call.

        Post-call analytics are stored as a snapshot with
        ``snapshot_type = 'call_analytics'`` and the call_id embedded in ``data``.
        """
        response = (
            self._table()
            .select("*")
            .eq("organization_id", str(organization_id))
            .eq("snapshot_type", "call_analytics")
            .limit(100)
            .execute()
        )
        rows = response.data or []
        for row in rows:
            if row.get("data", {}).get("call_id") == str(call_id):
                return row
        return None

    async def create_call_analytics(
        self,
        organization_id: UUID,
        call_id: UUID,
        analytics_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Store post-call analytics as a snapshot."""
        now = datetime.now(timezone.utc)
        record = {
            "organization_id": str(organization_id),
            "snapshot_type": "call_analytics",
            "period_start": now.date().isoformat(),
            "period_end": now.date().isoformat(),
            "data": {
                "call_id": str(call_id),
                **analytics_data,
            },
        }
        response = self._table().insert(record).execute()
        return self._first_or_raise(response, resource="CallAnalytics")

    async def get_dashboard_metrics(
        self,
        organization_id: UUID,
        *,
        days: int = 30,
    ) -> dict[str, Any]:
        """Aggregate raw metrics for the dashboard.

        This queries deals, calls, and scores tables directly.
        For large orgs, pre-compute via background worker.
        """
        now = datetime.now(timezone.utc)
        since = (now - timedelta(days=days)).isoformat()
        org = str(organization_id)

        # Pipeline stats
        deals_resp = (
            self.db.table("deals")
            .select("id,stage,value,current_score,score_trend,expected_close_date")
            .eq("organization_id", org)
            .is_("deleted_at", "null")
            .execute()
        )
        deals = deals_resp.data or []

        total_deals = len(deals)
        total_value = sum(float(d.get("value", 0) or 0) for d in deals)
        active_deals = [d for d in deals if d.get("stage") not in ("closed_won", "closed_lost")]
        by_stage: dict[str, int] = {}
        for d in active_deals:
            stage = d.get("stage", "unknown")
            by_stage[stage] = by_stage.get(stage, 0) + 1

        at_risk = sum(1 for d in active_deals if (d.get("current_score") or 0) < 30)
        stalled = sum(1 for d in active_deals if d.get("score_trend") == "declining")

        # Weighted pipeline value (stage-based weights)
        stage_weights = {
            "prospecting": 0.05, "qualification": 0.15, "discovery": 0.30,
            "demo": 0.50, "proposal": 0.65, "negotiation": 0.80,
            "closed_won": 1.0, "closed_lost": 0.0,
        }
        weighted = sum(
            float(d.get("value", 0) or 0) * stage_weights.get(d.get("stage", ""), 0.1)
            for d in deals
        )

        # Call stats
        calls_resp = (
            self.db.table("calls")
            .select("id,duration_seconds,objection_count,suggestions_delivered,suggestions_accepted,status")
            .eq("organization_id", org)
            .gte("created_at", since)
            .execute()
        )
        calls = calls_resp.data or []
        completed_calls = [c for c in calls if c.get("status") == "completed"]
        total_calls = len(calls)
        durations = [c["duration_seconds"] for c in completed_calls if c.get("duration_seconds")]
        avg_duration = (sum(durations) / len(durations) / 60) if durations else 0
        total_objections = sum(c.get("objection_count", 0) or 0 for c in completed_calls)
        avg_objections = (total_objections / len(completed_calls)) if completed_calls else 0
        total_suggestions = sum(c.get("suggestions_delivered", 0) or 0 for c in completed_calls)
        total_accepted = sum(c.get("suggestions_accepted", 0) or 0 for c in completed_calls)
        acceptance_rate = (total_accepted / total_suggestions) if total_suggestions else 0

        # Score stats
        scores = [d.get("current_score", 0) or 0 for d in active_deals]
        avg_score = (sum(scores) / len(scores)) if scores else 0
        improving = sum(1 for d in active_deals if d.get("score_trend") == "improving")
        declining = sum(1 for d in active_deals if d.get("score_trend") == "declining")
        sorted_scores = sorted(scores)
        median_score = sorted_scores[len(sorted_scores) // 2] if sorted_scores else 0

        # Win rate
        closed = [d for d in deals if d.get("stage") in ("closed_won", "closed_lost")]
        won = sum(1 for d in closed if d.get("stage") == "closed_won")
        win_rate = (won / len(closed)) if closed else 0

        return {
            "pipeline": {
                "total_deals": total_deals,
                "total_value": total_value,
                "weighted_value": round(weighted, 2),
                "deals_by_stage": by_stage,
                "at_risk_count": at_risk,
                "stalled_count": stalled,
            },
            "calls": {
                "total_calls": total_calls,
                "avg_duration_minutes": round(avg_duration, 1),
                "avg_objections_per_call": round(avg_objections, 1),
                "coaching_suggestions_delivered": total_suggestions,
                "suggestion_acceptance_rate": round(acceptance_rate, 2),
            },
            "scores": {
                "avg_deal_score": round(avg_score, 1),
                "score_improving_count": improving,
                "score_declining_count": declining,
                "median_score": median_score,
            },
            "forecast": {
                "expected_revenue": round(weighted, 2),
                "best_case": round(total_value * 0.7, 2),
                "worst_case": round(weighted * 0.5, 2),
                "confidence": round(win_rate, 2) if win_rate else 0.5,
            },
            "performance": {
                "win_rate": round(win_rate, 2),
                "avg_deal_cycle_days": 0,  # requires closed_at - created_at computation
                "objection_resolution_rate": 0,  # requires objection aggregation
            },
        }
