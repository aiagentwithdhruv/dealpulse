"""
DealPulse — FastAPI application entry point.

Registers routers, middleware, exception handlers, and lifecycle events.
"""

from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.middleware import register_middleware

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("dealpulse")


# ── Lifespan ──────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup / shutdown lifecycle."""
    settings = get_settings()

    # ── Startup ───────────────────────────────────────────────────────
    logger.info(
        "Starting DealPulse API",
        extra={
            "env": settings.APP_ENV,
            "port": settings.APP_PORT,
            "version": settings.APP_VERSION,
        },
    )

    # Validate critical config at startup
    assert settings.SUPABASE_URL, "SUPABASE_URL is required"
    assert settings.JWT_SECRET, "JWT_SECRET is required"

    # Sentry
    if settings.SENTRY_DSN:
        try:
            import sentry_sdk

            sentry_sdk.init(
                dsn=settings.SENTRY_DSN,
                environment=settings.APP_ENV,
                traces_sample_rate=0.2 if settings.is_production else 1.0,
            )
            logger.info("Sentry initialized")
        except ImportError:
            logger.warning("sentry-sdk not installed, skipping Sentry init")

    logger.info("DealPulse API ready")

    yield

    # ── Shutdown ──────────────────────────────────────────────────────
    logger.info("Shutting down DealPulse API")


# ── App factory ───────────────────────────────────────────────────────────────


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/api/docs" if not settings.is_production else None,
        redoc_url="/api/redoc" if not settings.is_production else None,
        openapi_url="/api/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # Middleware (CORS, RequestId, TenantContext, Logging)
    register_middleware(app)

    # Exception handlers
    register_exception_handlers(app)

    # ── Routers ───────────────────────────────────────────────────────
    from app.routes import (
        admin,
        analytics,
        auth,
        calls,
        coaching,
        contacts,
        crm,
        deals,
        health,
        leads,
        playbooks,
        recordings,
        ws,
    )

    api_prefix = "/api/v1"

    app.include_router(health.router, prefix=api_prefix, tags=["Health"])
    app.include_router(auth.router, prefix=api_prefix, tags=["Auth"])
    app.include_router(calls.router, prefix=api_prefix, tags=["Calls"])
    app.include_router(deals.router, prefix=api_prefix, tags=["Deals"])
    app.include_router(leads.router, prefix=api_prefix, tags=["Leads"])
    app.include_router(contacts.router, prefix=api_prefix, tags=["Contacts"])
    app.include_router(analytics.router, prefix=api_prefix, tags=["Analytics"])
    app.include_router(playbooks.router, prefix=api_prefix, tags=["Playbooks"])
    app.include_router(recordings.router, prefix=api_prefix, tags=["Recordings"])
    app.include_router(coaching.router, prefix=api_prefix, tags=["AI / Coaching"])
    app.include_router(crm.router, prefix=api_prefix, tags=["CRM"])
    app.include_router(admin.router, prefix=api_prefix, tags=["Admin"])
    app.include_router(ws.router, prefix=api_prefix, tags=["WebSocket"])

    return app


app = create_app()
