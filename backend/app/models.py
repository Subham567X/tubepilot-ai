from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

JSONVariant = JSON().with_variant(JSONB, "postgresql")


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class OAuthConnection(Base):
    __tablename__ = "oauth_connections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)  # google_drive | youtube | google_combined
    account_email: Mapped[str | None] = mapped_column(String(255))
    account_name: Mapped[str | None] = mapped_column(String(255))
    channel_id: Mapped[str | None] = mapped_column(String(128))
    channel_title: Mapped[str | None] = mapped_column(String(255))
    scopes: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    encrypted_access_token: Mapped[str] = mapped_column(Text, nullable=False)
    encrypted_refresh_token: Mapped[str | None] = mapped_column(Text)
    token_expiry: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), default="connected")
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class DriveSource(Base):
    __tablename__ = "drive_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)  # google_drive | local_folder | uploaded_archive
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    root_ref: Mapped[str] = mapped_column(Text, nullable=False)
    oauth_connection_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("oauth_connections.id", ondelete="SET NULL"))
    auto_scan_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    last_scanned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    folder_structure_suggestion: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    assets: Mapped[list[MediaAsset]] = relationship(back_populates="source", cascade="all, delete-orphan")


class MediaAsset(Base):
    __tablename__ = "media_assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("drive_sources.id", ondelete="CASCADE"), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(255))
    parent_folder: Mapped[str] = mapped_column(Text, default="/")
    archive_path: Mapped[str | None] = mapped_column(Text)
    original_name: Mapped[str] = mapped_column(String(512), nullable=False)
    suggested_name: Mapped[str | None] = mapped_column(String(512))
    suggested_folder: Mapped[str | None] = mapped_column(Text)
    media_type: Mapped[str] = mapped_column(String(32), nullable=False)  # video | image | audio | document | archive | other
    mime_type: Mapped[str | None] = mapped_column(String(128))
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    sha256_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    duplicate_of_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("media_assets.id", ondelete="SET NULL"))
    local_path: Mapped[str | None] = mapped_column(Text)
    duration_sec: Mapped[float | None] = mapped_column(Float)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    fps: Mapped[float | None] = mapped_column(Float)
    video_codec: Mapped[str | None] = mapped_column(String(64))
    audio_codec: Mapped[str | None] = mapped_column(String(64))
    bitrate_kbps: Mapped[int | None] = mapped_column(Integer)
    sample_rate: Mapped[int | None] = mapped_column(Integer)
    language: Mapped[str | None] = mapped_column(String(32))
    topic_summary: Mapped[str | None] = mapped_column(Text)
    quality_score: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(32), default="discovered")
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    source: Mapped[DriveSource] = relationship(back_populates="assets")
    analyses: Mapped[list[VideoAnalysis]] = relationship(back_populates="asset", cascade="all, delete-orphan")
    versions: Mapped[list[VideoVersion]] = relationship(back_populates="asset", cascade="all, delete-orphan")


class VideoAnalysis(Base):
    __tablename__ = "video_analyses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False)
    analysis_version: Mapped[int] = mapped_column(Integer, default=1)
    technical_metrics: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    silence_segments: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant, default=list)
    audio_issues: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    visual_issues: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    hook_score: Mapped[float] = mapped_column(Float, default=0.0)
    pacing_score: Mapped[float] = mapped_column(Float, default=0.0)
    audio_score: Mapped[float] = mapped_column(Float, default=0.0)
    visual_score: Mapped[float] = mapped_column(Float, default=0.0)
    storytelling_score: Mapped[float] = mapped_column(Float, default=0.0)
    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    copyright_risk_level: Mapped[str] = mapped_column(String(32), default="low")
    copyright_notes: Mapped[str | None] = mapped_column(Text)
    recommendations: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant, default=list)
    ai_provider: Mapped[str] = mapped_column(String(64), default="ffprobe_heuristic")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    asset: Mapped[MediaAsset] = relationship(back_populates="analyses")


class VideoVersion(Base):
    __tablename__ = "video_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    version_label: Mapped[str] = mapped_column(String(128), nullable=False)
    editing_style: Mapped[str] = mapped_column(String(64), nullable=False)
    aspect_ratio: Mapped[str] = mapped_column(String(16), default="16:9")
    is_short: Mapped[bool] = mapped_column(Boolean, default=False)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    storage_url: Mapped[str | None] = mapped_column(Text)
    duration_sec: Mapped[float | None] = mapped_column(Float)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    lufs: Mapped[float | None] = mapped_column(Float)
    subtitles_path: Mapped[str | None] = mapped_column(Text)
    thumbnail_path: Mapped[str | None] = mapped_column(Text)
    improvements_applied: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    comparison_metrics: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    approval_status: Mapped[str] = mapped_column(String(32), default="pending_review")
    created_by_automation: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    asset: Mapped[MediaAsset] = relationship(back_populates="versions")


