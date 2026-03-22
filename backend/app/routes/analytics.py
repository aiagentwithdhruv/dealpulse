"""Analytics routes — dashboard, pipeline, reps, forecast."""

from __future__ import annotations
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from app.core.security import CurrentUser, get_current_user, require_manager_or_admin
from app.schemas.common import SuccessResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics")

def _svc() -> AnalyticsService:
    return AnalyticsService()

@router.get("/dashboard", dependencies=[Depends(require_manager_or_admin)])
async def get_dashboard(
    period: str = Query("30d", regex="^(7d|30d|90d)$"),
    user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_svc),
):
    """Aggregated dashboard — pipeline summary, call stats, score distribution, forecast."""
    data = await svc.get_dashboard(user.organization_id, period)
    return SuccessResponse(data=data)

@router.get("/pipeline", dependencies=[Depends(require_manager_or_admin)])
async def get_pipeline_analytics(
    period: str = Query("30d"),
    user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_svc),
):
    """Pipeline analytics — stage conversion rates, velocity, stuck deals."""
    data = await svc.get_pipeline_analytics(user.organization_id, period)
    return SuccessResponse(data=data)

@router.get("/reps", dependencies=[Depends(require_manager_or_admin)])
async def get_reps_performance(
    period: str = Query("30d"),
    user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_svc),
):
    """Rep performance — calls made, win rate, avg deal size, objection handling."""
    data = await svc.get_reps_performance(user.organization_id, period)
    return SuccessResponse(data=data)

@router.get("/reps/{rep_id}")
async def get_rep_detail(
    rep_id: UUID,
    period: str = Query("30d"),
    user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_svc),
):
    """Individual rep performance detail."""
    data = await svc.get_rep_detail(rep_id, user.organization_id, period)
    return SuccessResponse(data=data)

@router.get("/calls", dependencies=[Depends(require_manager_or_admin)])
async def get_call_analytics(
    period: str = Query("30d"),
    user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_svc),
):
    data = await svc.get_call_analytics(user.organization_id, period)
    return SuccessResponse(data=data)

@router.get("/objections", dependencies=[Depends(require_manager_or_admin)])
async def get_objection_analytics(
    period: str = Query("30d"),
    user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_svc),
):
    data = await svc.get_objection_analytics(user.organization_id, period)
    return SuccessResponse(data=data)

@router.get("/forecast", dependencies=[Depends(require_manager_or_admin)])
async def get_forecast(
    user: CurrentUser = Depends(get_current_user),
    svc: AnalyticsService = Depends(_svc),
):
    data = await svc.get_forecast(user.organization_id)
    return SuccessResponse(data=data)
