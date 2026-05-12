from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.broker.paper import PaperBroker
from app.database import get_db
from app.deps.write_auth import require_write_auth
from app.deps.broker import get_paper_broker
from app.schemas import QuoteSet
from app.services.audit import log_audit
from app.services.market_data import MarketDataService


def get_market(request: Request) -> MarketDataService:
    return request.app.state.market_data


router = APIRouter(prefix="/market", tags=["market"])


class QuoteOut(BaseModel):
    symbol: str
    last: float


@router.get("/quotes", response_model=list[QuoteOut])
def list_quotes(market: MarketDataService = Depends(get_market)) -> list[QuoteOut]:
    return [QuoteOut(symbol=s, last=p) for s, p in market.list_symbols().items()]


@router.get("/quote/{symbol}", response_model=QuoteOut)
def get_quote(symbol: str, market: MarketDataService = Depends(get_market)) -> QuoteOut:
    p = market.get_last_price(symbol)
    if p is None:
        raise HTTPException(status_code=404, detail="未知标的")
    return QuoteOut(symbol=symbol.upper(), last=p)


@router.post("/quote", response_model=QuoteOut)
def set_quote(
    body: QuoteSet,
    request: Request,
    db: Session = Depends(get_db),
    market: MarketDataService = Depends(get_market),
    broker: PaperBroker = Depends(get_paper_broker),
    _: str = Depends(require_write_auth),
) -> QuoteOut:
    try:
        market.set_last_price(body.symbol, body.price)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    sym = body.symbol.strip().upper()
    broker.process_price_tick(db, sym, float(body.price))
    log_audit(db, "market.set_quote", f"{sym}={body.price}")
    return QuoteOut(symbol=sym, last=body.price)
