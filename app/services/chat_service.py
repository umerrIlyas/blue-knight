"""The atomic chat turn — §5 of the design, the core of the feature.

The turn runs as **two independent transactions**:

  T1  Persist the user message and COMMIT immediately.            (Invariant 1)
  T2  Only when the LLM returns a patch: advance the criteria
      pointer under a version predicate, then write the version
      row and the agent message in ONE transaction.              (Invariants 2/3/4)

Between them sits the (transaction-less) LLM call. If it raises, T1's user message
survives and no version is written (-> 502). If it returns ``patch=None``, we write a
single agent message and stop (-> 200, no version).
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import LLMUnavailableError, VersionConflictError
from app.core.logging import log_chat_turn
from app.core.merge_patch import merge_patch
from app.llm.protocol import LLMClient, LLMMessage
from app.models import ChatMessage, ChatRole, CriteriaVersion, CriteriaVersionSource
from app.repository import chat_repo, criteria_repo


@dataclass
class ChatTurnResult:
    user_message: ChatMessage
    agent_message: ChatMessage
    criteria_version_after: CriteriaVersion | None


@dataclass
class ChatPage:
    messages: list[ChatMessage]
    next_cursor: int | None


async def list_messages(
    session: AsyncSession, *, config_id: int, cursor: int | None, limit: int
) -> ChatPage:
    """One cursor-bounded query in insertion order; next_cursor is the last id seen."""
    messages = await chat_repo.list_messages(
        session, sc_id=config_id, cursor=cursor, limit=limit
    )
    next_cursor = messages[-1].id if len(messages) == limit else None
    return ChatPage(messages=messages, next_cursor=next_cursor)


async def run_chat_turn(
    session_factory: async_sessionmaker[AsyncSession],
    llm_client: LLMClient,
    *,
    config_id: int,
    caller_user_id: int,
    content: str,
    request_id: str,
) -> ChatTurnResult:
    # --- T1: persist the user message, committed on its own. ----------------------
    async with session_factory() as session, session.begin():
        user_message = await chat_repo.add_message(
            session,
            sc_id=config_id,
            role=ChatRole.user,
            content=content,
            user_id=caller_user_id,
        )
    user_message_id = user_message.id

    # --- Read current criteria + history for the LLM (no open transaction). -------
    async with session_factory() as session:
        criteria = await criteria_repo.get_by_config(session, config_id)
        history = await chat_repo.recent_history(session, sc_id=config_id)
    assert criteria is not None  # guaranteed by create_config
    criteria_id = criteria.id
    prev_version = criteria.version
    current_content = criteria.content
    thread_history = [LLMMessage(role=m.role.value, content=m.content) for m in history]

    # --- LLM call (no DB transaction held across it). -----------------------------
    try:
        reply = await llm_client.call(
            operation="agent.chat.respond",
            request_id=request_id,
            thread_history=thread_history,
            current_criteria=current_content,
            latest_user_message=content,
        )
    except Exception as exc:  # noqa: BLE001 — any provider failure maps to 502.
        # Invariant 1: the user message persisted in T1 stays put.
        raise LLMUnavailableError("LLM call failed") from exc

    # --- Branch on the patch. -----------------------------------------------------
    if reply.criteria_patch is None:
        async with session_factory() as session, session.begin():
            agent_message = await chat_repo.add_message(
                session,
                sc_id=config_id,
                role=ChatRole.agent,
                content=reply.reply,
                metadata={"applied_criteria_patch": False},
            )
        log_chat_turn(
            user_id=caller_user_id,
            config_id=config_id,
            patch_applied=False,
            criteria_version_after=None,
        )
        return ChatTurnResult(user_message, agent_message, None)

    # --- T2: atomic patch transaction. --------------------------------------------
    new_content = merge_patch(current_content, reply.criteria_patch)
    async with session_factory() as session, session.begin():
        # (a) optimistic concurrency on the version predicate.
        new_version = await criteria_repo.bump_version_if_unchanged(
            session,
            criteria_id=criteria_id,
            prev_version=prev_version,
            new_content=new_content,
            updated_by_user_id=caller_user_id,
        )
        # (b) zero rows updated => someone raced us => rollback + 409.
        if new_version is None:
            raise VersionConflictError("criteria was modified concurrently")
        # (c) immutable history row, linked to the causing user message.
        version_row = await criteria_repo.add_version(
            session,
            criteria_id=criteria_id,
            version=new_version,
            content=new_content,
            diff=reply.criteria_patch,
            editor_user_id=caller_user_id,
            source=CriteriaVersionSource.agent_edit,
            caused_by_message_id=user_message_id,
        )
        # (d) the agent reply, in the SAME transaction as (c) => Invariant 2.
        agent_message = await chat_repo.add_message(
            session,
            sc_id=config_id,
            role=ChatRole.agent,
            content=reply.reply,
            metadata={"applied_criteria_patch": True, "criteria_version_after": new_version},
        )

    log_chat_turn(
        user_id=caller_user_id,
        config_id=config_id,
        patch_applied=True,
        criteria_version_after=new_version,
    )
    return ChatTurnResult(user_message, agent_message, version_row)
