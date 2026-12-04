from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from .models import ActivityLog


def log_activity(
    db: Session,
    category: str,
    message: str,
    level: str = "info",
    details: dict[str, Any] | None = None,
) -> ActivityLog:
    entry = ActivityLog(
        level=level,
        category=category,
        message=message,
        details=details or {},
        resolved=level != "error",
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
