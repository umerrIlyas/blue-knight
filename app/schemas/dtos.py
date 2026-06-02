"""Request/response DTOs. These are the only shapes the routers speak."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    org_id: int
    created_by_user_id: int
    created_at: datetime


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    search_configuration_id: int
    role: str
    content: str
    metadata: dict | None = Field(default=None, validation_alias="msg_metadata")
    user_id: int | None
    created_at: datetime


class SendMessageIn(BaseModel):
    content: str = Field(min_length=1)


class CriteriaVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    criteria_id: int
    version: int
    content: dict
    diff: dict | None
    editor_user_id: int | None
    source: str
    caused_by_message_id: int | None
    ts: datetime


class ChatTurnOut(BaseModel):
    user_message: ChatMessageOut
    agent_message: ChatMessageOut
    criteria_version_after: CriteriaVersionOut | None = None


class CriteriaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    search_configuration_id: int
    content: dict
    version: int
    updated_at: datetime
    updated_by_user_id: int | None


class ChatListOut(BaseModel):
    messages: list[ChatMessageOut]
    next_cursor: int | None = None
