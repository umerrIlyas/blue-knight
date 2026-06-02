"""The single seam between the application and any LLM provider.

Routers and services depend only on these types. Production swaps in a real
implementation of ``LLMClient`` (Anthropic, OpenAI, ...) without touching any layer
above ``app/llm``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class LLMMessage:
    role: str  # "user" | "agent" | "system"
    content: str


@dataclass(frozen=True)
class AgentReply:
    """What the agent returns for one turn.

    ``criteria_patch`` is an RFC 7396 merge patch, or ``None`` when the turn made no
    change to the criteria.
    """

    reply: str
    criteria_patch: dict | None = None
    tokens: int = 0


@runtime_checkable
class LLMClient(Protocol):
    async def call(
        self,
        *,
        operation: str,
        request_id: str,
        thread_history: list[LLMMessage],
        current_criteria: dict,
        latest_user_message: str,
        model: str | None = None,
    ) -> AgentReply: ...
