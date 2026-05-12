from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Account, Position
from app.schemas import AccountSummary, PositionOut

router = APIRouter(prefix="/account", tags=["account"])


def _default_account(db: Session) -> Account:
    acc = db.execute(select(Account).where(Account.name == "default")).scalar_one_or_none()
    if not acc:
        raise RuntimeError("默认账户未初始化")
    return acc


@router.get("", response_model=AccountSummary)
def get_default_account(db: Session = Depends(get_db)) -> AccountSummary:
    acc = _default_account(db)
    positions = db.execute(select(Position).where(Position.account_id == acc.id)).scalars().all()
    return AccountSummary(
        id=acc.id,
        name=acc.name,
        cash=float(acc.cash),
        positions=[
            PositionOut(symbol=p.symbol, quantity=float(p.quantity), avg_cost=float(p.avg_cost))
            for p in positions
            if float(p.quantity) > 0
        ],
    )
