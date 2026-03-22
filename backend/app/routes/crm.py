"""CRM routes — connections, sync, field mapping (Phase 2 scaffold)."""

from __future__ import annotations
from uuid import UUID
from fastapi import APIRouter, Depends
from app.core.security import CurrentUser, get_current_user, require_admin, require_manager_or_admin
from app.schemas.common import SuccessResponse
from app.schemas.crm import CrmConnectionCreate, CrmConnectionUpdate
from app.services.crm_service import CrmService

router = APIRouter(prefix="/crm")

def _svc() -> CrmService:
    return CrmService()

@router.get("/connections", dependencies=[Depends(require_admin)])
async def list_connections(
    user: CurrentUser = Depends(get_current_user),
    svc: CrmService = Depends(_svc),
):
    data = await svc.list_connections(user.organization_id)
    return SuccessResponse(data=data)

@router.post("/connections", status_code=201, dependencies=[Depends(require_admin)])
async def create_connection(
    body: CrmConnectionCreate,
    user: CurrentUser = Depends(get_current_user),
    svc: CrmService = Depends(_svc),
):
    data = await svc.create_connection(user.organization_id, body)
    return SuccessResponse(data=data)

@router.patch("/connections/{conn_id}", dependencies=[Depends(require_admin)])
async def update_connection(
    conn_id: UUID,
    body: CrmConnectionUpdate,
    user: CurrentUser = Depends(get_current_user),
    svc: CrmService = Depends(_svc),
):
    data = await svc.update_connection(conn_id, user.organization_id, body)
    return SuccessResponse(data=data)

@router.post("/connections/{conn_id}/test", dependencies=[Depends(require_admin)])
async def test_connection(
    conn_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CrmService = Depends(_svc),
):
    data = await svc.test_connection(conn_id, user.organization_id)
    return SuccessResponse(data=data)

@router.post("/sync", dependencies=[Depends(require_manager_or_admin)])
async def trigger_sync(
    deal_id: UUID | None = None,
    user: CurrentUser = Depends(get_current_user),
    svc: CrmService = Depends(_svc),
):
    data = await svc.trigger_sync(user.organization_id, deal_id)
    return SuccessResponse(data=data)

@router.get("/sync/status", dependencies=[Depends(require_manager_or_admin)])
async def get_sync_status(
    user: CurrentUser = Depends(get_current_user),
    svc: CrmService = Depends(_svc),
):
    data = await svc.get_sync_status(user.organization_id)
    return SuccessResponse(data=data)

@router.get("/sync/logs", dependencies=[Depends(require_admin)])
async def get_sync_logs(
    user: CurrentUser = Depends(get_current_user),
    svc: CrmService = Depends(_svc),
):
    data = await svc.get_sync_logs(user.organization_id)
    return SuccessResponse(data=data)
