"""Playbook repository — playbook and step CRUD."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.core.exceptions import NotFound
from app.repositories.base_repo import BaseRepository


class PlaybookRepository(BaseRepository):
    table_name = "playbooks"

    async def get_by_id(  # type: ignore[override]
        self,
        playbook_id: UUID,
        organization_id: UUID,
        *,
        select: str = "*",
    ) -> dict[str, Any]:
        response = (
            self._table()
            .select(select)
            .eq("id", str(playbook_id))
            .eq("organization_id", str(organization_id))
            .is_("deleted_at", "null")
            .maybe_single()
            .execute()
        )
        if not response.data:
            raise NotFound(resource="Playbook", resource_id=str(playbook_id))
        return response.data

    async def list_playbooks(
        self,
        organization_id: UUID,
        *,
        playbook_type: str | None = None,
        is_active: bool | None = None,
        cursor: str | None = None,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        filters: dict[str, Any] = {}
        if playbook_type:
            filters["playbook_type"] = playbook_type
        if is_active is not None:
            filters["is_active"] = is_active
        return await self.list_with_pagination(
            organization_id, cursor=cursor, limit=limit, filters=filters
        )

    # ── Steps ─────────────────────────────────────────────────────────

    async def list_steps(
        self,
        playbook_id: UUID,
        organization_id: UUID,
    ) -> list[dict[str, Any]]:
        response = (
            self.db.table("playbook_steps")
            .select("*")
            .eq("playbook_id", str(playbook_id))
            .eq("organization_id", str(organization_id))
            .order("order_index")
            .execute()
        )
        return response.data or []

    async def create_step(
        self,
        organization_id: UUID,
        playbook_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        data["organization_id"] = str(organization_id)
        data["playbook_id"] = str(playbook_id)
        response = self.db.table("playbook_steps").insert(data).execute()
        return self._first_or_raise(response, resource="PlaybookStep")

    async def get_step(
        self,
        step_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any]:
        response = (
            self.db.table("playbook_steps")
            .select("*")
            .eq("id", str(step_id))
            .eq("organization_id", str(organization_id))
            .maybe_single()
            .execute()
        )
        if not response.data:
            raise NotFound(resource="PlaybookStep", resource_id=str(step_id))
        return response.data

    async def update_step(
        self,
        step_id: UUID,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        clean = {k: v for k, v in data.items() if v is not None}
        clean["updated_at"] = datetime.now(timezone.utc).isoformat()
        response = (
            self.db.table("playbook_steps")
            .update(clean)
            .eq("id", str(step_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="PlaybookStep", resource_id=str(step_id))

    async def delete_step(
        self,
        step_id: UUID,
        organization_id: UUID,
    ) -> None:
        self.db.table("playbook_steps").delete().eq("id", str(step_id)).eq(
            "organization_id", str(organization_id)
        ).execute()

    async def reorder_steps(
        self,
        playbook_id: UUID,
        organization_id: UUID,
        ordered_ids: list[UUID],
    ) -> list[dict[str, Any]]:
        """Reorder steps by setting order_index based on position in list."""
        results: list[dict[str, Any]] = []
        for idx, step_id in enumerate(ordered_ids):
            response = (
                self.db.table("playbook_steps")
                .update({
                    "order_index": idx,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                })
                .eq("id", str(step_id))
                .eq("playbook_id", str(playbook_id))
                .eq("organization_id", str(organization_id))
                .execute()
            )
            if response.data:
                results.append(response.data[0])
        return results

    async def increment_usage(
        self,
        playbook_id: UUID,
        organization_id: UUID,
    ) -> None:
        """Bump times_used counter for a playbook."""
        playbook = await self.get_by_id(playbook_id, organization_id)
        self._table().update(
            {
                "times_used": (playbook.get("times_used", 0) or 0) + 1,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", str(playbook_id)).eq("organization_id", str(organization_id)).execute()
