"""Contact management — CRUD, interactions, related deals/calls."""

from __future__ import annotations
from uuid import UUID
from app.integrations.supabase_client import get_supabase_client
from app.repositories.contact_repo import ContactRepository


class ContactService:
    def __init__(self) -> None:
        db = get_supabase_client()
        self.contact_repo = ContactRepository(db)
        self.db = db

    async def list_contacts(self, org_id: UUID, filters: dict, cursor: str | None, limit: int, search: str | None = None) -> dict:
        rows, total, next_cursor, has_more = await self.contact_repo.list_with_pagination(
            org_id, filters=filters, cursor=cursor, limit=limit,
        )
        return {"data": rows, "total": total, "next_cursor": next_cursor, "has_more": has_more}

    async def get_contact(self, contact_id: UUID, org_id: UUID) -> dict:
        return await self.contact_repo.get_by_id(contact_id, org_id)

    async def create_contact(self, org_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        return await self.contact_repo.create(org_id, data)

    async def update_contact(self, contact_id: UUID, org_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        return await self.contact_repo.update(contact_id, org_id, data)

    async def get_interactions(self, contact_id: UUID, org_id: UUID) -> list:
        result = (
            self.db.table("contact_interactions")
            .select("*")
            .eq("contact_id", str(contact_id))
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []

    async def get_contact_deals(self, contact_id: UUID, org_id: UUID) -> list:
        result = (
            self.db.table("deals")
            .select("*")
            .eq("contact_id", str(contact_id))
            .eq("organization_id", str(org_id))
            .is_("deleted_at", "null")
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []

    async def get_contact_calls(self, contact_id: UUID, org_id: UUID) -> list:
        result = (
            self.db.table("calls")
            .select("*")
            .eq("contact_id", str(contact_id))
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []
