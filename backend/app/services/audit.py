from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import AuditLog


def log_audit(db: Session, action: str, detail: str = "") -> None:
    db.add(AuditLog(action=action, detail=detail[:500]))
    db.commit()
