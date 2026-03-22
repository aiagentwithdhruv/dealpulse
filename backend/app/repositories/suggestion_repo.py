"""Coaching suggestion repository."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.repositories.base_repo import BaseRepository


class SuggestionRepository(BaseRepository):
    table_name = "coaching_suggestions"

    async def create(  # type: ignore[override]
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        data["organization_id"] = str(organization_id)
        response = self._table().insert(data).execute()
        return self._first_or_raise(response, resource="Suggestion")

    async def list_by_call(
        self,
        call_id: UUID,
        organization_id: UUID,
        *,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        response = (
            self._table()
            .select("*")
            .eq("call_id", str(call_id))
            .eq("organization_id", str(organization_id))
            .order("created_at")
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def update_feedback(
        self,
        suggestion_id: UUID,
        organization_id: UUID,
        accepted: bool,
        rating: int | None = None,
        edited_text: str | None = None,
    ) -> dict[str, Any]:
        data: dict[str, Any] = {"accepted": accepted}
        if rating is not None:
            data["rating"] = rating
        if edited_text is not None:
            data["edited_text"] = edited_text

        response = (
            self._table()
            .update(data)
            .eq("id", str(suggestion_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(
            response, resource="Suggestion", resource_id=str(suggestion_id)
        )

    async def get_acceptance_stats(
        self,
        organization_id: UUID,
        *,
        call_id: UUID | None = None,
        rep_id: UUID | None = None,
    ) -> dict[str, Any]:
        """Compute acceptance rate and average rating for suggestions."""
        query = (
            self._table()
            .select("accepted,rating")
            .eq("organization_id", str(organization_id))
        )
        if call_id:
            query = query.eq("call_id", str(call_id))

        response = query.limit(5000).execute()
        rows = response.data or []

        total = len(rows)
        with_feedback = [r for r in rows if r.get("accepted") is not None]
        accepted_count = sum(1 for r in with_feedback if r["accepted"])
        ratings = [r["rating"] for r in with_feedback if r.get("rating") is not None]

        return {
            "total_delivered": total,
            "total_with_feedback": len(with_feedback),
            "accepted_count": accepted_count,
            "acceptance_rate": (accepted_count / len(with_feedback)) if with_feedback else 0,
            "avg_rating": (sum(ratings) / len(ratings)) if ratings else None,
        }
