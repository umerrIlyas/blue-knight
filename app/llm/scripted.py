"""Deterministic LLM stub.

``ScriptedLLMClient`` is handed a list of canned outcomes — each either an
``AgentReply`` to return or an ``Exception`` to raise — and pops one per ``call``.
This lets tests drive every branch of the atomic chat turn (no patch / patch / raise)
deterministically, and lets the app run locally without a provider.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable

from app.llm.protocol import AgentReply, LLMMessage


class ScriptedLLMClient:
    def __init__(self, outcomes: Iterable[AgentReply | Exception] | None = None) -> None:
        self._outcomes: deque[AgentReply | Exception] = deque(outcomes or [])

    def enqueue(self, outcome: AgentReply | Exception) -> None:
        self._outcomes.append(outcome)

    async def call(
        self,
        *,
        operation: str,
        request_id: str,
        thread_history: list[LLMMessage],
        current_criteria: dict,
        latest_user_message: str,
        model: str | None = None,
    ) -> AgentReply:
        if not self._outcomes:
            # Default behaviour: a plain reply that changes nothing.
            return AgentReply(reply="(no scripted response)", criteria_patch=None)
        outcome = self._outcomes.popleft()
        if isinstance(outcome, Exception):
            raise outcome
        return outcome
