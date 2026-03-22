"""WebSocket event schemas — both client-to-server and server-to-client."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel

from app.schemas.common import ObjectionTypeSlug, Speaker


# ── Server -> Client events ──────────────────────────────────────────────────


class TranscriptChunkEvent(BaseModel):
    event: str = "transcript_chunk"
    text: str
    speaker: Speaker
    timestamp_start: float
    timestamp_end: float | None = None
    is_final: bool = True
    confidence: float | None = None


class ObjectionDetectedEvent(BaseModel):
    event: str = "objection_detected"
    objection_id: str
    type: ObjectionTypeSlug
    confidence: float
    text: str
    timestamp: float


class CoachingSuggestionEvent(BaseModel):
    event: str = "coaching_suggestion"
    suggestion_id: str
    objection_type: ObjectionTypeSlug
    response: str
    playbook_ref: dict[str, str] | None = None


class DealScoreUpdateEvent(BaseModel):
    event: str = "deal_score_update"
    deal_id: str
    score: int
    previous_score: int
    trend: str
    factors: dict[str, Any] = {}


class CallMetricEvent(BaseModel):
    event: str = "call_metric"
    metric: str
    value: float
    timestamp: float


class CallEndedEvent(BaseModel):
    event: str = "call_ended"
    call_id: str
    duration_seconds: int
    final_score: int | None = None


class ErrorEvent(BaseModel):
    event: str = "error"
    code: str
    message: str


# ── Client -> Server events ──────────────────────────────────────────────────


class AudioChunkEvent(BaseModel):
    event: str = "audio_chunk"
    audio: str  # base64 encoded
    sample_rate: int = 16000


class SuggestionFeedbackEvent(BaseModel):
    event: str = "suggestion_feedback"
    suggestion_id: str
    accepted: bool
    rating: int | None = None


class CallNoteEvent(BaseModel):
    event: str = "call_note"
    text: str
    timestamp: float | None = None


class EndCallEvent(BaseModel):
    event: str = "end_call"


# ── Dashboard WebSocket events ───────────────────────────────────────────────


class ActiveCallUpdateEvent(BaseModel):
    event: str = "active_call_update"
    call_id: str
    rep_name: str
    deal_name: str
    duration: int
    score: int | None = None
    objections: int = 0
    status: str = "active"


class DealAtRiskEvent(BaseModel):
    event: str = "deal_at_risk"
    deal_id: str
    deal_name: str
    score: int
    risk_factors: list[str] = []
