"""Revert flow (§7): forward-only, system message, pointer + history agree."""
from sqlalchemy import select

from app.llm.protocol import AgentReply
from app.models import ChatMessage, CriteriaVersion
from tests.conftest import auth


async def _make_config_with_two_edits(client, llm, user):
    config_id = (await client.post("/search-configurations", headers=auth(user))).json()["id"]
    llm.enqueue(AgentReply(reply="v2", criteria_patch={"min_revenue": 5}))
    await client.post(f"/{config_id}/chat", json={"content": "a"}, headers=auth(user))
    llm.enqueue(AgentReply(reply="v3", criteria_patch={"industry": "tech"}))
    await client.post(f"/{config_id}/chat", json={"content": "b"}, headers=auth(user))
    return config_id


async def test_revert_writes_forward_and_logs_system_message(client, llm, users, session_factory):
    user = users["org_a"][0]
    config_id = await _make_config_with_two_edits(client, llm, user)

    # Current is v3 = {min_revenue:5, industry:tech}. Revert to v2.
    resp = await client.post(f"/{config_id}/criteria/revert/2", headers=auth(user))
    assert resp.status_code == 200
    new_version = resp.json()
    assert new_version["version"] == 4  # forward, never rewriting history
    assert new_version["source"] == "manual_revert"
    assert new_version["caused_by_message_id"] is None

    # Content equals the v2 target.
    v2 = (await client.get(f"/{config_id}/criteria/versions/2", headers=auth(user))).json()
    assert new_version["content"] == v2["content"] == {"min_revenue": 5}

    # Pointer now at v4; history is dense 1..4 and nothing was mutated/deleted.
    crit = (await client.get(f"/{config_id}/criteria", headers=auth(user))).json()
    assert crit["version"] == 4
    versions = (await client.get(f"/{config_id}/criteria/versions", headers=auth(user))).json()
    assert [v["version"] for v in versions] == [4, 3, 2, 1]  # newest first

    # A system message records the revert.
    async with session_factory() as s:
        sys_msgs = (
            await s.scalars(select(ChatMessage).where(ChatMessage.role == "system"))
        ).all()
    assert len(sys_msgs) == 1
    assert "version 2" in sys_msgs[0].content


async def test_revert_unknown_version_404(client, users):
    user = users["org_a"][0]
    config_id = (await client.post("/search-configurations", headers=auth(user))).json()["id"]
    resp = await client.post(f"/{config_id}/criteria/revert/99", headers=auth(user))
    assert resp.status_code == 404


async def test_history_is_append_only(client, llm, users, session_factory):
    user = users["org_a"][0]
    config_id = await _make_config_with_two_edits(client, llm, user)
    async with session_factory() as s:
        before = (await s.scalars(select(CriteriaVersion.id))).all()
    await client.post(f"/{config_id}/criteria/revert/1", headers=auth(user))
    async with session_factory() as s:
        after = (await s.scalars(select(CriteriaVersion.id))).all()
    # Every prior row still exists; revert only appended.
    assert set(before).issubset(set(after))
    assert len(after) == len(before) + 1
