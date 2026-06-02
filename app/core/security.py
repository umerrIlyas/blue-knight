"""Bearer-token authentication.

JWT *issuance* is out of scope (no login endpoint). We only verify an inbound HS256
token carrying ``user_id`` and ``org_id`` and surface it as ``CurrentUser``. The seed
script mints dev tokens with the same secret.
"""
from __future__ import annotations

from dataclasses import dataclass

import jwt
from fastapi import Depends, Header

from app.core.config import Settings, get_settings
from app.core.errors import AuthError


@dataclass(frozen=True)
class CurrentUser:
    user_id: int
    org_id: int


def encode_token(*, user_id: int, org_id: int, secret: str, algorithm: str = "HS256") -> str:
    return jwt.encode({"user_id": user_id, "org_id": org_id}, secret, algorithm=algorithm)


def decode_token(token: str, settings: Settings) -> CurrentUser:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return CurrentUser(user_id=int(payload["user_id"]), org_id=int(payload["org_id"]))
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise AuthError("invalid bearer token") from exc


async def get_current_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthError("missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    return decode_token(token, settings)
