"""Admin management — organization, users, teams, AI config, audit logs."""

from __future__ import annotations
from uuid import UUID
from app.integrations.supabase_client import get_supabase_client


class AdminService:
    def __init__(self) -> None:
        self.db = get_supabase_client()

    async def get_organization(self, org_id: UUID) -> dict:
        result = self.db.table("tenants").select("*").eq("id", str(org_id)).execute()
        return result.data[0] if result.data else {}

    async def update_organization(self, org_id: UUID, updates: dict) -> dict:
        result = self.db.table("tenants").update(updates).eq("id", str(org_id)).execute()
        return result.data[0] if result.data else {}

    async def list_users(self, org_id: UUID, cursor: str | None, limit: int) -> dict:
        query = self.db.table("users").select("*", count="exact").eq(
            "organization_id", str(org_id)).order("created_at", desc=True).limit(limit)
        result = query.execute()
        return {"data": result.data or [], "total": result.count or 0}

    async def invite_user(self, org_id: UUID, email: str, role: str, team_id: UUID | None) -> dict:
        data = {
            "organization_id": str(org_id),
            "email": email,
            "display_name": email.split("@")[0],
            "role": role,
            "status": "invited",
        }
        if team_id:
            data["team_id"] = str(team_id)
        result = self.db.table("users").insert(data).execute()
        return result.data[0] if result.data else {}

    async def update_user(self, user_id: UUID, org_id: UUID, updates: dict) -> dict:
        result = self.db.table("users").update(updates).eq(
            "id", str(user_id)).eq("organization_id", str(org_id)).execute()
        return result.data[0] if result.data else {}

    async def list_teams(self, org_id: UUID) -> list:
        result = self.db.table("teams").select("*").eq("organization_id", str(org_id)).execute()
        return result.data or []

    async def create_team(self, org_id: UUID, name: str, manager_id: UUID | None) -> dict:
        data = {"organization_id": str(org_id), "name": name}
        if manager_id:
            data["manager_id"] = str(manager_id)
        result = self.db.table("teams").insert(data).execute()
        return result.data[0] if result.data else {}

    async def get_ai_config(self, org_id: UUID) -> dict:
        tenant = self.db.table("tenants").select("settings").eq("id", str(org_id)).execute()
        settings = (tenant.data[0].get("settings") or {}) if tenant.data else {}
        return {
            "objection_detection": {
                "enabled": settings.get("objection_enabled", True),
                "model": settings.get("classification_model", "gpt-4o-mini"),
                "confidence_threshold": settings.get("objection_threshold", 0.7),
                "batch_interval_seconds": settings.get("batch_interval", 5),
            },
            "coaching_suggestions": {
                "enabled": settings.get("coaching_enabled", True),
                "model": settings.get("coaching_model", "gpt-4o"),
                "max_suggestions_per_call": settings.get("max_suggestions", 10),
                "cache_ttl_seconds": settings.get("cache_ttl", 3600),
            },
            "deal_scoring": {
                "enabled": True,
                "method": settings.get("scoring_method", "heuristic"),
                "at_risk_threshold": settings.get("at_risk_threshold", 30),
            },
            "lead_scoring": {
                "enabled": True,
                "decay_points_per_week": settings.get("lead_decay", 2),
                "hot_lead_threshold": settings.get("hot_threshold", 80),
            },
        }

    async def update_ai_config(self, org_id: UUID, config: dict) -> dict:
        tenant = self.db.table("tenants").select("settings").eq("id", str(org_id)).execute()
        current = (tenant.data[0].get("settings") or {}) if tenant.data else {}
        current.update(config)
        self.db.table("tenants").update({"settings": current}).eq("id", str(org_id)).execute()
        return await self.get_ai_config(org_id)

    async def list_audit_logs(self, org_id: UUID, action: str | None, resource_type: str | None, cursor: str | None, limit: int) -> dict:
        query = self.db.table("audit_logs").select("*", count="exact").eq(
            "organization_id", str(org_id)).order("created_at", desc=True).limit(limit)
        if action:
            query = query.eq("action", action)
        if resource_type:
            query = query.eq("resource_type", resource_type)
        result = query.execute()
        return {"data": result.data or [], "total": result.count or 0}

    async def get_usage(self, org_id: UUID) -> dict:
        tenant = self.db.table("tenants").select("*").eq("id", str(org_id)).execute()
        t = tenant.data[0] if tenant.data else {}
        calls = self.db.table("calls").select("id", count="exact").eq(
            "organization_id", str(org_id)).execute()
        users = self.db.table("users").select("id", count="exact").eq(
            "organization_id", str(org_id)).eq("status", "active").execute()
        ai_logs = self.db.table("ai_decision_logs").select("cost_usd").eq(
            "organization_id", str(org_id)).execute()
        total_cost = sum(float(l.get("cost_usd") or 0) for l in (ai_logs.data or []))
        return {
            "plan": t.get("plan", "starter"),
            "calls_this_month": calls.count or 0,
            "max_calls_per_month": t.get("max_calls_per_month", 500),
            "active_users": users.count or 0,
            "max_seats": t.get("max_seats", 5),
            "ai_cost_usd": round(total_cost, 4),
        }
