"""Deal / lead scoring schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ScoreFactorDetail(BaseModel):
    score: int
    weight: float
    signals: list[str] = []


class ScoreResponse(BaseModel):
    id: UUID
    deal_id: UUID | None = None
    lead_id: UUID | None = None
    score: int
    previous_score: int | None = None
    factors: dict[str, ScoreFactorDetail] = {}
    risk_factors: list[str] = []
    model_version: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScoreHistoryResponse(BaseModel):
    entity_id: UUID
    entity_type: str  # deal or lead
    scores: list[ScoreResponse]
    trend: str = "stable"  # improving, declining, stable


class ScoringModelConfig(BaseModel):
    method: str = "heuristic"
    weights: dict[str, float] = {}
    at_risk_threshold: int = 30
    stale_days_threshold: int = 14
    hot_lead_threshold: int = 80
    decay_points_per_week: int = 2
