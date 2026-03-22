"""
Post-call summary prompt template (GPT-4o — generation).

Generates a comprehensive post-call summary including key moments,
action items, objection analysis, deal health assessment, and coaching notes.

Model: gpt-4o | Temperature: 0.3 | Max tokens: 1000 | Cost: ~$0.05-0.10/summary
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Literal

import structlog

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

# ── Prompt configuration ────────────────────────────────────────────────────

MODEL = "gpt-4o"
TEMPERATURE = 0.3
MAX_TOKENS = 1000
PROMPT_VERSION = "v1.0"


class DealHealth(str, Enum):
    """Overall deal health assessment."""

    STRONG = "strong"
    MODERATE = "moderate"
    AT_RISK = "at_risk"


# ── System prompt ───────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a sales call analyst. Generate a comprehensive post-call summary from the full transcript. Focus on actionable insights for the sales rep and their manager.

Respond in JSON:
{
  "summary": string (3-5 sentences covering key discussion points),
  "key_moments": [
    {
      "timestamp_seconds": int,
      "type": "objection" | "commitment" | "question" | "insight" | "risk_signal",
      "text": string (brief description)
    }
  ],
  "action_items": [
    {
      "text": string,
      "owner": "rep" | "prospect" | "internal",
      "priority": "high" | "medium" | "low"
    }
  ],
  "objections_summary": {
    "total": int,
    "resolved": int,
    "unresolved_types": [string]
  },
  "next_steps": string (recommended next action for the rep),
  "deal_health": "strong" | "moderate" | "at_risk" (overall assessment),
  "coaching_notes": string (brief note on what the rep did well and what to improve)
}"""


# ── Result dataclasses ──────────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class KeyMoment:
    """A significant moment identified in the call."""

    timestamp_seconds: int
    type: str  # "objection" | "commitment" | "question" | "insight" | "risk_signal"
    text: str


@dataclass(frozen=True, slots=True)
class SummaryActionItem:
    """An action item extracted from the call summary."""

    text: str
    owner: str  # "rep" | "prospect" | "internal"
    priority: str  # "high" | "medium" | "low"


@dataclass(frozen=True, slots=True)
class ObjectionsSummary:
    """Summary of objections raised during the call."""

    total: int
    resolved: int
    unresolved_types: list[str]


@dataclass(frozen=True, slots=True)
class PostCallSummaryResult:
    """Parsed result from the post-call summary prompt."""

    summary: str
    key_moments: list[KeyMoment]
    action_items: list[SummaryActionItem]
    objections_summary: ObjectionsSummary
    next_steps: str
    deal_health: DealHealth
    coaching_notes: str


# ── Prompt builder ──────────────────────────────────────────────────────────


def build_summary_prompt(
    deal_name: str,
    company_name: str,
    deal_stage: str,
    deal_value: str,
    rep_name: str,
    duration_minutes: int,
    score_start: int,
    score_end: int,
    full_transcript: str,
    objections_list: str,
    suggestions_list: str,
) -> list[dict[str, str]]:
    """Build the message list for a post-call summary LLM call.

    Args:
        deal_name: Name of the deal / opportunity.
        company_name: Prospect company name.
        deal_stage: Current deal pipeline stage.
        deal_value: Deal value as a display string.
        rep_name: Name of the sales rep on the call.
        duration_minutes: Call duration in minutes.
        score_start: Deal score at the start of the call.
        score_end: Deal score at the end of the call.
        full_transcript: Complete call transcript (speaker-diarized).
        objections_list: Formatted list of objections detected during the call.
        suggestions_list: Formatted list of AI suggestions provided and their acceptance.

    Returns:
        OpenAI-compatible message list (system + user).
    """
    user_content = (
        f"Call metadata:\n"
        f"- Deal: {deal_name} ({company_name})\n"
        f"- Stage: {deal_stage}\n"
        f"- Value: {deal_value}\n"
        f"- Rep: {rep_name}\n"
        f"- Duration: {duration_minutes} minutes\n"
        f"- Deal score at start: {score_start}/100\n"
        f"- Deal score at end: {score_end}/100\n\n"
        f"Full transcript:\n{full_transcript}\n\n"
        f"Objections detected during call:\n{objections_list}\n\n"
        f"Suggestions provided and acceptance:\n{suggestions_list}"
    )

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


