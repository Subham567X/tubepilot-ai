from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..database import get_db
from ..models import BrandingProfile, MediaAsset, VideoAnalysis, VideoVersion
from ..schemas import VideoAnalysisOut, VideoEditRequest, VideoVersionOut, VersionApprovalRequest
from ..services.storage import StorageService
from ..services.video_analyzer import VideoAnalyzerService
from ..services.video_editor import VideoEditorService

router = APIRouter(prefix="/api/videos", tags=["videos"])


@router.post("/assets/{asset_id}/analyze", response_model=VideoAnalysisOut)
def analyze_video(asset_id: str, db: Session = Depends(get_db)):
    asset = db.get(MediaAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Media asset not found")
    try:
        return VideoAnalyzerService(db).analyze_asset(asset)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/assets/{asset_id}/analyses", response_model=list[VideoAnalysisOut])
def get_video_analyses(asset_id: str, db: Session = Depends(get_db)):
    return (
        db.query(VideoAnalysis)
        .filter(VideoAnalysis.asset_id == asset_id)
        .order_by(VideoAnalysis.analysis_version.desc())
        .all()
    )


@router.post("/assets/{asset_id}/edit", response_model=VideoVersionOut)
def edit_video(asset_id: str, req: VideoEditRequest, db: Session = Depends(get_db)):
    asset = db.get(MediaAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Media asset not found")
    try:
        return VideoEditorService(db).create_edited_version(asset, req)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/assets/{asset_id}/versions", response_model=list[VideoVersionOut])
def list_video_versions(asset_id: str, db: Session = Depends(get_db)):
    return (
        db.query(VideoVersion)
        .filter(VideoVersion.asset_id == asset_id)
        .order_by(VideoVersion.version_number.desc())
        .all()
    )


@router.get("/versions", response_model=list[VideoVersionOut])
def list_all_versions(db: Session = Depends(get_db)):
    return db.query(VideoVersion).order_by(VideoVersion.created_at.desc()).all()


@router.patch("/versions/{version_id}/approval", response_model=VideoVersionOut)
def set_version_approval(version_id: str, req: VersionApprovalRequest, db: Session = Depends(get_db)):
    ver = db.get(VideoVersion, version_id)
    if not ver:
        raise HTTPException(status_code=404, detail="Video version not found")
    ver.approval_status = req.approval_status
    db.commit()
    db.refresh(ver)
    log_activity(db, "video_editor", f"Version {ver.version_label} marked '{req.approval_status}'", level="audit")
    return ver


@router.post("/assets/{asset_id}/thumbnail")
def regenerate_thumbnail(asset_id: str, headline: str | None = None, db: Session = Depends(get_db)):
    asset = db.get(MediaAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    brand = db.query(BrandingProfile).filter(BrandingProfile.is_active.is_(True)).first()
    path = VideoEditorService(db).generate_thumbnail(asset, headline=headline, brand=brand)
    url = StorageService().public_url_for(path)
    return {"thumbnail_path": str(path), "thumbnail_url": url}


@router.get("/assets/{asset_id}/media")
def stream_original_asset(asset_id: str, db: Session = Depends(get_db)):
    asset = db.get(MediaAsset, asset_id)
    if not asset or not asset.local_path:
        raise HTTPException(status_code=404, detail="Media file not available")
    p = Path(asset.local_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Media file missing on disk")
    return FileResponse(p)


@router.get("/versions/{version_id}/subtitles")
def download_version_subtitles(version_id: str, db: Session = Depends(get_db)):
    ver = db.get(VideoVersion, version_id)
    if not ver or not ver.subtitles_path:
        raise HTTPException(status_code=404, detail="Subtitles not available")
    p = Path(ver.subtitles_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Subtitle file missing")
    return FileResponse(p, media_type="text/plain", filename=p.name)


@router.get("/assets/{asset_id}/comparison")
def compare_video_versions(asset_id: str, db: Session = Depends(get_db)):
    """Returns 3-way comparison: Original Video vs Previous Edit vs New AI Edit."""
    asset = db.get(MediaAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Media asset not found")
    versions = (
        db.query(VideoVersion)
        .filter(VideoVersion.asset_id == asset_id)
        .order_by(VideoVersion.version_number.desc())
        .all()
    )
    new_edit = versions[0] if len(versions) >= 1 else None
    prev_edit = versions[1] if len(versions) >= 2 else None
    return {
        "asset": {
            "id": asset.id,
            "original_name": asset.original_name,
            "duration_sec": asset.duration_sec,
            "width": asset.width,
            "height": asset.height,
            "quality_score": asset.quality_score,
            "media_url": f"/api/videos/assets/{asset.id}/media",
        },
        "previous_edit": VideoVersionOut.model_validate(prev_edit) if prev_edit else None,
        "new_edit": VideoVersionOut.model_validate(new_edit) if new_edit else None,
        "total_versions": len(versions),
    }

