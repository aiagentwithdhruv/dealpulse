"""Call repository — call lifecycle and query operations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.core.exceptions import NotFound
from app.repositories.base_repo import BaseRepository


class CallRepository(BaseRepository):
    table_name = "calls"

    async def get_by_id(  # type: ignore[override]
        self,
        call_id: UUID,
        organization_id: UUID,
        *,
        select: str = "*",
    ) -> dict[str, Any]:
        response = (
            self._table()
            .select(select)
            .eq("id", str(call_id))
            .eq("organization_id", str(organization_id))
            .maybe_single()
            .execute()
        )
        if not response.data:
            raise NotFound(resource="Call", resource_id=str(call_id))
        return response.data

    async def list_by_deal(
        self,
        organization_id: UUID,
        deal_id: UUID,
        *,
        cursor: str | None = None,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        return await self.list_with_pagination(
            organization_id,
            cursor=cursor,
            limit=limit,
            filters={"deal_id": deal_id},
        )

    async def list_by_rep(
        self,
        organization_id: UUID,
        rep_id: UUID,
        *,
        status: str | None = None,
        cursor: str | None = None,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        filters: dict[str, Any] = {"rep_id": rep_id}
        if status:
            filters["status"] = status
        return await self.list_with_pagination(
            organization_id, cursor=cursor, limit=limit, filters=filters
        )

    async def get_active_calls(
        self,
        organization_id: UUID,
    ) -> list[dict[str, Any]]:
        """Return all currently active calls for manager monitoring."""
        response = (
            self._table()
            .select("*")
            .eq("organization_id", str(organization_id))
            .eq("status", "active")
            .order("started_at", desc=True)
            .execute()
        )
        return response.data or []

    async def update_status(
        self,
        call_id: UUID,
        organization_id: UUID,
        status: str,
        *,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Transition call status with optional extra fields."""
        data: dict[str, Any] = {
            "status": status,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        if status == "active":
            data["started_at"] = datetime.now(timezone.utc).isoformat()
        elif status in ("completed", "failed", "cancelled"):
            data["ended_at"] = datetime.now(timezone.utc).isoformat()
        if extra:
            data.update(extra)

        response = (
            self._table()
            .update(data)
            .eq("id", str(call_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="Call", resource_id=str(call_id))

    async def update_metrics(
        self,
        call_id: UUID,
        organization_id: UUID,
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        """Update post-call computed metrics (talk ratio, counts, duration)."""
        metrics["updated_at"] = datetime.now(timezone.utc).isoformat()
        response = (
            self._table()
            .update(metrics)
            .eq("id", str(call_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="Call", resource_id=str(call_id))

    async def count_by_org_this_month(
        self,
        organization_id: UUID,
    ) -> int:
        """Count calls created this calendar month for quota checking."""
        now = datetime.now(timezone.utc)
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        response = (
            self._table()
            .select("id", count="exact")
            .eq("organization_id", str(organization_id))
            .gte("created_at", month_start.isoformat())
            .execute()
        )
        return response.count or 0
