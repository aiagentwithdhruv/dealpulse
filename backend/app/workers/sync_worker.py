"""CRM sync worker — Phase 2 scaffold.

Processes CRM sync jobs from queue and executes bidirectional sync.
"""

from __future__ import annotations

import logging

logger = logging.getLogger("dealpulse.worker.sync")


async def process_crm_sync_job(job: dict) -> None:
    """Process a single CRM sync job (Phase 2)."""
    logger.info("CRM sync job received (Phase 2 — not implemented): %s", job)
