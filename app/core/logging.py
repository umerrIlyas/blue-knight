"""Structured (JSON) logging.

Two domain events are emitted as single log lines, each carrying the request id:
``chat.turn`` (one per POST /chat) and ``criteria.revert`` (one per revert). The
request id is pulled from the ContextVar so callers never pass it explicitly.
"""
from __future__ import annotations

import json
import logging
import sys
from typing import Any

from app.core.request_id import get_request_id

_RESERVED = set(logging.makeLogRecord({}).__dict__) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
            "request_id": get_request_id(),
        }
        # Promote any structured `extra=` fields to top level.
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                payload[key] = value
        return json.dumps(payload, default=str)


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)


logger = logging.getLogger("blueknight")


def log_chat_turn(
    *, user_id: int, config_id: int, patch_applied: bool, criteria_version_after: int | None
) -> None:
    logger.info(
        "chat.turn",
        extra={
            "user_id": user_id,
            "config_id": config_id,
            "patch_applied": patch_applied,
            "criteria_version_after": criteria_version_after,
        },
    )


def log_revert(*, user_id: int, config_id: int, target_version: int, new_version: int) -> None:
    logger.info(
        "criteria.revert",
        extra={
            "user_id": user_id,
            "config_id": config_id,
            "target_version": target_version,
            "new_version": new_version,
        },
    )
