"""Deal schemas — CRUD, scoring, pipeline, forecast, timeline."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import CrmProvider, CrmSyncStatus, DealStage


class DealCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    company_name: str = Field(min_length=1, max_length=300)
    contact_id: UUID | None = None
    value: float | None = None
    currency: str = "USD"
    stage: DealStage = DealStage.prospecting
    expected_close_date: date | None = None
    next_steps: str | None = None
    crm_external_id: str | None = None
    metadata: dict[str, Any] | None = None


class DealUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    company_name: str | None = None
    contact_id: UUID | None = None
    value: float | None = None
    currency: str | None = None
    stage: DealStage | None = None
    expected_close_date: date | None = None
    next_steps: str | None = None
    owner_id: UUID | None = None
    metadata: dict[str, Any] | None = None


class DealResponse(BaseModel):
    id: UUID
    organization_id: UUID
    owner_id: UUID
    contact_id: UUID | None = None
    title: str
    company_name: str
    value: float | None = None
    currency: str = "USD"
    stage: DealStage
    current_score: int = 0
    score_trend: str = "stable"
    risk_factors: list[str] = []
    expected_close_date: date | None = None
    next_steps: str | None = None
    total_calls: int = 0
    last_call_at: datetime | None = None
    crm_external_id: str | None = None
    crm_provider: CrmProvider | None = None
    crm_sync_status: CrmSyncStatus = CrmSyncStatus.not_configured
    crm_last_synced_at: datetime | None = None
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class DealListResponse(BaseModel):
    data: list[DealResponse]
    total: int
    next_cursor: str | None = None
    has_more: bool = False


class ScoreFactor(BaseModel):
    score: int
    weight: float
    signals: list[str] = []


class DealScoreResponse(BaseModel):
    deal_id: UUID
    current_score: int
    previous_score: int | None = None
    trend: str = "stable"
    factors: dict[str, ScoreFactor] = {}
    risk_factors: list[str] = []
    model_version: str = "heuristic_v1"
    last_updated_at: datetime | None = None


class DealTimelineEvent(BaseModel):
    id: UUID
    event_type: str
    previous_value: str | None = None
    new_value: str | None = None
    details: dict[str, Any] | None = None
    actor_id: UUID | None = None
    created_at: datetime


class PipelineStageStats(BaseModel):
    stage: DealStage
    count: int
    total_value: float
    avg_score: float


class PipelineResponse(BaseModel):
    stages: list[PipelineStageStats]
    total_deals: int
    total_value: float
    weighted_value: float


class ForecastResponse(BaseModel):
    expected_revenue: float
    best_case: float
    worst_case: float
    confidence: float
    deals_by_stage: dict[str, int] = {}
    period: str = "current_quarter"
