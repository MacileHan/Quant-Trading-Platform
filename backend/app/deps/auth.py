from __future__ import annotations

from typing import Annotated

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from app.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(
    x_api_key: Annotated[str | None, Security(api_key_header)],
) -> None:
    if not settings.api_key_required:
        return
    if not x_api_key or x_api_key.strip() != settings.api_key.strip():
        raise HTTPException(status_code=401, detail="无效或缺失 X-API-Key")
