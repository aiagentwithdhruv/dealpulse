"""AI / Coaching routes — suggestions, analysis, scoring, objection detection."""

from __future__ import annotations
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from app.core.security import CurrentUser, get_current_user, require_admin
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.services.coaching_service import CoachingService

router = APIRouter(prefix="/ai")

def _svc() -> CoachingService:
    return CoachingService()

@router.post("/coaching/suggest", response_model=SuccessResponse)
async def suggest_coaching(
    call_id: UUID,
    objection_text: str,
    objection_type: str = "pricing",
    user: CurrentUser = Depends(get_current_user),
    svc: CoachingService = Depends(_svc),
):
    """Generate a coaching suggestion for a detected objection."""
    data = await svc.generate_suggestion(
        organization_id=user.organization_id,
        call_id=call_id,
        objection_text=objection_text,
        objection_type=objection_type,
    )
    return SuccessResponse(data=data)

@router.post("/coaching/analyze-call", response_model=SuccessResponse)
async def analyze_call(
    call_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CoachingService = Depends(_svc),
):
    """Trigger or retrieve call analysis."""
    data = await svc.analyze_call(call_id, user.organization_id)
    return SuccessResponse(data=data)

@router.post("/scoring/deal", response_model=SuccessResponse)
async def score_deal(
    deal_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CoachingService = Depends(_svc),
):
    """Compute or refresh deal score."""
    data = await svc.score_deal(deal_id, user.organization_id)
    return SuccessResponse(data=data)

@router.post("/scoring/lead", response_model=SuccessResponse)
async def score_lead(
    lead_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: CoachingService = Depends(_svc),
):
    """Compute or refresh lead score."""
    data = await svc.score_lead(lead_id, user.organization_id)
    return SuccessResponse(data=data)

@router.post("/detect-objections", response_model=SuccessResponse)
async def detect_objections(
    text: str,
    user: CurrentUser = Depends(get_current_user),
    svc: CoachingService = Depends(_svc),
):
    """Run objection detection on text input (testing/manual)."""
    data = await svc.detect_objections(text, user.organization_id)
    return SuccessResponse(data=data)

@router.get("/decision-logs", dependencies=[Depends(require_admin)])
async def list_decision_logs(
    decision_type: str | None = None,
    call_id: UUID | None = None,
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    svc: CoachingService = Depends(_svc),
):
    return await svc.list_decision_logs(user.organization_id, decision_type, call_id, cursor, limit)

@router.get("/costs", dependencies=[Depends(require_admin)])
async def get_ai_costs(
    user: CurrentUser = Depends(get_current_user),
    svc: CoachingService = Depends(_svc),
):
    data = await svc.get_costs(user.organization_id)
    return SuccessResponse(data=data)
