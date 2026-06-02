"""Chat endpoints: run a turn, and list the transcript with cursor pagination."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.config import Settings, get_settings
from app.core.request_id import get_request_id
from app.core.security import CurrentUser, get_current_user
from app.deps import get_authorized_config, get_db_session, get_db_session_factory, get_llm_client
from app.schemas.dtos import ChatListOut, ChatMessageOut, ChatTurnOut, SendMessageIn
from app.services import chat_service

router = APIRouter(tags=["chat"])


@router.post("/{id}/chat", response_model=ChatTurnOut)
async def send_message(
    body: SendMessageIn,
    config=Depends(get_authorized_config),
    current_user: CurrentUser = Depends(get_current_user),
    session_factory=Depends(get_db_session_factory),
    llm_client=Depends(get_llm_client),
) -> ChatTurnOut:
    result = await chat_service.run_chat_turn(
        session_factory,
        llm_client,
        config_id=config.id,
        caller_user_id=current_user.user_id,
        content=body.content,
        request_id=get_request_id(),
    )
    return ChatTurnOut(
        user_message=ChatMessageOut.model_validate(result.user_message),
        agent_message=ChatMessageOut.model_validate(result.agent_message),
        criteria_version_after=result.criteria_version_after,
    )


@router.get("/{id}/chat", response_model=ChatListOut)
async def list_messages(
    config=Depends(get_authorized_config),
    session=Depends(get_db_session),
    settings: Settings = Depends(get_settings),
    cursor: int | None = Query(default=None, ge=0),
    limit: int | None = Query(default=None, ge=1, le=200),
) -> ChatListOut:
    page_size = limit or settings.chat_page_size
    page = await chat_service.list_messages(
        session, config_id=config.id, cursor=cursor, limit=page_size
    )
    return ChatListOut(
        messages=[ChatMessageOut.model_validate(m) for m in page.messages],
        next_cursor=page.next_cursor,
    )
