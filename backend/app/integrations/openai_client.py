"""
OpenAI / LLM client wrapper with retry, token tracking, cost estimation,
and structured logging of every AI call.

Supports GPT-4o for reasoning and Claude Haiku for classification
via the OpenAI-compatible API surface.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

import openai
import structlog
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import get_settings

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

# ── Cost-per-token lookup (USD) ─────────────────────────────────────────────
# Prices as of early 2026 — update when OpenAI changes pricing.

_COST_TABLE: dict[str, dict[str, float]] = {
    "gpt-4o": {"input": 2.50 / 1_000_000, "output": 10.00 / 1_000_000},
    "gpt-4o-mini": {"input": 0.15 / 1_000_000, "output": 0.60 / 1_000_000},
    "gpt-3.5-turbo": {"input": 0.50 / 1_000_000, "output": 1.50 / 1_000_000},
    # Anthropic models via OpenAI-compatible proxy (e.g. LiteLLM, OpenRouter)
    "claude-3-haiku": {"input": 0.25 / 1_000_000, "output": 1.25 / 1_000_000},
    "claude-3-haiku-20240307": {"input": 0.25 / 1_000_000, "output": 1.25 / 1_000_000},
}

# Fallback when model is not in the table
_DEFAULT_COST = {"input": 5.00 / 1_000_000, "output": 15.00 / 1_000_000}


@dataclass(frozen=True, slots=True)
class LLMUsage:
    """Token usage and cost for a single LLM call."""

    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float
    model: str
    latency_ms: int


@dataclass(frozen=True, slots=True)
class LLMResponse:
    """Structured response from an LLM call."""

    content: str
    usage: LLMUsage
    finish_reason: str | None = None
    raw: Any = field(default=None, repr=False)


def _estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Estimate cost in USD for a given model and token counts."""
    rates = _COST_TABLE.get(model, _DEFAULT_COST)
    return (input_tokens * rates["input"]) + (output_tokens * rates["output"])


# ── Retryable exceptions ────────────────────────────────────────────────────

_RETRYABLE = (
    openai.APITimeoutError,
    openai.APIConnectionError,
    openai.RateLimitError,
    openai.InternalServerError,
)


class OpenAIClient:
    """Async OpenAI client with retry, token tracking, and structured logging."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        logger.info("openai_client_initialised")

    # ── Chat completion ─────────────────────────────────────────────────

    @retry(
        retry=retry_if_exception_type(_RETRYABLE),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True,
    )
    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str = "gpt-4o",
        temperature: float = 0.3,
        max_tokens: int = 1000,
        response_format: dict[str, str] | None = None,
    ) -> LLMResponse:
        """Send a chat completion request with automatic retry.

        Args:
            messages: OpenAI-style message list (role + content).
            model: Model identifier.
            temperature: Sampling temperature (0.0 = deterministic).
            max_tokens: Max output tokens.
            response_format: Optional response format (e.g. {"type": "json_object"}).

        Returns:
            LLMResponse containing the response text, token usage, and cost.

        Raises:
            openai.AuthenticationError: Invalid API key.
            openai.BadRequestError: Malformed request.
        """
        start = time.perf_counter()

        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format is not None:
            kwargs["response_format"] = response_format

        response = await self._client.chat.completions.create(**kwargs)

        elapsed_ms = int((time.perf_counter() - start) * 1000)

        choice = response.choices[0]
        usage_data = response.usage

        input_tokens = usage_data.prompt_tokens if usage_data else 0
        output_tokens = usage_data.completion_tokens if usage_data else 0

        cost = _estimate_cost(model, input_tokens, output_tokens)

        usage = LLMUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cost_usd=cost,
            model=model,
            latency_ms=elapsed_ms,
        )

        logger.info(
            "llm_call_completed",
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=round(cost, 6),
            latency_ms=elapsed_ms,
            finish_reason=choice.finish_reason,
            temperature=temperature,
        )

        return LLMResponse(
            content=choice.message.content or "",
            usage=usage,
            finish_reason=choice.finish_reason,
            raw=response,
        )

    # ── Classification shortcut ─────────────────────────────────────────

    async def classify(
        self,
        prompt: str,
        system_prompt: str | None = None,
        model: str = "claude-3-haiku",
        temperature: float = 0.0,
        max_tokens: int = 200,
    ) -> LLMResponse:
        """Run a classification prompt (low-cost, deterministic).

        Convenience wrapper for objection detection and similar tasks.
        Defaults to Haiku for cost efficiency.

        Args:
            prompt: The user-role content to classify.
            system_prompt: Optional system instruction.
            model: Classification model (default: claude-3-haiku).
            temperature: 0.0 for deterministic classification.
            max_tokens: Short output expected for classifications.

        Returns:
            LLMResponse with the classification result.
        """
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        return await self.chat_completion(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"},
        )

    # ── Embedding (post-MVP) ────────────────────────────────────────────

    @retry(
        retry=retry_if_exception_type(_RETRYABLE),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True,
    )
    async def generate_embedding(
        self,
        text: str,
        model: str = "text-embedding-3-small",
    ) -> list[float]:
        """Generate a vector embedding for the given text.

        Post-MVP: used for knowledge-base RAG (battle cards, playbooks).

        Args:
            text: Input text to embed.
            model: Embedding model identifier.

        Returns:
            Embedding vector as a list of floats.
        """
        start = time.perf_counter()

        response = await self._client.embeddings.create(
            model=model,
            input=text,
        )

        elapsed_ms = int((time.perf_counter() - start) * 1000)
        vector = response.data[0].embedding

        logger.info(
            "embedding_generated",
            model=model,
            dimensions=len(vector),
            latency_ms=elapsed_ms,
        )

        return vector

    # ── Lifecycle ───────────────────────────────────────────────────────

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.close()
        logger.info("openai_client_closed")


# ── Module-level singleton ──────────────────────────────────────────────────

_instance: OpenAIClient | None = None


def get_openai_client() -> OpenAIClient:
    """FastAPI dependency — returns module-level OpenAIClient singleton."""
    global _instance
    if _instance is None:
        _instance = OpenAIClient()
    return _instance
