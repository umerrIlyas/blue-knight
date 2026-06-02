"""Test fixtures: a real Postgres test DB, per-test isolation, and a scripted LLM.

Tests run against ``TEST_DATABASE_URL`` (a SEPARATE database). The schema is applied
once per session via the real Alembic migration; rows are truncated between tests.
The app's engine globals are bypassed — each test builds its own engine/session
factory inside the running event loop and injects them through dependency overrides,
which sidesteps the classic "engine bound to a closed loop" problem.
"""
from __future__ import annotations

import os

# Must run before any app import so settings pick up the test database.
TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+asyncpg://dev@localhost:5432/blueknight_test"
)
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ.setdefault("JWT_SECRET", "test-secret")

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

from app.core import db as core_db  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.security import encode_token  # noqa: E402
from app.deps import get_db_session_factory, get_llm_client  # noqa: E402
from app.llm.scripted import ScriptedLLMClient  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402

_TABLES = [
    "criteria_versions",
    "criterias",
    "chat_messages",
    "search_configurations",
    "users",
]


@pytest.fixture(scope="session", autouse=True)
def _migrate() -> None:
    """Apply the real migration once; prove reversibility by cycling down then up."""
    cfg = Config("alembic.ini")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


@pytest_asyncio.fixture
async def engine():
    eng = create_async_engine(TEST_DB_URL, future=True)
    # Per-test isolation: wipe rows and reset BIGSERIAL counters.
    async with eng.begin() as conn:
        await conn.execute(
            text(f"TRUNCATE {', '.join(_TABLES)} RESTART IDENTITY CASCADE")
        )
    yield eng
    await eng.dispose()


@pytest_asyncio.fixture
async def session_factory(engine):
    return async_sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)


@pytest.fixture
def llm() -> ScriptedLLMClient:
    return ScriptedLLMClient()


@pytest_asyncio.fixture
async def client(session_factory, llm):
    async def _override_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[core_db.get_session] = _override_session
    app.dependency_overrides[get_db_session_factory] = lambda: session_factory
    app.dependency_overrides[get_llm_client] = lambda: llm
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def users(session_factory) -> dict[str, dict]:
    """Two orgs, three users each (Invariant: enough for the isolation test)."""
    rows = {
        "org_a": [("a1@a.test", "A1", 101), ("a2@a.test", "A2", 101), ("a3@a.test", "A3", 101)],
        "org_b": [("b1@b.test", "B1", 202), ("b2@b.test", "B2", 202), ("b3@b.test", "B3", 202)],
    }
    out: dict[str, dict] = {}
    secret = get_settings().jwt_secret
    async with session_factory() as session, session.begin():
        for group, members in rows.items():
            out[group] = []
            for email, name, org in members:
                u = User(email=email, name=name, org_id=org)
                session.add(u)
                await session.flush()
                out[group].append(
                    {
                        "id": u.id,
                        "org_id": org,
                        "token": encode_token(user_id=u.id, org_id=org, secret=secret),
                    }
                )
    return out


def auth(user: dict) -> dict[str, str]:
    return {"Authorization": f"Bearer {user['token']}"}
