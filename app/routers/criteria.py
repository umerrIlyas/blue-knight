"""Criteria endpoints: current view (with ETag), version history, and revert."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from app.core.security import CurrentUser, get_current_user
from app.deps import get_authorized_config, get_db_session, get_db_session_factory
from app.schemas.dtos import CriteriaOut, CriteriaVersionOut
from app.services import criteria_service

router = APIRouter(tags=["criteria"])


@router.get("/{id}/criteria", response_model=CriteriaOut)
async def get_criteria(
    response: Response,
    config=Depends(get_authorized_config),
    session=Depends(get_db_session),
) -> CriteriaOut:
    criteria = await criteria_service.get_current(session, config.id)
    response.headers["ETag"] = f'"{criteria.version}"'
    return CriteriaOut.model_validate(criteria)


@router.get("/{id}/criteria/versions", response_model=list[CriteriaVersionOut])
async def list_versions(
    config=Depends(get_authorized_config),
    session=Depends(get_db_session),
) -> list[CriteriaVersionOut]:
    versions = await criteria_service.list_versions(session, config.id)
    return [CriteriaVersionOut.model_validate(v) for v in versions]


@router.get("/{id}/criteria/versions/{v}", response_model=CriteriaVersionOut)
async def get_version(
    v: int,
    config=Depends(get_authorized_config),
    session=Depends(get_db_session),
) -> CriteriaVersionOut:
    version = await criteria_service.get_version(session, config.id, v)
    return CriteriaVersionOut.model_validate(version)


@router.post("/{id}/criteria/revert/{v}", response_model=CriteriaVersionOut)
async def revert_criteria(
    v: int,
    config=Depends(get_authorized_config),
    current_user: CurrentUser = Depends(get_current_user),
    session_factory=Depends(get_db_session_factory),
) -> CriteriaVersionOut:
    version = await criteria_service.revert(
        session_factory,
        config_id=config.id,
        target_version=v,
        caller_user_id=current_user.user_id,
    )
    return CriteriaVersionOut.model_validate(version)
