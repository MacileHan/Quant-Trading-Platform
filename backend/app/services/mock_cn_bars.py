from __future__ import annotations

from datetime import date, datetime, time

import numpy as np
import pandas as pd

from app.data_providers.base import BarRow


def generate_mock_cn_bars(symbol: str, start: date, end: date, seed: int = 42) -> list[BarRow]:
    """生成可重复的 A 股样式占位日线（非真实行情）。"""
    sym = symbol.strip().upper()
    if start >= end:
        raise ValueError("start 必须早于 end")
    rng = np.random.default_rng(seed)
    bdays = pd.bdate_range(start=start, end=end)
    if len(bdays) == 0:
        return []
    rows: list[BarRow] = []
    close = float(10.0 + rng.random() * 5.0)
    for d in bdays:
        daily_ret = float(rng.normal(0.0008, 0.018))
        o = close * (1.0 + float(rng.normal(0, 0.004)))
        c = max(0.01, close * (1.0 + daily_ret))
        hi = max(o, c) * (1.0 + abs(float(rng.random() * 0.012)))
        lo = min(o, c) * (1.0 - abs(float(rng.random() * 0.012)))
        vol = float(rng.uniform(1e5, 5e6))
        bar_start = datetime.combine(d.date(), time.min)
        rows.append(
            BarRow(
                symbol=sym,
                timeframe="1d",
                bar_start=bar_start,
                open=round(o, 4),
                high=round(hi, 4),
                low=round(max(0.01, lo), 4),
                close=round(c, 4),
                volume=round(vol, 2),
            )
        )
        close = c
    return rows


def default_mock_symbols() -> list[str]:
    return ["600000.SH", "000001.SZ", "600519.SH"]
