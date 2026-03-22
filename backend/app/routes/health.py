"""Health check endpoints."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.core.security import require_admin
from app.integrations.redis_client import RedisClient, get_redis
from app.integrations.supabase_client import get_supabase_client

router = APIRouter()

_start_time = time.time()


@router.get("/health")
async def health_check(settings: Settings = Depends(get_settings)):
    """Basic health check — returns 200 if API is running."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get(
    "/health/detailed",
    dependencies=[Depends(require_admin)],
)
async def detailed_health_check(
    settings: Settings = Depends(get_settings),
    redis: RedisClient = Depends(get_redis),
):
    """Detailed health check — DB, Redis, external service connectivity."""
    components: dict = {}

    # Redis
    try:
        start = time.perf_counter()
        pong = await redis.ping()
        latency = round((time.perf_counter() - start) * 1000, 1)
        components["redis"] = {
            "status": "healthy" if pong else "unhealthy",
            "latency_ms": latency,
        }
    except Exception as e:
        components["redis"] = {"status": "unhealthy", "error": str(e)}

    # Database (Supabase)
    try:
        start = time.perf_counter()
        client = get_supabase_client()
        client.table("tenants").select("id").limit(1).execute()
        latency = round((time.perf_counter() - start) * 1000, 1)
        components["database"] = {"status": "healthy", "latency_ms": latency}
    except Exception as e:
        components["database"] = {"status": "unhealthy", "error": str(e)}

    overall = "healthy" if all(
        c.get("status") == "healthy" for c in components.values()
    ) else "degraded"

    return {
        "status": overall,
        "version": settings.APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime_seconds": round(time.time() - _start_time),
        "components": components,
    }
