"""Async engine + session factory.

The factory is deliberately *not* wrapped in a request-scoped "one transaction per
request" pattern. The atomic chat turn (see ``app.services.chat_service``) needs to
open and commit two independent transactions within a single request, so services
own their transaction boundaries explicitly via ``async with session.begin()``.
"""
from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        _engine = create_async_engine(get_settings().database_url, future=True, pool_pre_ping=True)
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(), expire_on_commit=False, autoflush=False
        )
    return _session_factory


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency yielding a session whose lifetime is the request.

    Transaction control is left to the services, which call ``session.begin()``.
    """
    async with get_session_factory()() as session:
        yield session
