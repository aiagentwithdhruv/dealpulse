"""Call schemas — CRUD, transcript, analytics."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import CallStatus, CallType, Speaker


class CallCreate(BaseModel):
    deal_id: UUID
    contact_id: UUID | None = None
    call_type: CallType
    notes: str | None = None


class CallUpdate(BaseModel):
    notes: str | None = None
    disposition: str | None = None


class CallResponse(BaseModel):
    id: UUID
    organization_id: UUID
    deal_id: UUID
    contact_id: UUID | None = None
    rep_id: UUID
    call_type: CallType
    status: CallStatus
    started_at: datetime | None = None
    ended_at: datetime | None = None
    duration_seconds: int | None = None
    recording_url: str | None = None
    recording_size_bytes: int | None = None
    deal_score_at_start: int | None = None
    deal_score_at_end: int | None = None
    objection_count: int = 0
    suggestions_delivered: int = 0
    suggestions_accepted: int = 0
    talk_to_listen_ratio: float | None = None
    disposition: str | None = None
    notes: str | None = None
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CallListResponse(BaseModel):
    data: list[CallResponse]
    total: int
    next_cursor: str | None = None
    has_more: bool = False


class TranscriptChunk(BaseModel):
    id: UUID
    call_id: UUID
    speaker: Speaker
    text: str
    timestamp_start: float
    timestamp_end: float | None = None
    is_final: bool = True
    confidence: float | None = None
    chunk_index: int
    word_count: int | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KeyMoment(BaseModel):
    timestamp: float
    type: str  # objection, commitment, question
    text: str
    resolution: str | None = None


class ActionItem(BaseModel):
    text: str
    owner: str  # rep, prospect


class CallMetrics(BaseModel):
    talk_to_listen_ratio: float | None = None
    filler_word_count: int | None = None
    questions_asked_by_rep: int | None = None
    questions_asked_by_prospect: int | None = None
    duration_seconds: int | None = None


class CallAnalyticsResponse(BaseModel):
    call_id: UUID
    summary: str | None = None
    key_moments: list[KeyMoment] = []
    action_items: list[ActionItem] = []
    metrics: CallMetrics | None = None
    deal_score: int | None = None
    deal_score_change: int | None = None
    model_used: str | None = None
    generated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
