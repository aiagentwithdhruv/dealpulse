"""Admin routes — organization, users, teams, AI config, audit logs."""

from __future__ import annotations
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from app.core.security import CurrentUser, get_current_user, require_admin, require_manager_or_admin
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin")

def _svc() -> AdminService:
    return AdminService()

@router.get("/organization", dependencies=[Depends(require_admin)])
async def get_organization(
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    data = await svc.get_organization(user.organization_id)
    return SuccessResponse(data=data)

@router.patch("/organization", dependencies=[Depends(require_admin)])
async def update_organization(
    updates: dict,
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    data = await svc.update_organization(user.organization_id, updates)
    return SuccessResponse(data=data)

@router.get("/users", dependencies=[Depends(require_admin)])
async def list_users(
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    return await svc.list_users(user.organization_id, cursor, limit)

@router.post("/users/invite", status_code=201, dependencies=[Depends(require_admin)])
async def invite_user(
    email: str,
    role: str = "rep",
    team_id: UUID | None = None,
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    data = await svc.invite_user(user.organization_id, email, role, team_id)
    return SuccessResponse(data=data)

@router.patch("/users/{user_id}", dependencies=[Depends(require_admin)])
async def update_user(
    user_id: UUID,
    updates: dict,
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    data = await svc.update_user(user_id, user.organization_id, updates)
    return SuccessResponse(data=data)

@router.get("/teams", dependencies=[Depends(require_manager_or_admin)])
async def list_teams(
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    data = await svc.list_teams(user.organization_id)
    return SuccessResponse(data=data)

@router.post("/teams", status_code=201, dependencies=[Depends(require_admin)])
async def create_team(
    name: str,
    manager_id: UUID | None = None,
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    data = await svc.create_team(user.organization_id, name, manager_id)
    return SuccessResponse(data=data)

@router.get("/config/ai", dependencies=[Depends(require_admin)])
async def get_ai_config(
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    data = await svc.get_ai_config(user.organization_id)
    return SuccessResponse(data=data)

@router.patch("/config/ai", dependencies=[Depends(require_admin)])
async def update_ai_config(
    config: dict,
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    data = await svc.update_ai_config(user.organization_id, config)
    return SuccessResponse(data=data)

@router.get("/audit-logs", dependencies=[Depends(require_admin)])
async def list_audit_logs(
    action: str | None = None,
    resource_type: str | None = None,
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    return await svc.list_audit_logs(user.organization_id, action, resource_type, cursor, limit)

@router.get("/usage", dependencies=[Depends(require_admin)])
async def get_usage(
    user: CurrentUser = Depends(get_current_user),
    svc: AdminService = Depends(_svc),
):
    data = await svc.get_usage(user.organization_id)
    return SuccessResponse(data=data)
