"""Coaching suggestion schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import CoachingType


class SuggestionResponse(BaseModel):
    id: UUID
    organization_id: UUID
    call_id: UUID
    objection_id: UUID
    playbook_step_id: UUID | None = None
    coaching_type: CoachingType
    text: str
    accepted: bool | None = None
    edited_text: str | None = None
    rating: int | None = None
    model_used: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None
    latency_ms: int | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SuggestionFeedbackRequest(BaseModel):
    accepted: bool
    rating: int | None = Field(default=None, ge=1, le=5)
    edited_text: str | None = None
