"""
Centralized exception hierarchy and FastAPI exception handlers.

All business errors raise subclasses of AppException.  The handlers
registered in ``register_exception_handlers`` translate them into the
standard JSON envelope:

    {"code": "RESOURCE_NOT_FOUND", "message": "Deal not found", "details": {...}}
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


# ── Base exception ────────────────────────────────────────────────────────────


class AppException(Exception):
    """Base for all application-level errors."""

    def __init__(
        self,
        code: str = "INTERNAL_ERROR",
        message: str = "An unexpected error occurred",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


# ── Concrete exceptions ──────────────────────────────────────────────────────


class NotFound(AppException):
    def __init__(self, resource: str = "Resource", resource_id: str | None = None) -> None:
        details: dict[str, Any] = {"resource": resource}
        if resource_id:
            details["id"] = resource_id
        super().__init__(
            code="RESOURCE_NOT_FOUND",
            message=f"{resource} not found",
            status_code=404,
            details=details,
        )


class Unauthorized(AppException):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(code="UNAUTHORIZED", message=message, status_code=401)


class Forbidden(AppException):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(code="FORBIDDEN", message=message, status_code=403)


class ValidationError(AppException):
    def __init__(self, message: str = "Validation error", details: dict[str, Any] | None = None) -> None:
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=400,
            details=details or {},
        )


class Conflict(AppException):
    def __init__(self, message: str = "Resource conflict", details: dict[str, Any] | None = None) -> None:
        super().__init__(
            code="CONFLICT",
            message=message,
            status_code=409,
            details=details or {},
        )


class RateLimited(AppException):
    def __init__(self, retry_after: int = 60) -> None:
        super().__init__(
            code="RATE_LIMITED",
            message="Too many requests",
            status_code=429,
            details={"retry_after_seconds": retry_after},
        )
        self.retry_after = retry_after


class ExternalServiceError(AppException):
    """Wraps failures from third-party APIs (Deepgram, OpenAI, CRM, S3)."""

    def __init__(
        self,
        service: str,
        message: str = "External service error",
        details: dict[str, Any] | None = None,
    ) -> None:
        code_map = {
            "deepgram": "DEEPGRAM_ERROR",
            "openai": "OPENAI_ERROR",
            "crm": "CRM_ERROR",
            "s3": "S3_ERROR",
        }
        super().__init__(
            code=code_map.get(service.lower(), "EXTERNAL_ERROR"),
            message=message,
            status_code=502,
            details={"service": service, **(details or {})},
        )


# ── FastAPI handlers ──────────────────────────────────────────────────────────


def _error_body(code: str, message: str, details: dict[str, Any] | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"code": code, "message": message}
    if details:
        body["details"] = details
    return body


async def _app_exception_handler(_request: Request, exc: AppException) -> JSONResponse:
    headers: dict[str, str] = {}
    if isinstance(exc, RateLimited):
        headers["Retry-After"] = str(exc.retry_after)
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body(exc.code, exc.message, exc.details),
        headers=headers or None,
    )


async def _validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    first = errors[0] if errors else {}
    return JSONResponse(
        status_code=400,
        content=_error_body(
            "VALIDATION_ERROR",
            first.get("msg", "Request validation failed"),
            {"errors": errors},
        ),
    )


async def _generic_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=_error_body("INTERNAL_ERROR", "An unexpected error occurred"),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers on the FastAPI application."""
    app.add_exception_handler(AppException, _app_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _validation_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _generic_exception_handler)
