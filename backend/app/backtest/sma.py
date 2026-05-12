from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import numpy as np
import pandas as pd


@dataclass
class BacktestResult:
    symbol: str
    timeframe: str
    fast: int
    slow: int
    bars_used: int
    trades: int
    total_return: float
    max_drawdown: float
    sharpe_approx: float
    equity_curve: list[dict[str, float | str]]


def run_sma_crossover(
    df: pd.DataFrame,
    *,
    symbol: str,
    timeframe: str,
    fast: int,
    slow: int,
) -> BacktestResult:
    """df 需含列 close，索引为时间升序。"""
    if fast >= slow:
        raise ValueError("fast 必须小于 slow")
    if len(df) < slow + 5:
        raise ValueError("K 线数量不足以计算均线")

    close = df["close"].astype(float)
    s_fast = close.rolling(fast).mean()
    s_slow = close.rolling(slow).mean()
    signal = np.where(s_fast > s_slow, 1.0, 0.0)
    pos = pd.Series(signal, index=df.index).shift(1).fillna(0.0)
    ret = close.pct_change().fillna(0.0)
    strat_ret = pos * ret
    equity = (1.0 + strat_ret).cumprod()
    total_return = float(equity.iloc[-1] - 1.0)

    peak = equity.cummax()
    dd = (equity / peak) - 1.0
    max_drawdown = float(dd.min())

    mu = float(strat_ret.mean())
    sig = float(strat_ret.std())
    sharpe_approx = (mu / sig * np.sqrt(252)) if sig > 1e-12 else 0.0

    trades = int((pos.diff().abs() > 0).sum())

    curve = []
    for ts, v in equity.items():
        tss = ts.isoformat() if isinstance(ts, datetime) else str(ts)
        curve.append({"t": tss, "equity": float(v)})
    if len(curve) > 500:
        curve = curve[:: max(1, len(curve) // 500) ]

    return BacktestResult(
        symbol=symbol,
        timeframe=timeframe,
        fast=fast,
        slow=slow,
        bars_used=len(df),
        trades=trades,
        total_return=total_return,
        max_drawdown=max_drawdown,
        sharpe_approx=sharpe_approx,
        equity_curve=curve,
    )
