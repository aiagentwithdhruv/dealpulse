"""WebSocket routes — live call coaching and dashboard updates."""

from __future__ import annotations

import asyncio
import json
import logging
from uuid import UUID

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.security import decode_token
from app.integrations.redis_client import get_redis

logger = logging.getLogger("dealpulse.ws")

router = APIRouter()


@router.websocket("/ws/calls/{call_id}/live")
async def live_call_ws(
    websocket: WebSocket,
    call_id: UUID,
    token: str = Query(...),
):
    """WebSocket endpoint for live call coaching.

    Server pushes: transcript_chunk, objection_detected, coaching_suggestion,
    deal_score_update, call_metric, error, call_ended.

    Client sends: audio_chunk, suggestion_feedback, call_note, end_call.
    """
    # Validate JWT
    try:
        payload = decode_token(token)
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    await websocket.accept()
    redis = get_redis()
    channel = f"call:{call_id}:events"

    # Subscribe to Redis pub/sub for this call
    async def relay_events():
        """Listen to Redis and forward events to this WebSocket client."""
        try:
            async def forward(message: str):
                try:
                    await websocket.send_text(message)
                except Exception:
                    pass
            await redis.subscribe(channel, forward)
        except Exception:
            logger.debug("Redis subscription ended for call %s", call_id)

    relay_task = asyncio.create_task(relay_events())

    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            event_type = msg.get("type", "")

            if event_type == "audio_chunk":
                # Forward audio to transcription pipeline via Redis
                await redis.publish(
                    f"call:{call_id}:audio",
                    json.dumps(msg),
                )
            elif event_type == "suggestion_feedback":
                await redis.publish(
                    f"call:{call_id}:feedback",
                    json.dumps(msg),
                )
            elif event_type == "call_note":
                await redis.publish(
                    f"call:{call_id}:notes",
                    json.dumps(msg),
                )
            elif event_type == "end_call":
                await redis.publish(channel, json.dumps({
                    "type": "call_ended",
                    "call_id": str(call_id),
                }))
                break
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected for call %s", call_id)
    except Exception as e:
        logger.error("WebSocket error for call %s: %s", call_id, e)
    finally:
        relay_task.cancel()
        try:
            await relay_task
        except asyncio.CancelledError:
            pass


@router.websocket("/ws/dashboard")
async def dashboard_ws(
    websocket: WebSocket,
    token: str = Query(...),
):
    """WebSocket for manager dashboard — active call updates, deal alerts."""
    try:
        payload = decode_token(token)
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    await websocket.accept()
    redis = get_redis()
    org_id = payload.organization_id
    channel = f"org:{org_id}:dashboard"

    async def relay():
        try:
            async def forward(message: str):
                try:
                    await websocket.send_text(message)
                except Exception:
                    pass
            await redis.subscribe(channel, forward)
        except Exception:
            pass

    relay_task = asyncio.create_task(relay())

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        relay_task.cancel()
        try:
            await relay_task
        except asyncio.CancelledError:
            pass
