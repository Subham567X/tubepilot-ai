from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from googleapiclient.discovery import build
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..models import (
    AnalyticsSnapshot,
    LearningInsight,
    OAuthConnection,
    PublishingHistory,
    UploadJob,
    VideoVersion,
)
from .drive_service import get_valid_google_credentials


class AnalyticsService:
    """Ingests YouTube Analytics / Data API metrics and derives continuous learning recommendations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def sync_youtube_analytics(self) -> dict[str, Any]:
        conn = (
            self.db.query(OAuthConnection)
            .filter(OAuthConnection.status == "connected")
            .order_by(OAuthConnection.updated_at.desc())
            .first()
        )
        published_jobs = self.db.query(UploadJob).filter(UploadJob.youtube_video_id.isnot(None)).all()
        if not conn or not published_jobs:
            return {
                "synced": 0,
                "source_mode": "no_connected_published_videos",
                "message": "Connect YouTube OAuth and publish at least one video to sync live YouTube Analytics.",
            }

        creds = get_valid_google_credentials(self.db, conn)
        yt_data = build("youtube", "v3", credentials=creds)
        yt_analytics = None
        if "https://www.googleapis.com/auth/yt-analytics.readonly" in (conn.scopes or []):
            yt_analytics = build("youtubeAnalytics", "v2", credentials=creds)

        synced = 0
        today = date.today()
        start_str = (today - timedelta(days=28)).isoformat()
        end_str = today.isoformat()

        for job in published_jobs:
            vid = job.youtube_video_id
            if not vid:
                continue
            stats_resp = yt_data.videos().list(part="statistics", id=vid).execute()
            items = stats_resp.get("items", [])
            stats = items[0].get("statistics", {}) if items else {}
            views = int(stats.get("viewCount", 0) or 0)
            likes = int(stats.get("likeCount", 0) or 0)
            comments = int(stats.get("commentCount", 0) or 0)

            watch_mins = 0.0
            avg_dur = 0.0
            subs_gained = 0
            retention_pct = 0.0
            ctr_pct = 0.0
            traffic_sources: dict[str, Any] = {}
            mode = "youtube_data_api"

            if yt_analytics:
                try:
                    rep = yt_analytics.reports().query(
                        ids="channel==MINE",
                        startDate=start_str,
                        endDate=end_str,
                        metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
                        filters=f"video=={vid}",
                    ).execute()
                    rows = rep.get("rows", [])
                    if rows:
                        row = rows[0]
                        views = int(row[0])
                        watch_mins = float(row[1])
                        avg_dur = float(row[2])
                        retention_pct = float(row[3])
                        subs_gained = int(row[4])
                        mode = "youtube_analytics_api"
                except Exception:
                    pass

            snap = AnalyticsSnapshot(
                upload_job_id=job.id,
                youtube_video_id=vid,
                snapshot_date=today,
                views=views,
                watch_time_minutes=watch_mins,
                avg_view_duration_sec=avg_dur,
                retention_pct=retention_pct,
                ctr_pct=ctr_pct,
                subscribers_gained=subs_gained,
                likes=likes,
                comments=comments,
                traffic_sources=traffic_sources,
                source_mode=mode,
            )
            self.db.add(snap)
            synced += 1

        self.db.commit()
        self.generate_learning_insights()
        log_activity(self.db, "analytics", f"Synced {synced} video analytics snapshot(s) from YouTube APIs.")
        return {"synced": synced, "source_mode": "youtube_api"}

    def generate_learning_insights(self) -> list[LearningInsight]:
        snapshots = self.db.query(AnalyticsSnapshot).order_by(AnalyticsSnapshot.created_at.desc()).all()
        if not snapshots:
            return []

        avg_retention = sum(s.retention_pct for s in snapshots) / len(snapshots)
        avg_ctr = sum(s.ctr_pct for s in snapshots) / len(snapshots)
        total_views = sum(s.views for s in snapshots)

        # Group by editing style when linked to UploadJob -> VideoVersion
        style_perf: dict[str, list[float]] = {}
        for s in snapshots:
            if s.upload_job_id:
                job = self.db.get(UploadJob, s.upload_job_id)
                if job:
                    ver = self.db.get(VideoVersion, job.video_version_id)
                    if ver:
                        style_perf.setdefault(ver.editing_style, []).append(s.retention_pct)

        insights: list[LearningInsight] = []
        if style_perf:
            best_style, vals = max(style_perf.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))
            best_ret = sum(vals) / len(vals)
            insights.append(LearningInsight(
                insight_type="editing_style",
                title=f"Top performing editing style: {best_style}",
                finding=f"Videos edited with '{best_style}' averaged {best_ret:.1f}% audience retention across {len(vals)} snapshot(s).",
                recommendation=f"Prefer '{best_style}' as the default policy editing preset (note: historical correlation does not guarantee future views).",
                confidence=min(0.9, 0.45 + 0.1 * len(vals)),
                supporting_metrics={"style": best_style, "avg_retention_pct": round(best_ret, 1), "samples": len(vals)},
            ))

        if avg_ctr > 0 and avg_ctr < 5.0:
            insights.append(LearningInsight(
                insight_type="ctr_title",
                title="Thumbnail & title CTR optimization opportunity",
                finding=f"Average CTR across tracked snapshots is {avg_ctr:.1f}% (below 5% benchmark).",
                recommendation="Test higher-contrast 2-3 word thumbnail hooks and shorter front-loaded SEO titles.",
                confidence=0.7,
                supporting_metrics={"avg_ctr_pct": round(avg_ctr, 2), "total_views": total_views},
            ))

        if avg_retention > 0 and avg_retention < 45.0:
            insights.append(LearningInsight(
                insight_type="hook_retention",
                title="Opening hook & pacing adjustment advised",
                finding=f"Average retention is {avg_retention:.1f}% across {len(snapshots)} snapshot(s).",
                recommendation="Enable aggressive silence trimming and limit intro banners to <=2.5s to reduce early drop-off.",
                confidence=0.75,
                supporting_metrics={"avg_retention_pct": round(avg_retention, 1)},
            ))

        for ins in insights:
            self.db.add(ins)
        self.db.commit()
        for ins in insights:
            self.db.refresh(ins)
        return insights
