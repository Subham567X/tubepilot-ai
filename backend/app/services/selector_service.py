from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..models import (
    AnalyticsSnapshot,
    AutomationPolicy,
    BrandingProfile,
    MediaAsset,
    PublishingHistory,
    SelectionCandidate,
    VideoAnalysis,
    VideoVersion,
)


class SelectorService:
    """Ranks library videos for publishing, enforces cooldown history, and detects re-edit opportunities."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def rank_candidates(self, run_id: str | None = None) -> list[SelectionCandidate]:
        policy = self.db.query(AutomationPolicy).first()
        niche = (policy.target_niche if policy else None) or "Technology & AI Tutorials"
        brand = self.db.query(BrandingProfile).filter(BrandingProfile.is_active.is_(True)).first()
        if brand:
            niche = brand.niche

        niche_tokens = {w.lower() for w in niche.replace("&", " ").split() if len(w) > 2}
        videos = (
            self.db.query(MediaAsset)
            .filter(MediaAsset.media_type == "video", MediaAsset.is_duplicate.is_(False))
            .all()
        )
        now = datetime.now(timezone.utc)
        created_candidates: list[SelectionCandidate] = []

        for asset in videos:
            latest_analysis = (
                self.db.query(VideoAnalysis)
                .filter(VideoAnalysis.asset_id == asset.id)
                .order_by(VideoAnalysis.analysis_version.desc())
                .first()
            )
            latest_version = (
                self.db.query(VideoVersion)
                .filter(VideoVersion.asset_id == asset.id)
                .order_by(VideoVersion.version_number.desc())
                .first()
            )
            latest_pub = (
                self.db.query(PublishingHistory)
                .filter(PublishingHistory.asset_id == asset.id)
                .order_by(PublishingHistory.published_at.desc())
                .first()
            )

            # Check publishing cooldown
            in_cooldown = False
            if latest_pub and latest_pub.cooldown_until:
                cd = latest_pub.cooldown_until
                if cd.tzinfo is None:
                    cd = cd.replace(tzinfo=timezone.utc)
                in_cooldown = cd > now

            quality = float(latest_analysis.overall_score if latest_analysis else (asset.quality_score or 55.0))
            originality = 95.0 if not asset.is_duplicate else 10.0

            # Niche fit based on filename/topic overlap
            text_tokens = set(f"{asset.original_name} {asset.topic_summary or ''}".lower().replace("-", " ").replace("_", " ").split())
            overlap = len(niche_tokens & text_tokens)
            niche_fit = min(98.0, 62.0 + overlap * 12.0)

            discovered = asset.discovered_at
            if discovered.tzinfo is None:
                discovered = discovered.replace(tzinfo=timezone.utc)
            age_days = max(0.0, (now - discovered).total_seconds() / 86400.0)
            freshness = max(35.0, 100.0 - age_days * 2.0)
            relevance = round((niche_fit * 0.6 + freshness * 0.4), 1)

            total = round(
                quality * 0.35 + relevance * 0.25 + originality * 0.20 + freshness * 0.10 + niche_fit * 0.10,
                1,
            )
            if in_cooldown:
                total = round(total * 0.25, 1)

            needs_reedit, reedit_reason = self._evaluate_reedit_need(asset, latest_analysis, latest_version)

            decision = "skipped_cooldown" if in_cooldown else "queued"
            rationale = (
                f"Skipped: published recently (cooldown active until {latest_pub.cooldown_until.date()})."
                if in_cooldown
                else f"Quality {quality:.0f}, Niche fit {niche_fit:.0f}, Freshness {freshness:.0f}."
                + (f" Re-edit flagged: {reedit_reason}" if needs_reedit else " Ready for packaging.")
            )

            cand = SelectionCandidate(
                asset_id=asset.id,
                version_id=latest_version.id if latest_version else None,
                run_id=run_id,
                relevance_score=relevance,
                quality_score=round(quality, 1),
                originality_score=originality,
                freshness_score=round(freshness, 1),
                niche_fit_score=round(niche_fit, 1),
                total_score=total,
                rationale=rationale,
                needs_reedit=needs_reedit,
                reedit_reason=reedit_reason,
                decision=decision,
            )
            self.db.add(cand)
            created_candidates.append(cand)

        created_candidates.sort(key=lambda c: c.total_score, reverse=True)
        if created_candidates and created_candidates[0].decision == "queued":
            created_candidates[0].decision = "selected"
            created_candidates[0].decided_at = now

        self.db.commit()
        for c in created_candidates:
            self.db.refresh(c)

        log_activity(
            self.db,
            "video_selector",
            f"Ranked {len(created_candidates)} candidate video(s); top score="
            f"{created_candidates[0].total_score if created_candidates else 0}",
            details={"count": len(created_candidates)},
        )
        return created_candidates

    def _evaluate_reedit_need(
        self,
        asset: MediaAsset,
        analysis: VideoAnalysis | None,
        version: VideoVersion | None,
    ) -> tuple[bool, str | None]:
        if not version:
            return True, "No edited master exists yet; initial enhancement recommended."

        reasons: list[str] = []
        if not version.subtitles_path:
            reasons.append("Missing synchronized .srt subtitles")
        if not version.thumbnail_path:
            reasons.append("Missing branded thumbnail")
        if analysis:
            silence_ratio = float((analysis.technical_metrics or {}).get("silence_ratio") or 0.0)
            if analysis.hook_score < 72 and version.version_number < 2:
                reasons.append(f"Measurable weak opening hook ({analysis.hook_score}/100 < 72)")
            if silence_ratio > 0.10 and version.version_number < 2:
                reasons.append(f"High pause ratio ({silence_ratio*100:.0f}% > 10%)")
            if analysis.audio_score < 72 and version.lufs is None:
                reasons.append("Audio lacks -14 LUFS loudness normalization")

        # Check analytics retention/CTR if video was published
        snap = (
            self.db.query(AnalyticsSnapshot)
            .join(PublishingHistory, PublishingHistory.youtube_video_id == AnalyticsSnapshot.youtube_video_id)
            .filter(PublishingHistory.asset_id == asset.id)
            .order_by(AnalyticsSnapshot.snapshot_date.desc())
            .first()
        )
        if snap:
            if snap.retention_pct < 40.0:
                reasons.append(f"Historical retention is {snap.retention_pct:.1f}% (<40%); tighten hook & pacing")
            if snap.ctr_pct < 4.0:
                reasons.append(f"Historical CTR is {snap.ctr_pct:.1f}% (<4%); refresh thumbnail & title")

        if reasons:
            return True, "; ".join(reasons)
        return False, "Existing edit meets quality, audio (-14 LUFS), and caption benchmarks; skipping redundant re-edit."
