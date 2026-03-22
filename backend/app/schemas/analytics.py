"""Analytics & dashboard schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


# ── Sub-models for dashboard ─────────────────────────────────────────────────


class PipelineSummary(BaseModel):
    total_deals: int = 0
    total_value: float = 0
    weighted_value: float = 0
    deals_by_stage: dict[str, int] = {}
    at_risk_count: int = 0
    stalled_count: int = 0


class CallsSummary(BaseModel):
    total_calls: int = 0
    avg_duration_minutes: float = 0
    avg_objections_per_call: float = 0
    coaching_suggestions_delivered: int = 0
    suggestion_acceptance_rate: float = 0


class ScoresSummary(BaseModel):
    avg_deal_score: float = 0
    score_improving_count: int = 0
    score_declining_count: int = 0
    median_score: float = 0


class ForecastSummary(BaseModel):
    expected_revenue: float = 0
    best_case: float = 0
    worst_case: float = 0
    confidence: float = 0


class PerformanceSummary(BaseModel):
    win_rate: float = 0
    avg_deal_cycle_days: float = 0
    objection_resolution_rate: float = 0


# ── Dashboard ─────────────────────────────────────────────────────────────────


class DashboardResponse(BaseModel):
    period: str = "last_30_days"
    pipeline: PipelineSummary = PipelineSummary()
    calls: CallsSummary = CallsSummary()
    scores: ScoresSummary = ScoresSummary()
    forecast: ForecastSummary = ForecastSummary()
    performance: PerformanceSummary = PerformanceSummary()

    model_config = ConfigDict(from_attributes=True)


# ── Rep performance ──────────────────────────────────────────────────────────


class RepPerformanceResponse(BaseModel):
    rep_id: UUID
    display_name: str
    total_calls: int = 0
    total_deals: int = 0
    win_rate: float = 0
    avg_deal_value: float = 0
    avg_deal_score: float = 0
    objection_resolution_rate: float = 0
    coaching_acceptance_rate: float = 0
    avg_talk_to_listen_ratio: float = 0
    period: str = "last_30_days"


# ── Pipeline analytics ───────────────────────────────────────────────────────


class StageConversion(BaseModel):
    from_stage: str
    to_stage: str
    conversion_rate: float
    avg_days_in_stage: float
    deal_count: int


class PipelineAnalyticsResponse(BaseModel):
    conversions: list[StageConversion] = []
    avg_velocity_days: float = 0
    stuck_deals_count: int = 0
    drop_off_stage: str | None = None
    period: str = "last_30_days"


# ── Objection analytics ──────────────────────────────────────────────────────


class ObjectionAnalyticsResponse(BaseModel):
    total_objections: int = 0
    resolution_rate: float = 0
    by_type: dict[str, int] = {}
    resolution_by_type: dict[str, float] = {}
    correlation_with_wins: dict[str, float] = {}
    period: str = "last_30_days"
