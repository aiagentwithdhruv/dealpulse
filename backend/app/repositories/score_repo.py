"""Score repository — deal_scores and lead_scores history."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.repositories.base_repo import BaseRepository


class ScoreRepository(BaseRepository):
    table_name = "deal_scores"

    # ── Deal scores ───────────────────────────────────────────────────

    async def create_deal_score(
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        data["organization_id"] = str(organization_id)
        response = self._table().insert(data).execute()
        return self._first_or_raise(response, resource="DealScore")

    async def get_deal_history(
        self,
        deal_id: UUID,
        organization_id: UUID,
        *,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        response = (
            self._table()
            .select("*")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(organization_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def get_latest_deal_score(
        self,
        deal_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any] | None:
        response = (
            self._table()
            .select("*")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(organization_id))
            .order("created_at", desc=True)
            .limit(1)
            .maybe_single()
            .execute()
        )
        return response.data

    # ── Lead scores ───────────────────────────────────────────────────

    async def create_lead_score(
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        data["organization_id"] = str(organization_id)
        response = self.db.table("lead_scores").insert(data).execute()
        return self._first_or_raise(response, resource="LeadScore")

    async def get_lead_history(
        self,
        lead_id: UUID,
        organization_id: UUID,
        *,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        response = (
            self.db.table("lead_scores")
            .select("*")
            .eq("lead_id", str(lead_id))
            .eq("organization_id", str(organization_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def get_latest_lead_score(
        self,
        lead_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any] | None:
        response = (
            self.db.table("lead_scores")
            .select("*")
            .eq("lead_id", str(lead_id))
            .eq("organization_id", str(organization_id))
            .order("created_at", desc=True)
            .limit(1)
            .maybe_single()
            .execute()
        )
        return response.data
