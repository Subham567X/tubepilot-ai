from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import StudioAsset
from ..schemas import BannerStudioRequest, LogoStudioRequest, StudioAssetOut, ThumbnailStudioRequest
from ..services.visual_studio_service import VisualStudioService

router = APIRouter(prefix="/api/studio", tags=["studio"])


@router.get("/assets", response_model=list[StudioAssetOut])
def list_studio_assets(asset_kind: str | None = None, db: Session = Depends(get_db)):
    q = db.query(StudioAsset)
    if asset_kind:
        q = q.filter(StudioAsset.asset_kind == asset_kind)
    return q.order_by(StudioAsset.created_at.desc()).limit(60).all()


@router.post("/thumbnails", response_model=list[StudioAssetOut])
def create_thumbnails(req: ThumbnailStudioRequest, db: Session = Depends(get_db)):
    return VisualStudioService(db).generate_thumbnails(req)


@router.post("/logos", response_model=StudioAssetOut)
def create_logo(req: LogoStudioRequest, db: Session = Depends(get_db)):
    return VisualStudioService(db).generate_logo(req)


@router.post("/banners", response_model=StudioAssetOut)
def create_banner(req: BannerStudioRequest, db: Session = Depends(get_db)):
    return VisualStudioService(db).generate_banner(req)


@router.post("/assets/{studio_asset_id}/select", response_model=StudioAssetOut)
def select_studio_asset(studio_asset_id: str, db: Session = Depends(get_db)):
    sa = db.get(StudioAsset, studio_asset_id)
    if not sa:
        raise HTTPException(status_code=404, detail="Studio asset not found")
    db.query(StudioAsset).filter(StudioAsset.asset_kind == sa.asset_kind).update({StudioAsset.is_selected: False})
    sa.is_selected = True
    db.commit()
    db.refresh(sa)
    return sa
