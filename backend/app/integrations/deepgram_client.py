"""
Deepgram client for real-time speech-to-text streaming and batch transcription.

Uses Deepgram Nova-2 with speaker diarization, smart formatting, and
punctuation. Manages WebSocket lifecycle for live call transcription.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Callable, Awaitable

import structlog
from deepgram import (
    DeepgramClient as _DeepgramSDKClient,
    DeepgramClientOptions,
    LiveOptions,
    LiveTranscriptionEvents,
    PrerecordedOptions,
)

from app.core.config import get_settings

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

# ── Default transcription configuration ─────────────────────────────────────

DEFAULT_LIVE_OPTIONS = LiveOptions(
    model="nova-2",
    language="en",
    smart_format=True,
    diarize=True,
    punctuate=True,
    interim_results=True,
    utterance_end_ms="1000",
    vad_events=True,
    encoding="linear16",
    sample_rate=16000,
    channels=1,
)

DEFAULT_BATCH_OPTIONS = PrerecordedOptions(
    model="nova-2",
    language="en",
    smart_format=True,
    diarize=True,
    punctuate=True,
    utterances=True,
)


@dataclass(frozen=True, slots=True)
class TranscriptChunk:
    """A single transcript chunk from a live or batch transcription."""

    text: str
    speaker: int | None  # Speaker index from diarization
    start_seconds: float
    end_seconds: float
    confidence: float
    is_final: bool


class DeepgramLiveConnection:
    """Wraps a Deepgram live WebSocket connection with lifecycle management.

    Usage:
        connection = await client.create_live_connection(on_transcript)
        await connection.send(audio_bytes)
        await connection.close()
    """

    def __init__(
        self,
        dg_connection: Any,
        call_id: str,
    ) -> None:
        self._connection = dg_connection
        self._call_id = call_id
        self._is_open = False

    @property
    def is_open(self) -> bool:
        return self._is_open

    async def send(self, audio_data: bytes) -> None:
        """Send an audio chunk to Deepgram for transcription.

        Args:
            audio_data: Raw audio bytes (linear16, 16kHz, mono).

        Raises:
            RuntimeError: If the connection is not open.
        """
        if not self._is_open:
            raise RuntimeError("Deepgram connection is not open")
        self._connection.send(audio_data)

    async def close(self) -> None:
        """Gracefully close the WebSocket connection."""
        if self._is_open:
            try:
                await self._connection.finish()
            except Exception:
                logger.warning(
                    "deepgram_close_error",
                    call_id=self._call_id,
                )
            self._is_open = True
            logger.info("deepgram_connection_closed", call_id=self._call_id)

    def _mark_open(self) -> None:
        self._is_open = True

    def _mark_closed(self) -> None:
        self._is_open = False


class DeepgramClient:
    """High-level Deepgram client for DealPulse call transcription."""

    def __init__(self) -> None:
        settings = get_settings()
        config = DeepgramClientOptions(
            api_key=settings.DEEPGRAM_API_KEY,
            options={"keepalive": "true"},
        )
        self._client = _DeepgramSDKClient("", config)
        logger.info("deepgram_client_initialised")

    async def create_live_connection(
        self,
        call_id: str,
        on_transcript: Callable[[TranscriptChunk], Awaitable[None]],
        on_error: Callable[[Exception], Awaitable[None]] | None = None,
        options: LiveOptions | None = None,
    ) -> DeepgramLiveConnection:
        """Create a streaming WebSocket connection for live transcription.

        Args:
            call_id: Unique call identifier for logging and correlation.
            on_transcript: Async callback invoked for each transcript chunk.
            on_error: Optional async callback for connection errors.
            options: Override default LiveOptions if needed.

        Returns:
            A DeepgramLiveConnection for sending audio and managing lifecycle.
        """
        live_options = options or DEFAULT_LIVE_OPTIONS
        dg_connection = self._client.listen.asynclive.v("1")

        wrapper = DeepgramLiveConnection(dg_connection, call_id)

        # ── Event handlers ──────────────────────────────────────────────

        async def _on_open(client: Any, open_response: Any, **kwargs: Any) -> None:
            wrapper._mark_open()
            logger.info("deepgram_connection_opened", call_id=call_id)

        async def _on_close(client: Any, close_response: Any, **kwargs: Any) -> None:
            wrapper._mark_closed()
            logger.info("deepgram_connection_closed_event", call_id=call_id)

        async def _on_transcript(client: Any, result: Any, **kwargs: Any) -> None:
            try:
                channel = result.channel
                if not channel or not channel.alternatives:
                    return

                alt = channel.alternatives[0]
                text = alt.transcript.strip()
                if not text:
                    return

                # Extract speaker from diarization (first word's speaker)
                speaker: int | None = None
                if alt.words:
                    speaker = getattr(alt.words[0], "speaker", None)

                chunk = TranscriptChunk(
                    text=text,
                    speaker=speaker,
                    start_seconds=result.start or 0.0,
                    end_seconds=(result.start or 0.0) + (result.duration or 0.0),
                    confidence=alt.confidence or 0.0,
                    is_final=result.is_final if hasattr(result, "is_final") else True,
                )

                await on_transcript(chunk)

            except Exception:
                logger.exception("deepgram_transcript_handler_error", call_id=call_id)

        async def _on_error(client: Any, error: Any, **kwargs: Any) -> None:
            logger.error(
                "deepgram_error",
                call_id=call_id,
                error=str(error),
            )
            if on_error:
                await on_error(Exception(str(error)))

        # ── Register handlers ───────────────────────────────────────────

        dg_connection.on(LiveTranscriptionEvents.Open, _on_open)
        dg_connection.on(LiveTranscriptionEvents.Close, _on_close)
        dg_connection.on(LiveTranscriptionEvents.Transcript, _on_transcript)
        dg_connection.on(LiveTranscriptionEvents.Error, _on_error)

        # ── Start the connection ────────────────────────────────────────

        started = await dg_connection.start(live_options)
        if not started:
            raise RuntimeError(
                f"Failed to start Deepgram live connection for call {call_id}"
            )

        logger.info(
            "deepgram_live_connection_created",
            call_id=call_id,
            model=live_options.model,
            diarize=live_options.diarize,
        )

        return wrapper

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        mimetype: str = "audio/wav",
        options: PrerecordedOptions | None = None,
    ) -> list[TranscriptChunk]:
        """Batch-transcribe an audio file (used for testing and recording re-processing).

        Args:
            audio_bytes: Complete audio file content.
            mimetype: Audio MIME type.
            options: Override default batch options.

        Returns:
            List of TranscriptChunk objects from the transcription.
        """
        batch_options = options or DEFAULT_BATCH_OPTIONS

        source = {"buffer": audio_bytes, "mimetype": mimetype}
        response = await self._client.listen.asyncprerecorded.v("1").transcribe_file(
            source,
            batch_options,
        )

        chunks: list[TranscriptChunk] = []

        for result in response.results.channels:
            for alt in result.alternatives:
                if not alt.transcript.strip():
                    continue

                # Group words by speaker for diarized output
                current_speaker: int | None = None
                current_words: list[str] = []
                current_start: float = 0.0
                current_end: float = 0.0

                for word in alt.words:
                    word_speaker = getattr(word, "speaker", None)

                    if word_speaker != current_speaker and current_words:
                        # Flush the current speaker segment
                        chunks.append(
                            TranscriptChunk(
                                text=" ".join(current_words),
                                speaker=current_speaker,
                                start_seconds=current_start,
                                end_seconds=current_end,
                                confidence=alt.confidence or 0.0,
                                is_final=True,
                            )
                        )
                        current_words = []

                    if not current_words:
                        current_start = word.start or 0.0
                        current_speaker = word_speaker

                    current_words.append(word.word)
                    current_end = word.end or current_start

                # Flush remaining words
                if current_words:
                    chunks.append(
                        TranscriptChunk(
                            text=" ".join(current_words),
                            speaker=current_speaker,
                            start_seconds=current_start,
                            end_seconds=current_end,
                            confidence=alt.confidence or 0.0,
                            is_final=True,
                        )
                    )

        logger.info(
            "deepgram_batch_transcription_complete",
            chunks=len(chunks),
            total_words=sum(len(c.text.split()) for c in chunks),
        )

        return chunks

    async def close(self) -> None:
        """Release resources held by the Deepgram SDK client."""
        logger.info("deepgram_client_closed")


# ── Module-level singleton ──────────────────────────────────────────────────

_instance: DeepgramClient | None = None


def get_deepgram_client() -> DeepgramClient:
    """FastAPI dependency — returns the module-level DeepgramClient singleton."""
    global _instance
    if _instance is None:
        _instance = DeepgramClient()
    return _instance
