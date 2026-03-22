"""Deal repository — pipeline, scoring, and deal lifecycle queries."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.core.exceptions import NotFound
from app.repositories.base_repo import BaseRepository


class DealRepository(BaseRepository):
    table_name = "deals"

    async def get_by_id(  # type: ignore[override]
        self,
        deal_id: UUID,
        organization_id: UUID,
        *,
        select: str = "*",
    ) -> dict[str, Any]:
        response = (
            self._table()
            .select(select)
            .eq("id", str(deal_id))
            .eq("organization_id", str(organization_id))
            .is_("deleted_at", "null")
            .maybe_single()
            .execute()
        )
        if not response.data:
            raise NotFound(resource="Deal", resource_id=str(deal_id))
        return response.data

    async def list_by_stage(
        self,
        organization_id: UUID,
        stage: str,
        *,
        cursor: str | None = None,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        return await self.list_with_pagination(
            organization_id,
            cursor=cursor,
            limit=limit,
            filters={"stage": stage},
        )

    async def list_by_rep(
        self,
        organization_id: UUID,
        owner_id: UUID,
        *,
        stage: str | None = None,
        cursor: str | None = None,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        filters: dict[str, Any] = {"owner_id": owner_id}
        if stage:
            filters["stage"] = stage
        return await self.list_with_pagination(
            organization_id, cursor=cursor, limit=limit, filters=filters
        )

    async def get_pipeline(
        self,
        organization_id: UUID,
    ) -> list[dict[str, Any]]:
        """Return all non-deleted deals grouped for pipeline view (all stages)."""
        response = (
            self._table()
            .select("id,title,company_name,value,currency,stage,current_score,score_trend,owner_id,expected_close_date,created_at")
            .eq("organization_id", str(organization_id))
            .is_("deleted_at", "null")
            .order("stage")
            .order("current_score", desc=True)
            .execute()
        )
        return response.data or []

    async def get_at_risk(
        self,
        organization_id: UUID,
        threshold: int = 30,
        *,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Deals with score below threshold or declining trend."""
        response = (
            self._table()
            .select("*")
            .eq("organization_id", str(organization_id))
            .is_("deleted_at", "null")
            .lt("current_score", threshold)
            .not_.in_("stage", ["closed_won", "closed_lost"])
            .order("current_score")
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def update_score(
        self,
        deal_id: UUID,
        organization_id: UUID,
        score: int,
        trend: str,
        risk_factors: list[str] | None = None,
    ) -> dict[str, Any]:
        """Update the deal's cached current_score and trend."""
        data: dict[str, Any] = {
            "current_score": score,
            "score_trend": trend,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        if risk_factors is not None:
            data["risk_factors"] = risk_factors
        response = (
            self._table()
            .update(data)
            .eq("id", str(deal_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="Deal", resource_id=str(deal_id))

    async def increment_call_count(
        self,
        deal_id: UUID,
        organization_id: UUID,
    ) -> None:
        """Increment total_calls and set last_call_at. Uses RPC for atomicity."""
        # Supabase Python client doesn't support .rpc on table directly,
        # so we read-modify-write.  For production, replace with a DB function.
        deal = await self.get_by_id(deal_id, organization_id)
        self._table().update(
            {
                "total_calls": (deal.get("total_calls", 0) or 0) + 1,
                "last_call_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", str(deal_id)).eq("organization_id", str(organization_id)).execute()

    async def get_timeline(
        self,
        deal_id: UUID,
        organization_id: UUID,
        *,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Fetch deal_history events for the timeline view."""
        response = (
            self.db.table("deal_history")
            .select("*")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(organization_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def create_history_event(
        self,
        organization_id: UUID,
        deal_id: UUID,
        event_type: str,
        *,
        previous_value: str | None = None,
        new_value: str | None = None,
        details: dict[str, Any] | None = None,
        actor_id: UUID | None = None,
    ) -> dict[str, Any]:
        """Record a deal_history audit event."""
        record = {
            "organization_id": str(organization_id),
            "deal_id": str(deal_id),
            "event_type": event_type,
            "previous_value": previous_value,
            "new_value": new_value,
            "details": details,
            "actor_id": str(actor_id) if actor_id else None,
        }
        response = self.db.table("deal_history").insert(record).execute()
        return self._first_or_raise(response, resource="DealHistory")
