from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import SelectionCandidate
from ..schemas import SelectionCandidateOut
from ..services.selector_service import SelectorService

router = APIRouter(prefix="/api/selector", tags=["selector"])


@router.post("/rank", response_model=list[SelectionCandidateOut])
def run_selector_ranking(db: Session = Depends(get_db)):
    return SelectorService(db).rank_candidates()


@router.get("/candidates", response_model=list[SelectionCandidateOut])
def list_candidates(db: Session = Depends(get_db)):
    return db.query(SelectionCandidate).order_by(SelectionCandidate.created_at.desc(), SelectionCandidate.total_score.desc()).limit(50).all()


@router.get("/reedit-queue", response_model=list[SelectionCandidateOut])
def list_reedit_queue(db: Session = Depends(get_db)):
    return (
        db.query(SelectionCandidate)
        .filter(SelectionCandidate.needs_reedit.is_(True))
        .order_by(SelectionCandidate.created_at.desc())
        .limit(30)
        .all()
    )
