"""
Supabase client initialization with singleton caching.

Provides both sync and async client access for database operations.
All DB access must go through repositories — services should never
import this module directly.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import TYPE_CHECKING

import structlog
from supabase import Client as SupabaseClient
from supabase import create_client

from app.core.config import get_settings

if TYPE_CHECKING:
    pass

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)


@lru_cache(maxsize=1)
def get_supabase_client() -> SupabaseClient:
    """Return a cached Supabase client using the service-role key.

    The service-role key bypasses RLS — use only in backend services
    where tenant isolation is enforced at the repository layer.

    Returns:
        Initialised Supabase client singleton.

    Raises:
        RuntimeError: If Supabase URL or key is not configured.
    """
    settings = get_settings()

    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set"
        )

    client = create_client(
        supabase_url=settings.SUPABASE_URL,
        supabase_key=settings.SUPABASE_SERVICE_ROLE_KEY,
    )

    logger.info(
        "supabase_client_initialised",
        url=settings.SUPABASE_URL[:40] + "...",
    )
    return client


@lru_cache(maxsize=1)
def get_supabase_anon_client() -> SupabaseClient:
    """Return a cached Supabase client using the anon key.

    The anon key respects RLS policies — use for operations that
    should be scoped by the authenticated user's JWT.

    Returns:
        Initialised Supabase anon-key client singleton.
    """
    settings = get_settings()

    client = create_client(
        supabase_url=settings.SUPABASE_URL,
        supabase_key=settings.SUPABASE_ANON_KEY,
    )

    logger.info("supabase_anon_client_initialised")
    return client


def reset_supabase_clients() -> None:
    """Clear cached clients — used in tests and config reload."""
    get_supabase_client.cache_clear()
    get_supabase_anon_client.cache_clear()
    logger.info("supabase_clients_cache_cleared")
