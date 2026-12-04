from __future__ import annotations

from datetime import datetime, timezone
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..database import SessionLocal
from ..models import (
    AutomationPolicy,
    AutomationRun,
    DriveSource,
    MediaAsset,
    OAuthConnection,
    VideoAnalysis,
    VideoVersion,
)
from ..schemas import SeoGenerateRequest, ThumbnailStudioRequest, VideoEditRequest
from .analytics_service import AnalyticsService
from .drive_service import DriveScannerService
from .selector_service import SelectorService
from .seo_service import SeoService
from .video_analyzer import VideoAnalyzerService
from .video_editor import VideoEditorService
from .visual_studio_service import VisualStudioService
from .youtube_service import YouTubeService


class AutomationSchedulerService:
    """Runs the 15-step daily/weekly multilingual automation pipeline with pause, resume, stop, and approval controls."""

    def __init__(self) -> None:
        self.scheduler = BackgroundScheduler(timezone="UTC")
        self._started = False
        self._stop_requested = False

    def start(self) -> None:
        if not self._started:
            self.scheduler.start()
            self._started = True
            self.sync_schedule_from_db()

    def shutdown(self) -> None:
        if self._started:
            self.scheduler.shutdown(wait=False)
            self._started = False

    def request_stop(self) -> None:
        self._stop_requested = True

    def sync_schedule_from_db(self) -> None:
        db = SessionLocal()
        try:
            policy = db.query(AutomationPolicy).first()
            if not policy:
                policy = AutomationPolicy(name="Default Channel Policy", enabled=False, mode="approval_required")
                db.add(policy)
                db.commit()
                db.refresh(policy)

            if self.scheduler.get_job("tubepilot_cycle"):
                self.scheduler.remove_job("tubepilot_cycle")

            if policy.enabled and policy.schedule_cadence in {"daily", "weekly"}:
                if policy.schedule_cadence == "daily":
                    self.scheduler.add_job(
                        self._scheduled_tick,
                        "interval",
                        hours=24,
                        id="tubepilot_cycle",
                        replace_existing=True,
                    )
                elif policy.schedule_cadence == "weekly":
                    self.scheduler.add_job(
                        self._scheduled_tick,
                        "interval",
                        days=7,
                        id="tubepilot_cycle",
                        replace_existing=True,
                    )
        finally:
            db.close()

    def _scheduled_tick(self) -> None:
        db = SessionLocal()
        try:
            policy = db.query(AutomationPolicy).first()
            if policy and policy.enabled:
                self.run_pipeline(db, trigger_type="scheduled")
        finally:
            db.close()

    def run_pipeline(self, db: Session, trigger_type: str = "manual") -> AutomationRun:
        self._stop_requested = False
        policy = db.query(AutomationPolicy).first()
        if not policy:
            policy = AutomationPolicy(name="Default Channel Policy", enabled=False, mode="approval_required")
            db.add(policy)
            db.commit()
            db.refresh(policy)

        langs = list(policy.preferred_languages or ["en"])
        primary_lang = langs[0] if langs else "en"

        run = AutomationRun(
            policy_id=policy.id,
            trigger_type=trigger_type,
            status="running",
            current_step="1. Scan Google Drive",
            steps_log=[],
        )
        db.add(run)
        db.commit()
        db.refresh(run)

        def record_step(step_name: str, detail: str, status: str = "ok") -> None:
            if self._stop_requested:
                raise InterruptedError("Automation stopped by user")
            logs = list(run.steps_log or [])
            logs.append({
                "step": step_name,
                "status": status,
                "detail": detail,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            run.steps_log = logs
            run.current_step = step_name
            db.commit()

        try:
            # 1 & 2. Scan Google Drive & detect new videos
            scanner = DriveScannerService(db)
            sources = db.query(DriveSource).filter(DriveSource.auto_scan_enabled.is_(True)).all()
            total_new = 0
            for src in sources:
                res = scanner.scan_source(src)
                total_new += res.get("discovered", 0)
            run.new_files_found = total_new
            record_step("1. Scan Google Drive", f"Scanned {len(sources)} connected source(s)")
            record_step("2. Detect new videos", f"Discovered {total_new} new file(s)")

            # 3. Analyze content
            analyzer = VideoAnalyzerService(db)
            unanalyzed = (
                db.query(MediaAsset)
                .filter(MediaAsset.media_type == "video", MediaAsset.is_duplicate.is_(False), MediaAsset.status == "discovered")
                .all()
            )
            for v in unanalyzed:
                analyzer.analyze_asset(v)
            record_step("3. Analyze content", f"Analyzed {len(unanalyzed)} unanalyzed video(s)")

            # 4. Select the best video
            selector = SelectorService(db)
            candidates = selector.rank_candidates(run_id=run.id)
            best = next((c for c in candidates if c.decision == "selected"), None)
            if not best:
                run.status = "completed"
                run.completed_at = datetime.now(timezone.utc)
                record_step("4. Select best video", "No eligible video outside publishing cooldown", status="skipped")
                return run

            asset = db.get(MediaAsset, best.asset_id)
            run.selected_asset_id = asset.id
            record_step("4. Select best video", f"Selected '{asset.original_name}' (score {best.total_score}/100)")

            # 5 & 6. Check editing quality & re-edit if measurable improvement exists
            latest_ver = (
                db.query(VideoVersion)
                .filter(VideoVersion.asset_id == asset.id)
                .order_by(VideoVersion.version_number.desc())
                .first()
            )
            record_step("5. Check editing quality", best.reedit_reason or "Quality verified")

            if best.needs_reedit or not latest_ver:
                editor = VideoEditorService(db)
                latest_ver = editor.create_edited_version(
                    asset,
                    VideoEditRequest(
                        editing_style=policy.preferred_editing_style,
                        aspect_ratio="16:9",
                        trim_silences=True,
                        enhance_audio=True,
                        color_correct=True,
                        add_intro_outro=True,
                        generate_subtitles=True,
                        generate_thumbnail=True,
                    ),
                    created_by_automation=True,
                )
                record_step("6. Re-edit if necessary", f"Rendered {latest_ver.version_label} ({latest_ver.duration_sec}s)")
            else:
                record_step("6. Re-edit if necessary", f"Skipped redundant re-edit; keeping {latest_ver.version_label}", status="skipped")
            run.created_version_id = latest_ver.id

            # 7. Generate thumbnail variations
            thumbs = VisualStudioService(db).generate_thumbnails(
                ThumbnailStudioRequest(
                    asset_id=asset.id,
                    topic=asset.topic_summary or asset.original_name,
                    headline_text=(asset.suggested_name or asset.original_name).rsplit(".", 1)[0].replace("-", " ").upper()[:32],
                    language=primary_lang,
                    variations=2,
                )
            )
            record_step("7. Generate thumbnail", f"Generated {len(thumbs)} thumbnail variation(s) ({thumbs[0].provider_used})")

            # 8, 9, 10, 11. Generate multilingual title, description, keywords, tags & hashtags
            seo = SeoService(db).generate_seo(
                SeoGenerateRequest(
                    asset_id=asset.id,
                    version_id=latest_ver.id,
                    target_language=primary_lang,
                    languages=langs,
                )
            )
            record_step("8. Generate multilingual title", f"Title ({langs}): '{seo.title}'")
            record_step("9. Generate description", f"Generated long & short descriptions with {len(seo.chapters)} chapters")
            record_step("10. Generate keywords & tags", f"{len(seo.primary_keywords)} primary, {len(seo.long_tail_keywords)} long-tail, {len(seo.tags)} tags")
            record_step("11. Generate hashtags", ", ".join(seo.hashtags))

            # 12 & 13. Prepare YouTube upload & publish according to user authorization
            latest_analysis = (
                db.query(VideoAnalysis)
                .filter(VideoAnalysis.asset_id == asset.id)
                .order_by(VideoAnalysis.analysis_version.desc())
                .first()
            )
            risk = latest_analysis.copyright_risk_level if latest_analysis else "unknown"

            yt_svc = YouTubeService(db)
            conn = db.query(OAuthConnection).filter(OAuthConnection.status == "connected").first()
            can_auto_publish = (
                policy.mode == "authorized_auto"
                and policy.enabled
                and conn is not None
                and risk == "low"
                and best.quality_score >= policy.min_quality_score
            )
            job = yt_svc.create_upload_job(
                asset=asset,
                version=latest_ver,
                seo=seo,
                visibility=policy.default_visibility,
                authorize_immediately=can_auto_publish,
                authorized_by="authorized_automation_policy" if can_auto_publish else None,
            )
            run.upload_job_id = job.id
            record_step("12. Prepare YouTube upload", f"Prepared upload job {job.id[:8]} (visibility={job.visibility})")

            if can_auto_publish:
                job = yt_svc.execute_upload(job, cooldown_days=policy.cooldown_days)
                record_step("13. Publish per authorization", f"Upload status={job.status} ({job.youtube_url or job.error_message})")
                run.status = "completed" if job.status in {"published", "scheduled"} else "failed"
                if job.status == "failed":
                    run.error_message = job.error_message
            else:
                best.decision = "awaiting_approval"
                record_step(
                    "13. Publish per authorization",
                    f"Paused at awaiting_approval (policy={policy.mode}, oauth_connected={conn is not None}, risk={risk})",
                )
                run.status = "awaiting_approval"

            # 14 & 15. Monitor performance & learn from analytics
            analytics_svc = AnalyticsService(db)
            sync_info = analytics_svc.sync_youtube_analytics()
            record_step("14. Monitor performance", f"Analytics mode: {sync_info.get('source_mode')} (synced={sync_info.get('synced')})")
            insights = analytics_svc.generate_learning_insights()
            record_step("15. Learn from analytics", f"Evaluated {len(insights)} learning insight(s)")

            run.completed_at = datetime.now(timezone.utc)
            db.commit()
            log_activity(db, "automation", f"15-step automation run {run.id[:8]} finished: {run.status}", details={"run_id": run.id})
            return run

        except InterruptedError as exc:
            run.status = "stopped"
            run.error_message = str(exc)
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
            return run
        except Exception as exc:
            run.status = "failed"
            run.error_message = str(exc)
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
            log_activity(db, "automation", f"Automation run failed: {exc}", level="error", details={"run_id": run.id})
            return run


scheduler_service = AutomationSchedulerService()
