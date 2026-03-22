"""Notification repository — in-app notification CRUD."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.repositories.base_repo import BaseRepository


class NotificationRepository(BaseRepository):
    table_name = "notifications"

    async def create(  # type: ignore[override]
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        data["organization_id"] = str(organization_id)
        response = self._table().insert(data).execute()
        return self._first_or_raise(response, resource="Notification")

    async def list_by_user(
        self,
        user_id: UUID,
        organization_id: UUID,
        *,
        unread_only: bool = False,
        cursor: str | None = None,
        limit: int = 30,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        """List notifications for a user, newest first."""
        query = (
            self._table()
            .select("*", count="exact")
            .eq("user_id", str(user_id))
            .eq("organization_id", str(organization_id))
        )
        if unread_only:
            query = query.eq("read", False)

        query = query.order("created_at", desc=True)

        if cursor:
            query = query.lt("created_at", cursor)

        query = query.limit(limit + 1)
        response = query.execute()

        rows = response.data or []
        total = response.count or len(rows)
        has_more = len(rows) > limit
        if has_more:
            rows = rows[:limit]
        next_cursor = rows[-1]["created_at"] if has_more and rows else None

        return rows, total, next_cursor, has_more

    async def mark_read(
        self,
        notification_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Mark a single notification as read."""
        response = (
            self._table()
            .update({
                "read": True,
                "read_at": datetime.now(timezone.utc).isoformat(),
            })
            .eq("id", str(notification_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(
            response, resource="Notification", resource_id=str(notification_id)
        )

    async def mark_all_read(
        self,
        user_id: UUID,
        organization_id: UUID,
    ) -> int:
        """Mark all unread notifications for a user as read. Returns count updated."""
        now = datetime.now(timezone.utc).isoformat()
        response = (
            self._table()
            .update({"read": True, "read_at": now})
            .eq("user_id", str(user_id))
            .eq("organization_id", str(organization_id))
            .eq("read", False)
            .execute()
        )
        return len(response.data or [])

    async def unread_count(
        self,
        user_id: UUID,
        organization_id: UUID,
    ) -> int:
        """Count unread notifications for a user."""
        response = (
            self._table()
            .select("id", count="exact")
            .eq("user_id", str(user_id))
            .eq("organization_id", str(organization_id))
            .eq("read", False)
            .execute()
        )
        return response.count or 0

    async def create_bulk(
        self,
        organization_id: UUID,
        notifications: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Batch-create notifications (e.g., alerting all managers of at-risk deal)."""
        for n in notifications:
            n["organization_id"] = str(organization_id)
        response = self._table().insert(notifications).execute()
        return response.data or []
