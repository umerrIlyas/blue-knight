"""Seed >= 2 orgs with >= 3 users each and print a dev bearer token per user.

The tokens are signed with JWT_SECRET, so they work directly against the running API:

    python -m scripts.seed
    curl -H "Authorization: Bearer <token>" localhost:8000/search-configurations -X POST

Idempotent: users are matched by email and reused on re-run.
"""
from __future__ import annotations

import asyncio

from sqlalchemy import select

from app.core.config import get_settings
from app.core.db import get_session_factory
from app.core.security import encode_token
from app.models import User

ORGS: dict[int, list[tuple[str, str]]] = {
    101: [
        ("ada@acme.test", "Ada Acme"),
        ("ben@acme.test", "Ben Acme"),
        ("cleo@acme.test", "Cleo Acme"),
    ],
    202: [
        ("dan@globex.test", "Dan Globex"),
        ("eve@globex.test", "Eve Globex"),
        ("finn@globex.test", "Finn Globex"),
    ],
}


async def _seed() -> list[User]:
    factory = get_session_factory()
    created: list[User] = []
    async with factory() as session, session.begin():
        for org_id, members in ORGS.items():
            for email, name in members:
                existing = await session.scalar(select(User).where(User.email == email))
                if existing is None:
                    user = User(org_id=org_id, email=email, name=name)
                    session.add(user)
                    await session.flush()
                    created.append(user)
                else:
                    created.append(existing)
    return created


def main() -> None:
    settings = get_settings()
    users = asyncio.run(_seed())
    print(f"Seeded/loaded {len(users)} users across {len(ORGS)} orgs.\n")
    print(f"{'user_id':>7}  {'org_id':>6}  {'email':<22}  bearer token")
    print("-" * 110)
    for user in users:
        token = encode_token(
            user_id=user.id,
            org_id=user.org_id,
            secret=settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
        print(f"{user.id:>7}  {user.org_id:>6}  {user.email:<22}  {token}")


if __name__ == "__main__":
    main()
