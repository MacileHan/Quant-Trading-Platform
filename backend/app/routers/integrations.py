from fastapi import APIRouter, Depends, HTTPException, Request

from app.config import settings
from app.deps.write_auth import require_write_auth
from app.services.ai_hedge_fund_proxy import stream_hedge_fund_run

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.post("/ai-hedge-fund/run")
async def ai_hedge_fund_run_direct(
    request: Request,
    _: str = Depends(require_write_auth),
):
    """将请求 JSON 原样转发至侧车 POST /hedge-fund/run（SSE）。"""
    payload = await request.json()
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="请求体须为 JSON 对象")
    base = settings.ai_hedge_fund_base_url.strip()
    return await stream_hedge_fund_run(payload, base)