class BrandingProfile(Base):
    __tablename__ = "branding_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    channel_name: Mapped[str] = mapped_column(String(255), nullable=False)
    handle: Mapped[str] = mapped_column(String(128), nullable=False)
    username: Mapped[str] = mapped_column(String(128), nullable=False)
    tagline: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, nullable=False)
    about_text: Mapped[str] = mapped_column(Text, nullable=False)
    channel_intro: Mapped[str | None] = mapped_column(Text)
    target_audience_profile: Mapped[str | None] = mapped_column(Text)
    brand_voice: Mapped[str | None] = mapped_column(Text)
    brand_identity: Mapped[str | None] = mapped_column(Text)
    niche: Mapped[str] = mapped_column(String(128), nullable=False)
    languages: Mapped[list[str]] = mapped_column(JSONVariant, default=lambda: ["en"])
    localized_content: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    social_links: Mapped[dict[str, str]] = mapped_column(JSONVariant, default=dict)
    keywords: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    categories: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    color_palette: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    visual_identity: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    suggested_emails: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    email_check_results: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant, default=list)
    logo_path: Mapped[str | None] = mapped_column(Text)
    banner_path: Mapped[str | None] = mapped_column(Text)
    thumbnail_template_path: Mapped[str | None] = mapped_column(Text)
    ai_provider: Mapped[str] = mapped_column(String(64), default="local_synthesizer")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class StudioAsset(Base):
    __tablename__ = "studio_assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    asset_kind: Mapped[str] = mapped_column(String(32), nullable=False)  # thumbnail | logo | banner
    related_media_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("media_assets.id", ondelete="SET NULL"))
    language: Mapped[str] = mapped_column(String(32), default="en")
    style_preset: Mapped[str] = mapped_column(String(64), default="modern_tech")
    concept_title: Mapped[str] = mapped_column(String(255), nullable=False)
    prompt_used: Mapped[str | None] = mapped_column(Text)
    provider_used: Mapped[str] = mapped_column(String(64), default="pillow_studio_fallback")
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    storage_url: Mapped[str | None] = mapped_column(Text)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    transparent_bg: Mapped[bool] = mapped_column(Boolean, default=False)
    variant_group: Mapped[str | None] = mapped_column(String(64))
    config_json: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    is_selected: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AutomationPolicy(Base):
    __tablename__ = "automation_policies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    name: Mapped[str] = mapped_column(String(128), default="Default Channel Policy")
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mode: Mapped[str] = mapped_column(String(32), default="approval_required")  # approval_required | authorized_auto
    schedule_cadence: Mapped[str] = mapped_column(String(32), default="daily")  # daily | weekly | manual
    schedule_cron: Mapped[str] = mapped_column(String(64), default="0 9 * * *")
    default_visibility: Mapped[str] = mapped_column(String(32), default="private")
    max_uploads_per_run: Mapped[int] = mapped_column(Integer, default=1)
    cooldown_days: Mapped[int] = mapped_column(Integer, default=30)
    min_quality_score: Mapped[float] = mapped_column(Float, default=55.0)
    auto_reedit_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    preferred_editing_style: Mapped[str] = mapped_column(String(64), default="energetic_yt")
    target_niche: Mapped[str] = mapped_column(String(128), default="Technology & AI Tutorials")
    preferred_languages: Mapped[list[str]] = mapped_column(JSONVariant, default=lambda: ["en"])
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class AutomationRun(Base):
    __tablename__ = "automation_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    policy_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("automation_policies.id", ondelete="SET NULL"))
    trigger_type: Mapped[str] = mapped_column(String(32), default="manual")
    status: Mapped[str] = mapped_column(String(32), default="running")
    current_step: Mapped[str | None] = mapped_column(String(128))
    steps_log: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant, default=list)
    new_files_found: Mapped[int] = mapped_column(Integer, default=0)
    selected_asset_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("media_assets.id", ondelete="SET NULL"))
    created_version_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("video_versions.id", ondelete="SET NULL"))
    upload_job_id: Mapped[str | None] = mapped_column(String(36))
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SelectionCandidate(Base):
    __tablename__ = "selection_candidates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False)
    version_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("video_versions.id", ondelete="SET NULL"))
    run_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("automation_runs.id", ondelete="SET NULL"))
    relevance_score: Mapped[float] = mapped_column(Float, default=0.0)
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    originality_score: Mapped[float] = mapped_column(Float, default=0.0)
    freshness_score: Mapped[float] = mapped_column(Float, default=0.0)
    niche_fit_score: Mapped[float] = mapped_column(Float, default=0.0)
    total_score: Mapped[float] = mapped_column(Float, default=0.0)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    needs_reedit: Mapped[bool] = mapped_column(Boolean, default=False)
    reedit_reason: Mapped[str | None] = mapped_column(Text)
    decision: Mapped[str] = mapped_column(String(32), default="queued")
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class SeoMetadataVersion(Base):
    __tablename__ = "seo_metadata_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False)
    version_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("video_versions.id", ondelete="SET NULL"))
    seo_version: Mapped[int] = mapped_column(Integer, default=1)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    previous_title: Mapped[str | None] = mapped_column(String(255))
    title_variants: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    short_description: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    previous_description: Mapped[str | None] = mapped_column(Text)
    primary_keywords: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    secondary_keywords: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    long_tail_keywords: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    tags: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    hashtags: Mapped[list[str]] = mapped_column(JSONVariant, default=list)
    search_intent_suggestions: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant, default=list)
    trending_topic_suggestions: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant, default=list)
    chapters: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant, default=list)
    keyword_relevance_notes: Mapped[list[dict[str, Any]]] = mapped_column(JSONVariant, default=list)
    languages: Mapped[list[str]] = mapped_column(JSONVariant, default=lambda: ["en"])
    localized_seo: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    category_id: Mapped[str] = mapped_column(String(32), default="28")
    category_name: Mapped[str] = mapped_column(String(64), default="Science & Technology")
    playlist_recommendation: Mapped[str | None] = mapped_column(String(255))
    pinned_comment: Mapped[str | None] = mapped_column(Text)
    end_screen_plan: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    language: Mapped[str] = mapped_column(String(32), default="en")
    made_for_kids: Mapped[bool] = mapped_column(Boolean, default=False)
    thumbnail_path: Mapped[str | None] = mapped_column(Text)
    subtitles_path: Mapped[str | None] = mapped_column(Text)
    ai_provider: Mapped[str] = mapped_column(String(64), default="local_synthesizer")
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class UploadJob(Base):
    __tablename__ = "upload_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False)
    video_version_id: Mapped[str] = mapped_column(String(36), ForeignKey("video_versions.id", ondelete="CASCADE"), nullable=False)
    seo_version_id: Mapped[str] = mapped_column(String(36), ForeignKey("seo_metadata_versions.id", ondelete="CASCADE"), nullable=False)
    oauth_connection_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("oauth_connections.id", ondelete="SET NULL"))
    youtube_video_id: Mapped[str | None] = mapped_column(String(64))
    youtube_url: Mapped[str | None] = mapped_column(Text)
    visibility: Mapped[str] = mapped_column(String(32), default="private")
    scheduled_publish_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    playlist_id: Mapped[str | None] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(32), default="awaiting_approval")
    progress_pct: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text)
    recovery_action: Mapped[str | None] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    authorized_by: Mapped[str | None] = mapped_column(String(128))
    authorized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class PublishingHistory(Base):
    __tablename__ = "publishing_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("media_assets.id", ondelete="CASCADE"), nullable=False)
    video_version_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("video_versions.id", ondelete="SET NULL"))
    upload_job_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("upload_jobs.id", ondelete="SET NULL"))
    youtube_video_id: Mapped[str | None] = mapped_column(String(64))
    youtube_url: Mapped[str | None] = mapped_column(Text)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    cooldown_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)


