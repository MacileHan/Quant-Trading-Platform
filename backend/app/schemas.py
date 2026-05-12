from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class QuoteSet(BaseModel):
    symbol: str = Field(..., min_length=1)
    price: float = Field(..., gt=0)


class OrderCreate(BaseModel):
    symbol: str
    side: Literal["buy", "sell"]
    order_type: Literal["market", "limit"]
    quantity: float = Field(..., gt=0)
    limit_price: float | None = Field(None, gt=0)


class OrderOut(BaseModel):
    id: int
    account_id: int
    symbol: str
    side: str
    order_type: str
    quantity: float
    limit_price: float | None
    filled_quantity: float
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TradeOut(BaseModel):
    id: int
    order_id: int
    symbol: str
    side: str
    quantity: float
    price: float
    fee: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PositionOut(BaseModel):
    symbol: str
    quantity: float
    avg_cost: float

    model_config = ConfigDict(from_attributes=True)


class AccountSummary(BaseModel):
    id: int
    name: str
    cash: float
    mode: Literal["paper"] = "paper"
    positions: list[PositionOut]


class DataIngestRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    timeframe: Literal["1d"] = "1d"
    start: datetime | None = None
    end: datetime | None = None


class DataIngestResponse(BaseModel):
    symbol: str
    timeframe: str
    rows_inserted: int
    message: str = ""


class BarOut(BaseModel):
    symbol: str
    timeframe: str
    bar_start: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float

    model_config = ConfigDict(from_attributes=True)


class BacktestSmaRequest(BaseModel):
    symbol: str
    timeframe: Literal["1d"] = "1d"
    fast: int = Field(5, ge=2, le=200)
    slow: int = Field(20, ge=3, le=400)


class BacktestSmaResponse(BaseModel):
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


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserMe(BaseModel):
    username: str | None = None
    login_enabled: bool = False


class MockIngestRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    timeframe: Literal["1d"] = "1d"
    start: datetime | None = None
    end: datetime | None = None
    seed: int = Field(42, ge=0, le=2_147_483_647)


class StrategyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    type: Literal["ai", "script"]
    symbol: str | None = None
    config_json: str = "{}"
    script_body: str = ""
    status: str = "draft"


class StrategyUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=256)
    symbol: str | None = None
    config_json: str | None = None
    script_body: str | None = None
    status: str | None = None


class StrategyOut(BaseModel):
    id: int
    name: str
    type: str
    symbol: str | None
    config_json: str
    script_body: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
