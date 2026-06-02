"""Dependency-injection wiring shared by the routers."""
from __future__ import annotations

from fastapi import Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from functools import lru_cache

from app.core.config import get_settings
from app.core.db import get_session, get_session_factory
from app.core.errors import NotFoundError, OrgIsolationError
from app.core.security import CurrentUser, get_current_user
from app.llm.dev import DevPatchLLMClient
from app.llm.protocol import LLMClient
from app.llm.scripted import ScriptedLLMClient
from app.models import SearchConfiguration
from app.repository import search_config_repo

# Re-export the session dependency for routers.
get_db_session = get_session


@lru_cache
def _default_llm_client() -> LLMClient:
    """Pick the app's LLM client from settings. Tests bypass this via overrides."""
    if get_settings().llm_mode == "dev":
        return DevPatchLLMClient()
    return ScriptedLLMClient()


def get_llm_client() -> LLMClient:
    return _default_llm_client()


def get_db_session_factory() -> async_sessionmaker[AsyncSession]:
    return get_session_factory()


async def get_authorized_config(
    config_id: int = Path(..., alias="id"),
    session: AsyncSession = Depends(get_session),
    current_user: CurrentUser = Depends(get_current_user),
) -> SearchConfiguration:
    """Load the config and enforce org isolation *before any work* (403, else 404)."""
    config = await search_config_repo.get(session, config_id)
    if config is None:
        raise NotFoundError("search configuration not found")
    if config.org_id != current_user.org_id:
        raise OrgIsolationError("config belongs to a different organization")
    return config
