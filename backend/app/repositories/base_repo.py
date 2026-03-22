"""
Base repository with common CRUD operations against Supabase.

All repositories inherit from this.  Every query is scoped to
``organization_id`` to enforce tenant isolation at the data-access layer
(belt-and-suspenders with RLS).
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from supabase import Client as SupabaseClient

from app.core.exceptions import NotFound

logger = logging.getLogger("dealpulse.repository")


class BaseRepository:
    """Thin wrapper providing org-scoped CRUD helpers over a Supabase table."""

    table_name: str = ""

    def __init__(self, supabase: SupabaseClient) -> None:
        self.db = supabase

    # ── Helpers ───────────────────────────────────────────────────────

    def _table(self):  # noqa: ANN202
        return self.db.table(self.table_name)

    @staticmethod
    def _first_or_none(response) -> dict[str, Any] | None:  # noqa: ANN001
        data = response.data
        return data[0] if data else None

    @staticmethod
    def _first_or_raise(response, resource: str = "Resource", resource_id: str | None = None) -> dict[str, Any]:  # noqa: ANN001
        data = response.data
        if not data:
            raise NotFound(resource=resource, resource_id=resource_id)
        return data[0]

    # ── Generic CRUD ──────────────────────────────────────────────────

    async def get_by_id(
        self,
        record_id: UUID,
        organization_id: UUID,
        *,
        select: str = "*",
    ) -> dict[str, Any]:
        """Fetch a single record by primary key, scoped to org."""
        response = (
            self._table()
            .select(select)
            .eq("id", str(record_id))
            .eq("organization_id", str(organization_id))
            .maybe_single()
            .execute()
        )
        if not response.data:
            raise NotFound(resource=self.table_name, resource_id=str(record_id))
        return response.data

    async def list_with_pagination(
        self,
        organization_id: UUID,
        *,
        select: str = "*",
        cursor: str | None = None,
        limit: int = 20,
        order_column: str = "created_at",
        order_desc: bool = True,
        filters: dict[str, Any] | None = None,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        """
        Paginated list with cursor support.

        Returns (rows, total_count, next_cursor, has_more).
        """
        query = (
            self._table()
            .select(select, count="exact")
            .eq("organization_id", str(organization_id))
        )

        # Apply soft-delete filter if the table has deleted_at
        if filters and "include_deleted" not in filters:
            query = query.is_("deleted_at", "null")
        elif not filters:
            # Attempt to filter deleted — safe to call even if column missing
            try:
                query = query.is_("deleted_at", "null")
            except Exception:
                pass

        # Additional filters
        if filters:
            for key, value in filters.items():
                if key in ("include_deleted",):
                    continue
                if value is not None:
                    query = query.eq(key, str(value) if isinstance(value, UUID) else value)

        # Cursor pagination
        if cursor:
            if order_desc:
                query = query.lt(order_column, cursor)
            else:
                query = query.gt(order_column, cursor)

        # Ordering
        query = query.order(order_column, desc=order_desc)

        # Limit + 1 to check has_more
        query = query.limit(limit + 1)

        response = query.execute()
        rows = response.data or []
        total = response.count or len(rows)

        has_more = len(rows) > limit
        if has_more:
            rows = rows[:limit]

        next_cursor_value = None
        if has_more and rows:
            next_cursor_value = str(rows[-1].get(order_column, ""))

        return rows, total, next_cursor_value, has_more

    async def create(
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Insert a new record, scoped to org."""
        data["organization_id"] = str(organization_id)
        response = self._table().insert(data).execute()
        return self._first_or_raise(response, resource=self.table_name)

    async def update(
        self,
        record_id: UUID,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Update an existing record by PK, scoped to org."""
        # Remove None values to avoid overwriting with nulls
        clean = {k: v for k, v in data.items() if v is not None}
        if not clean:
            return await self.get_by_id(record_id, organization_id)

        response = (
            self._table()
            .update(clean)
            .eq("id", str(record_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(
            response, resource=self.table_name, resource_id=str(record_id)
        )

    async def soft_delete(
        self,
        record_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Set deleted_at timestamp (soft delete)."""
        from datetime import datetime, timezone

        return await self.update(
            record_id,
            organization_id,
            {"deleted_at": datetime.now(timezone.utc).isoformat()},
        )

    async def hard_delete(
        self,
        record_id: UUID,
        organization_id: UUID,
    ) -> None:
        """Permanently remove a record (use sparingly)."""
        self._table().delete().eq("id", str(record_id)).eq(
            "organization_id", str(organization_id)
        ).execute()

    async def count(
        self,
        organization_id: UUID,
        filters: dict[str, Any] | None = None,
    ) -> int:
        """Count records matching org + optional filters."""
        query = (
            self._table()
            .select("id", count="exact")
            .eq("organization_id", str(organization_id))
        )
        if filters:
            for key, value in filters.items():
                if value is not None:
                    query = query.eq(key, str(value) if isinstance(value, UUID) else value)

        response = query.execute()
        return response.count or 0
