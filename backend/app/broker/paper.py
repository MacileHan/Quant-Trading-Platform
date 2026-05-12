from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.broker.base import Broker, OrderRequest
from app.models import Account, Order, Position, Trade
from app.services.market_data import MarketDataService

FEE_RATE = Decimal("0.0005")


def _d(x: Decimal | float | None) -> float:
    if x is None:
        return 0.0
    if isinstance(x, Decimal):
        return float(x)
    return float(x)


def _remaining_qty(order: Order) -> float:
    return max(0.0, _d(order.quantity) - _d(order.filled_quantity))


class PaperBroker(Broker):
    """纸交易：市价/限价；限价 FIFO；支持部分成交；参考价变化时撮合挂单。"""

    def __init__(self, market: MarketDataService) -> None:
        self._market = market

    def place_order(self, db: Session, account_id: int, req: OrderRequest) -> int:
        symbol = req.symbol.strip().upper()
        side = req.side.lower()
        otype = req.order_type.lower()
        if side not in ("buy", "sell"):
            raise ValueError("side 必须为 buy 或 sell")
        if otype not in ("market", "limit"):
            raise ValueError("order_type 必须为 market 或 limit")
        if req.quantity <= 0:
            raise ValueError("quantity 必须为正数")
        if otype == "limit" and req.limit_price is None:
            raise ValueError("限价单需提供 limit_price")

        account = db.get(Account, account_id)
        if not account:
            raise ValueError("账户不存在")

        last = self._market.get_last_price(symbol)
        if last is None:
            raise ValueError(f"未知标的 {symbol}，请先设置行情或拉取 K 线")

        cross = False
        fill_price: float | None = None
        if otype == "market":
            fill_price = last
            cross = True
        else:
            assert req.limit_price is not None
            lp = float(req.limit_price)
            if side == "buy" and last <= lp:
                fill_price = last
                cross = True
            elif side == "sell" and last >= lp:
                fill_price = last
                cross = True

        order = Order(
            account_id=account_id,
            symbol=symbol,
            side=side,
            order_type=otype,
            quantity=req.quantity,
            limit_price=req.limit_price,
            filled_quantity=0,
            status="pending",
        )
        db.add(order)
        db.flush()

        if otype == "market":
            if fill_price is None:
                order.status = "rejected"
            else:
                self._fill_available(db, account, order, fill_price)
        elif cross and fill_price is not None:
            self._fill_available(db, account, order, fill_price)
        else:
            order.status = "pending"

        db.commit()
        db.refresh(order)
        return order.id

    def _max_buy_qty(self, account: Account, price: float) -> float:
        cash = Decimal(str(_d(account.cash)))
        if price <= 0 or cash <= 0:
            return 0.0
        px = Decimal(str(price))
        unit = px * (Decimal("1") + FEE_RATE)
        if unit <= 0:
            return 0.0
        return float((cash / unit).quantize(Decimal("0.000001")))

    def _max_sell_qty(self, db: Session, account_id: int, symbol: str) -> float:
        pos = self._get_position(db, account_id, symbol)
        return max(0.0, _d(pos.quantity))

    def _fill_available(self, db: Session, account: Account, order: Order, price: float) -> None:
        rem = _remaining_qty(order)
        if rem <= 0:
            return
        if order.side == "buy":
            cap = self._max_buy_qty(account, price)
            fill_qty = min(rem, cap)
        else:
            cap = self._max_sell_qty(db, account.id, order.symbol)
            fill_qty = min(rem, cap)

        if fill_qty <= 1e-9:
            if order.status == "pending" and _d(order.filled_quantity) < 1e-9:
                if order.order_type == "market":
                    order.status = "rejected"
            return

        self._apply_fill(db, account, order, fill_qty, price)

    def _apply_fill(self, db: Session, account: Account, order: Order, qty: float, price: float) -> None:
        notional = Decimal(str(qty)) * Decimal(str(price))
        fee = notional * FEE_RATE
        fee_f = float(fee)
        cash = Decimal(str(_d(account.cash)))

        if order.side == "buy":
            need = float(notional + fee)
            if cash < Decimal(str(need)):
                return
            account.cash = float(cash - Decimal(str(need)))
            self._apply_position_buy(db, account.id, order.symbol, qty, price)
        else:
            pos = self._get_position(db, account.id, order.symbol)
            if _d(pos.quantity) < qty - 1e-9:
                return
            account.cash = float(cash + float(notional - fee))
            self._apply_position_sell(db, pos, qty, price)

        trade = Trade(
            order_id=order.id,
            symbol=order.symbol,
            side=order.side,
            quantity=qty,
            price=price,
            fee=fee_f,
        )
        db.add(trade)
        new_filled = _d(order.filled_quantity) + qty
        order.filled_quantity = new_filled
        if new_filled + 1e-9 >= _d(order.quantity):
            order.status = "filled"
        else:
            order.status = "partial"

    def process_price_tick(self, db: Session, symbol: str, last: float) -> int:
        """参考价变化时按 FIFO 撮合未完结限价单；返回本 tick 有成交的委托数量。"""
        sym = symbol.upper()
        q = (
            select(Order)
            .where(
                Order.symbol == sym,
                Order.order_type == "limit",
                Order.status.in_(["pending", "partial"]),
            )
            .order_by(Order.id.asc())
        )
        orders = list(db.scalars(q).all())
        matched = 0
        for order in orders:
            rem = _remaining_qty(order)
            if rem <= 1e-9:
                continue
            lp = float(order.limit_price or 0)
            if order.side == "buy" and not (last <= lp):
                continue
            if order.side == "sell" and not (last >= lp):
                continue
            account = db.get(Account, order.account_id)
            if not account:
                continue
            prev_filled = _d(order.filled_quantity)
            self._fill_available(db, account, order, last)
            db.flush()
            if _d(order.filled_quantity) > prev_filled + 1e-9:
                matched += 1
        db.commit()
        return matched

    def _get_position(self, db: Session, account_id: int, symbol: str) -> Position:
        q = select(Position).where(Position.account_id == account_id, Position.symbol == symbol)
        pos = db.execute(q).scalar_one_or_none()
        if pos:
            return pos
        pos = Position(account_id=account_id, symbol=symbol, quantity=0, avg_cost=0)
        db.add(pos)
        db.flush()
        return pos

    def _apply_position_buy(self, db: Session, account_id: int, symbol: str, qty: float, price: float) -> None:
        pos = self._get_position(db, account_id, symbol)
        old_q = _d(pos.quantity)
        old_c = _d(pos.avg_cost)
        new_q = old_q + qty
        if new_q <= 0:
            pos.quantity = 0
            pos.avg_cost = 0
            return
        pos.avg_cost = (old_q * old_c + qty * price) / new_q
        pos.quantity = new_q

    def _apply_position_sell(self, db: Session, pos: Position, qty: float, price: float) -> None:
        old_q = _d(pos.quantity)
        new_q = old_q - qty
        pos.quantity = max(0.0, new_q)
        if pos.quantity <= 1e-9:
            pos.quantity = 0
            pos.avg_cost = 0

    def cancel_order(self, db: Session, account_id: int, order_id: int) -> bool:
        order = db.get(Order, order_id)
        if not order or order.account_id != account_id:
            return False
        if order.status not in ("pending", "partial"):
            return False
        if _remaining_qty(order) <= 1e-9:
            return False
        order.status = "cancelled"
        db.commit()
        return True
