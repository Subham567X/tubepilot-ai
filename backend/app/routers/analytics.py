from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AnalyticsSnapshot, AutomationPolicy, LearningInsight
from ..schemas import AnalyticsSnapshotOut, LearningInsightOut
from ..services.analytics_service import AnalyticsService

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/snapshots", response_model=list[AnalyticsSnapshotOut])
def list_snapshots(db: Session = Depends(get_db)):
    return db.query(AnalyticsSnapshot).order_by(AnalyticsSnapshot.snapshot_date.desc()).all()


@router.post("/sync")
def sync_analytics(db: Session = Depends(get_db)):
    return AnalyticsService(db).sync_youtube_analytics()


@router.get("/insights", response_model=list[LearningInsightOut])
def list_insights(db: Session = Depends(get_db)):
    return db.query(LearningInsight).order_by(LearningInsight.created_at.desc()).all()


@router.post("/insights/{insight_id}/apply", response_model=LearningInsightOut)
def apply_insight_to_policy(insight_id: str, db: Session = Depends(get_db)):
    insight = db.get(LearningInsight, insight_id)
    if not insight:
        raise HTTPException(status_code=404, detail="Insight not found")
    policy = db.query(AutomationPolicy).first()
    if policy and insight.insight_type == "editing_style":
        best_style = insight.supporting_metrics.get("style")
        if best_style in {"cinematic", "energetic_yt", "clean_tech", "podcast", "shorts_viral"}:
            policy.preferred_editing_style = best_style
    insight.applied_to_policy = True
    db.commit()
    db.refresh(insight)
    return insight
