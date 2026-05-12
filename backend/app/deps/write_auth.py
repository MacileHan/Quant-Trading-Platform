from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.deps.auth import api_key_header
from app.security.jwt_tokens import decode_token

_bearer = HTTPBearer(auto_error=False)


def require_write_auth(
    x_api_key: Annotated[str | None, Depends(api_key_header)],
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> str:
    """写操作鉴权：有效 X-API-Key 或（启用登录时）有效 Bearer JWT；均未配置时放行（本地开发）。"""
    if settings.api_key_required and x_api_key and x_api_key.strip() == settings.api_key.strip():
        return "api_key"
    if settings.login_enabled:
        if creds is None or (creds.scheme or "").lower() != "bearer":
            raise HTTPException(status_code=401, detail="需要登录：Authorization: Bearer <token> 或有效 X-API-Key")
        try:
            decode_token(creds.credentials)
        except Exception as e:
            raise HTTPException(status_code=401, detail="无效或过期的登录令牌") from e
        return "jwt"
    if settings.api_key_required:
        raise HTTPException(status_code=401, detail="无效或缺失 X-API-Key")
    return "anonymous"
