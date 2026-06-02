"""Application error hierarchy and FastAPI handlers.

Every error maps to a stable HTTP status and a structured JSON body of the shape
``{"error": {"code": <str>, "message": <str>, "request_id": <str>}}``.
"""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.request_id import get_request_id


class AppError(Exception):
    """Base class for expected, mapped application errors."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.code
        super().__init__(self.message)


class AuthError(AppError):
    status_code = 401
    code = "unauthorized"


class NotFoundError(AppError):
    status_code = 404
    code = "not_found"


class OrgIsolationError(AppError):
    status_code = 403
    code = "forbidden"


class VersionConflictError(AppError):
    status_code = 409
    code = "version_conflict"


class LLMUnavailableError(AppError):
    status_code = 502
    code = "llm_unavailable"


def _body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message, "request_id": get_request_id()}}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=_body(exc.code, exc.message))

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_body("validation_error", "Request body failed validation")
            | {"detail": exc.errors()},
        )
