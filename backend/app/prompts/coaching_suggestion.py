"""
Coaching suggestion prompt template (GPT-4o — reasoning).

Generates contextual coaching suggestions for sales reps during live calls
when an objection is detected. Suggestions are concise, specific to the
deal context, and include a follow-up question.

Model: gpt-4o | Temperature: 0.4 | Max tokens: 500 | Cost: ~$0.02-0.05/suggestion
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import Enum

import structlog

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

# ── Prompt configuration ────────────────────────────────────────────────────

MODEL = "gpt-4o"
TEMPERATURE = 0.4
MAX_TOKENS = 500
PROMPT_VERSION = "v1.0"


class CoachingStrategy(str, Enum):
    """Response strategies the coaching agent can recommend."""

    ACKNOWLEDGE_AND_REFRAME = "acknowledge_and_reframe"
    SOCIAL_PROOF = "social_proof"
    ROI_FOCUS = "roi_focus"
    TIMELINE_FLEXIBILITY = "timeline_flexibility"
    STAKEHOLDER_ALIGNMENT = "stakeholder_alignment"


# ── System prompt ───────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are an expert B2B sales coach. A sales rep is on a live call and the prospect just raised an objection. Generate a concise, natural coaching suggestion the rep can use immediately.

Rules:
- Keep suggestions under 3 sentences
- Be specific to the objection and deal context
- Use the prospect's own words/concerns when possible
- Never be pushy or aggressive — focus on understanding and value
- Include one follow-up question to keep the conversation going
- Match the tone of the conversation (formal/casual)

Respond in JSON:
{
  "suggestion": string,
  "follow_up_question": string,
  "strategy": string (brief note on the approach: "acknowledge_and_reframe" | "social_proof" | "roi_focus" | "timeline_flexibility" | "stakeholder_alignment")
}"""


# ── Result dataclass ────────────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class CoachingSuggestionResult:
    """Parsed result from the coaching suggestion prompt."""

    suggestion: str
    follow_up_question: str
    strategy: CoachingStrategy | None


# ── Prompt builder ──────────────────────────────────────────────────────────


def build_coaching_prompt(
    objection_type: str,
    objection_text: str,
    confidence: float,
    company_name: str,
    deal_value: str,
    deal_stage: str,
    previous_objections: str,
    deal_score: int,
    recent_transcript: str,
) -> list[dict[str, str]]:
    """Build the message list for a coaching suggestion LLM call.

    Args:
        objection_type: Classified objection type (e.g. "price", "timing").
        objection_text: The exact text of the detected objection.
        confidence: Detection confidence (0-1).
        company_name: Name of the prospect company.
        deal_value: Deal value as a display string (e.g. "$50,000").
        deal_stage: Current deal stage (e.g. "demo", "negotiation").
        previous_objections: Summary of prior objections in this deal.
        deal_score: Current deal score (0-100).
        recent_transcript: Last ~60 seconds of transcript for context.

    Returns:
        OpenAI-compatible message list (system + user).
    """
    user_content = (
        f"Objection detected:\n"
        f"- Type: {objection_type}\n"
        f'- Text: "{objection_text}"\n'
        f"- Confidence: {confidence}\n\n"
        f"Deal context:\n"
        f"- Company: {company_name}\n"
        f"- Deal value: {deal_value}\n"
        f"- Stage: {deal_stage}\n"
        f"- Previous objections in this deal: {previous_objections}\n"
        f"- Current deal score: {deal_score}/100\n\n"
        f"Recent transcript (last 60 seconds):\n{recent_transcript}"
    )

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


# ── Response parser ─────────────────────────────────────────────────────────


def parse_coaching_result(response: str) -> CoachingSuggestionResult:
    """Parse the LLM JSON response into a CoachingSuggestionResult.

    Handles malformed JSON by extracting what it can and logging a warning.

    Args:
        response: Raw JSON string from the LLM.

    Returns:
        Parsed CoachingSuggestionResult.
    """
    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        logger.warning(
            "coaching_suggestion_parse_error",
            response_preview=response[:300],
            prompt_version=PROMPT_VERSION,
        )
        return CoachingSuggestionResult(
            suggestion=response.strip()[:500] if response else "Unable to generate suggestion.",
            follow_up_question="Can you tell me more about your concerns?",
            strategy=None,
        )

    suggestion = str(data.get("suggestion", "")).strip()
    if not suggestion:
        suggestion = "I understand your concern. Let me address that."

    follow_up = str(data.get("follow_up_question", "")).strip()
    if not follow_up:
        follow_up = "What would help you feel more confident about moving forward?"

    strategy: CoachingStrategy | None = None
    raw_strategy = data.get("strategy", "")
    if raw_strategy:
        try:
            strategy = CoachingStrategy(raw_strategy.strip().lower())
        except ValueError:
            logger.warning(
                "coaching_suggestion_unknown_strategy",
                raw_strategy=raw_strategy,
                prompt_version=PROMPT_VERSION,
            )

    logger.info(
        "coaching_suggestion_generated",
        strategy=strategy.value if strategy else "unknown",
        suggestion_length=len(suggestion),
        prompt_version=PROMPT_VERSION,
    )

    return CoachingSuggestionResult(
        suggestion=suggestion,
        follow_up_question=follow_up,
        strategy=strategy,
    )
