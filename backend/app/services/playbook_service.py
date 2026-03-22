"""Playbook management — CRUD playbooks and steps."""

from __future__ import annotations
from uuid import UUID
from app.integrations.supabase_client import get_supabase_client
from app.repositories.playbook_repo import PlaybookRepository


class PlaybookService:
    def __init__(self) -> None:
        db = get_supabase_client()
        self.playbook_repo = PlaybookRepository(db)
        self.db = db

    async def list_playbooks(self, org_id: UUID, filters: dict, cursor: str | None, limit: int) -> dict:
        rows, total, next_cursor, has_more = await self.playbook_repo.list_with_pagination(
            org_id, filters=filters, cursor=cursor, limit=limit,
        )
        return {"data": rows, "total": total, "next_cursor": next_cursor, "has_more": has_more}

    async def get_playbook(self, playbook_id: UUID, org_id: UUID) -> dict:
        playbook = await self.playbook_repo.get_by_id(playbook_id, org_id)
        steps = self.db.table("playbook_steps").select("*").eq(
            "playbook_id", str(playbook_id)).eq(
            "organization_id", str(org_id)).order("order_index").execute()
        playbook["steps"] = steps.data or []
        return playbook

    async def create_playbook(self, org_id: UUID, user_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        data["created_by"] = str(user_id)
        return await self.playbook_repo.create(org_id, data)

    async def update_playbook(self, playbook_id: UUID, org_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        return await self.playbook_repo.update(playbook_id, org_id, data)

    async def list_steps(self, playbook_id: UUID, org_id: UUID) -> list:
        result = self.db.table("playbook_steps").select("*").eq(
            "playbook_id", str(playbook_id)).eq(
            "organization_id", str(org_id)).order("order_index").execute()
        return result.data or []

    async def add_step(self, playbook_id: UUID, org_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        data["playbook_id"] = str(playbook_id)
        data["organization_id"] = str(org_id)
        result = self.db.table("playbook_steps").insert(data).execute()
        return result.data[0] if result.data else {}

    async def update_step(self, step_id: UUID, org_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        result = self.db.table("playbook_steps").update(data).eq(
            "id", str(step_id)).eq("organization_id", str(org_id)).execute()
        return result.data[0] if result.data else {}

    async def reorder_steps(self, playbook_id: UUID, org_id: UUID, step_ids: list[UUID]) -> None:
        for idx, sid in enumerate(step_ids):
            self.db.table("playbook_steps").update({"order_index": idx}).eq(
                "id", str(sid)).eq("organization_id", str(org_id)).execute()

    async def get_effectiveness(self, playbook_id: UUID, org_id: UUID) -> dict:
        playbook = await self.playbook_repo.get_by_id(playbook_id, org_id)
        return {
            "playbook_id": str(playbook_id),
            "times_used": playbook.get("times_used", 0),
            "win_rate_when_used": playbook.get("win_rate_when_used"),
        }
