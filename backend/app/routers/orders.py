from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.broker import OrderRequest, PaperBroker
from app.database import get_db
from app.deps.write_auth import require_write_auth
from app.deps.broker import get_paper_broker
from app.models import Account, Order, Trade
from app.schemas import OrderCreate, OrderOut, TradeOut
from app.services.audit import log_audit

router = APIRouter(prefix="/orders", tags=["orders"])


def _default_account(db: Session) -> Account:
    acc = db.execute(select(Account).where(Account.name == "default")).scalar_one_or_none()
    if not acc:
        raise HTTPException(status_code=500, detail="默认账户未初始化")
    return acc


@router.get("", response_model=list[OrderOut])
def list_orders(db: Session = Depends(get_db)) -> list[Order]:
    acc = _default_account(db)
    rows = db.scalars(select(Order).where(Order.account_id == acc.id).order_by(Order.id.desc())).all()
    return list(rows)


@router.post("", response_model=OrderOut)
def create_order(
    body: OrderCreate,
    db: Session = Depends(get_db),
    broker: PaperBroker = Depends(get_paper_broker),
    _: str = Depends(require_write_auth),
) -> Order:
    acc = _default_account(db)
    req = OrderRequest(
        symbol=body.symbol,
        side=body.side,
        order_type=body.order_type,
        quantity=body.quantity,
        limit_price=body.limit_price,
    )
    try:
        oid = broker.place_order(db, acc.id, req)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    order = db.get(Order, oid)
    assert order
    log_audit(db, "orders.create", f"id={oid} {body.symbol} {body.side} {body.order_type} qty={body.quantity}")
    return order


@router.post("/{order_id}/cancel")
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    broker: PaperBroker = Depends(get_paper_broker),
    _: str = Depends(require_write_auth),
) -> dict[str, bool]:
    acc = _default_account(db)
    ok = broker.cancel_order(db, acc.id, order_id)
    if not ok:
        raise HTTPException(status_code=400, detail="无法撤销该订单")
    log_audit(db, "orders.cancel", f"id={order_id}")
    return {"ok": True}


@router.get("/trades", response_model=list[TradeOut])
def list_trades(db: Session = Depends(get_db)) -> list[Trade]:
    acc = _default_account(db)
    q = (
        select(Trade)
        .join(Order, Trade.order_id == Order.id)
        .where(Order.account_id == acc.id)
        .order_by(Trade.id.desc())
    )
    return list(db.scalars(q).all())
