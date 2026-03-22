"""
Shared schema primitives: pagination, envelopes, enums.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


# ── Enums ─────────────────────────────────────────────────────────────────────


class UserRole(str, Enum):
    admin = "admin"
    manager = "manager"
    rep = "rep"
    viewer = "viewer"


class DealStage(str, Enum):
    prospecting = "prospecting"
    qualification = "qualification"
    discovery = "discovery"
    demo = "demo"
    proposal = "proposal"
    negotiation = "negotiation"
    closed_won = "closed_won"
    closed_lost = "closed_lost"


class CallType(str, Enum):
    outbound = "outbound"
    inbound = "inbound"
    scheduled = "scheduled"


class CallStatus(str, Enum):
    created = "created"
    active = "active"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class Speaker(str, Enum):
    rep = "rep"
    prospect = "prospect"
    unknown = "unknown"


class CrmProvider(str, Enum):
    salesforce = "salesforce"
    hubspot = "hubspot"
    zoho = "zoho"


class CrmSyncStatus(str, Enum):
    not_configured = "not_configured"
    pending = "pending"
    synced = "synced"
    failed = "failed"
    conflict = "conflict"


class LeadStatus(str, Enum):
    new = "new"
    contacted = "contacted"
    qualified = "qualified"
    unqualified = "unqualified"
    converted = "converted"
    nurturing = "nurturing"
    lost = "lost"


class ObjectionTypeSlug(str, Enum):
    pricing = "pricing"
    timing = "timing"
    authority = "authority"
    need = "need"
    competition = "competition"
    risk = "risk"
    status_quo = "status_quo"
    integration = "integration"
    custom = "custom"


class CoachingType(str, Enum):
    objection_response = "objection_response"
    battlecard = "battlecard"
    talk_track = "talk_track"
    nudge = "nudge"
    custom = "custom"


class PlaybookType(str, Enum):
    discovery = "discovery"
    demo = "demo"
    negotiation = "negotiation"
    closing = "closing"
    objection_handling = "objection_handling"
    competitive = "competitive"
    custom = "custom"


class NotificationType(str, Enum):
    objection_alert = "objection_alert"
    coaching_feedback = "coaching_feedback"
    deal_at_risk = "deal_at_risk"
    deal_stalled = "deal_stalled"
    call_review = "call_review"
    score_change = "score_change"
    system = "system"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


# ── Pagination ────────────────────────────────────────────────────────────────


class CursorParams(BaseModel):
    cursor: str | None = None
    limit: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseModel, Generic[T]):
    data: list[T]
    total: int
    next_cursor: str | None = None
    has_more: bool = False

    model_config = ConfigDict(from_attributes=True)


# ── Standard envelopes ────────────────────────────────────────────────────────


class SuccessResponse(BaseModel):
    data: Any = None
    message: str = "ok"

    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: dict[str, Any] | None = None


class TimestampMixin(BaseModel):
    created_at: datetime
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
