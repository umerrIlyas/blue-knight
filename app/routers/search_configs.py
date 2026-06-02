"""Search-configuration endpoints. No SQLAlchemy here — services own the data layer."""
from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.core.security import CurrentUser, get_current_user
from app.deps import get_db_session_factory
from app.schemas.dtos import ConfigOut
from app.services import config_service

router = APIRouter(tags=["search-configurations"])


@router.post(
    "/search-configurations",
    response_model=ConfigOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_search_configuration(
    current_user: CurrentUser = Depends(get_current_user),
    session_factory=Depends(get_db_session_factory),
) -> ConfigOut:
    config = await config_service.create_config(
        session_factory,
        org_id=current_user.org_id,
        created_by_user_id=current_user.user_id,
    )
    return ConfigOut.model_validate(config)
