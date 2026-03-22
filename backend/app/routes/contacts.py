"""Contact routes — CRUD, interaction history."""

from __future__ import annotations
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from app.core.security import CurrentUser, get_current_user
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.schemas.contacts import ContactCreate, ContactUpdate
from app.services.contact_service import ContactService

router = APIRouter(prefix="/contacts")

def _svc() -> ContactService:
    return ContactService()

@router.get("", response_model=PaginatedResponse)
async def list_contacts(
    company: str | None = None,
    search: str | None = None,
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    svc: ContactService = Depends(_svc),
):
    filters: dict = {}
    if company:
        filters["company_name"] = company
    return await svc.list_contacts(user.organization_id, filters, cursor, limit, search)

@router.get("/{contact_id}", response_model=SuccessResponse)
async def get_contact(
    contact_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: ContactService = Depends(_svc),
):
    data = await svc.get_contact(contact_id, user.organization_id)
    return SuccessResponse(data=data)

@router.post("", status_code=201, response_model=SuccessResponse)
async def create_contact(
    body: ContactCreate,
    user: CurrentUser = Depends(get_current_user),
    svc: ContactService = Depends(_svc),
):
    data = await svc.create_contact(user.organization_id, body)
    return SuccessResponse(data=data)

@router.patch("/{contact_id}", response_model=SuccessResponse)
async def update_contact(
    contact_id: UUID,
    body: ContactUpdate,
    user: CurrentUser = Depends(get_current_user),
    svc: ContactService = Depends(_svc),
):
    data = await svc.update_contact(contact_id, user.organization_id, body)
    return SuccessResponse(data=data)

@router.get("/{contact_id}/interactions")
async def get_contact_interactions(
    contact_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: ContactService = Depends(_svc),
):
    data = await svc.get_interactions(contact_id, user.organization_id)
    return SuccessResponse(data=data)

@router.get("/{contact_id}/deals")
async def get_contact_deals(
    contact_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: ContactService = Depends(_svc),
):
    data = await svc.get_contact_deals(contact_id, user.organization_id)
    return SuccessResponse(data=data)

@router.get("/{contact_id}/calls")
async def get_contact_calls(
    contact_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: ContactService = Depends(_svc),
):
    data = await svc.get_contact_calls(contact_id, user.organization_id)
    return SuccessResponse(data=data)
