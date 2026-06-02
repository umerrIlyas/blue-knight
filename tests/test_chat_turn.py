"""The atomic chat turn — the three LLM branches and the four invariants."""
import pytest
from sqlalchemy import func, select

from app.llm.protocol import AgentReply
from app.models import ChatMessage, Criteria, CriteriaVersion
from tests.conftest import auth


@pytest.fixture
async def config(client, users):
    user = users["org_a"][0]
    resp = await client.post("/search-configurations", headers=auth(user))
    assert resp.status_code == 201
    return resp.json()["id"], user


async def test_no_patch_branch_writes_agent_message_no_version(client, llm, config):
    config_id, user = config
    llm.enqueue(AgentReply(reply="noted, no change", criteria_patch=None))

    resp = await client.post(f"/{config_id}/chat", json={"content": "hello"}, headers=auth(user))
    assert resp.status_code == 200
    body = resp.json()
    assert body["agent_message"]["metadata"]["applied_criteria_patch"] is False
    assert body["criteria_version_after"] is None

    # Criteria untouched: still v1.
    crit = await client.get(f"/{config_id}/criteria", headers=auth(user))
    assert crit.json()["version"] == 1


async def test_patch_branch_applies_and_versions(client, llm, config):
    config_id, user = config
    llm.enqueue(AgentReply(reply="set revenue", criteria_patch={"min_revenue": 5}))

    resp = await client.post(
        f"/{config_id}/chat", json={"content": "min revenue 5"}, headers=auth(user)
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["agent_message"]["metadata"] == {
        "applied_criteria_patch": True,
        "criteria_version_after": 2,
    }
    version = body["criteria_version_after"]
    assert version["version"] == 2
    assert version["content"] == {"min_revenue": 5}
    assert version["source"] == "agent_edit"
    # Invariant: the version links back to the causing user message.
    assert version["caused_by_message_id"] == body["user_message"]["id"]

    crit = await client.get(f"/{config_id}/criteria", headers=auth(user))
    assert crit.json()["content"] == {"min_revenue": 5}
    assert crit.json()["version"] == 2


# --- Invariant 1: user message survives an LLM failure (502). --------------------
async def test_invariant1_user_message_persists_on_llm_failure(client, llm, config, session_factory):
    config_id, user = config
    llm.enqueue(RuntimeError("provider exploded"))

    resp = await client.post(f"/{config_id}/chat", json={"content": "boom"}, headers=auth(user))
    assert resp.status_code == 502

    # The user message is in the log; no agent message, no new version.
    async with session_factory() as s:
        msgs = (await s.scalars(select(ChatMessage).order_by(ChatMessage.id))).all()
        roles = [m.role.value for m in msgs]
        version_count = await s.scalar(select(func.count()).select_from(CriteriaVersion))
    assert roles == ["user"]
    assert version_count == 1  # only the initial version


# --- Invariant 2: agent reply + version row are atomic with each other. ----------
async def test_invariant2_agent_and_version_atomic(client, llm, config, session_factory):
    config_id, user = config
    llm.enqueue(AgentReply(reply="ok", criteria_patch={"industry": "tech"}))
    await client.post(f"/{config_id}/chat", json={"content": "x"}, headers=auth(user))

    async with session_factory() as s:
        agent_msgs = (
            await s.scalars(select(ChatMessage).where(ChatMessage.role == "agent"))
        ).all()
        edits = (
            await s.scalars(
                select(CriteriaVersion).where(CriteriaVersion.source == "agent_edit")
            )
        ).all()
    # Exactly one of each — both landed together.
    assert len(agent_msgs) == 1
    assert len(edits) == 1


# --- Invariants 3 & 4: dense monotonic versions; pointer == MAX(history). --------
async def test_invariants3_4_dense_monotonic_and_pointer(client, llm, config, session_factory):
    config_id, user = config
    for i in range(3):
        llm.enqueue(AgentReply(reply=f"edit {i}", criteria_patch={f"f{i}": i}))
        await client.post(f"/{config_id}/chat", json={"content": str(i)}, headers=auth(user))

    async with session_factory() as s:
        criteria = await s.scalar(select(Criteria))
        versions = (
            await s.scalars(
                select(CriteriaVersion.version)
                .where(CriteriaVersion.criteria_id == criteria.id)
                .order_by(CriteriaVersion.version)
            )
        ).all()
        max_version = await s.scalar(
            select(func.max(CriteriaVersion.version)).where(
                CriteriaVersion.criteria_id == criteria.id
            )
        )
    assert versions == [1, 2, 3, 4]  # dense, no gaps, starting at the initial v1
    assert criteria.version == max_version == 4


async def test_request_id_echoed(client, llm, config):
    config_id, user = config
    llm.enqueue(AgentReply(reply="hi", criteria_patch=None))
    resp = await client.post(
        f"/{config_id}/chat",
        json={"content": "hi"},
        headers={**auth(user), "X-Request-ID": "test-req-123"},
    )
    assert resp.headers["X-Request-ID"] == "test-req-123"
