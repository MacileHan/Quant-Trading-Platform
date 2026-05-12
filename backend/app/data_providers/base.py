from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

Timeframe = Literal["1d"]


@dataclass
class BarRow:
    symbol: str
    timeframe: str
    bar_start: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class HistoricalDataProvider(ABC):
    @abstractmethod
    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: Timeframe,
        start: date,
        end: date,
    ) -> list[BarRow]:
        ...
