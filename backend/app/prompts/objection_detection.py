"""
Objection detection prompt template (Haiku — classification).

Classifies transcript chunks for 7 objection types with confidence scoring.
Designed for real-time use during live calls (every 3-5 seconds).

Model: claude-3-haiku | Temperature: 0.0 | Max tokens: 200 | Cost: ~$0.001/call
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum

import structlog

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

# ── Prompt configuration ────────────────────────────────────────────────────

MODEL = "claude-3-haiku"
TEMPERATURE = 0.0
MAX_TOKENS = 200
PROMPT_VERSION = "v1.0"


class ObjectionType(str, Enum):
    """The 7 objection types in the DealPulse taxonomy."""

    PRICE = "price"
    TIMING = "timing"
    AUTHORITY = "authority"
    NEED = "need"
    COMPETITION = "competition"
    RISK = "risk"
    STATUS_QUO = "status_quo"


# ── System prompt ───────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a sales call objection detector. Analyze the transcript excerpt and determine if the prospect is raising an objection.

Objection types:
- price: Cost, budget, or pricing concerns
- timing: Not the right time, too early, too late, need more time
- authority: Need to check with someone else, not the decision maker
- need: Don't see the need, already have a solution, not a priority
- competition: Using or evaluating a competitor
- risk: Concerns about implementation, reliability, or change
- status_quo: Happy with current process, resistance to change

Respond in JSON:
{
  "has_objection": boolean,
  "objection_type": string | null,
  "confidence": float (0-1),
  "excerpt": string (the exact text that indicates the objection)
}

If no objection is detected, set has_objection to false and other fields to null."""


# ── Result dataclass ────────────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class ObjectionDetectionResult:
    """Parsed result from the objection detection prompt."""

    has_objection: bool
    objection_type: ObjectionType | None
    confidence: float
    excerpt: str | None

    @property
    def is_high_confidence(self) -> bool:
        """True if confidence exceeds the default threshold (0.7)."""
        return self.has_objection and self.confidence >= 0.7


# ── Prompt builder ──────────────────────────────────────────────────────────


def build_objection_detection_prompt(
    transcript_chunk: str,
    speaker: str,
    recent_context: str,
) -> list[dict[str, str]]:
    """Build the message list for an objection detection LLM call.

    Args:
        transcript_chunk: The latest transcript text to analyze (3-5s window).
        speaker: Speaker label (e.g. "Prospect", "Rep", "Speaker 1").
        recent_context: The last ~30 seconds of transcript for context.

    Returns:
        OpenAI-compatible message list (system + user).
    """
    user_content = (
        f"Analyze this transcript excerpt from a sales call:\n\n"
        f"Speaker: {speaker}\n"
        f'Text: "{transcript_chunk}"\n\n'
        f"Context (last 30 seconds):\n{recent_context}"
    )

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


# ── Response parser ─────────────────────────────────────────────────────────


def parse_objection_result(response: str) -> ObjectionDetectionResult:
    """Parse the LLM JSON response into an ObjectionDetectionResult.

    Handles malformed JSON gracefully by returning a no-objection result
    with a warning log.

    Args:
        response: Raw JSON string from the LLM.

    Returns:
        Parsed ObjectionDetectionResult.
    """
    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        logger.warning(
            "objection_detection_parse_error",
            response_preview=response[:200],
            prompt_version=PROMPT_VERSION,
        )
        return ObjectionDetectionResult(
            has_objection=False,
            objection_type=None,
            confidence=0.0,
            excerpt=None,
        )

    has_objection = bool(data.get("has_objection", False))

    objection_type: ObjectionType | None = None
    if has_objection and data.get("objection_type"):
        raw_type = data["objection_type"].lower().strip()
        try:
            objection_type = ObjectionType(raw_type)
        except ValueError:
            logger.warning(
                "objection_detection_unknown_type",
                raw_type=raw_type,
                prompt_version=PROMPT_VERSION,
            )
            objection_type = None

    confidence = float(data.get("confidence", 0.0))
    # Clamp confidence to [0, 1]
    confidence = max(0.0, min(1.0, confidence))

    excerpt = data.get("excerpt")
    if excerpt is not None:
        excerpt = str(excerpt).strip() or None

    result = ObjectionDetectionResult(
        has_objection=has_objection,
        objection_type=objection_type,
        confidence=confidence,
        excerpt=excerpt,
    )

    if result.is_high_confidence:
        logger.info(
            "objection_detected",
            objection_type=result.objection_type,
            confidence=result.confidence,
            excerpt_preview=result.excerpt[:80] if result.excerpt else None,
            prompt_version=PROMPT_VERSION,
        )

    return result
