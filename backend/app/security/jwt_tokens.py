from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings


def create_access_token(subject: str) -> str:
    secret = settings.effective_jwt_secret
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": subject, "exp": exp, "iat": datetime.now(timezone.utc)}
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_token(token: str) -> dict:
    secret = settings.effective_jwt_secret
    return jwt.decode(token, secret, algorithms=["HS256"])
