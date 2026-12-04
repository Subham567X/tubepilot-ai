from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import SeoMetadataVersion
from ..schemas import SeoGenerateRequest, SeoMetadataOut
from ..services.seo_service import SeoService

router = APIRouter(prefix="/api/seo", tags=["seo"])


@router.post("/generate", response_model=SeoMetadataOut)
def generate_seo(req: SeoGenerateRequest, db: Session = Depends(get_db)):
    try:
        return SeoService(db).generate_seo(req)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/assets/{asset_id}/history", response_model=list[SeoMetadataOut])
def seo_history(asset_id: str, db: Session = Depends(get_db)):
    return (
        db.query(SeoMetadataVersion)
        .filter(SeoMetadataVersion.asset_id == asset_id)
        .order_by(SeoMetadataVersion.seo_version.desc())
        .all()
    )


@router.get("/all", response_model=list[SeoMetadataOut])
def list_all_seo(db: Session = Depends(get_db)):
    return db.query(SeoMetadataVersion).order_by(SeoMetadataVersion.created_at.desc()).limit(50).all()
