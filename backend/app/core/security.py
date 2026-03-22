"""
Authentication, JWT handling, RBAC dependency factories.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Sequence
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

from app.core.config import Settings, get_settings

# ── Password hashing ─────────────────────────────────────────────────────────

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ── JWT ───────────────────────────────────────────────────────────────────────


class TokenPayload(BaseModel):
    sub: str  # user id
    email: str
    role: str
    organization_id: str
    exp: datetime | None = None


def create_access_token(
    data: dict[str, Any],
    settings: Settings | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT access token."""
    settings = settings or get_settings()
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.JWT_EXPIRY_MINUTES)
    )
    to_encode["exp"] = expire
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str, settings: Settings | None = None) -> TokenPayload:
    """Decode and validate a JWT, returning the payload."""
    settings = settings or get_settings()
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
        return TokenPayload(
            sub=payload["sub"],
            email=payload["email"],
            role=payload["role"],
            organization_id=payload["organization_id"],
            exp=payload.get("exp"),
        )
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Invalid or expired token"},
        ) from exc


# ── Current User ──────────────────────────────────────────────────────────────

_bearer_scheme = HTTPBearer(auto_error=False)


class CurrentUser(BaseModel):
    """Lightweight representation of the authenticated caller."""

    id: UUID
    email: str
    role: str
    organization_id: UUID


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    """FastAPI dependency — extracts and validates the JWT bearer token."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "UNAUTHORIZED", "message": "Missing authorization header"},
        )

    payload = decode_token(credentials.credentials, settings)
    return CurrentUser(
        id=UUID(payload.sub),
        email=payload.email,
        role=payload.role,
        organization_id=UUID(payload.organization_id),
    )


# ── RBAC ──────────────────────────────────────────────────────────────────────


class RoleChecker:
    """
    Dependency factory that enforces role-based access.

    Usage in routes:
        require_admin = RoleChecker(["admin"])

        @router.get("/admin-only", dependencies=[Depends(require_admin)])
        async def admin_endpoint(): ...

    Or as a parameter dependency:
        async def handler(user: CurrentUser = Depends(require_role("admin", "manager"))):
    """

    def __init__(self, allowed_roles: Sequence[str]) -> None:
        self.allowed_roles = allowed_roles

    async def __call__(self, user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "FORBIDDEN",
                    "message": f"Role '{user.role}' is not permitted for this action",
                },
            )
        return user


def require_role(*roles: str) -> RoleChecker:
    """Convenience factory to create a RoleChecker dependency."""
    return RoleChecker(list(roles))


# ── Pre-built checkers ───────────────────────────────────────────────────────

require_admin = RoleChecker(["admin"])
require_manager_or_admin = RoleChecker(["admin", "manager"])
require_rep_or_above = RoleChecker(["admin", "manager", "rep"])
require_any_authenticated = RoleChecker(["admin", "manager", "rep", "viewer"])
