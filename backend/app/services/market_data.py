class MarketDataService:
    """内存参考价；后续可替换为实时行情源。"""

    def __init__(self) -> None:
        self._last: dict[str, float] = {"DEMO": 100.0}

    def get_last_price(self, symbol: str) -> float | None:
        return self._last.get(symbol.upper())

    def set_last_price(self, symbol: str, price: float) -> None:
        if price <= 0:
            raise ValueError("price 必须为正数")
        self._last[symbol.upper()] = price

    def list_symbols(self) -> dict[str, float]:
        return dict(self._last)
