"""Recording management — list, playback URLs, transcript sync."""

from __future__ import annotations
from uuid import UUID
from app.integrations.supabase_client import get_supabase_client


class RecordingService:
    def __init__(self) -> None:
        self.db = get_supabase_client()

    async def list_recordings(self, org_id: UUID, filters: dict, cursor: str | None, limit: int) -> dict:
        query = self.db.table("recordings").select("*, calls!inner(deal_id, rep_id, status)", count="exact").eq(
            "organization_id", str(org_id)).order("created_at", desc=True).limit(limit)
        result = query.execute()
        return {"data": result.data or [], "total": result.count or 0, "next_cursor": None, "has_more": False}

    async def get_recording(self, recording_id: UUID, org_id: UUID) -> dict:
        result = self.db.table("recordings").select("*").eq("id", str(recording_id)).eq(
            "organization_id", str(org_id)).execute()
        if not result.data:
            from app.core.exceptions import NotFound
            raise NotFound("Recording", str(recording_id))
        return result.data[0]

    async def get_playback_url(self, recording_id: UUID, org_id: UUID) -> dict:
        recording = await self.get_recording(recording_id, org_id)
        from app.integrations.s3_client import get_s3_client
        try:
            s3 = get_s3_client()
            url = s3.generate_presigned_url(recording["s3_bucket"], recording["s3_key"], expires_in=3600)
            return {"playback_url": url, "expires_in": 3600}
        except Exception:
            return {"playback_url": None, "error": "Failed to generate URL"}

    async def get_transcript(self, recording_id: UUID, org_id: UUID) -> list:
        recording = await self.get_recording(recording_id, org_id)
        result = self.db.table("call_transcripts").select("*").eq(
            "call_id", recording["call_id"]).eq(
            "organization_id", str(org_id)).order("chunk_index").execute()
        return result.data or []

    async def search_recordings(self, org_id: UUID, query: str) -> list:
        result = self.db.table("call_transcripts").select(
            "call_id, text, timestamp_start").eq(
            "organization_id", str(org_id)).textSearch("text", query).limit(20).execute()
        return result.data or []