# ── Response parser ─────────────────────────────────────────────────────────


def parse_summary_result(response: str) -> PostCallSummaryResult:
    """Parse the LLM JSON response into a PostCallSummaryResult.

    Handles partial or malformed JSON gracefully with sensible defaults
    and warning logs.

    Args:
        response: Raw JSON string from the LLM.

    Returns:
        Parsed PostCallSummaryResult.
    """
    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        logger.warning(
            "post_call_summary_parse_error",
            response_preview=response[:300],
            prompt_version=PROMPT_VERSION,
        )
        return PostCallSummaryResult(
            summary=response.strip()[:500] if response else "Summary generation failed.",
            key_moments=[],
            action_items=[],
            objections_summary=ObjectionsSummary(total=0, resolved=0, unresolved_types=[]),
            next_steps="Review call recording and follow up with prospect.",
            deal_health=DealHealth.MODERATE,
            coaching_notes="Unable to generate coaching notes from response.",
        )

    # Parse summary
    summary = str(data.get("summary", "")).strip()
    if not summary:
        summary = "No summary available."

    # Parse key moments
    key_moments: list[KeyMoment] = []
    for moment_data in data.get("key_moments", []):
        if not isinstance(moment_data, dict):
            continue
        try:
            key_moments.append(
                KeyMoment(
                    timestamp_seconds=int(moment_data.get("timestamp_seconds", 0)),
                    type=str(moment_data.get("type", "insight")),
                    text=str(moment_data.get("text", "")),
                )
            )
        except (ValueError, TypeError):
            logger.debug("post_call_summary_skip_moment", data=moment_data)

    # Parse action items
    action_items: list[SummaryActionItem] = []
    for item_data in data.get("action_items", []):
        if not isinstance(item_data, dict):
            continue
        text = str(item_data.get("text", "")).strip()
        if not text:
            continue
        owner = str(item_data.get("owner", "rep")).lower()
        if owner not in ("rep", "prospect", "internal"):
            owner = "rep"
        priority = str(item_data.get("priority", "medium")).lower()
        if priority not in ("high", "medium", "low"):
            priority = "medium"
        action_items.append(
            SummaryActionItem(text=text, owner=owner, priority=priority)
        )

    # Parse objections summary
    obj_data = data.get("objections_summary", {})
    if not isinstance(obj_data, dict):
        obj_data = {}
    objections_summary = ObjectionsSummary(
        total=int(obj_data.get("total", 0)),
        resolved=int(obj_data.get("resolved", 0)),
        unresolved_types=[
            str(t) for t in obj_data.get("unresolved_types", [])
            if isinstance(t, str)
        ],
    )

    # Parse next steps
    next_steps = str(data.get("next_steps", "")).strip()
    if not next_steps:
        next_steps = "Follow up with prospect."

    # Parse deal health
    deal_health = DealHealth.MODERATE
    raw_health = str(data.get("deal_health", "moderate")).lower().strip()
    try:
        deal_health = DealHealth(raw_health)
    except ValueError:
        logger.warning(
            "post_call_summary_unknown_health",
            raw_health=raw_health,
            prompt_version=PROMPT_VERSION,
        )

    # Parse coaching notes
    coaching_notes = str(data.get("coaching_notes", "")).strip()
    if not coaching_notes:
        coaching_notes = "No coaching notes available."

    logger.info(
        "post_call_summary_parsed",
        key_moments_count=len(key_moments),
        action_items_count=len(action_items),
        objections_total=objections_summary.total,
        deal_health=deal_health.value,
        prompt_version=PROMPT_VERSION,
    )

    return PostCallSummaryResult(
        summary=summary,
        key_moments=key_moments,
        action_items=action_items,
        objections_summary=objections_summary,
        next_steps=next_steps,
        deal_health=deal_health,
        coaching_notes=coaching_notes,
    )
