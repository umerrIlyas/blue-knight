"""Optimistic-concurrency / version-predicate behaviour (409)."""
import pytest
from sqlalchemy import func, select

from app.llm.protocol import AgentReply
from app.models import ChatMessage, CriteriaVersion
from app.repository import criteria_repo
from tests.conftest import auth


async def test_version_predicate_rejects_stale_writer(session_factory, users):
    """The UPDATE matches zero rows when the version moved on (the 409 mechanism)."""
    from app.services import config_service

    uid = users["org_a"][0]["id"]
    config = await config_service.create_config(
        session_factory, org_id=101, created_by_user_id=uid
    )
    async with session_factory() as s:
        criteria = await criteria_repo.get_by_config(s, config.id)
    cid = criteria.id

    async with session_factory() as s, s.begin():
        v = await criteria_repo.bump_version_if_unchanged(
            s, criteria_id=cid, prev_version=1, new_content={"a": 1}, updated_by_user_id=1
        )
    assert v == 2

    # A writer still holding prev_version=1 is now stale.
    async with session_factory() as s, s.begin():
        v = await criteria_repo.bump_version_if_unchanged(
            s, criteria_id=cid, prev_version=1, new_content={"a": 2}, updated_by_user_id=1
        )
    assert v is None


class _RacingLLM:
    """Advances the criteria version mid-call, then asks for its own patch.

    By the time run_chat_turn runs its UPDATE, the prev_version it read is stale.
    """

    def __init__(self, session_factory, criteria_id):
        self._sf = session_factory
        self._cid = criteria_id

    async def call(self, **_):
        async with self._sf() as s, s.begin():
            await criteria_repo.bump_version_if_unchanged(
                s, criteria_id=self._cid, prev_version=1, new_content={"raced": True},
                updated_by_user_id=1,
            )
        return AgentReply(reply="mine", criteria_patch={"mine": 1})


async def test_chat_turn_returns_409_on_race(client, config_and_user, session_factory):
    config_id, user, criteria_id = config_and_user

    from app.deps import get_llm_client
    from app.main import app

    app.dependency_overrides[get_llm_client] = lambda: _RacingLLM(session_factory, criteria_id)

    resp = await client.post(
        f"/{config_id}/chat", json={"content": "go"}, headers=auth(user)
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "version_conflict"

    # The user message still persisted (Invariant 1). The racing writer's version
    # exists, but our turn wrote neither an agent message nor a second new version.
    async with session_factory() as s:
        roles = [
            m.role.value
            for m in (await s.scalars(select(ChatMessage).order_by(ChatMessage.id))).all()
        ]
        edit_versions = await s.scalar(
            select(func.count()).select_from(CriteriaVersion).where(
                CriteriaVersion.source == "agent_edit"
            )
        )
    assert roles == ["user"]  # no agent reply
    assert edit_versions == 0  # the race winner used the predicate too (manual bump, no version row)


@pytest.fixture
async def config_and_user(client, users):
    user = users["org_a"][0]
    resp = await client.post("/search-configurations", headers=auth(user))
    config_id = resp.json()["id"]
    crit = await client.get(f"/{config_id}/criteria", headers=auth(user))
    return config_id, user, crit.json()["id"]
