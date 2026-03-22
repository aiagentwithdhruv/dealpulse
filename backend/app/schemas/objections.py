"""Objection detection schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.common import ObjectionTypeSlug


class ObjectionResponse(BaseModel):
    id: UUID
    organization_id: UUID
    call_id: UUID
    deal_id: UUID
    objection_type: ObjectionTypeSlug
    custom_type_name: str | None = None
    text: str
    confidence: float
    timestamp_seconds: float
    resolved: bool = False
    resolution_text: str | None = None
    model_used: str
    cost_usd: float | None = None
    latency_ms: int | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ObjectionTypeResponse(BaseModel):
    slug: ObjectionTypeSlug
    label: str
    description: str | None = None
    count: int = 0


class ObjectionStatsResponse(BaseModel):
    total_objections: int
    resolution_rate: float
    by_type: list[ObjectionTypeCount]
    avg_confidence: float
    most_common_type: str | None = None


class ObjectionTypeCount(BaseModel):
    objection_type: ObjectionTypeSlug
    count: int
    resolved_count: int
    resolution_rate: float
