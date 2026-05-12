from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.schemas import LoginRequest, TokenResponse, UserMe
from app.security.jwt_tokens import create_access_token, decode_token

router = APIRouter(prefix="/auth", tags=["auth"])
_bearer = HTTPBearer(auto_error=False)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest) -> TokenResponse:
    if not settings.login_enabled:
        raise HTTPException(
            status_code=503,
            detail="未启用登录：请在环境变量中设置 APP_LOGIN_USER 与 APP_LOGIN_PASSWORD",
        )
    u, p = body.username.strip(), body.password
    if u != settings.app_login_user.strip() or p != settings.app_login_password:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = create_access_token(u)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserMe)
def read_me(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> UserMe:
    if not settings.login_enabled:
        return UserMe(username=None, login_enabled=False)
    if creds is None or (creds.scheme or "").lower() != "bearer":
        raise HTTPException(status_code=401, detail="未登录")
    try:
        payload = decode_token(creds.credentials)
    except Exception as e:
        raise HTTPException(status_code=401, detail="无效或过期的令牌") from e
    sub = payload.get("sub")
    return UserMe(username=str(sub) if sub is not None else None, login_enabled=True)


@router.get("/status")
def auth_status() -> dict[str, bool]:
    """无需鉴权：供前端判断是否需要登录页或 API Key。"""
    return {
        "login_enabled": settings.login_enabled,
        "api_key_required": settings.api_key_required,
    }
