from __future__ import annotations

import json
from typing import Any

import httpx
from fastapi import HTTPException
from fastapi.responses import StreamingResponse


async def stream_hedge_fund_run(payload: dict[str, Any], base_url: str) -> StreamingResponse:
    """将 JSON 请求体转发至 ai-hedge-fund 的 POST /hedge-fund/run（SSE 流）。"""
    base = base_url.strip().rstrip("/")
    if not base:
        raise HTTPException(status_code=503, detail="未配置 AI_HEDGE_FUND_BASE_URL；请启动侧车并在环境变量中设置。")
    url = f"{base}/hedge-fund/run"
    client = httpx.AsyncClient(timeout=httpx.Timeout(600.0, connect=30.0))
    req = client.build_request(
        "POST",
        url,
        content=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
    )
    resp = await client.send(req, stream=True)
    if resp.status_code >= 400:
        body = await resp.aread()
        await resp.aclose()
        await client.aclose()
        raise HTTPException(
            status_code=resp.status_code,
            detail=body.decode("utf-8", errors="replace")[:8000],
        )
    media = resp.headers.get("content-type", "text/event-stream")

    async def gen() -> bytes:
        try:
            async for chunk in resp.aiter_bytes():
                yield chunk
        finally:
            await resp.aclose()
            await client.aclose()

    return StreamingResponse(gen(), media_type=media)
