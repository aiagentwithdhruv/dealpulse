"""CRM sync orchestration (Phase 2 scaffold)."""

from __future__ import annotations
from uuid import UUID
from app.integrations.supabase_client import get_supabase_client


class CrmService:
    def __init__(self) -> None:
        self.db = get_supabase_client()

    async def list_connections(self, org_id: UUID) -> list:
        result = self.db.table("crm_connections").select("*").eq(
            "organization_id", str(org_id)).execute()
        return result.data or []

    async def create_connection(self, org_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        data["organization_id"] = str(org_id)
        result = self.db.table("crm_connections").insert(data).execute()
        return result.data[0] if result.data else {}

    async def update_connection(self, conn_id: UUID, org_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        result = self.db.table("crm_connections").update(data).eq(
            "id", str(conn_id)).eq("organization_id", str(org_id)).execute()
        return result.data[0] if result.data else {}

    async def test_connection(self, conn_id: UUID, org_id: UUID) -> dict:
        return {"status": "ok", "message": "CRM connection test — Phase 2"}

    async def trigger_sync(self, org_id: UUID, deal_id: UUID | None) -> dict:
        return {"status": "queued", "message": "CRM sync — Phase 2"}

    async def get_sync_status(self, org_id: UUID) -> dict:
        return {"status": "not_configured", "message": "CRM sync not configured — Phase 2"}

    async def get_sync_logs(self, org_id: UUID) -> list:
        result = self.db.table("crm_sync_logs").select("*").eq(
            "organization_id", str(org_id)).order("synced_at", desc=True).limit(50).execute()
        return result.data or []
