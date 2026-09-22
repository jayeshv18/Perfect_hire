from __future__ import annotations

from sqlalchemy.orm import Session

from app.database.models import AuditLog


def audit(
    db: Session,
    *,
    event_type: str,
    stage: str | None = None,
    status: str | None = None,
    batch_id: str | None = None,
    candidate_id: str | None = None,
    message: str | None = None,
) -> None:
    db.add(
        AuditLog(
            event_type=event_type,
            stage=stage,
            status=status,
            batch_id=batch_id,
            candidate_id=candidate_id,
            message=message,
        )
    )
    db.commit()
