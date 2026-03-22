"""
Action item extraction prompt template (GPT-4o — generation).

Extracts explicit action items from the last ~5 minutes of a sales call
transcript. Each action item has an owner, priority, and optional timeline.

Model: gpt-4o | Temperature: 0.2 | Max tokens: 400 | Cost: ~$0.02/extraction
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum

import structlog

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

# ── Prompt configuration ────────────────────────────────────────────────────

MODEL = "gpt-4o"
TEMPERATURE = 0.2
MAX_TOKENS = 400
PROMPT_VERSION = "v1.0"


class ActionItemOwner(str, Enum):
    """Who is responsible for the action item."""

    REP = "rep"
    PROSPECT = "prospect"
    INTERNAL = "internal"


class ActionItemPriority(str, Enum):
    """Priority level of the action item."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# ── System prompt ───────────────────────────────────────────────────────────

SYSTEM_PROMPT = """Extract action items from this sales call transcript. Each action item should have an owner (rep, prospect, or internal team) and priority.

Respond in JSON:
{
  "action_items": [
    {
      "text": string,
      "owner": "rep" | "prospect" | "internal",
      "priority": "high" | "medium" | "low",
      "due_context": string | null (any mentioned timeline)
    }
  ]
}

Only include explicit commitments or clear follow-ups. Do not infer action items that weren't discussed."""


# ── Result dataclass ────────────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class ActionItem:
    """A single action item extracted from a call transcript."""

    text: str
    owner: ActionItemOwner
    priority: ActionItemPriority
    due_context: str | None


# ── Prompt builder ──────────────────────────────────────────────────────────


def build_action_items_prompt(
    transcript_excerpt: str,
) -> list[dict[str, str]]:
    """Build the message list for an action items extraction LLM call.

    Args:
        transcript_excerpt: The last ~5 minutes of the call transcript.

    Returns:
        OpenAI-compatible message list (system + user).
    """
    user_content = (
        f"Transcript excerpt (last 5 minutes of call):\n{transcript_excerpt}"
    )

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


# ── Response parser ─────────────────────────────────────────────────────────


def parse_action_items_result(response: str) -> list[ActionItem]:
    """Parse the LLM JSON response into a list of ActionItem objects.

    Handles malformed JSON gracefully by returning an empty list with
    a warning log.

    Args:
        response: Raw JSON string from the LLM.

    Returns:
        List of parsed ActionItem objects.
    """
    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        logger.warning(
            "action_items_parse_error",
            response_preview=response[:300],
            prompt_version=PROMPT_VERSION,
        )
        return []

    raw_items = data.get("action_items", [])
    if not isinstance(raw_items, list):
        logger.warning(
            "action_items_unexpected_format",
            type=type(raw_items).__name__,
            prompt_version=PROMPT_VERSION,
        )
        return []

    items: list[ActionItem] = []

    for raw in raw_items:
        if not isinstance(raw, dict):
            continue

        # Extract and validate text
        text = str(raw.get("text", "")).strip()
        if not text:
            continue

        # Parse owner with fallback
        raw_owner = str(raw.get("owner", "rep")).lower().strip()
        try:
            owner = ActionItemOwner(raw_owner)
        except ValueError:
            logger.debug(
                "action_items_unknown_owner",
                raw_owner=raw_owner,
            )
            owner = ActionItemOwner.REP

        # Parse priority with fallback
        raw_priority = str(raw.get("priority", "medium")).lower().strip()
        try:
            priority = ActionItemPriority(raw_priority)
        except ValueError:
            logger.debug(
                "action_items_unknown_priority",
                raw_priority=raw_priority,
            )
            priority = ActionItemPriority.MEDIUM

        # Parse due context (nullable)
        due_context = raw.get("due_context")
        if due_context is not None:
            due_context = str(due_context).strip() or None

        items.append(
            ActionItem(
                text=text,
                owner=owner,
                priority=priority,
                due_context=due_context,
            )
        )

    logger.info(
        "action_items_extracted",
        count=len(items),
        high_priority=sum(1 for i in items if i.priority == ActionItemPriority.HIGH),
        prompt_version=PROMPT_VERSION,
    )

    return items
