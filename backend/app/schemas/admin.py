"""Admin panel schemas — org, users, teams, AI config, usage."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.common import UserRole


class OrganizationResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    plan: str = "starter"
    settings: dict[str, Any] = {}
    recording_retention_days: int = 365
    max_calls_per_month: int = 500
    max_seats: int = 5
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    settings: dict[str, Any] | None = None
    recording_retention_days: int | None = Field(default=None, ge=30, le=3650)
    max_calls_per_month: int | None = Field(default=None, ge=10)
    max_seats: int | None = Field(default=None, ge=1)


class UserListResponse(BaseModel):
    data: list[UserListItem]
    total: int


class UserListItem(BaseModel):
    id: UUID
    email: str
    display_name: str
    role: UserRole
    team_id: UUID | None = None
    team_name: str | None = None
    status: str = "active"
    last_active_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InviteUserRequest(BaseModel):
    email: EmailStr
    role: UserRole = UserRole.rep
    team_id: UUID | None = None


class AdminUserUpdate(BaseModel):
    role: UserRole | None = None
    team_id: UUID | None = None
    status: str | None = None


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    manager_id: UUID | None = None


class TeamUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    manager_id: UUID | None = None


class TeamResponse(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    manager_id: UUID | None = None
    member_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AIConfigResponse(BaseModel):
    objection_detection: dict[str, Any] = {}
    coaching_suggestions: dict[str, Any] = {}
    deal_scoring: dict[str, Any] = {}
    lead_scoring: dict[str, Any] = {}
    post_call_summary: dict[str, Any] = {}

    model_config = ConfigDict(from_attributes=True)


class AIConfigUpdate(BaseModel):
    objection_detection: dict[str, Any] | None = None
    coaching_suggestions: dict[str, Any] | None = None
    deal_scoring: dict[str, Any] | None = None
    lead_scoring: dict[str, Any] | None = None
    post_call_summary: dict[str, Any] | None = None


class UsageResponse(BaseModel):
    calls_this_month: int = 0
    calls_limit: int = 500
    ai_cost_this_month: float = 0.0
    storage_used_gb: float = 0.0
    active_users: int = 0
    seats_limit: int = 5
    plan: str = "starter"
    period: str = "current_month"

    model_config = ConfigDict(from_attributes=True)
