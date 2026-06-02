"""A developer-friendly LLM stub for local/UI demos.

It is *not* used by tests (those inject a ``ScriptedLLMClient``) and is opt-in via
``LLM_MODE=dev``. Behaviour: if the user's message parses as a JSON object, that object
is used as the RFC 7396 criteria patch; otherwise the turn makes no change. This lets
the chat UI exercise the full versioning loop without a real provider.
"""
from __future__ import annotations

import json

from app.llm.protocol import AgentReply, LLMMessage


class DevPatchLLMClient:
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
        try:
            parsed = json.loads(latest_user_message)
        except (ValueError, TypeError):
            parsed = None

        if isinstance(parsed, dict):
            return AgentReply(
                reply=f"Applied your changes: {json.dumps(parsed)}",
                criteria_patch=parsed,
            )
        return AgentReply(
            reply=(
                "I didn't detect a structured change. Send a JSON object to edit the "
                'criteria, e.g. {"min_revenue": 5} or {"industry": null} to remove a field.'
            ),
            criteria_patch=None,
        )
