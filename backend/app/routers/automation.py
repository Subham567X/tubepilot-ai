from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..database import get_db
from ..models import ActivityLog, AutomationPolicy, AutomationRun
from ..schemas import (
    ActivityLogOut,
    AutomationPolicyOut,
    AutomationPolicyUpdate,
    AutomationRunOut,
)
from ..services.scheduler_service import scheduler_service

router = APIRouter(prefix="/api/automation", tags=["automation"])


def _get_or_create_policy(db: Session) -> AutomationPolicy:
    policy = db.query(AutomationPolicy).first()
    if not policy:
        policy = AutomationPolicy(name="Default Channel Policy", enabled=False, mode="approval_required")
        db.add(policy)
        db.commit()
        db.refresh(policy)
    return policy


@router.get("/policy", response_model=AutomationPolicyOut)
def get_policy(db: Session = Depends(get_db)):
    return _get_or_create_policy(db)


@router.patch("/policy", response_model=AutomationPolicyOut)
def update_policy(req: AutomationPolicyUpdate, db: Session = Depends(get_db)):
    policy = _get_or_create_policy(db)
    for field, value in req.model_dump(exclude_none=True).items():
        setattr(policy, field, value)
    db.commit()
    db.refresh(policy)
    scheduler_service.sync_schedule_from_db()
    log_activity(
        db,
        "automation",
        f"Updated automation policy (enabled={policy.enabled}, mode={policy.mode}, cadence={policy.schedule_cadence})",
        level="audit",
    )
    return policy


@router.post("/run-now", response_model=AutomationRunOut)
def run_now(db: Session = Depends(get_db)):
    return scheduler_service.run_pipeline(db, trigger_type="manual")


@router.post("/stop")
def stop_automation(db: Session = Depends(get_db)):
    policy = _get_or_create_policy(db)
    policy.enabled = False
    db.commit()
    scheduler_service.request_stop()
    scheduler_service.sync_schedule_from_db()
    log_activity(db, "automation", "Automation stopped by user", level="audit")
    return {"stopped": True, "enabled": False}


@router.post("/pause", response_model=AutomationPolicyOut)
def pause_automation(db: Session = Depends(get_db)):
    policy = _get_or_create_policy(db)
    policy.enabled = False
    db.commit()
    db.refresh(policy)
    scheduler_service.sync_schedule_from_db()
    log_activity(db, "automation", "Automation schedule paused by user", level="audit")
    return policy


@router.post("/resume", response_model=AutomationPolicyOut)
def resume_automation(db: Session = Depends(get_db)):
    policy = _get_or_create_policy(db)
    policy.enabled = True
    if policy.schedule_cadence == "manual":
        policy.schedule_cadence = "daily"
    db.commit()
    db.refresh(policy)
    scheduler_service.sync_schedule_from_db()
    log_activity(db, "automation", "Automation schedule resumed by user", level="audit")
    return policy


@router.get("/runs", response_model=list[AutomationRunOut])
def list_runs(db: Session = Depends(get_db)):
    return db.query(AutomationRun).order_by(AutomationRun.started_at.desc()).limit(30).all()


@router.get("/logs", response_model=list[ActivityLogOut])
def list_logs(level: str | None = None, db: Session = Depends(get_db)):
    q = db.query(ActivityLog)
    if level:
        q = q.filter(ActivityLog.level == level)
    return q.order_by(ActivityLog.created_at.desc()).limit(100).all()


@router.post("/logs/{log_id}/resolve", response_model=ActivityLogOut)
def resolve_log(log_id: str, db: Session = Depends(get_db)):
    entry = db.get(ActivityLog, log_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Log entry not found")
    entry.resolved = True
    db.commit()
    db.refresh(entry)
    return entry
