"""Transcript repository — chunked transcript storage and search."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.repositories.base_repo import BaseRepository


class TranscriptRepository(BaseRepository):
    table_name = "call_transcripts"

    async def create_chunk(
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Insert a single transcript chunk."""
        data["organization_id"] = str(organization_id)
        response = self._table().insert(data).execute()
        return self._first_or_raise(response, resource="TranscriptChunk")

    async def create_chunks_batch(
        self,
        organization_id: UUID,
        chunks: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Batch-insert multiple transcript chunks."""
        for chunk in chunks:
            chunk["organization_id"] = str(organization_id)
        response = self._table().insert(chunks).execute()
        return response.data or []

    async def get_by_call(
        self,
        call_id: UUID,
        organization_id: UUID,
        *,
        cursor: str | None = None,
        limit: int = 200,
    ) -> tuple[list[dict[str, Any]], int, str | None, bool]:
        """Fetch transcript chunks for a call, ordered by chunk_index."""
        query = (
            self._table()
            .select("*", count="exact")
            .eq("call_id", str(call_id))
            .eq("organization_id", str(organization_id))
            .order("chunk_index")
        )

        if cursor:
            query = query.gt("chunk_index", int(cursor))

        query = query.limit(limit + 1)
        response = query.execute()

        rows = response.data or []
        total = response.count or len(rows)
        has_more = len(rows) > limit
        if has_more:
            rows = rows[:limit]

        next_cursor = str(rows[-1]["chunk_index"]) if has_more and rows else None
        return rows, total, next_cursor, has_more

    async def search_transcript(
        self,
        call_id: UUID,
        organization_id: UUID,
        query_text: str,
        *,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Full-text search within a call's transcript chunks.

        Uses Postgres ``textSearch`` via Supabase.  Falls back to ``ilike``
        if the full-text function is unavailable.
        """
        try:
            response = (
                self._table()
                .select("*")
                .eq("call_id", str(call_id))
                .eq("organization_id", str(organization_id))
                .text_search("text", query_text, config="english")
                .order("chunk_index")
                .limit(limit)
                .execute()
            )
        except Exception:
            # Fallback to ILIKE pattern matching
            response = (
                self._table()
                .select("*")
                .eq("call_id", str(call_id))
                .eq("organization_id", str(organization_id))
                .ilike("text", f"%{query_text}%")
                .order("chunk_index")
                .limit(limit)
                .execute()
            )
        return response.data or []

    async def get_full_text(
        self,
        call_id: UUID,
        organization_id: UUID,
    ) -> str:
        """Return the concatenated full transcript text for a call."""
        rows, _, _, _ = await self.get_by_call(call_id, organization_id, limit=10000)
        return " ".join(row["text"] for row in rows if row.get("text"))

    async def delete_by_call(
        self,
        call_id: UUID,
        organization_id: UUID,
    ) -> None:
        """Remove all transcript chunks for a call (hard delete)."""
        self._table().delete().eq("call_id", str(call_id)).eq(
            "organization_id", str(organization_id)
        ).execute()
