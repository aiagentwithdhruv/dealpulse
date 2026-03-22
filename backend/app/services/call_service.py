"""Call lifecycle management — create, start, end, transcription, analytics."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import UUID

from app.integrations.redis_client import get_redis
from app.integrations.supabase_client import get_supabase_client
from app.repositories.call_repo import CallRepository
from app.repositories.transcript_repo import TranscriptRepository

logger = logging.getLogger("dealpulse.service.call")


class CallService:
    def __init__(self) -> None:
        db = get_supabase_client()
        self.call_repo = CallRepository(db)
        self.transcript_repo = TranscriptRepository(db)
        self.db = db
        self.redis = get_redis()

    async def list_calls(
        self,
        organization_id: UUID,
        filters: dict,
        cursor: str | None,
        limit: int,
    ) -> dict:
        rows, total, next_cursor, has_more = await self.call_repo.list_with_pagination(
            organization_id,
            filters=filters,
            cursor=cursor,
            limit=limit,
            order_column="created_at",
        )
        return {"data": rows, "total": total, "next_cursor": next_cursor, "has_more": has_more}

    async def get_call(self, call_id: UUID, organization_id: UUID) -> dict:
        return await self.call_repo.get_by_id(call_id, organization_id)

    async def create_call(self, organization_id: UUID, rep_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        data["rep_id"] = str(rep_id)
        data["status"] = "created"
        if "deal_id" in data and data["deal_id"]:
            data["deal_id"] = str(data["deal_id"])
        if "contact_id" in data and data["contact_id"]:
            data["contact_id"] = str(data["contact_id"])
        result = await self.call_repo.create(organization_id, data)
        # Return WS URL
        result["ws_url"] = f"/api/v1/ws/calls/{result['id']}/live"
        return result

    async def update_call(self, call_id: UUID, organization_id: UUID, payload) -> dict:
        data = payload.model_dump(exclude_unset=True)
        return await self.call_repo.update(call_id, organization_id, data)

    async def start_call(self, call_id: UUID, organization_id: UUID) -> dict:
        """Set call status to active and record start time."""
        now = datetime.now(timezone.utc).isoformat()
        # Get current deal score
        call = await self.call_repo.get_by_id(call_id, organization_id)
        deal_score = None
        if call.get("deal_id"):
            deal = self.db.table("deals").select("current_score").eq("id", call["deal_id"]).execute()
            if deal.data:
                deal_score = deal.data[0].get("current_score", 0)

        update_data = {
            "status": "active",
            "started_at": now,
        }
        if deal_score is not None:
            update_data["deal_score_at_start"] = deal_score

        result = await self.call_repo.update(call_id, organization_id, update_data)

        # Publish event to Redis for live monitoring
        await self.redis.publish(
            f"org:{organization_id}:dashboard",
            {"type": "active_call_update", "call_id": str(call_id), "status": "active"},
        )

        result["ws_url"] = f"/api/v1/ws/calls/{call_id}/live"
        return result

    async def end_call(self, call_id: UUID, organization_id: UUID) -> dict:
        """End call — set status completed, compute duration, trigger post-call analytics."""
        call = await self.call_repo.get_by_id(call_id, organization_id)
        now = datetime.now(timezone.utc)

        duration = None
        if call.get("started_at"):
            from dateutil.parser import parse as parse_dt
            try:
                started = parse_dt(call["started_at"])
                duration = int((now - started).total_seconds())
            except Exception:
                duration = 0

        # Get final deal score
        deal_score = None
        if call.get("deal_id"):
            deal = self.db.table("deals").select("current_score").eq("id", call["deal_id"]).execute()
            if deal.data:
                deal_score = deal.data[0].get("current_score", 0)

        update_data: dict = {
            "status": "completed",
            "ended_at": now.isoformat(),
            "duration_seconds": duration,
        }
        if deal_score is not None:
            update_data["deal_score_at_end"] = deal_score

        result = await self.call_repo.update(call_id, organization_id, update_data)

        # Update deal last_call_at and total_calls
        if call.get("deal_id"):
            deal_data = self.db.table("deals").select("total_calls").eq("id", call["deal_id"]).execute()
            current_total = deal_data.data[0]["total_calls"] if deal_data.data else 0
            self.db.table("deals").update({
                "last_call_at": now.isoformat(),
                "total_calls": current_total + 1,
            }).eq("id", call["deal_id"]).execute()

        # Publish end event
        await self.redis.publish(
            f"call:{call_id}:events",
            {"type": "call_ended", "call_id": str(call_id), "duration_seconds": duration, "final_score": deal_score},
        )
        await self.redis.publish(
            f"org:{organization_id}:dashboard",
            {"type": "call_ended_notification", "call_id": str(call_id)},
        )

        return result

    async def get_transcript(self, call_id: UUID, organization_id: UUID, cursor: str | None, limit: int) -> dict:
        rows, total, next_cursor, has_more = await self.transcript_repo.get_by_call(
            call_id, organization_id, cursor=cursor, limit=limit,
        )
        return {"data": rows, "total": total, "next_cursor": next_cursor, "has_more": has_more}

    async def search_transcript(self, call_id: UUID, organization_id: UUID, query: str) -> dict:
        results = await self.transcript_repo.search_transcript(call_id, organization_id, query)
        return {"data": results}

    async def get_call_analytics(self, call_id: UUID, organization_id: UUID) -> dict:
        """Return post-call analytics if available."""
        result = (
            self.db.table("analytics_snapshots")
            .select("*")
            .eq("organization_id", str(organization_id))
            .eq("data->>call_id", str(call_id))
            .eq("snapshot_type", "call_analytics")
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        if result.data:
            return result.data[0].get("data", {})

        # Fallback: build basic analytics from available data
        call = await self.call_repo.get_by_id(call_id, organization_id)
        return {
            "call_id": str(call_id),
            "summary": "Post-call analytics pending generation.",
            "key_moments": [],
            "action_items": [],
            "metrics": {
                "talk_to_listen_ratio": call.get("talk_to_listen_ratio"),
                "duration_seconds": call.get("duration_seconds"),
                "objection_count": call.get("objection_count", 0),
                "suggestions_delivered": call.get("suggestions_delivered", 0),
            },
            "deal_score": call.get("deal_score_at_end"),
        }

    async def get_call_objections(self, call_id: UUID, organization_id: UUID) -> dict:
        result = (
            self.db.table("objection_detections")
            .select("*")
            .eq("call_id", str(call_id))
            .eq("organization_id", str(organization_id))
            .order("timestamp_seconds")
            .execute()
        )
        return {"data": result.data or []}

    async def get_call_suggestions(self, call_id: UUID, organization_id: UUID) -> dict:
        result = (
            self.db.table("coaching_suggestions")
            .select("*")
            .eq("call_id", str(call_id))
            .eq("organization_id", str(organization_id))
            .order("created_at")
            .execute()
        )
        return {"data": result.data or []}

    async def get_recording_url(self, call_id: UUID, organization_id: UUID) -> dict:
        """Generate a presigned S3 URL for recording playback."""
        result = (
            self.db.table("recordings")
            .select("*")
            .eq("call_id", str(call_id))
            .eq("organization_id", str(organization_id))
            .limit(1)
            .execute()
        )
        if not result.data:
            return {"recording_url": None, "message": "No recording available"}

        recording = result.data[0]
        # Generate presigned URL via S3
        from app.integrations.s3_client import get_s3_client
        try:
            s3 = get_s3_client()
            url = s3.generate_presigned_url(recording["s3_bucket"], recording["s3_key"], expires_in=3600)
            return {"recording_url": url, "duration_seconds": recording.get("duration_seconds")}
        except Exception as e:
            logger.error("Failed to generate presigned URL: %s", e)
            return {"recording_url": None, "error": str(e)}
