"""Data access for criterias and criteria_versions."""
from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Criteria, CriteriaVersion, CriteriaVersionSource


async def create(
    session: AsyncSession, *, sc_id: int, content: dict, version: int, updated_by_user_id: int
) -> Criteria:
    criteria = Criteria(
        search_configuration_id=sc_id,
        content=content,
        version=version,
        updated_by_user_id=updated_by_user_id,
    )
    session.add(criteria)
    await session.flush()
    return criteria


async def get_by_config(session: AsyncSession, sc_id: int) -> Criteria | None:
    return await session.scalar(
        select(Criteria).where(Criteria.search_configuration_id == sc_id)
    )


async def bump_version_if_unchanged(
    session: AsyncSession,
    *,
    criteria_id: int,
    prev_version: int,
    new_content: dict,
    updated_by_user_id: int,
) -> int | None:
    """Optimistic-concurrency UPDATE.

    Advances the criteria pointer only if its version still equals ``prev_version``.
    Returns the new version, or ``None`` if zero rows matched (someone raced us).
    """
    stmt = (
        update(Criteria)
        .where(Criteria.id == criteria_id, Criteria.version == prev_version)
        .values(
            content=new_content,
            version=Criteria.version + 1,
            updated_at=func.now(),
            updated_by_user_id=updated_by_user_id,
        )
        .returning(Criteria.version)
    )
    result = await session.execute(stmt)
    row = result.first()
    return int(row[0]) if row is not None else None


async def add_version(
    session: AsyncSession,
    *,
    criteria_id: int,
    version: int,
    content: dict,
    diff: dict | None,
    editor_user_id: int | None,
    source: CriteriaVersionSource,
    caused_by_message_id: int | None,
) -> CriteriaVersion:
    row = CriteriaVersion(
        criteria_id=criteria_id,
        version=version,
        content=content,
        diff=diff,
        editor_user_id=editor_user_id,
        source=source,
        caused_by_message_id=caused_by_message_id,
    )
    session.add(row)
    await session.flush()
    return row


async def list_versions(session: AsyncSession, criteria_id: int) -> list[CriteriaVersion]:
    stmt = (
        select(CriteriaVersion)
        .where(CriteriaVersion.criteria_id == criteria_id)
        .order_by(CriteriaVersion.version.desc())  # newest first
    )
    return list(await session.scalars(stmt))


async def get_version(
    session: AsyncSession, *, criteria_id: int, version: int
) -> CriteriaVersion | None:
    return await session.scalar(
        select(CriteriaVersion).where(
            CriteriaVersion.criteria_id == criteria_id,
            CriteriaVersion.version == version,
        )
    )
