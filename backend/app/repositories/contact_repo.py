"""Contact repository — people associated with deals and leads."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.exceptions import NotFound
from app.repositories.base_repo import BaseRepository


class ContactRepository(BaseRepository):
    table_name = "contacts"

    async def get_by_id(  # type: ignore[override]
        self,
        contact_id: UUID,
        organization_id: UUID,
        *,
        select: str = "*",
    ) -> dict[str, Any]:
        response = (
            self._table()
            .select(select)
            .eq("id", str(contact_id))
            .eq("organization_id", str(organization_id))
            .is_("deleted_at", "null")
            .maybe_single()
            .execute()
        )
        if not response.data:
            raise NotFound(resource="Contact", resource_id=str(contact_id))
        return response.data

    async def list_by_company(
        self,
        organization_id: UUID,
        company_name: str,
        *,
        cursor: str | None = None,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        return await self.list_with_pagination(
            organization_id,
            cursor=cursor,
            limit=limit,
            filters={"company_name": company_name},
        )

    async def search(
        self,
        organization_id: UUID,
        query: str,
        *,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Search contacts by name, email, or company (ILIKE)."""
        pattern = f"%{query}%"
        response = (
            self._table()
            .select("*")
            .eq("organization_id", str(organization_id))
            .is_("deleted_at", "null")
            .or_(
                f"first_name.ilike.{pattern},"
                f"last_name.ilike.{pattern},"
                f"email.ilike.{pattern},"
                f"company_name.ilike.{pattern}"
            )
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def get_interactions(
        self,
        contact_id: UUID,
        organization_id: UUID,
        *,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Fetch contact_interactions for a given contact."""
        response = (
            self.db.table("contact_interactions")
            .select("*")
            .eq("contact_id", str(contact_id))
            .eq("organization_id", str(organization_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def create_interaction(
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Record a new interaction with a contact."""
        data["organization_id"] = str(organization_id)
        response = self.db.table("contact_interactions").insert(data).execute()
        return self._first_or_raise(response, resource="ContactInteraction")

    async def get_deals(
        self,
        contact_id: UUID,
        organization_id: UUID,
        *,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Fetch deals associated with a contact."""
        response = (
            self.db.table("deals")
            .select("*")
            .eq("contact_id", str(contact_id))
            .eq("organization_id", str(organization_id))
            .is_("deleted_at", "null")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def get_calls(
        self,
        contact_id: UUID,
        organization_id: UUID,
        *,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Fetch calls associated with a contact."""
        response = (
            self.db.table("calls")
            .select("*")
            .eq("contact_id", str(contact_id))
            .eq("organization_id", str(organization_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []
