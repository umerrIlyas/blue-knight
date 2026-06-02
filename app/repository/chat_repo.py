"""Data access for chat_messages."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ChatMessage, ChatRole


async def add_message(
    session: AsyncSession,
    *,
    sc_id: int,
    role: ChatRole,
    content: str,
    user_id: int | None = None,
    metadata: dict | None = None,
) -> ChatMessage:
    message = ChatMessage(
        search_configuration_id=sc_id,
        role=role,
        content=content,
        user_id=user_id,
        msg_metadata=metadata,
    )
    session.add(message)
    await session.flush()
    return message


async def list_messages(
    session: AsyncSession, *, sc_id: int, cursor: int | None, limit: int
) -> list[ChatMessage]:
    """One cursor-bounded query, served by the (sc_id, id) index. No N+1."""
    stmt = select(ChatMessage).where(ChatMessage.search_configuration_id == sc_id)
    if cursor is not None:
        stmt = stmt.where(ChatMessage.id > cursor)
    stmt = stmt.order_by(ChatMessage.id).limit(limit)
    return list(await session.scalars(stmt))


async def recent_history(
    session: AsyncSession, *, sc_id: int, limit: int = 50
) -> list[ChatMessage]:
    """Last ``limit`` messages in insertion order, for the LLM thread history."""
    stmt = (
        select(ChatMessage)
        .where(ChatMessage.search_configuration_id == sc_id)
        .order_by(ChatMessage.id.desc())
        .limit(limit)
    )
    rows = list(await session.scalars(stmt))
    return list(reversed(rows))
