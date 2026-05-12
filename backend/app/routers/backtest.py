from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.backtest.sma import run_sma_crossover
from app.database import get_db
from app.deps.write_auth import require_write_auth
from app.models import Bar
from app.schemas import BacktestSmaRequest, BacktestSmaResponse
from app.services.audit import log_audit

router = APIRouter(prefix="/backtest", tags=["backtest"])


@router.post("/sma", response_model=BacktestSmaResponse)
def backtest_sma_crossover(
    body: BacktestSmaRequest,
    db: Session = Depends(get_db),
    _: str = Depends(require_write_auth),
) -> BacktestSmaResponse:
    """基于已入库 K 线的双均线交叉简单回测（教学用）。"""
    sym = body.symbol.strip().upper()
    q = (
        select(Bar)
        .where(Bar.symbol == sym, Bar.timeframe == body.timeframe)
        .order_by(Bar.bar_start.asc())
    )
    bars = list(db.scalars(q).all())
    if len(bars) < body.slow + 5:
        raise HTTPException(status_code=400, detail="K 线不足，请先 /api/data/ingest 拉取数据")

    df = pd.DataFrame(
        {
            "close": [float(b.close) for b in bars],
        },
        index=[b.bar_start for b in bars],
    )
    try:
        res = run_sma_crossover(df, symbol=sym, timeframe=body.timeframe, fast=body.fast, slow=body.slow)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    log_audit(db, "backtest.sma", f"{sym} fast={body.fast} slow={body.slow} bars={res.bars_used}")
    return BacktestSmaResponse(
        symbol=res.symbol,
        timeframe=res.timeframe,
        fast=res.fast,
        slow=res.slow,
        bars_used=res.bars_used,
        trades=res.trades,
        total_return=res.total_return,
        max_drawdown=res.max_drawdown,
        sharpe_approx=res.sharpe_approx,
        equity_curve=res.equity_curve,
    )
