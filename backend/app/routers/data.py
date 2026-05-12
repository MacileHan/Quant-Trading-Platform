from __future__ import annotations

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps.broker import get_paper_broker
from app.deps.write_auth import require_write_auth
from app.broker.paper import PaperBroker
from app.data_providers import get_cn_akshare_provider, get_default_provider, normalize_cn_listing_symbol
from app.schemas import DataIngestRequest, DataIngestResponse, MockIngestRequest
from app.services.audit import log_audit
from app.services.bars_service import upsert_bars
from app.services.mock_cn_bars import generate_mock_cn_bars

router = APIRouter(prefix="/data", tags=["data"])


@router.post("/ingest", response_model=DataIngestResponse)
def ingest_ohlcv(
    body: DataIngestRequest,
    request: Request,
    db: Session = Depends(get_db),
    broker: PaperBroker = Depends(get_paper_broker),
    _: str = Depends(require_write_auth),
) -> DataIngestResponse:
    """从默认 Provider（yfinance）拉取日线并入库；同步最新价到内存并尝试撮合挂单。"""
    sym = body.symbol.strip().upper()
    end_d = body.end.date() if body.end else date.today()
    start_d = body.start.date() if body.start else end_d - timedelta(days=730)
    if start_d >= end_d:
        raise HTTPException(status_code=400, detail="start 必须早于 end")

    try:
        provider = get_default_provider()
        rows = provider.fetch_ohlcv(sym, body.timeframe, start_d, end_d)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"拉取行情失败: {e!s}") from e

    n = upsert_bars(db, rows)
    market = request.app.state.market_data
    if rows:
        last = float(rows[-1].close)
        market.set_last_price(sym, last)
        broker.process_price_tick(db, sym, last)
    log_audit(db, "data.ingest", f"{sym} {body.timeframe} rows={n}")
    return DataIngestResponse(
        symbol=sym,
        timeframe=body.timeframe,
        rows_inserted=n,
        message="ok" if n else "无数据返回（检查代码或日期区间）",
    )


@router.post("/ingest-cn", response_model=DataIngestResponse)
def ingest_cn_ohlcv(
    body: DataIngestRequest,
    request: Request,
    db: Session = Depends(get_db),
    broker: PaperBroker = Depends(get_paper_broker),
    _: str = Depends(require_write_auth),
) -> DataIngestResponse:
    """通过 AKShare 拉取 A 股日线并入库（需网络）；标的如 600000.SH、000001.SZ 或 6 位代码。"""
    end_d = body.end.date() if body.end else date.today()
    start_d = body.start.date() if body.start else end_d - timedelta(days=730)
    if start_d >= end_d:
        raise HTTPException(status_code=400, detail="start 必须早于 end")

    try:
        sym, _ = normalize_cn_listing_symbol(body.symbol)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    try:
        provider = get_cn_akshare_provider()
        rows = provider.fetch_ohlcv(sym, body.timeframe, start_d, end_d)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"拉取 A 股行情失败: {e!s}") from e

    n = upsert_bars(db, rows)
    market = request.app.state.market_data
    if rows:
        last = float(rows[-1].close)
        market.set_last_price(sym, last)
        broker.process_price_tick(db, sym, last)
    log_audit(db, "data.ingest_cn", f"{sym} {body.timeframe} rows={n}")
    return DataIngestResponse(
        symbol=sym,
        timeframe=body.timeframe,
        rows_inserted=n,
        message="akshare" if n else "无数据返回（检查代码、日期或网络）",
    )


@router.post("/ingest-mock", response_model=DataIngestResponse)
def ingest_mock_cn(
    body: MockIngestRequest,
    request: Request,
    db: Session = Depends(get_db),
    broker: PaperBroker = Depends(get_paper_broker),
    _: str = Depends(require_write_auth),
) -> DataIngestResponse:
    """写入可重复的 A 股样式占位日线（非真实行情），用于前端联调。"""
    sym = body.symbol.strip().upper()
    end_d = body.end.date() if body.end else date.today()
    start_d = body.start.date() if body.start else end_d - timedelta(days=180)
    if start_d >= end_d:
        raise HTTPException(status_code=400, detail="start 必须早于 end")
    try:
        rows = generate_mock_cn_bars(sym, start_d, end_d, seed=body.seed)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    n = upsert_bars(db, rows)
    market = request.app.state.market_data
    if rows:
        last = float(rows[-1].close)
        market.set_last_price(sym, last)
        broker.process_price_tick(db, sym, last)
    log_audit(db, "data.ingest_mock", f"{sym} seed={body.seed} rows={n}")
    return DataIngestResponse(
        symbol=sym,
        timeframe=body.timeframe,
        rows_inserted=n,
        message="mock_cn" if n else "无交易日（检查日期区间）",
    )
