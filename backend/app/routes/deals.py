"""Deal routes — CRUD, scoring, pipeline, forecast, timeline."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.core.security import CurrentUser, get_current_user, require_manager_or_admin
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.schemas.deals import DealCreate, DealUpdate
from app.services.deal_service import DealService

router = APIRouter(prefix="/deals")


def _get_service() -> DealService:
    return DealService()


@router.get("", response_model=PaginatedResponse)
async def list_deals(
    stage: str | None = None,
    owner_id: UUID | None = None,
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """List deals with filters and pagination."""
    filters: dict = {}
    if stage:
        filters["stage"] = stage
    if owner_id:
        filters["owner_id"] = owner_id
    elif user.role == "rep":
        filters["owner_id"] = user.id
    return await svc.list_deals(user.organization_id, filters, cursor, limit)


@router.get("/pipeline", dependencies=[Depends(require_manager_or_admin)])
async def get_pipeline(
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Pipeline view — deals grouped by stage with aggregate stats."""
    data = await svc.get_pipeline(user.organization_id)
    return SuccessResponse(data=data)


@router.get("/forecast", dependencies=[Depends(require_manager_or_admin)])
async def get_forecast(
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Revenue forecast — weighted pipeline, confidence bands."""
    data = await svc.get_forecast(user.organization_id)
    return SuccessResponse(data=data)


@router.get("/at-risk", dependencies=[Depends(require_manager_or_admin)])
async def get_at_risk_deals(
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """List deals at risk (score below threshold, stalled, declining)."""
    data = await svc.get_at_risk_deals(user.organization_id)
    return SuccessResponse(data=data)


@router.get("/{deal_id}", response_model=SuccessResponse)
async def get_deal(
    deal_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Get deal detail with current score, contacts, last call summary."""
    data = await svc.get_deal(deal_id, user.organization_id)
    return SuccessResponse(data=data)


@router.post("", status_code=201, response_model=SuccessResponse)
async def create_deal(
    body: DealCreate,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Create a new deal."""
    data = await svc.create_deal(user.organization_id, user.id, body)
    return SuccessResponse(data=data)


@router.patch("/{deal_id}", response_model=SuccessResponse)
async def update_deal(
    deal_id: UUID,
    body: DealUpdate,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Update deal (stage, value, owner, notes, etc.)."""
    data = await svc.update_deal(deal_id, user.organization_id, body)
    return SuccessResponse(data=data)


@router.delete("/{deal_id}", status_code=204, dependencies=[Depends(require_manager_or_admin)])
async def delete_deal(
    deal_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Soft-delete a deal."""
    await svc.delete_deal(deal_id, user.organization_id)
    return None


@router.get("/{deal_id}/score", response_model=SuccessResponse)
async def get_deal_score(
    deal_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Get current deal score with factor breakdown."""
    data = await svc.get_deal_score(deal_id, user.organization_id)
    return SuccessResponse(data=data)


@router.get("/{deal_id}/score/history")
async def get_deal_score_history(
    deal_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Get deal score history (time series)."""
    data = await svc.get_score_history(deal_id, user.organization_id)
    return SuccessResponse(data=data)


@router.post("/{deal_id}/score/refresh", response_model=SuccessResponse)
async def refresh_deal_score(
    deal_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Trigger manual deal score recalculation."""
    data = await svc.refresh_score(deal_id, user.organization_id)
    return SuccessResponse(data=data)


@router.get("/{deal_id}/calls")
async def get_deal_calls(
    deal_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """List all calls for this deal."""
    data = await svc.get_deal_calls(deal_id, user.organization_id)
    return SuccessResponse(data=data)


@router.get("/{deal_id}/timeline")
async def get_deal_timeline(
    deal_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Unified timeline — calls, score changes, stage changes, notes."""
    data = await svc.get_deal_timeline(deal_id, user.organization_id)
    return SuccessResponse(data=data)


@router.get("/{deal_id}/risk-factors")
async def get_risk_factors(
    deal_id: UUID,
    user: CurrentUser = Depends(get_current_user),
    svc: DealService = Depends(_get_service),
):
    """Current risk factors for this deal."""
    data = await svc.get_risk_factors(deal_id, user.organization_id)
    return SuccessResponse(data=data)
