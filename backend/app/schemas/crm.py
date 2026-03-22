"""CRM connection and sync schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.common import CrmProvider


class CrmConnectionCreate(BaseModel):
    provider: CrmProvider
    credentials: dict[str, str]
    field_mapping: dict[str, str] = {}
    base_url: str | None = None
    auto_sync: bool = False
    sync_on_call_end: bool = True


class CrmConnectionResponse(BaseModel):
    id: UUID
    organization_id: UUID
    provider: CrmProvider
    base_url: str | None = None
    field_mapping: dict[str, str] = {}
    auto_sync: bool = False
    sync_on_call_end: bool = True
    enabled: bool = True
    last_tested_at: datetime | None = None
    last_sync_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CrmSyncResponse(BaseModel):
    sync_id: UUID
    status: str
    deals_synced: int = 0
    errors: list[str] = []
    started_at: datetime
    completed_at: datetime | None = None


class CrmSyncLogResponse(BaseModel):
    id: UUID
    organization_id: UUID
    deal_id: UUID
    call_id: UUID | None = None
    provider: CrmProvider
    direction: str
    status: str
    fields_synced: list[str] | None = None
    crm_external_id: str | None = None
    conflict_details: dict[str, Any] | None = None
    error: str | None = None
    synced_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FieldMappingUpdate(BaseModel):
    field_mapping: dict[str, str]


class CrmConflictResolution(BaseModel):
    conflict_id: UUID
    resolution: str  # "dealpulse" or "crm"


class CrmConnectionUpdate(BaseModel):
    field_mapping: dict[str, str] | None = None
    auto_sync: bool | None = None
    sync_on_call_end: bool | None = None
    enabled: bool | None = None
    base_url: str | None = None
