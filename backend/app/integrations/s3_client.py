"""
AWS S3 client for call recording storage and retrieval.

Handles upload, presigned URL generation, deletion, and size queries.
All recordings are stored with Content-Type metadata for browser playback.
"""

from __future__ import annotations

import io
import time
from typing import Any

import boto3
import structlog
from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import get_settings

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)

# ── Audio content-type mapping ──────────────────────────────────────────────

_AUDIO_CONTENT_TYPES: dict[str, str] = {
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
    "webm": "audio/webm",
    "ogg": "audio/ogg",
    "m4a": "audio/mp4",
    "flac": "audio/flac",
}

DEFAULT_CONTENT_TYPE = "audio/wav"


def _content_type_for_key(s3_key: str) -> str:
    """Infer audio content type from the S3 key extension."""
    ext = s3_key.rsplit(".", 1)[-1].lower() if "." in s3_key else ""
    return _AUDIO_CONTENT_TYPES.get(ext, DEFAULT_CONTENT_TYPE)


class S3Client:
    """Async-compatible S3 wrapper for call recording operations.

    Note: boto3 is synchronous. In production, offload heavy uploads
    to a background worker or use asyncio.to_thread.
    """

    def __init__(self) -> None:
        settings = get_settings()

        self._bucket = settings.AWS_S3_BUCKET
        if not self._bucket:
            logger.warning("s3_bucket_not_configured")

        boto_config = BotoConfig(
            region_name=settings.AWS_REGION,
            retries={"max_attempts": 3, "mode": "adaptive"},
            signature_version="s3v4",
        )

        client_kwargs: dict[str, Any] = {
            "config": boto_config,
            "region_name": settings.AWS_REGION,
        }
        # Use explicit credentials if provided; otherwise fall back to
        # instance profile / environment-based credential chain.
        if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            client_kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY_ID
            client_kwargs["aws_secret_access_key"] = settings.AWS_SECRET_ACCESS_KEY

        self._s3 = boto3.client("s3", **client_kwargs)
        logger.info(
            "s3_client_initialised",
            bucket=self._bucket,
            region=settings.AWS_REGION,
        )

    # ── Upload ──────────────────────────────────────────────────────────

    def upload_recording(
        self,
        call_id: str,
        audio_data: bytes,
        extension: str = "wav",
        metadata: dict[str, str] | None = None,
    ) -> str:
        """Upload a call recording to S3.

        Args:
            call_id: Unique call identifier (used to build the S3 key).
            audio_data: Raw audio bytes.
            extension: File extension (determines Content-Type).
            metadata: Optional user-defined metadata to attach to the object.

        Returns:
            The S3 key where the recording was stored.

        Raises:
            ClientError: On S3 API failure.
        """
        s3_key = f"recordings/{call_id}.{extension}"
        content_type = _AUDIO_CONTENT_TYPES.get(extension, DEFAULT_CONTENT_TYPE)

        extra_args: dict[str, Any] = {"ContentType": content_type}
        if metadata:
            extra_args["Metadata"] = metadata

        start = time.perf_counter()

        try:
            self._s3.upload_fileobj(
                Fileobj=io.BytesIO(audio_data),
                Bucket=self._bucket,
                Key=s3_key,
                ExtraArgs=extra_args,
            )
        except (BotoCoreError, ClientError):
            logger.exception("s3_upload_failed", call_id=call_id, key=s3_key)
            raise

        elapsed_ms = int((time.perf_counter() - start) * 1000)

        logger.info(
            "s3_upload_complete",
            call_id=call_id,
            key=s3_key,
            size_bytes=len(audio_data),
            content_type=content_type,
            latency_ms=elapsed_ms,
        )

        return s3_key

    # ── Presigned URL ───────────────────────────────────────────────────

    def get_presigned_url(
        self,
        s3_key: str,
        expires_in: int = 3600,
    ) -> str:
        """Generate a presigned GET URL for secure browser playback.

        Args:
            s3_key: The S3 object key.
            expires_in: URL expiry in seconds (default 1 hour).

        Returns:
            Presigned URL string.

        Raises:
            ClientError: If the key does not exist or permissions are denied.
        """
        content_type = _content_type_for_key(s3_key)

        url = self._s3.generate_presigned_url(
            ClientMethod="get_object",
            Params={
                "Bucket": self._bucket,
                "Key": s3_key,
                "ResponseContentType": content_type,
            },
            ExpiresIn=expires_in,
        )

        logger.debug(
            "s3_presigned_url_generated",
            key=s3_key,
            expires_in=expires_in,
        )

        return url

    # ── Delete ──────────────────────────────────────────────────────────

    def delete_recording(self, s3_key: str) -> None:
        """Delete a recording from S3.

        Args:
            s3_key: The S3 object key to delete.

        Raises:
            ClientError: On S3 API failure.
        """
        try:
            self._s3.delete_object(Bucket=self._bucket, Key=s3_key)
            logger.info("s3_recording_deleted", key=s3_key)
        except (BotoCoreError, ClientError):
            logger.exception("s3_delete_failed", key=s3_key)
            raise

    # ── Size query ──────────────────────────────────────────────────────

    def get_recording_size(self, s3_key: str) -> int:
        """Return the size of a recording in bytes.

        Args:
            s3_key: The S3 object key.

        Returns:
            Object size in bytes.

        Raises:
            ClientError: If the key does not exist.
        """
        try:
            response = self._s3.head_object(Bucket=self._bucket, Key=s3_key)
            size = response["ContentLength"]
            logger.debug("s3_recording_size", key=s3_key, size_bytes=size)
            return size
        except (BotoCoreError, ClientError):
            logger.exception("s3_head_failed", key=s3_key)
            raise

    # ── Health check ────────────────────────────────────────────────────

    def health_check(self) -> bool:
        """Verify S3 bucket is accessible."""
        try:
            self._s3.head_bucket(Bucket=self._bucket)
            return True
        except Exception:
            return False


# ── Module-level singleton ──────────────────────────────────────────────────

_instance: S3Client | None = None


def get_s3_client() -> S3Client:
    """FastAPI dependency — returns module-level S3Client singleton."""
    global _instance
    if _instance is None:
        _instance = S3Client()
    return _instance
