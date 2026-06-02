"""Create a search configuration and its initial criteria, atomically."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import CriteriaVersionSource, SearchConfiguration
from app.repository import criteria_repo, search_config_repo

INITIAL_CONTENT: dict = {}


async def create_config(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    org_id: int,
    created_by_user_id: int,
) -> SearchConfiguration:
    """One transaction: parent config + v1 criteria + v1 ('initial') version row."""
    async with session_factory() as session, session.begin():
        config = await search_config_repo.create(
            session, org_id=org_id, created_by_user_id=created_by_user_id
        )
        criteria = await criteria_repo.create(
            session,
            sc_id=config.id,
            content=dict(INITIAL_CONTENT),
            version=1,
            updated_by_user_id=created_by_user_id,
        )
        await criteria_repo.add_version(
            session,
            criteria_id=criteria.id,
            version=1,
            content=dict(INITIAL_CONTENT),
            diff=None,
            editor_user_id=created_by_user_id,
            source=CriteriaVersionSource.initial,
            caused_by_message_id=None,
        )
    return config
