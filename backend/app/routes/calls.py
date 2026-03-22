"""Call routes — CRUD, start/end, transcript, analytics, objections, suggestions."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.core.security import CurrentUser, get_current_user, require_manager_or_admin
from app.schemas.calls import (
    CallAnalyticsResponse,
    CallCreate,
    CallResponse,
    CallUpdate,
)
from app.schemas.common import CursorParams, PaginatedResponse, SuccessResponse
from app.services.call_service import CallService

router = APIRouter(prefix="/calls")


def _get_service() -> CallService:
    return CallService()


@router.get("", response_model=PaginatedResponse)
async def list_calls(
    deal_id: UUID | None = None,
    status: str | None = None,
    rep_id: UUID | None = None,
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """List calls with optional filters and pagination."""
    filters: dict = {}
    if deal_id:
        filters["deal_id"] = deal_id
    if status:
        filters["status"] = status
    if rep_id:
        filters["rep_id"] = rep_id
    elif user.role == "rep":
        filters["rep_id"] = user.id

    return await svc.list_calls(
        organization_id=user.organization_id,
        filters=filters,
        cursor=cursor,
        limit=limit,
    )


@router.get("/active", dependencies=[Depends(require_manager_or_admin)])
async def list_active_calls(
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """List currently active calls (manager/admin live monitoring)."""
    return await svc.list_calls(
        organization_id=user.organization_id,
        filters={"status": "active"},
        cursor=None,
        limit=50,
    )


@router.get("/{call_id}", response_model=SuccessResponse)
async def get_call(
    call_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """Get call detail."""
    data = await svc.get_call(call_id, user.organization_id)
    return SuccessResponse(data=data)


@router.post("", status_code=201, response_model=SuccessResponse)
async def create_call(
    body: CallCreate,
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """Create/register a new call."""
    data = await svc.create_call(
        organization_id=user.organization_id,
        rep_id=user.id,
        payload=body,
    )
    return SuccessResponse(data=data)


@router.patch("/{call_id}", response_model=SuccessResponse)
async def update_call(
    call_id: UUID,
    body: CallUpdate,
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """Update call notes/disposition."""
    data = await svc.update_call(call_id, user.organization_id, body)
    return SuccessResponse(data=data)


@router.post("/{call_id}/start", response_model=SuccessResponse)
async def start_call(
    call_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """Start a call — initiates Deepgram stream, sets status to active."""
    data = await svc.start_call(call_id, user.organization_id)
    return SuccessResponse(data=data)


@router.post("/{call_id}/end", response_model=SuccessResponse)
async def end_call(
    call_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """End a call — closes stream, triggers post-call analytics."""
    data = await svc.end_call(call_id, user.organization_id)
    return SuccessResponse(data=data)


@router.get("/{call_id}/transcript")
async def get_transcript(
    call_id: UUID,
    cursor: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """Get full transcript for a call."""
    return await svc.get_transcript(call_id, user.organization_id, cursor, limit)


@router.get("/{call_id}/transcript/search")
async def search_transcript(
    call_id: UUID,
    q: str = Query(..., min_length=2),
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """Search within a call transcript."""
    return await svc.search_transcript(call_id, user.organization_id, q)


@router.get("/{call_id}/analytics", response_model=SuccessResponse)
async def get_call_analytics(
    call_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """Get post-call analytics (summary, key moments, metrics)."""
    data = await svc.get_call_analytics(call_id, user.organization_id)
    return SuccessResponse(data=data)


@router.get("/{call_id}/objections")
async def get_call_objections(
    call_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """List objections detected in this call."""
    return await svc.get_call_objections(call_id, user.organization_id)


@router.get("/{call_id}/suggestions")
async def get_call_suggestions(
    call_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """List coaching suggestions generated for this call."""
    return await svc.get_call_suggestions(call_id, user.organization_id)


@router.get("/{call_id}/recording", response_model=SuccessResponse)
async def get_call_recording(
    call_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CallService = Depends(_get_service),
):
    """Get presigned S3 URL for call recording playback."""
    data = await svc.get_recording_url(call_id, user.organization_id)
    return SuccessResponse(data=data)
