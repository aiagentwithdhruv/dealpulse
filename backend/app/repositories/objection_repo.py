"""Objection detection repository."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.repositories.base_repo import BaseRepository


class ObjectionRepository(BaseRepository):
    table_name = "objection_detections"

    async def create(  # type: ignore[override]
        self,
        organization_id: UUID,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        data["organization_id"] = str(organization_id)
        response = self._table().insert(data).execute()
        return self._first_or_raise(response, resource="Objection")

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
            .order("timestamp_seconds")
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def list_by_deal(
        self,
        deal_id: UUID,
        organization_id: UUID,
        *,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        response = (
            self._table()
            .select("*")
            .eq("deal_id", str(deal_id))
            .eq("organization_id", str(organization_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data or []

    async def get_stats(
        self,
        organization_id: UUID,
        *,
        deal_id: UUID | None = None,
        call_id: UUID | None = None,
    ) -> dict[str, Any]:
        """Compute objection statistics (counts, resolution rates, type distribution).

        Because Supabase client doesn't support raw SQL aggregates, we fetch
        rows and aggregate in Python.  For large orgs, replace with an RPC.
        """
        query = (
            self._table()
            .select("objection_type,resolved,confidence")
            .eq("organization_id", str(organization_id))
        )
        if deal_id:
            query = query.eq("deal_id", str(deal_id))
        if call_id:
            query = query.eq("call_id", str(call_id))

        response = query.limit(5000).execute()
        rows = response.data or []

        total = len(rows)
        resolved_count = sum(1 for r in rows if r.get("resolved"))
        resolution_rate = (resolved_count / total) if total else 0.0

        type_counts: dict[str, dict[str, int]] = {}
        confidence_sum = 0.0
        for row in rows:
            otype = row.get("objection_type", "unknown")
            if otype not in type_counts:
                type_counts[otype] = {"count": 0, "resolved": 0}
            type_counts[otype]["count"] += 1
            if row.get("resolved"):
                type_counts[otype]["resolved"] += 1
            confidence_sum += row.get("confidence", 0)

        by_type = [
            {
                "objection_type": k,
                "count": v["count"],
                "resolved_count": v["resolved"],
                "resolution_rate": (v["resolved"] / v["count"]) if v["count"] else 0,
            }
            for k, v in sorted(type_counts.items(), key=lambda x: x[1]["count"], reverse=True)
        ]

        most_common = by_type[0]["objection_type"] if by_type else None

        return {
            "total_objections": total,
            "resolution_rate": round(resolution_rate, 3),
            "by_type": by_type,
            "avg_confidence": round(confidence_sum / total, 3) if total else 0,
            "most_common_type": most_common,
        }

    async def get_types(self) -> list[dict[str, str]]:
        """Return the system objection type taxonomy."""
        types = [
            {"slug": "pricing", "label": "Pricing", "description": "Budget and cost objections"},
            {"slug": "timing", "label": "Timing", "description": "Timeline and urgency objections"},
            {"slug": "authority", "label": "Authority", "description": "Decision-maker access objections"},
            {"slug": "need", "label": "Need", "description": "Product-fit and need objections"},
            {"slug": "competition", "label": "Competition", "description": "Competitor comparison objections"},
            {"slug": "risk", "label": "Risk", "description": "Implementation and risk objections"},
            {"slug": "status_quo", "label": "Status Quo", "description": "Change resistance objections"},
            {"slug": "integration", "label": "Integration", "description": "Technical integration objections"},
            {"slug": "custom", "label": "Custom", "description": "Custom/uncategorized objections"},
        ]
        return types

    async def mark_resolved(
        self,
        objection_id: UUID,
        organization_id: UUID,
        resolution_text: str | None = None,
    ) -> dict[str, Any]:
        data: dict[str, Any] = {"resolved": True}
        if resolution_text:
            data["resolution_text"] = resolution_text
        response = (
            self._table()
            .update(data)
            .eq("id", str(objection_id))
            .eq("organization_id", str(organization_id))
            .execute()
        )
        return self._first_or_raise(response, resource="Objection", resource_id=str(objection_id))
