"""
FastAPI middleware: CORS, request-id injection, tenant context, structured logging.
"""

from __future__ import annotations

import logging
import time
import uuid
from contextvars import ContextVar
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from jose import JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.config import get_settings

logger = logging.getLogger("dealpulse")

# ── Context vars (accessible from services / repos) ──────────────────────────

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")
organization_id_ctx: ContextVar[str] = ContextVar("organization_id", default="")
user_id_ctx: ContextVar[str] = ContextVar("user_id", default="")


# ── Request-ID middleware ─────────────────────────────────────────────────────


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Generates a unique request_id for every inbound request and sets it
    on the response header + context var."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        rid = request.headers.get("X-Request-ID", uuid.uuid4().hex)
        request_id_ctx.set(rid)
        request.state.request_id = rid

        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response


# ── Tenant context middleware ─────────────────────────────────────────────────


class TenantContextMiddleware(BaseHTTPMiddleware):
    """Extracts ``organization_id`` and ``user_id`` from the JWT (if present)
    and stores them in context vars for downstream use."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.removeprefix("Bearer ").strip()
            try:
                settings = get_settings()
                payload: dict[str, Any] = jwt.decode(
                    token,
                    settings.JWT_SECRET,
                    algorithms=[settings.JWT_ALGORITHM],
                    options={"verify_exp": False},  # expiry checked later in deps
                )
                org_id = payload.get("organization_id", "")
                uid = payload.get("sub", "")
                organization_id_ctx.set(str(org_id))
                user_id_ctx.set(str(uid))
                request.state.organization_id = org_id
                request.state.user_id = uid
            except (JWTError, KeyError):
                pass  # unauthenticated — context vars stay empty

        return await call_next(request)


# ── Structured logging middleware ─────────────────────────────────────────────


class LoggingMiddleware(BaseHTTPMiddleware):
    """Logs every request/response with timing, request_id, and user context."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        start = time.perf_counter()
        response: Response | None = None
        try:
            response = await call_next(request)
            return response
        finally:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            status_code = response.status_code if response else 500
            log_data = {
                "request_id": request_id_ctx.get(""),
                "method": request.method,
                "path": request.url.path,
                "status": status_code,
                "duration_ms": elapsed_ms,
                "user_id": user_id_ctx.get(""),
                "organization_id": organization_id_ctx.get(""),
                "client_ip": request.client.host if request.client else "",
            }
            if status_code >= 500:
                logger.error("request completed", extra=log_data)
            elif status_code >= 400:
                logger.warning("request completed", extra=log_data)
            else:
                logger.info("request completed", extra=log_data)


# ── Registration helper ──────────────────────────────────────────────────────


def register_middleware(app: FastAPI) -> None:
    """Register all middleware on the FastAPI app instance.

    Order matters — outermost first:
    1. CORS (must wrap everything)
    2. RequestId (set request_id before anything else)
    3. TenantContext (needs JWT parsing)
    4. Logging (wraps final timing)
    """
    settings = get_settings()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.FRONTEND_URL] if settings.is_production else ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Starlette applies middleware in *reverse* registration order.
    # Register logging first so it wraps outermost after CORS.
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(TenantContextMiddleware)
    app.add_middleware(RequestIdMiddleware)
