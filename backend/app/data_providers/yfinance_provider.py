from __future__ import annotations

from datetime import date, datetime

from app.data_providers.base import BarRow, HistoricalDataProvider, Timeframe


class YfinanceProvider(HistoricalDataProvider):
    """使用 yfinance 拉取日线（需网络）。symbol 如 AAPL、MSFT。"""

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: Timeframe,
        start: date,
        end: date,
    ) -> list[BarRow]:
        import yfinance as yf

        if timeframe != "1d":
            raise ValueError("当前仅支持 timeframe=1d")

        sym = symbol.strip().upper()
        t = yf.Ticker(sym)
        df = t.history(start=start.isoformat(), end=end.isoformat(), auto_adjust=True, actions=False)
        if df is None or df.empty:
            return []

        rows: list[BarRow] = []
        for idx, row in df.iterrows():
            ts = idx.to_pydatetime() if hasattr(idx, "to_pydatetime") else datetime.fromisoformat(str(idx)[:10])
            if ts.tzinfo is not None:
                ts = ts.replace(tzinfo=None)
            rows.append(
                BarRow(
                    symbol=sym,
                    timeframe="1d",
                    bar_start=ts,
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=float(row.get("Volume", 0) or 0),
                )
            )
        return rows


def get_default_provider() -> HistoricalDataProvider:
    return YfinanceProvider()
