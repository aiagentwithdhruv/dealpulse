"""Lead repository — CRUD, scoring, and conversion."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.core.exceptions import Conflict, NotFound
from app.repositories.base_repo import BaseRepository


class LeadRepository(BaseRepository):
    table_name = "leads"

    async def get_by_id(  # type: ignore[override]
        self,
        lead_id: UUID,
        organization_id: UUID,
        *,
        select: str = "*",
    ) -> dict[str, Any]:
        response = (
            self._table()
            .select(select)
            .eq("id", str(lead_id))
            .eq("organization_id", str(organization_id))
            .is_("deleted_at", "null")
            .maybe_single()
            .execute()
        )
        if not response.data:
            raise NotFound(resource="Lead", resource_id=str(lead_id))
        return response.data

    async def list_by_status(
        self,
        organization_id: UUID,
        status: str,
        *,
        cursor: str | None = None,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        return await self.list_with_pagination(
            organization_id,
            cursor=cursor,
            limit=limit,
            filters={"status": status},
        )

    async def list_by_owner(
        self,
        organization_id: UUID,
        owner_id: UUID,
        *,
        status: str | None = None,
        cursor: str | None = None,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        filters: dict[str, Any] = {"owner_id": owner_id}
        if status:
            filters["status"] = status
        return await self.list_with_pagination(
            organization_id, cursor=cursor, limit=limit, filters=filters
        )

    async def update_score(
        self,
        lead_id: UUID,
        organization_id: UUID,
        score: int,
        score_factors: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        data: dict[str, Any] = {
            "score": score,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        if score_factors is not None:
            data["score_factors"] = score_factors
        response = (
            self._table()
            .update(data)
            .eq("id", str(lead_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="Lead", resource_id=str(lead_id))

    async def convert_to_deal(
        self,
        lead_id: UUID,
        organization_id: UUID,
        deal_id: UUID,
    ) -> dict[str, Any]:
        """Mark a lead as converted and link the resulting deal."""
        lead = await self.get_by_id(lead_id, organization_id)
        if lead.get("status") == "converted":
            raise Conflict(
                message="Lead is already converted",
                details={"lead_id": str(lead_id), "existing_deal_id": lead.get("converted_deal_id")},
            )

        data = {
            "status": "converted",
            "converted_deal_id": str(deal_id),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        response = (
            self._table()
            .update(data)
            .eq("id", str(lead_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="Lead", resource_id=str(lead_id))

    async def update_last_interaction(
        self,
        lead_id: UUID,
        organization_id: UUID,
    ) -> None:
        """Touch last_interaction_at timestamp."""
        self._table().update(
            {"last_interaction_at": datetime.now(timezone.utc).isoformat()}
        ).eq("id", str(lead_id)).eq("organization_id", str(organization_id)).execute()
