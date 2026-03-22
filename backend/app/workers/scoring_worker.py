"""Batch deal/lead scoring worker.

Runs periodically to recalculate scores for active deals and leads.
"""

from __future__ import annotations

import asyncio
import logging

from app.integrations.supabase_client import get_supabase_client
from app.services.scoring_service import ScoringService

logger = logging.getLogger("dealpulse.worker.scoring")


async def batch_score_deals() -> None:
    """Recalculate scores for all active deals."""
    db = get_supabase_client()
    scoring = ScoringService()

    deals = (
        db.table("deals")
        .select("id, organization_id")
        .is_("deleted_at", "null")
        .neq("stage", "closed_won")
        .neq("stage", "closed_lost")
        .execute()
    )

    scored = 0
    for deal in (deals.data or []):
        try:
            from uuid import UUID
            await scoring.compute_deal_score(UUID(deal["id"]), UUID(deal["organization_id"]))
            scored += 1
        except Exception as e:
            logger.error("Failed to score deal %s: %s", deal["id"], e)

    logger.info("Batch scoring complete: %d deals scored", scored)


async def batch_score_leads() -> None:
    """Recalculate scores for active leads with decay."""
    db = get_supabase_client()
    scoring = ScoringService()

    leads = (
        db.table("leads")
        .select("id, organization_id")
        .is_("deleted_at", "null")
        .neq("status", "converted")
        .neq("status", "lost")
        .execute()
    )

    scored = 0
    for lead in (leads.data or []):
        try:
            from uuid import UUID
            await scoring.compute_lead_score(UUID(lead["id"]), UUID(lead["organization_id"]))
            scored += 1
        except Exception as e:
            logger.error("Failed to score lead %s: %s", lead["id"], e)

    logger.info("Batch lead scoring complete: %d leads scored", scored)


async def run_scoring_loop(interval_seconds: int = 3600) -> None:
    """Run scoring in a loop with configurable interval."""
    while True:
        await batch_score_deals()
        await batch_score_leads()
        await asyncio.sleep(interval_seconds)
