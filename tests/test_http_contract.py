"""HTTP surface: org isolation, auth, ETag, cursor pagination."""
from app.llm.protocol import AgentReply
from tests.conftest import auth


async def test_org_isolation_403(client, users):
    owner = users["org_a"][0]
    intruder = users["org_b"][0]
    config_id = (await client.post("/search-configurations", headers=auth(owner))).json()["id"]

    for path in (f"/{config_id}/criteria", f"/{config_id}/chat", f"/{config_id}/criteria/versions"):
        resp = await client.get(path, headers=auth(intruder))
        assert resp.status_code == 403, path
        assert resp.json()["error"]["code"] == "forbidden"


async def test_same_org_other_user_allowed(client, users):
    owner = users["org_a"][0]
    teammate = users["org_a"][1]
    config_id = (await client.post("/search-configurations", headers=auth(owner))).json()["id"]
    resp = await client.get(f"/{config_id}/criteria", headers=auth(teammate))
    assert resp.status_code == 200


async def test_missing_token_401(client):
    assert (await client.post("/search-configurations")).status_code == 401


async def test_unknown_config_404(client, users):
    user = users["org_a"][0]
    assert (await client.get("/99999/criteria", headers=auth(user))).status_code == 404


async def test_empty_content_422(client, users):
    user = users["org_a"][0]
    config_id = (await client.post("/search-configurations", headers=auth(user))).json()["id"]
    resp = await client.post(f"/{config_id}/chat", json={"content": ""}, headers=auth(user))
    assert resp.status_code == 422


async def test_etag_tracks_version(client, llm, users):
    user = users["org_a"][0]
    config_id = (await client.post("/search-configurations", headers=auth(user))).json()["id"]
    r1 = await client.get(f"/{config_id}/criteria", headers=auth(user))
    assert r1.headers["ETag"] == '"1"'

    llm.enqueue(AgentReply(reply="x", criteria_patch={"a": 1}))
    await client.post(f"/{config_id}/chat", json={"content": "x"}, headers=auth(user))
    r2 = await client.get(f"/{config_id}/criteria", headers=auth(user))
    assert r2.headers["ETag"] == '"2"'


async def test_cursor_pagination_in_insertion_order(client, llm, users):
    user = users["org_a"][0]
    config_id = (await client.post("/search-configurations", headers=auth(user))).json()["id"]
    # 5 no-patch turns => 10 messages (user+agent each).
    for i in range(5):
        llm.enqueue(AgentReply(reply=f"r{i}", criteria_patch=None))
        await client.post(f"/{config_id}/chat", json={"content": f"m{i}"}, headers=auth(user))

    page1 = (await client.get(f"/{config_id}/chat?limit=4", headers=auth(user))).json()
    assert len(page1["messages"]) == 4
    assert [m["id"] for m in page1["messages"]] == [1, 2, 3, 4]  # strict insertion order
    assert page1["next_cursor"] == 4

    page2 = (
        await client.get(f"/{config_id}/chat?limit=4&cursor=4", headers=auth(user))
    ).json()
    assert [m["id"] for m in page2["messages"]] == [5, 6, 7, 8]

    last = (
        await client.get(f"/{config_id}/chat?limit=4&cursor=8", headers=auth(user))
    ).json()
    assert [m["id"] for m in last["messages"]] == [9, 10]
    assert last["next_cursor"] is None  # short page => end of list
