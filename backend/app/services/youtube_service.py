from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..models import (
    MediaAsset,
    OAuthConnection,
    PublishingHistory,
    SeoMetadataVersion,
    UploadJob,
    VideoVersion,
)
from .drive_service import get_valid_google_credentials


class YouTubeService:
    """Official YouTube Data API v3 upload, thumbnail, caption, and recovery service."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_upload_job(
        self,
        asset: MediaAsset,
        version: VideoVersion,
        seo: SeoMetadataVersion,
        visibility: str = "private",
        scheduled_publish_at: datetime | None = None,
        playlist_id: str | None = None,
        authorize_immediately: bool = False,
        authorized_by: str | None = None,
    ) -> UploadJob:
        conn = (
            self.db.query(OAuthConnection)
            .filter(OAuthConnection.status == "connected")
            .order_by(OAuthConnection.updated_at.desc())
            .first()
        )
        job = UploadJob(
            asset_id=asset.id,
            video_version_id=version.id,
            seo_version_id=seo.id,
            oauth_connection_id=conn.id if conn else None,
            visibility=visibility,
            scheduled_publish_at=scheduled_publish_at,
            playlist_id=playlist_id,
            status="scheduled" if (authorize_immediately and scheduled_publish_at) else ("awaiting_approval" if not authorize_immediately else "draft"),
            authorized_by=authorized_by if authorize_immediately else None,
            authorized_at=datetime.now(timezone.utc) if authorize_immediately else None,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        log_activity(
            self.db,
            "youtube_upload",
            f"Prepared upload job for '{seo.title}' (status={job.status}, visibility={visibility})",
            details={"upload_job_id": job.id, "asset_id": asset.id},
        )
        return job

    def execute_upload(self, job: UploadJob, cooldown_days: int = 30) -> UploadJob:
        if not job.authorized_by or not job.authorized_at:
            raise PermissionError("Upload blocked: explicit user authorization is required before publishing to YouTube.")

        conn = self.db.get(OAuthConnection, job.oauth_connection_id) if job.oauth_connection_id else None
        if not conn or conn.status != "connected":
            job.status = "failed"
            job.error_message = "No active Google/YouTube OAuth connection found."
            job.recovery_action = "Connect a YouTube channel via Google OAuth 2.0 in Settings, then click Retry Upload."
            self.db.commit()
            log_activity(self.db, "youtube_upload", job.error_message, level="error", details={"upload_job_id": job.id})
            return job

        if "https://www.googleapis.com/auth/youtube.upload" not in (conn.scopes or []):
            job.status = "failed"
            job.error_message = "Connected OAuth token lacks youtube.upload scope."
            job.recovery_action = "Re-authorize Google OAuth and grant YouTube upload permission."
            self.db.commit()
            return job

        version = self.db.get(VideoVersion, job.video_version_id)
        seo = self.db.get(SeoMetadataVersion, job.seo_version_id)
        asset = self.db.get(MediaAsset, job.asset_id)
        if not version or not seo or not asset or not Path(version.file_path).exists():
            job.status = "failed"
            job.error_message = "Edited video file or SEO metadata record is missing."
            job.recovery_action = "Re-render the edited video version in Video Studio and retry."
            self.db.commit()
            return job

        try:
            job.status = "uploading"
            job.progress_pct = 10
            self.db.commit()

            creds = get_valid_google_credentials(self.db, conn)
            youtube = build("youtube", "v3", credentials=creds)

            desc_with_tags = seo.description
            if seo.hashtags:
                desc_with_tags = f"{desc_with_tags}\n\n{' '.join(seo.hashtags[:5])}"

            privacy_status = job.visibility
            status_body: dict[str, Any] = {
                "privacyStatus": "private" if job.scheduled_publish_at else privacy_status,
                "selfDeclaredMadeForKids": seo.made_for_kids,
            }
            if job.scheduled_publish_at:
                status_body["publishAt"] = job.scheduled_publish_at.astimezone(timezone.utc).isoformat()

            body = {
                "snippet": {
                    "title": seo.title[:100],
                    "description": desc_with_tags[:5000],
                    "tags": seo.tags[:30],
                    "categoryId": seo.category_id or "28",
                    "defaultLanguage": seo.language or "en",
                },
                "status": status_body,
            }

            media = MediaFileUpload(version.file_path, chunksize=4 * 1024 * 1024, resumable=True)
            request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    job.progress_pct = min(85, max(15, int(status.progress() * 80)))
                    self.db.commit()

            video_id = response["id"]
            job.youtube_video_id = video_id
            job.youtube_url = f"https://www.youtube.com/watch?v={video_id}"
            job.progress_pct = 90
            self.db.commit()

            # Upload thumbnail if available
            thumb_file = seo.thumbnail_path or version.thumbnail_path
            if thumb_file and Path(thumb_file).exists():
                youtube.thumbnails().set(
                    videoId=video_id,
                    media_body=MediaFileUpload(thumb_file),
                ).execute()

            # Upload captions if available
            sub_file = seo.subtitles_path or version.subtitles_path
            if sub_file and Path(sub_file).exists():
                youtube.captions().insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "videoId": video_id,
                            "language": seo.language or "en",
                            "name": "English (TubePilot AI)",
                            "isDraft": False,
                        }
                    },
                    media_body=MediaFileUpload(sub_file),
                ).execute()

            # Add to playlist if specified
            if job.playlist_id:
                youtube.playlistItems().insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "playlistId": job.playlist_id,
                            "resourceId": {"kind": "youtube#video", "videoId": video_id},
                        }
                    },
                ).execute()

            now = datetime.now(timezone.utc)
            job.status = "scheduled" if job.scheduled_publish_at else "published"
            job.progress_pct = 100
            job.published_at = now
            job.error_message = None
            job.recovery_action = None
            asset.status = "published"
            version.approval_status = "approved"

            history = PublishingHistory(
                asset_id=asset.id,
                video_version_id=version.id,
                upload_job_id=job.id,
                youtube_video_id=video_id,
                youtube_url=job.youtube_url,
                title=seo.title,
                published_at=now,
                cooldown_until=now + timedelta(days=cooldown_days),
                notes=f"Uploaded via YouTube Data API v3 ({job.visibility})",
            )
            self.db.add(history)
            self.db.commit()
            self.db.refresh(job)

            log_activity(
                self.db,
                "youtube_upload",
                f"Published '{seo.title}' to YouTube ({job.youtube_url})",
                level="audit",
                details={"upload_job_id": job.id, "youtube_video_id": video_id},
            )
            return job
        except HttpError as exc:
            job.status = "failed"
            job.retry_count += 1
            job.error_message = f"YouTube API HttpError ({exc.status_code}): {exc.reason}"
            if exc.status_code == 403 and "quota" in str(exc).lower():
                job.recovery_action = "YouTube Data API daily quota exceeded. Retry after quota reset (midnight PT) or request higher quota."
            elif exc.status_code == 401:
                job.recovery_action = "OAuth token expired or revoked. Reconnect YouTube OAuth and click Retry."
            else:
                job.recovery_action = "Review video metadata/channel verification status and retry upload."
            self.db.commit()
            log_activity(self.db, "youtube_upload", job.error_message, level="error", details={"upload_job_id": job.id})
            return job
        except Exception as exc:
            job.status = "failed"
            job.retry_count += 1
            job.error_message = str(exc)
            job.recovery_action = "Verify network connectivity and YouTube channel upload eligibility, then retry."
            self.db.commit()
            log_activity(self.db, "youtube_upload", f"Upload failed: {exc}", level="error", details={"upload_job_id": job.id})
            return job
