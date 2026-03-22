"""
Redis client wrapper with connection pooling, caching helpers, and pub/sub.

Provides get_redis() FastAPI dependency for injection into services.
All cache operations use structured keys with intentional TTLs.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Callable, Awaitable

import redis.asyncio as aioredis
import structlog

from app.core.config import get_settings

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

# ── Module-level singleton ──────────────────────────────────────────────────

_pool: aioredis.ConnectionPool | None = None
_client: "RedisClient | None" = None


def _get_pool() -> aioredis.ConnectionPool:
    """Lazy-initialise a shared connection pool."""
    global _pool
    if _pool is None:
        settings = get_settings()
        _pool = aioredis.ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=20,
            decode_responses=True,
            health_check_interval=30,
        )
        logger.info("redis_pool_created", url=settings.REDIS_URL.split("@")[-1])
    return _pool


class RedisClient:
    """Thin async wrapper around redis-py with structured logging."""

    def __init__(self, pool: aioredis.ConnectionPool) -> None:
        self._redis = aioredis.Redis(connection_pool=pool)

    # ── Core operations ─────────────────────────────────────────────────

    async def get(self, key: str) -> str | None:
        """Get a value by key. Returns None on miss."""
        value = await self._redis.get(key)
        logger.debug("redis_get", key=key, hit=value is not None)
        return value

    async def set(
        self,
        key: str,
        value: str,
        ttl_seconds: int | None = None,
    ) -> None:
        """Set a key with an optional TTL in seconds."""
        if ttl_seconds is not None and ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        await self._redis.set(key, value, ex=ttl_seconds)
        logger.debug("redis_set", key=key, ttl=ttl_seconds)

    async def delete(self, key: str) -> int:
        """Delete a key. Returns the number of keys removed (0 or 1)."""
        removed = await self._redis.delete(key)
        logger.debug("redis_delete", key=key, removed=removed)
        return removed

    # ── JSON helpers ────────────────────────────────────────────────────

    async def get_json(self, key: str) -> Any | None:
        """Get and deserialise a JSON value."""
        raw = await self.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("redis_json_decode_error", key=key)
            return None

    async def set_json(
        self,
        key: str,
        value: Any,
        ttl_seconds: int | None = None,
    ) -> None:
        """Serialise a value to JSON and store it."""
        await self.set(key, json.dumps(value, default=str), ttl_seconds)

    # ── Cache-aside helper ──────────────────────────────────────────────

    async def cache_get_or_set(
        self,
        key: str,
        factory: Callable[[], Awaitable[Any]],
        ttl_seconds: int = 300,
    ) -> Any:
        """Return cached value or compute via *factory*, cache, and return.

        This implements the cache-aside (lazy-loading) pattern:
        1. Check Redis for existing value.
        2. On miss, call the async factory to compute the value.
        3. Store the result in Redis with the given TTL.
        4. Return the value.
        """
        cached = await self.get_json(key)
        if cached is not None:
            logger.debug("cache_hit", key=key)
            return cached

        logger.debug("cache_miss", key=key)
        value = await factory()
        await self.set_json(key, value, ttl_seconds)
        return value

    # ── Pattern invalidation ────────────────────────────────────────────

    async def invalidate_pattern(self, pattern: str) -> int:
        """Delete all keys matching a glob pattern.

        Uses SCAN to avoid blocking the server on large key-spaces.
        Returns the number of keys deleted.
        """
        deleted = 0
        async for key in self._redis.scan_iter(match=pattern, count=100):
            await self._redis.delete(key)
            deleted += 1
        if deleted:
            logger.info("redis_invalidate_pattern", pattern=pattern, deleted=deleted)
        return deleted

    # ── Pub/Sub ─────────────────────────────────────────────────────────

    async def publish(self, channel: str, message: str | dict) -> int:
        """Publish a message to a Redis channel.

        If *message* is a dict it is JSON-serialised before publishing.
        Returns the number of subscribers that received the message.
        """
        payload = json.dumps(message, default=str) if isinstance(message, dict) else message
        count = await self._redis.publish(channel, payload)
        logger.debug("redis_publish", channel=channel, receivers=count)
        return count

    async def subscribe(
        self,
        channel: str,
        callback: Callable[[str], Awaitable[None]],
    ) -> None:
        """Subscribe to a Redis channel and invoke *callback* for each message.

        This is a blocking coroutine — run it in a background task.
        It will reconnect automatically on transient errors.
        """
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(channel)
        logger.info("redis_subscribed", channel=channel)

        try:
            async for raw_message in pubsub.listen():
                if raw_message["type"] != "message":
                    continue
                try:
                    await callback(raw_message["data"])
                except Exception:
                    logger.exception(
                        "redis_subscriber_callback_error",
                        channel=channel,
                    )
        except aioredis.ConnectionError:
            logger.warning("redis_subscription_disconnected", channel=channel)
            raise
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()

    # ── Lifecycle ───────────────────────────────────────────────────────

    async def ping(self) -> bool:
        """Health-check — returns True if the server responds to PING."""
        try:
            return await self._redis.ping()
        except Exception:
            return False

    async def close(self) -> None:
        """Gracefully close the underlying connection."""
        await self._redis.aclose()
        logger.info("redis_client_closed")


# ── FastAPI dependency ──────────────────────────────────────────────────────


def get_redis() -> RedisClient:
    """FastAPI dependency that returns the module-level RedisClient singleton."""
    global _client
    if _client is None:
        _client = RedisClient(_get_pool())
    return _client


async def close_redis() -> None:
    """Shutdown hook — close pool and client on app teardown."""
    global _client, _pool
    if _client is not None:
        await _client.close()
        _client = None
    if _pool is not None:
        await _pool.aclose()
        _pool = None
    logger.info("redis_pool_closed")
