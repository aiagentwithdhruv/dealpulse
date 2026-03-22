"""Recording routes — list, playback, transcript, bookmarks, search."""

from __future__ import annotations
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from app.core.security import CurrentUser, get_current_user
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.services.recording_service import RecordingService

router = APIRouter(prefix="/recordings")

def _svc() -> RecordingService:
    return RecordingService()

@router.get("", response_model=PaginatedResponse)
async def list_recordings(
    rep_id: UUID | None = None,
    deal_id: UUID | None = None,
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    svc: RecordingService = Depends(_svc),
):
    filters: dict = {}
    if rep_id:
        filters["rep_id"] = rep_id
    if deal_id:
        filters["deal_id"] = deal_id
    return await svc.list_recordings(user.organization_id, filters, cursor, limit)

@router.get("/search")
async def search_recordings(
    q: str = Query(..., min_length=2),
    user: CurrentUser = Depends(get_current_user),
    svc: RecordingService = Depends(_svc),
):
    data = await svc.search_recordings(user.organization_id, q)
    return SuccessResponse(data=data)

@router.get("/{recording_id}", response_model=SuccessResponse)
async def get_recording(
    recording_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: RecordingService = Depends(_svc),
):
    data = await svc.get_recording(recording_id, user.organization_id)
    return SuccessResponse(data=data)

@router.get("/{recording_id}/playback", response_model=SuccessResponse)
async def get_playback_url(
    recording_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: RecordingService = Depends(_svc),
):
    data = await svc.get_playback_url(recording_id, user.organization_id)
    return SuccessResponse(data=data)

@router.get("/{recording_id}/transcript")
async def get_recording_transcript(
    recording_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: RecordingService = Depends(_svc),
):
    data = await svc.get_transcript(recording_id, user.organization_id)
    return SuccessResponse(data=data)
