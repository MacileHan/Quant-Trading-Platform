from __future__ import annotations

from sqlalchemy.orm import Session

from app.broker.base import Broker, OrderRequest


class LiveBroker(Broker):
    """实盘适配器占位：接入券商/交易所 API 前勿调用。"""

    def place_order(self, db: Session, account_id: int, req: OrderRequest) -> int:
        raise NotImplementedError("LiveBroker 未接入：请实现券商 API 并配置密钥后再用")

    def cancel_order(self, db: Session, account_id: int, order_id: int) -> bool:
        raise NotImplementedError("LiveBroker 未接入")
