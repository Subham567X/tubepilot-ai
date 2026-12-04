from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..database import get_db
from ..models import MediaAsset, PublishingHistory, SeoMetadataVersion, UploadJob, VideoVersion
from ..schemas import PublishingHistoryOut, UploadAuthorizeRequest, UploadJobCreate, UploadJobOut
from ..services.youtube_service import YouTubeService

router = APIRouter(prefix="/api/youtube", tags=["youtube"])


@router.get("/uploads", response_model=list[UploadJobOut])
def list_uploads(db: Session = Depends(get_db)):
    return db.query(UploadJob).order_by(UploadJob.created_at.desc()).all()


@router.post("/uploads", response_model=UploadJobOut)
def create_upload(req: UploadJobCreate, db: Session = Depends(get_db)):
    asset = db.get(MediaAsset, req.asset_id)
    version = db.get(VideoVersion, req.video_version_id)
    seo = db.get(SeoMetadataVersion, req.seo_version_id)
    if not asset or not version or not seo:
        raise HTTPException(status_code=404, detail="Asset, VideoVersion, or SeoMetadataVersion not found")

    svc = YouTubeService(db)
    job = svc.create_upload_job(
        asset=asset,
        version=version,
        seo=seo,
        visibility=req.visibility,
        scheduled_publish_at=req.scheduled_publish_at,
        playlist_id=req.playlist_id,
        authorize_immediately=req.authorize_immediately,
        authorized_by=req.authorized_by,
    )
    if req.authorize_immediately and not req.scheduled_publish_at:
        job = svc.execute_upload(job)
    return job


@router.post("/uploads/{job_id}/authorize", response_model=UploadJobOut)
def authorize_upload(job_id: str, req: UploadAuthorizeRequest, db: Session = Depends(get_db)):
    job = db.get(UploadJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Upload job not found")
    if req.visibility:
        job.visibility = req.visibility
    if req.scheduled_publish_at is not None:
        job.scheduled_publish_at = req.scheduled_publish_at
    job.authorized_by = req.authorized_by
    job.authorized_at = datetime.now(timezone.utc)
    job.status = "scheduled" if job.scheduled_publish_at else "draft"
    db.commit()

    log_activity(db, "youtube_upload", f"Authorized upload job {job.id[:8]} by '{req.authorized_by}'", level="audit")
    if req.execute_now:
        job = YouTubeService(db).execute_upload(job)
    return job


@router.post("/uploads/{job_id}/retry", response_model=UploadJobOut)
def retry_upload(job_id: str, db: Session = Depends(get_db)):
    job = db.get(UploadJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Upload job not found")
    if not job.authorized_by:
        raise HTTPException(status_code=403, detail="Cannot retry unauthorized upload job")
    return YouTubeService(db).execute_upload(job)


@router.post("/uploads/{job_id}/cancel", response_model=UploadJobOut)
def cancel_upload(job_id: str, db: Session = Depends(get_db)):
    job = db.get(UploadJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Upload job not found")
    job.status = "cancelled"
    db.commit()
    db.refresh(job)
    log_activity(db, "youtube_upload", f"Cancelled upload job {job.id[:8]}", level="audit")
    return job


@router.get("/history", response_model=list[PublishingHistoryOut])
def publishing_history(db: Session = Depends(get_db)):
    return db.query(PublishingHistory).order_by(PublishingHistory.published_at.desc()).all()
