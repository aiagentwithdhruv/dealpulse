"""Playbook routes — CRUD playbooks and steps."""

from __future__ import annotations
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from app.core.security import CurrentUser, get_current_user, require_manager_or_admin
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.schemas.playbooks import PlaybookCreate, PlaybookStepCreate, PlaybookStepUpdate, PlaybookUpdate
from app.services.playbook_service import PlaybookService

router = APIRouter(prefix="/playbooks")

def _svc() -> PlaybookService:
    return PlaybookService()

@router.get("", response_model=PaginatedResponse)
async def list_playbooks(
    playbook_type: str | None = None,
    is_active: bool | None = None,
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    svc: PlaybookService = Depends(_svc),
):
    filters: dict = {}
    if playbook_type:
        filters["playbook_type"] = playbook_type
    if is_active is not None:
        filters["is_active"] = is_active
    return await svc.list_playbooks(user.organization_id, filters, cursor, limit)

@router.get("/{playbook_id}", response_model=SuccessResponse)
async def get_playbook(
    playbook_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: PlaybookService = Depends(_svc),
):
    data = await svc.get_playbook(playbook_id, user.organization_id)
    return SuccessResponse(data=data)

@router.post("", status_code=201, dependencies=[Depends(require_manager_or_admin)])
async def create_playbook(
    body: PlaybookCreate,
    user: CurrentUser = Depends(get_current_user),
    svc: PlaybookService = Depends(_svc),
):
    data = await svc.create_playbook(user.organization_id, user.id, body)
    return SuccessResponse(data=data)

@router.patch("/{playbook_id}", dependencies=[Depends(require_manager_or_admin)])
async def update_playbook(
    playbook_id: UUID,
    body: PlaybookUpdate,
    user: CurrentUser = Depends(get_current_user),
    svc: PlaybookService = Depends(_svc),
):
    data = await svc.update_playbook(playbook_id, user.organization_id, body)
    return SuccessResponse(data=data)

@router.get("/{playbook_id}/steps")
async def list_steps(
    playbook_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: PlaybookService = Depends(_svc),
):
    data = await svc.list_steps(playbook_id, user.organization_id)
    return SuccessResponse(data=data)

@router.post("/{playbook_id}/steps", status_code=201, dependencies=[Depends(require_manager_or_admin)])
async def add_step(
    playbook_id: UUID,
    body: PlaybookStepCreate,
    user: CurrentUser = Depends(get_current_user),
    svc: PlaybookService = Depends(_svc),
):
    data = await svc.add_step(playbook_id, user.organization_id, body)
    return SuccessResponse(data=data)

@router.patch("/{playbook_id}/steps/{step_id}", dependencies=[Depends(require_manager_or_admin)])
async def update_step(
    playbook_id: UUID,
    step_id: UUID,
    body: PlaybookStepUpdate,
    user: CurrentUser = Depends(get_current_user),
    svc: PlaybookService = Depends(_svc),
):
    data = await svc.update_step(step_id, user.organization_id, body)
    return SuccessResponse(data=data)

@router.post("/{playbook_id}/steps/reorder", dependencies=[Depends(require_manager_or_admin)])
async def reorder_steps(
    playbook_id: UUID,
    step_ids: list[UUID],
    user: CurrentUser = Depends(get_current_user),
    svc: PlaybookService = Depends(_svc),
):
    await svc.reorder_steps(playbook_id, user.organization_id, step_ids)
    return SuccessResponse(message="Steps reordered")

@router.get("/{playbook_id}/effectiveness", dependencies=[Depends(require_manager_or_admin)])
async def get_effectiveness(
    playbook_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: PlaybookService = Depends(_svc),
):
    data = await svc.get_effectiveness(playbook_id, user.organization_id)
    return SuccessResponse(data=data)
