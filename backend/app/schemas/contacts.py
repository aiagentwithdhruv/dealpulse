"""Contact schemas — CRUD."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ContactCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    company_name: str | None = None
    title: str | None = None
    linkedin_url: str | None = None
    metadata: dict[str, Any] | None = None


class ContactUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    company_name: str | None = None
    title: str | None = None
    linkedin_url: str | None = None
    metadata: dict[str, Any] | None = None


class ContactResponse(BaseModel):
    id: UUID
    organization_id: UUID
    first_name: str
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None
    company_name: str | None = None
    title: str | None = None
    linkedin_url: str | None = None
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ContactInteractionResponse(BaseModel):
    id: UUID
    contact_id: UUID
    interaction_type: str
    reference_id: UUID | None = None
    reference_type: str | None = None
    summary: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
