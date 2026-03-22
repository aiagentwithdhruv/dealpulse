"""Lead management — CRUD, scoring, conversion to deal."""

from __future__ import annotations
from uuid import UUID
from app.integrations.supabase_client import get_supabase_client
from app.repositories.lead_repo import LeadRepository
from app.services.scoring_service import ScoringService


class LeadService:
    def __init__(self) -> None:
        db = get_supabase_client()
        self.lead_repo = LeadRepository(db)
        self.db = db
        self.scoring = ScoringService()

    async def list_leads(self, org_id: UUID, filters: dict, cursor: str | None, limit: int) -> dict:
        rows, total, next_cursor, has_more = await self.lead_repo.list_with_pagination(
            org_id, filters=filters, cursor=cursor, limit=limit,
        )
        return {"data": rows, "total": total, "next_cursor": next_cursor, "has_more": has_more}

    async def get_lead(self, lead_id: UUID, org_id: UUID) -> dict:
        return await self.lead_repo.get_by_id(lead_id, org_id)

    async def create_lead(self, org_id: UUID, owner_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        data["owner_id"] = str(owner_id)
        return await self.lead_repo.create(org_id, data)

    async def update_lead(self, lead_id: UUID, org_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        return await self.lead_repo.update(lead_id, org_id, data)

    async def delete_lead(self, lead_id: UUID, org_id: UUID) -> None:
        await self.lead_repo.soft_delete(lead_id, org_id)

    async def get_lead_score(self, lead_id: UUID, org_id: UUID) -> dict:
        return await self.scoring.compute_lead_score(lead_id, org_id)

    async def get_score_history(self, lead_id: UUID, org_id: UUID) -> list:
        result = (
            self.db.table("lead_scores")
            .select("*")
            .eq("lead_id", str(lead_id))
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        )
        return result.data or []

    async def convert_to_deal(self, lead_id: UUID, org_id: UUID, user_id: UUID) -> dict:
        """Convert lead to deal — creates deal, links contact, updates lead status."""
        lead = await self.lead_repo.get_by_id(lead_id, org_id)

        # Create deal from lead data
        deal_data = {
            "organization_id": str(org_id),
            "owner_id": str(user_id),
            "title": f"{lead.get('company_name', 'New')} - Opportunity",
            "company_name": lead.get("company_name", "Unknown"),
            "stage": "prospecting",
            "contact_id": lead.get("contact_id"),
        }
        deal = self.db.table("deals").insert(deal_data).execute()
        deal_id = deal.data[0]["id"] if deal.data else None

        # Update lead status
        await self.lead_repo.update(lead_id, org_id, {
            "status": "converted",
            "converted_deal_id": deal_id,
        })

        return {"lead_id": str(lead_id), "deal_id": deal_id, "status": "converted"}

    async def get_interactions(self, lead_id: UUID, org_id: UUID) -> list:
        lead = await self.lead_repo.get_by_id(lead_id, org_id)
        contact_id = lead.get("contact_id")
        if not contact_id:
            return []
        result = (
            self.db.table("contact_interactions")
            .select("*")
            .eq("contact_id", str(contact_id))
            .eq("organization_id", str(org_id))
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []
