from abc import ABC, abstractmethod
from dataclasses import dataclass

from sqlalchemy.orm import Session


@dataclass
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: float
    limit_price: float | None = None


@dataclass
class BalanceSnapshot:
    cash: float
    currency: str = "CNY"


class Broker(ABC):
    """统一经纪接口：模拟盘与实盘适配器均实现此抽象。"""

    @abstractmethod
    def place_order(self, db: Session, account_id: int, req: OrderRequest) -> int:
        """返回新建订单 ID。"""

    @abstractmethod
    def cancel_order(self, db: Session, account_id: int, order_id: int) -> bool:
        """取消未成交挂单；成功返回 True。"""
