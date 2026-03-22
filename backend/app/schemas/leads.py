"""Lead schemas — CRUD, scoring."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.common import LeadStatus
from app.schemas.scoring import ScoreFactorDetail


class LeadCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    company_name: str | None = None
    company_size: str | None = None
    industry: str | None = None
    title: str | None = None
    source: str | None = None
    owner_id: UUID | None = None
    contact_id: UUID | None = None
    metadata: dict[str, Any] | None = None


class LeadUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    company_name: str | None = None
    company_size: str | None = None
    industry: str | None = None
    title: str | None = None
    source: str | None = None
    status: LeadStatus | None = None
    owner_id: UUID | None = None
    metadata: dict[str, Any] | None = None


class LeadResponse(BaseModel):
    id: UUID
    organization_id: UUID
    owner_id: UUID | None = None
    contact_id: UUID | None = None
    first_name: str
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None
    company_name: str | None = None
    company_size: str | None = None
    industry: str | None = None
    title: str | None = None
    source: str | None = None
    status: LeadStatus
    score: int = 0
    score_factors: dict[str, Any] = {}
    last_interaction_at: datetime | None = None
    converted_deal_id: UUID | None = None
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LeadScoreResponse(BaseModel):
    lead_id: UUID
    score: int
    factors: dict[str, ScoreFactorDetail] = {}
    is_hot: bool = False
    decay_applied: bool = False
    last_updated_at: datetime | None = None
