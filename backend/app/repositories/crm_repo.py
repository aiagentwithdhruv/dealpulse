"""CRM connection and sync log repository."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from app.core.exceptions import NotFound
from app.repositories.base_repo import BaseRepository


class CrmRepository(BaseRepository):
    table_name = "crm_connections"

    async def get_config(
        self,
        organization_id: UUID,
    ) -> dict[str, Any] | None:
        """Get the CRM connection for an org (one per org)."""
        response = (
            self._table()
            .select("*")
            .eq("organization_id", str(organization_id))
            .maybe_single()
            .execute()
        )
        return response.data

    async def get_config_by_id(
        self,
        connection_id: UUID,
        organization_id: UUID,
    ) -> dict[str, Any]:
        response = (
            self._table()
            .select("*")
            .eq("id", str(connection_id))
            .eq("organization_id", str(organization_id))
            .maybe_single()
            .execute()
        )
        if not response.data:
            raise NotFound(resource="CrmConnection", resource_id=str(connection_id))
        return response.data

    async def upsert_config(
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Create or update the CRM connection config for an org."""
        existing = await self.get_config(organization_id)
        data["organization_id"] = str(organization_id)
        data["updated_at"] = datetime.now(timezone.utc).isoformat()

        if existing:
            response = (
                self._table()
                .update(data)
                .eq("organization_id", str(organization_id))
                .execute()
            )
        else:
            response = self._table().insert(data).execute()

        return self._first_or_raise(response, resource="CrmConnection")

    async def update_config(
        self,
        connection_id: UUID,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        clean = {k: v for k, v in data.items() if v is not None}
        clean["updated_at"] = datetime.now(timezone.utc).isoformat()
        response = (
            self._table()
            .update(clean)
            .eq("id", str(connection_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="CrmConnection", resource_id=str(connection_id))

    async def delete_config(
        self,
        connection_id: UUID,
        organization_id: UUID,
    ) -> None:
        self._table().delete().eq("id", str(connection_id)).eq(
            "organization_id", str(organization_id)
        ).execute()

    # ── Sync logs ─────────────────────────────────────────────────────

    async def create_sync_log(
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        data["organization_id"] = str(organization_id)
        response = self.db.table("crm_sync_logs").insert(data).execute()
        return self._first_or_raise(response, resource="CrmSyncLog")

    async def get_sync_history(
        self,
        organization_id: UUID,
        *,
        deal_id: UUID | None = None,
        status: str | None = None,
        cursor: str | None = None,
        limit: int = 50,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        query = (
            self.db.table("crm_sync_logs")
            .select("*", count="exact")
            .eq("organization_id", str(organization_id))
        )
        if deal_id:
            query = query.eq("deal_id", str(deal_id))
        if status:
            query = query.eq("status", status)

        query = query.order("synced_at", desc=True)

        if cursor:
            query = query.lt("synced_at", cursor)

        query = query.limit(limit + 1)
        response = query.execute()

        rows = response.data or []
        total = response.count or len(rows)
        has_more = len(rows) > limit
        if has_more:
            rows = rows[:limit]
        next_cursor = rows[-1]["synced_at"] if has_more and rows else None

        return rows, total, next_cursor, has_more

    async def get_sync_status(
        self,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Get overall sync status: last sync, pending count, error count."""
        config = await self.get_config(organization_id)
        if not config:
            return {
                "connected": False,
                "last_sync_at": None,
                "pending_count": 0,
                "error_count": 0,
            }

        # Get recent sync logs for summary
        pending_resp = (
            self.db.table("crm_sync_logs")
            .select("id", count="exact")
            .eq("organization_id", str(organization_id))
            .eq("status", "pending")
            .execute()
        )
        error_resp = (
            self.db.table("crm_sync_logs")
            .select("id", count="exact")
            .eq("organization_id", str(organization_id))
            .eq("status", "failed")
            .execute()
        )

        return {
            "connected": config.get("enabled", False),
            "provider": config.get("provider"),
            "last_sync_at": config.get("last_sync_at"),
            "pending_count": pending_resp.count or 0,
            "error_count": error_resp.count or 0,
        }

    async def update_field_mapping(
        self,
        organization_id: UUID,
        field_mapping: dict[str, str],
    ) -> dict[str, Any]:
        """Update the field mapping on the org's CRM connection."""
        config = await self.get_config(organization_id)
        if not config:
            raise NotFound(resource="CrmConnection")
        response = (
            self._table()
            .update({
                "field_mapping": field_mapping,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="CrmConnection")
