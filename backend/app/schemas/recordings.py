"""Recording, bookmark, and share-link schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RecordingResponse(BaseModel):
    id: UUID
    organization_id: UUID
    call_id: UUID
    s3_key: str
    s3_bucket: str
    size_bytes: int | None = None
    duration_seconds: int | None = None
    format: str = "webm"
    retention_until: str | None = None  # date as ISO string
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BookmarkCreate(BaseModel):
    timestamp_seconds: float = Field(ge=0)
    note: str = Field(min_length=1, max_length=500)


class BookmarkResponse(BaseModel):
    id: UUID
    recording_id: UUID
    user_id: UUID
    timestamp_seconds: float
    note: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ShareLinkResponse(BaseModel):
    url: str
    expires_at: datetime
    permission: str = "view"  # view, comment
