"""Data access for search_configurations."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import SearchConfiguration


async def create(
    session: AsyncSession, *, org_id: int, created_by_user_id: int
) -> SearchConfiguration:
    config = SearchConfiguration(org_id=org_id, created_by_user_id=created_by_user_id)
    session.add(config)
    await session.flush()
    return config


async def get(session: AsyncSession, config_id: int) -> SearchConfiguration | None:
    return await session.get(SearchConfiguration, config_id)
