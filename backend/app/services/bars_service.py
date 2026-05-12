from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data_providers.base import BarRow
from app.models import Bar


def upsert_bars(db: Session, rows: list[BarRow]) -> int:
    """按 symbol+timeframe+bar_start 幂等写入或更新。"""
    n = 0
    for r in rows:
        q = select(Bar).where(
            Bar.symbol == r.symbol,
            Bar.timeframe == r.timeframe,
            Bar.bar_start == r.bar_start,
        )
        row = db.execute(q).scalar_one_or_none()
        if row:
            row.open = r.open
            row.high = r.high
            row.low = r.low
            row.close = r.close
            row.volume = r.volume
        else:
            db.add(
                Bar(
                    symbol=r.symbol,
                    timeframe=r.timeframe,
                    bar_start=r.bar_start,
                    open=r.open,
                    high=r.high,
                    low=r.low,
                    close=r.close,
                    volume=r.volume,
                )
            )
        n += 1
    db.commit()
    return n
