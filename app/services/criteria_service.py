"""Criteria reads and the revert flow (§7)."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import NotFoundError, VersionConflictError
from app.core.logging import log_revert
from app.models import ChatRole, Criteria, CriteriaVersion, CriteriaVersionSource
from app.repository import chat_repo, criteria_repo


async def get_current(session: AsyncSession, config_id: int) -> Criteria:
    criteria = await criteria_repo.get_by_config(session, config_id)
    if criteria is None:
        raise NotFoundError("criteria not found")
    return criteria


async def list_versions(session: AsyncSession, config_id: int) -> list[CriteriaVersion]:
    criteria = await get_current(session, config_id)
    return await criteria_repo.list_versions(session, criteria.id)


async def get_version(session: AsyncSession, config_id: int, version: int) -> CriteriaVersion:
    criteria = await get_current(session, config_id)
    row = await criteria_repo.get_version(session, criteria_id=criteria.id, version=version)
    if row is None:
        raise NotFoundError(f"version {version} not found")
    return row


async def revert(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    config_id: int,
    target_version: int,
    caller_user_id: int,
) -> CriteriaVersion:
    """Roll the criteria back to ``target_version`` by writing *forward*.

    Appends a new ('manual_revert') version whose content equals the target, advances
    the pointer, and logs a system message — all in one transaction. History is never
    deleted or mutated.
    """
    async with session_factory() as session, session.begin():
        criteria = await criteria_repo.get_by_config(session, config_id)
        if criteria is None:
            raise NotFoundError("criteria not found")
        target = await criteria_repo.get_version(
            session, criteria_id=criteria.id, version=target_version
        )
        if target is None:
            raise NotFoundError(f"version {target_version} not found")

        prev_version = criteria.version
        # Same optimistic version predicate as the chat turn -> 409 on a race.
        new_version = await criteria_repo.bump_version_if_unchanged(
            session,
            criteria_id=criteria.id,
            prev_version=prev_version,
            new_content=target.content,
            updated_by_user_id=caller_user_id,
        )
        if new_version is None:
            raise VersionConflictError("criteria was modified concurrently")

        version_row = await criteria_repo.add_version(
            session,
            criteria_id=criteria.id,
            version=new_version,
            content=target.content,
            diff=None,
            editor_user_id=caller_user_id,
            source=CriteriaVersionSource.manual_revert,
            caused_by_message_id=None,
        )
        await chat_repo.add_message(
            session,
            sc_id=config_id,
            role=ChatRole.system,
            content=f"Reverted criteria to version {target_version}",
            metadata={"reverted_to": target_version, "criteria_version_after": new_version},
        )

    log_revert(
        user_id=caller_user_id,
        config_id=config_id,
        target_version=target_version,
        new_version=new_version,
    )
    return version_row