class AnalyticsSnapshot(Base):
    __tablename__ = "analytics_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    upload_job_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("upload_jobs.id", ondelete="SET NULL"))
    youtube_video_id: Mapped[str] = mapped_column(String(64), nullable=False)
    snapshot_date: Mapped[date] = mapped_column(Date, default=date.today)
    views: Mapped[int] = mapped_column(Integer, default=0)
    watch_time_minutes: Mapped[float] = mapped_column(Float, default=0.0)
    avg_view_duration_sec: Mapped[float] = mapped_column(Float, default=0.0)
    retention_pct: Mapped[float] = mapped_column(Float, default=0.0)
    ctr_pct: Mapped[float] = mapped_column(Float, default=0.0)
    subscribers_gained: Mapped[int] = mapped_column(Integer, default=0)
    likes: Mapped[int] = mapped_column(Integer, default=0)
    comments: Mapped[int] = mapped_column(Integer, default=0)
    traffic_sources: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    source_mode: Mapped[str] = mapped_column(String(32), default="youtube_analytics_api")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class LearningInsight(Base):
    __tablename__ = "learning_insights"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    insight_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    finding: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    supporting_metrics: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    applied_to_policy: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    level: Mapped[str] = mapped_column(String(16), default="info")
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class UserAccount(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="owner")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_device: Mapped[str | None] = mapped_column(String(32))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class UserSyncState(Base):
    __tablename__ = "user_sync_states"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    theme: Mapped[str] = mapped_column(String(16), default="dark")
    selected_languages: Mapped[list[str]] = mapped_column(JSONVariant, default=lambda: ["en"])
    channel_settings: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    automation_preferences: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    desktop_preferences: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
    last_synced_from: Mapped[str] = mapped_column(String(32), default="web")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class AppCredential(Base):
    __tablename__ = "app_credentials"

    cred_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    encrypted_value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)
