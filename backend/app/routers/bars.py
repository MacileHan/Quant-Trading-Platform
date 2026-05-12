from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Bar
from app.schemas import BarOut

router = APIRouter(prefix="/bars", tags=["data"])


@router.get("", response_model=list[BarOut])
def list_bars(
    symbol: str = Query(..., min_length=1),
    timeframe: str = Query("1d", min_length=1, max_length=16),
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(5000, ge=1, le=50_000),
    db: Session = Depends(get_db),
) -> list[Bar]:
    sym = symbol.strip().upper()
    q = select(Bar).where(Bar.symbol == sym, Bar.timeframe == timeframe)
    if start is not None:
        q = q.where(Bar.bar_start >= start)
    if end is not None:
        q = q.where(Bar.bar_start <= end)
    q = q.order_by(Bar.bar_start.asc()).limit(limit)
    return list(db.scalars(q).all())
