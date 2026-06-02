"""Declarative base and shared enum definitions."""
from __future__ import annotations

import enum

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class ChatRole(str, enum.Enum):
    user = "user"
    agent = "agent"
    system = "system"


class CriteriaVersionSource(str, enum.Enum):
    initial = "initial"
    agent_edit = "agent_edit"
    manual_revert = "manual_revert"


# Postgres enum type names — referenced by both the models and the migration so the
# two never drift.
CHAT_ROLE_ENUM = "chat_role"
CRITERIA_VERSION_SOURCE_ENUM = "criteria_version_source"
