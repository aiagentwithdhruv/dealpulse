"""Auth schemas — login, signup, tokens, user profile."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.common import UserRole


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=100)
    organization_name: str = Field(min_length=1, max_length=200)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    user: UserResponse


class UserResponse(BaseModel):
    id: UUID
    email: str
    display_name: str
    role: UserRole
    organization_id: UUID
    organization_name: str | None = None
    team_id: UUID | None = None
    avatar_url: str | None = None
    status: str = "active"
    last_active_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InviteRequest(BaseModel):
    email: EmailStr
    role: UserRole = UserRole.rep
    team_id: UUID | None = None


class AcceptInviteRequest(BaseModel):
    token: str
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=100)


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    avatar_url: str | None = None
    notification_preferences: dict | None = None


class RefreshTokenRequest(BaseModel):
    refresh_token: str


# ── Aliases used by linter-generated routes ───────────────────────────────────

class _DataEnvelope(BaseModel):
    """Generic data-envelope wrapper."""
    data: dict | None = None
    message: str = "ok"


# The routes use these names for response models
LoginResponse = _DataEnvelope
SignupResponse = _DataEnvelope
RefreshResponse = _DataEnvelope
RefreshRequest = RefreshTokenRequest
UserProfileResponse = _DataEnvelope
UserProfileUpdate = ProfileUpdateRequest
