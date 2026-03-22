"""Playbook schemas — CRUD, steps."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import DealStage, PlaybookType


class PlaybookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    playbook_type: PlaybookType
    applicable_stages: list[DealStage] = []


class PlaybookUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    playbook_type: PlaybookType | None = None
    applicable_stages: list[DealStage] | None = None
    is_active: bool | None = None


class PlaybookResponse(BaseModel):
    id: UUID
    organization_id: UUID
    title: str
    description: str | None = None
    playbook_type: PlaybookType
    applicable_stages: list[str] = []
    is_active: bool = True
    times_used: int = 0
    win_rate_when_used: float | None = None
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PlaybookStepCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)
    objection_responses: dict[str, str] = {}
    order_index: int = 0
    duration_minutes: int | None = None


class PlaybookStepUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = None
    objection_responses: dict[str, str] | None = None
    order_index: int | None = None
    duration_minutes: int | None = None


class PlaybookStepResponse(BaseModel):
    id: UUID
    playbook_id: UUID
    title: str
    content: str
    objection_responses: dict[str, str] = {}
    order_index: int
    duration_minutes: int | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
