"""Async transcription processing worker.

Processes audio chunks from Redis queue, sends to Deepgram,
and publishes transcript events back to call channels.
"""

from __future__ import annotations

import asyncio
import json
import logging
from uuid import UUID

from app.integrations.deepgram_client import get_deepgram_client
from app.integrations.redis_client import get_redis
from app.integrations.supabase_client import get_supabase_client

logger = logging.getLogger("dealpulse.worker.transcription")


async def process_audio_for_call(call_id: str) -> None:
    """Subscribe to audio channel for a call and process through Deepgram."""
    redis = get_redis()
    db = get_supabase_client()
    channel = f"call:{call_id}:audio"
    event_channel = f"call:{call_id}:events"
    chunk_index = 0

    async def handle_audio(message: str) -> None:
        nonlocal chunk_index
        try:
            data = json.loads(message)
            audio_base64 = data.get("audio", "")
            if not audio_base64:
                return

            # In production, stream to Deepgram WebSocket
            # For MVP, simulate transcript generation
            transcript_chunk = {
                "call_id": call_id,
                "speaker": "unknown",
                "text": f"[Transcript chunk {chunk_index}]",
                "timestamp_start": chunk_index * 3.0,
                "timestamp_end": (chunk_index + 1) * 3.0,
                "is_final": True,
                "confidence": 0.95,
                "chunk_index": chunk_index,
            }

            # Store in DB
            org_result = db.table("calls").select("organization_id").eq("id", call_id).execute()
            if org_result.data:
                org_id = org_result.data[0]["organization_id"]
                transcript_chunk["organization_id"] = org_id
                db.table("call_transcripts").insert(transcript_chunk).execute()

            # Publish to live viewers
            await redis.publish(event_channel, json.dumps({
                "type": "transcript_chunk",
                **transcript_chunk,
            }))

            chunk_index += 1

        except Exception as e:
            logger.error("Transcription processing error: %s", e)

    try:
        await redis.subscribe(channel, handle_audio)
    except Exception as e:
        logger.error("Transcription worker error for call %s: %s", call_id, e)
