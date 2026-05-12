from __future__ import annotations

import re
import time
from datetime import date, datetime, time as dtime

from app.config import settings
from app.data_providers.base import BarRow, HistoricalDataProvider, Timeframe

# akshare 返回列名（UTF-8）
_COL_DATE = "日期"
_COL_OPEN = "开盘"
_COL_CLOSE = "收盘"
_COL_HIGH = "最高"
_COL_LOW = "最低"
_COL_VOL = "成交量"


def normalize_cn_listing_symbol(symbol: str) -> tuple[str, str]:
    """
    规范化 A 股标的。
    返回 (canonical 如 600000.SH, akshare_6digit 如 600000)。
    """
    s = symbol.strip().upper().replace(" ", "")
    if not s:
        raise ValueError("symbol 不能为空")

    if "." in s:
        parts = s.split(".", 1)
        code = parts[0].strip()
        suf = parts[1].strip().upper()
        if suf not in ("SH", "SZ", "BJ"):
            raise ValueError("后缀须为 .SH / .SZ / .BJ")
        if not re.fullmatch(r"\d{6}", code):
            raise ValueError("股票代码须为 6 位数字")
        return f"{code}.{suf}", code

    if re.fullmatch(r"\d{6}", s):
        if s.startswith(("5", "6", "9")):
            return f"{s}.SH", s
        if s.startswith(("0", "3")):
            return f"{s}.SZ", s
        if s.startswith(("4", "8")):
            return f"{s}.BJ", s

    raise ValueError("无法解析的 A 股代码，请使用 600000.SH 或 6 位数字")


class AkshareCnProvider(HistoricalDataProvider):
    """使用 AKShare 拉取 A 股日线（需网络，数据源以 AKShare 为准）。"""

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: Timeframe,
        start: date,
        end: date,
    ) -> list[BarRow]:
        import akshare as ak

        if timeframe != "1d":
            raise ValueError("当前仅支持 timeframe=1d")

        canonical, code6 = normalize_cn_listing_symbol(symbol)
        start_s = start.strftime("%Y%m%d")
        end_s = end.strftime("%Y%m%d")
        if start >= end:
            raise ValueError("start 必须早于 end")

        try:
            df = ak.stock_zh_a_hist(
                symbol=code6,
                period="daily",
                start_date=start_s,
                end_date=end_s,
                adjust="",
            )
        except Exception as e:
            raise RuntimeError(f"AKShare 拉取失败: {e!s}") from e
        delay = float(settings.akshare_request_delay_seconds or 0)
        if delay > 0:
            time.sleep(delay)

        if df is None or df.empty:
            return []

        rows: list[BarRow] = []
        for _, r in df.iterrows():
            if _COL_DATE in df.columns:
                d_raw = r[_COL_DATE]
                o = float(r[_COL_OPEN])
                c = float(r[_COL_CLOSE])
                h = float(r[_COL_HIGH])
                low = float(r[_COL_LOW])
                vol = float(r.get(_COL_VOL, 0) or 0)
            else:
                vals = r.tolist()
                if len(vals) < 7:
                    continue
                d_raw, o, c, h, low, vol = vals[0], float(vals[2]), float(vals[3]), float(vals[4]), float(vals[5]), float(vals[6])

            if isinstance(d_raw, datetime):
                bar_start = d_raw.replace(tzinfo=None)
            elif hasattr(d_raw, "to_pydatetime"):
                bar_start = d_raw.to_pydatetime()
                if getattr(bar_start, "tzinfo", None):
                    bar_start = bar_start.replace(tzinfo=None)
            else:
                ds = str(d_raw)[:10]
                bar_start = datetime.combine(date.fromisoformat(ds), dtime.min)

            rows.append(
                BarRow(
                    symbol=canonical,
                    timeframe="1d",
                    bar_start=bar_start,
                    open=o,
                    high=h,
                    low=low,
                    close=c,
                    volume=vol,
                )
            )

        rows.sort(key=lambda x: x.bar_start)
        return rows


def get_cn_akshare_provider() -> HistoricalDataProvider:
    return AkshareCnProvider()
