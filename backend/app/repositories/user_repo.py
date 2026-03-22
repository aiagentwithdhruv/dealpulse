"""User repository — identity and access management queries."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.core.exceptions import NotFound
from app.repositories.base_repo import BaseRepository


class UserRepository(BaseRepository):
    table_name = "users"

    async def get_by_email(
        self,
        email: str,
        organization_id: UUID | None = None,
    ) -> dict[str, Any] | None:
        """Fetch user by email, optionally scoped to an org."""
        query = self._table().select("*").eq("email", email)
        if organization_id:
            query = query.eq("organization_id", str(organization_id))
        response = query.maybe_single().execute()
        return response.data

    async def get_by_auth_id(self, auth_id: UUID) -> dict[str, Any] | None:
        """Fetch user by Supabase Auth user id."""
        response = (
            self._table()
            .select("*")
            .eq("auth_id", str(auth_id))
            .maybe_single()
            .execute()
        )
        return response.data

    async def get_by_id(  # type: ignore[override]
        self,
        user_id: UUID,
        organization_id: UUID,
        *,
        select: str = "*",
    ) -> dict[str, Any]:
        response = (
            self._table()
            .select(select)
            .eq("id", str(user_id))
            .eq("organization_id", str(organization_id))
            .maybe_single()
            .execute()
        )
        if not response.data:
            raise NotFound(resource="User", resource_id=str(user_id))
        return response.data

    async def list_by_org(
        self,
        organization_id: UUID,
        *,
        role: str | None = None,
        status: str | None = None,
        cursor: str | None = None,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        """List users in an organization with optional role/status filters."""
        filters: dict[str, Any] = {}
        if role:
            filters["role"] = role
        if status:
            filters["status"] = status

        return await self.list_with_pagination(
            organization_id,
            cursor=cursor,
            limit=limit,
            filters=filters,
        )

    async def create(  # type: ignore[override]
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Create a new user record."""
        data["organization_id"] = str(organization_id)
        response = self._table().insert(data).execute()
        return self._first_or_raise(response, resource="User")

    async def update(  # type: ignore[override]
        self,
        user_id: UUID,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Update user fields."""
        clean = {k: v for k, v in data.items() if v is not None}
        clean["updated_at"] = datetime.now(timezone.utc).isoformat()
        response = (
            self._table()
            .update(clean)
            .eq("id", str(user_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="User", resource_id=str(user_id))

    async def deactivate(
        self,
        user_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Set user status to 'deactivated'."""
        return await self.update(
            user_id,
            organization_id,
            {"status": "deactivated"},
        )

    async def update_last_active(
        self,
        user_id: UUID,
        organization_id: UUID,
    ) -> None:
        """Touch last_active_at timestamp."""
        self._table().update(
            {"last_active_at": datetime.now(timezone.utc).isoformat()}
        ).eq("id", str(user_id)).eq("organization_id", str(organization_id)).execute()

    async def count_active(self, organization_id: UUID) -> int:
        """Count active users in the org (for seat-limit checks)."""
        return await self.count(organization_id, filters={"status": "active"})
