"""Lead routes — CRUD, scoring, conversion, interactions."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.core.security import CurrentUser, get_current_user, require_manager_or_admin
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.schemas.leads import LeadCreate, LeadUpdate
from app.services.lead_service import LeadService

router = APIRouter(prefix="/leads")


def _svc() -> LeadService:
    return LeadService()


@router.get("", response_model=PaginatedResponse)
async def list_leads(
    status: str | None = None,
    source: str | None = None,
    owner_id: UUID | None = None,
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    svc: LeadService = Depends(_svc),
):
    filters: dict = {}
    if status:
        filters["status"] = status
    if source:
        filters["source"] = source
    if owner_id:
        filters["owner_id"] = owner_id
    elif user.role == "rep":
        filters["owner_id"] = user.id
    return await svc.list_leads(user.organization_id, filters, cursor, limit)


@router.get("/{lead_id}", response_model=SuccessResponse)
async def get_lead(
    lead_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: LeadService = Depends(_svc),
):
    data = await svc.get_lead(lead_id, user.organization_id)
    return SuccessResponse(data=data)


@router.post("", status_code=201, response_model=SuccessResponse)
async def create_lead(
    body: LeadCreate,
    user: CurrentUser = Depends(get_current_user),
    svc: LeadService = Depends(_svc),
):
    data = await svc.create_lead(user.organization_id, user.id, body)
    return SuccessResponse(data=data)


@router.patch("/{lead_id}", response_model=SuccessResponse)
async def update_lead(
    lead_id: UUID,
    body: LeadUpdate,
    user: CurrentUser = Depends(get_current_user),
    svc: LeadService = Depends(_svc),
):
    data = await svc.update_lead(lead_id, user.organization_id, body)
    return SuccessResponse(data=data)


@router.delete("/{lead_id}", status_code=204, dependencies=[Depends(require_manager_or_admin)])
async def delete_lead(
    lead_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: LeadService = Depends(_svc),
):
    await svc.delete_lead(lead_id, user.organization_id)
    return None


@router.get("/{lead_id}/score", response_model=SuccessResponse)
async def get_lead_score(
    lead_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: LeadService = Depends(_svc),
):
    data = await svc.get_lead_score(lead_id, user.organization_id)
    return SuccessResponse(data=data)


@router.get("/{lead_id}/score/history")
async def get_lead_score_history(
    lead_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: LeadService = Depends(_svc),
):
    data = await svc.get_score_history(lead_id, user.organization_id)
    return SuccessResponse(data=data)


@router.post("/{lead_id}/convert", response_model=SuccessResponse)
async def convert_lead(
    lead_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: LeadService = Depends(_svc),
):
    """Convert lead to deal — creates deal, links contact."""
    data = await svc.convert_to_deal(lead_id, user.organization_id, user.id)
    return SuccessResponse(data=data)


@router.get("/{lead_id}/interactions")
async def get_lead_interactions(
    lead_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: LeadService = Depends(_svc),
):
    data = await svc.get_interactions(lead_id, user.organization_id)
    return SuccessResponse(data=data)
