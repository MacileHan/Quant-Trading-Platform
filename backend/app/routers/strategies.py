from __future__ import annotations

import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps.write_auth import require_write_auth
from app.models import Strategy
from app.schemas import StrategyCreate, StrategyOut, StrategyUpdate
from app.services.ai_hedge_fund_proxy import stream_hedge_fund_run
from app.services.audit import log_audit

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.get("", response_model=list[StrategyOut])
def list_strategies(
    db: Session = Depends(get_db),
    _: str = Depends(require_write_auth),
) -> list[Strategy]:
    rows = db.scalars(select(Strategy).order_by(Strategy.id.desc())).all()
    return list(rows)


@router.post("", response_model=StrategyOut)
def create_strategy(
    body: StrategyCreate,
    db: Session = Depends(get_db),
    _: str = Depends(require_write_auth),
) -> Strategy:
    _validate_strategy_body(body.type, body.config_json, body.script_body)
    row = Strategy(
        name=body.name.strip(),
        type=body.type,
        symbol=body.symbol.strip().upper() if body.symbol else None,
        config_json=body.config_json.strip() or "{}",
        script_body=body.script_body,
        status=body.status.strip() or "draft",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    log_audit(db, "strategies.create", f"id={row.id} type={row.type}")
    return row


@router.get("/{strategy_id}", response_model=StrategyOut)
def get_strategy(
    strategy_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_write_auth),
) -> Strategy:
    row = db.get(Strategy, strategy_id)
    if not row:
        raise HTTPException(status_code=404, detail="策略不存在")
    return row


@router.put("/{strategy_id}", response_model=StrategyOut)
def update_strategy(
    strategy_id: int,
    body: StrategyUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(require_write_auth),
) -> Strategy:
    row = db.get(Strategy, strategy_id)
    if not row:
        raise HTTPException(status_code=404, detail="策略不存在")
    if body.name is not None:
        row.name = body.name.strip()
    if body.symbol is not None:
        row.symbol = body.symbol.strip().upper() if body.symbol.strip() else None
    if body.config_json is not None:
        row.config_json = body.config_json.strip() or "{}"
        if row.type == "ai":
            _parse_json_or_400(row.config_json)
    if body.script_body is not None:
        row.script_body = body.script_body
    if body.status is not None:
        row.status = body.status.strip()
    db.commit()
    db.refresh(row)
    log_audit(db, "strategies.update", f"id={strategy_id}")
    return row


@router.delete("/{strategy_id}")
def delete_strategy(
    strategy_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_write_auth),
) -> dict[str, bool]:
    row = db.get(Strategy, strategy_id)
    if not row:
        raise HTTPException(status_code=404, detail="策略不存在")
    db.delete(row)
    db.commit()
    log_audit(db, "strategies.delete", f"id={strategy_id}")
    return {"ok": True}


@router.post("/{strategy_id}/run")
async def run_strategy(
    strategy_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_write_auth),
):
    row = db.get(Strategy, strategy_id)
    if not row:
        raise HTTPException(status_code=404, detail="策略不存在")
    if row.type == "script":
        log_audit(db, "strategies.run.script", f"id={strategy_id} queued_only")
        return JSONResponse(
            status_code=202,
            content={
                "accepted": True,
                "detail": "脚本策略已记录；当前版本不执行用户代码，后续将接入受限执行器。",
            },
        )
    if row.type != "ai":
        raise HTTPException(status_code=400, detail="未知策略类型")
    try:
        payload = json.loads(row.config_json or "{}")
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"config_json 不是合法 JSON: {e}") from e
    if not isinstance(payload, dict) or not payload:
        raise HTTPException(
            status_code=400,
            detail="AI 策略请在 config_json 中填入将转发至 ai-hedge-fund 的请求 JSON（见侧车 OpenAPI）。",
        )
    base = settings.ai_hedge_fund_base_url.strip()
    if not base:
        raise HTTPException(
            status_code=503,
            detail="未配置 AI_HEDGE_FUND_BASE_URL；请启动 ai-hedge-fund 侧车并设置该环境变量。",
        )
    log_audit(db, "strategies.run.ai", f"id={strategy_id}")
    return await stream_hedge_fund_run(payload, base)


def _validate_strategy_body(type_: str, config_json: str, script_body: str) -> None:
    if type_ == "ai":
        _parse_json_or_400(config_json.strip() or "{}")
    if type_ == "script" and not script_body.strip():
        pass  # 允许空脚本草稿


def _parse_json_or_400(raw: str) -> dict:
    try:
        out = json.loads(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"config_json 不是合法 JSON: {e}") from e
    if not isinstance(out, dict):
        raise HTTPException(status_code=400, detail="config_json 必须是 JSON 对象")
    return out
