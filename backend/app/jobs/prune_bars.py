from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy import delete

from app.config import settings
from app.database import SessionLocal
from app.models import Bar

log = logging.getLogger(__name__)


def prune_bars_by_db_age(session, retention_days: int) -> int:
    """删除 bars 表中 created_at 早于 (now - retention_days) 的行（首次插入时间）。"""
    if retention_days <= 0:
        return 0
    cutoff = datetime.utcnow() - timedelta(days=retention_days)
    res = session.execute(delete(Bar).where(Bar.created_at < cutoff))
    session.commit()
    return int(res.rowcount or 0)


def prune_job() -> None:
    """供 APScheduler 调用。"""
    days = int(settings.bar_db_retention_days or 0)
    if days <= 0:
        return
    try:
        with SessionLocal() as db:
            n = prune_bars_by_db_age(db, days)
            if n:
                log.info("bar prune: deleted %s rows (retention_days=%s)", n, days)
    except Exception:
        log.exception("bar prune job failed")


def main() -> None:
    """手动执行: python -m app.jobs.prune_bars"""
    logging.basicConfig(level=logging.INFO)
    days = int(settings.bar_db_retention_days or 0)
    if days <= 0:
        log.info("BAR_DB_RETENTION_DAYS 为 0，未执行清理。可在 .env 中设置后重试。")
        return
    with SessionLocal() as db:
        n = prune_bars_by_db_age(db, days)
    log.info("prune complete: deleted %s bar rows (retention_days=%s)", n, days)


if __name__ == "__main__":
    main()
