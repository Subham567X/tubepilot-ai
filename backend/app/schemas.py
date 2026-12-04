from __future__ import annotations

from datetime import date, datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Health & Capabilities ---
class CapabilityStatus(BaseModel):
    ffmpeg_available: bool
    ffprobe_available: bool
    ffmpeg_path: str | None = None
    google_oauth_configured: bool
    ai_provider: str
    image_provider: str
    database_dialect: str
    storage_backend: str
    redis_configured: bool = False
    external_requirements: list[dict[str, Any]]


# --- Auth / OAuth ---
class OAuthConnectionOut(ORMModel):
    id: str
    provider: str
    account_email: str | None = None
    account_name: str | None = None
    channel_id: str | None = None
    channel_title: str | None = None
    scopes: list[str]
    token_expiry: datetime | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class OAuthStartResponse(BaseModel):
    authorization_url: str
    provider: str
    scopes: list[str]
    configured: bool
    note: str


# --- Drive & Archive Scanner ---
class DriveSourceCreate(BaseModel):
    source_type: str = Field(pattern="^(google_drive|local_folder|uploaded_archive)$")
    name: str
    root_ref: str
    oauth_connection_id: str | None = None
    auto_scan_enabled: bool = True


class DriveSourceOut(ORMModel):
    id: str
    source_type: str
    name: str
    root_ref: str
    oauth_connection_id: str | None = None
    auto_scan_enabled: bool
    last_scanned_at: datetime | None = None
    folder_structure_suggestion: dict[str, Any]
    created_at: datetime


class MediaAssetOut(ORMModel):
    id: str
    source_id: str
    external_id: str | None = None
    parent_folder: str
    archive_path: str | None = None
    original_name: str
    suggested_name: str | None = None
    suggested_folder: str | None = None
    media_type: str
    mime_type: str | None = None
    size_bytes: int
    sha256_hash: str | None = None
    is_duplicate: bool
    duplicate_of_id: str | None = None
    local_path: str | None = None
    duration_sec: float | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    video_codec: str | None = None
    audio_codec: str | None = None
    bitrate_kbps: int | None = None
    sample_rate: int | None = None
    language: str | None = None
    topic_summary: str | None = None
    quality_score: float | None = None
    status: str
    discovered_at: datetime
    updated_at: datetime


class RenameApplyRequest(BaseModel):
    confirm_destructive_rename: bool = False
    new_name: str | None = None


# --- Video Analysis & Editing ---
class VideoAnalysisOut(ORMModel):
    id: str
    asset_id: str
    analysis_version: int
    technical_metrics: dict[str, Any]
    silence_segments: list[dict[str, Any]]
    audio_issues: list[str]
    visual_issues: list[str]
    hook_score: float
    pacing_score: float
    audio_score: float
    visual_score: float
    storytelling_score: float
    overall_score: float
    copyright_risk_level: str
    copyright_notes: str | None = None
    recommendations: list[dict[str, Any]]
    ai_provider: str
    created_at: datetime


class VideoEditRequest(BaseModel):
    editing_style: str = Field(
        default="energetic_yt",
        pattern="^(cinematic|energetic_yt|clean_tech|podcast|shorts_viral)$",
    )
    aspect_ratio: str = Field(default="16:9", pattern="^(16:9|9:16|1:1)$")
    trim_silences: bool = True
    enhance_audio: bool = True
    color_correct: bool = True
    add_intro_outro: bool = True
    generate_subtitles: bool = True
    burn_subtitles: bool = False
    generate_thumbnail: bool = True
    make_short: bool = False
    short_start_sec: float | None = None
    short_duration_sec: float = 30.0
    intro_title: str | None = None


class VideoVersionOut(ORMModel):
    id: str
    asset_id: str
    version_number: int
    version_label: str
    editing_style: str
    aspect_ratio: str
    is_short: bool
    file_path: str
    storage_url: str | None = None
    duration_sec: float | None = None
    width: int | None = None
    height: int | None = None
    lufs: float | None = None
    subtitles_path: str | None = None
    thumbnail_path: str | None = None
    improvements_applied: list[str]
    comparison_metrics: dict[str, Any]
    approval_status: str
    created_by_automation: bool
    created_at: datetime


class VersionApprovalRequest(BaseModel):
    approval_status: str = Field(pattern="^(approved|rejected|pending_review)$")


# --- Branding ---
class BrandingGenerateRequest(BaseModel):
    niche: str = "AI, Software Engineering & Productivity"
    target_audience: str = "Developers, tech builders, and curious creators"
    tone: str = "Authoritative, modern, clear, energetic"
    preferred_keywords: list[str] = Field(default_factory=list)
    custom_domain: str | None = None
    languages: list[str] = Field(default_factory=lambda: ["en"])
    social_links: dict[str, str] = Field(default_factory=dict)


class BrandingLocalizationUpdate(BaseModel):
    channel_name: str | None = None
    tagline: str | None = None
    description: str | None = None
    about_text: str | None = None
    channel_intro: str | None = None
    keywords: list[str] | None = None
    target_audience_profile: str | None = None
    brand_voice: str | None = None
    brand_identity: str | None = None
    category: str | None = None


class BrandingProfileOut(ORMModel):
    id: str
    channel_name: str
    handle: str
    username: str
    tagline: str | None = None
    description: str
    about_text: str
    channel_intro: str | None = None
    target_audience_profile: str | None = None
    brand_voice: str | None = None
    brand_identity: str | None = None
    niche: str
    languages: list[str] = Field(default_factory=lambda: ["en"])
    localized_content: dict[str, Any] = Field(default_factory=dict)
    social_links: dict[str, str] = Field(default_factory=dict)
    keywords: list[str]
    categories: list[str]
    color_palette: dict[str, Any]
    visual_identity: dict[str, Any]
    suggested_emails: list[str]
    email_check_results: list[dict[str, Any]]
    logo_path: str | None = None
    banner_path: str | None = None
    thumbnail_template_path: str | None = None
    ai_provider: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


# --- Studio Assets (Thumbnail / Logo / Banner) ---
class StudioAssetOut(ORMModel):
    id: str
    asset_kind: str
    related_media_id: str | None = None
    language: str
    style_preset: str
    concept_title: str
    prompt_used: str | None = None
    provider_used: str
    file_path: str
    storage_url: str | None = None
    width: int
    height: int
    transparent_bg: bool
    variant_group: str | None = None
    config_json: dict[str, Any]
    is_selected: bool
    created_at: datetime


class ThumbnailStudioRequest(BaseModel):
    asset_id: str | None = None
    topic: str = "AI YouTube Automation Workflow"
    headline_text: str = "AI AUTOMATION 2026"
    sub_text: str = "STEP-BY-STEP"
    language: str = "en"
    style_preset: str = "neon_cyber"
    subject_position: str = Field(default="right", pattern="^(left|center|right)$")
    primary_color: str = "#070B19"
    accent_color: str = "#22D3EE"
    secondary_color: str = "#8B5CF6"
    background_style: str = Field(default="gradient_cyber", pattern="^(gradient_cyber|video_frame|studio_dark|warm_contrast)$")
    variations: int = Field(default=3, ge=1, le=4)
    use_external_ai: bool = False


class LogoStudioRequest(BaseModel):
    channel_name: str = "TubePilot AI"
    tagline: str = "Your Channel. Your AI. Your Growth."
    niche_style: str = Field(
        default="modern_tech",
        pattern="^(minimalist|modern_tech|gaming|educational|entertainment|business)$",
    )
    layout: str = Field(default="badge", pattern="^(badge|monogram|emblem|split)$")
    icon_symbol: str = "play_spark"
    font_style: str = "geometric_bold"
    primary_color: str = "#090D1F"
    accent_color: str = "#22D3EE"
    secondary_color: str = "#8B5CF6"
    transparent_bg: bool = True
    use_external_ai: bool = False


class BannerStudioRequest(BaseModel):
    channel_name: str = "TubePilot AI"
    tagline: str = "Your Channel. Your AI. Your Growth."
    language: str = "en"
    social_handles: dict[str, str] = Field(default_factory=lambda: {"youtube": "@tubepilotai", "x": "@tubepilotai"})
    primary_color: str = "#070B19"
    accent_color: str = "#22D3EE"
    secondary_color: str = "#8B5CF6"
    variation: str = Field(default="cyber_grid", pattern="^(cyber_grid|minimal_studio|creator_gradient)$")
    show_safe_guides: bool = False
    use_external_ai: bool = False


class EmailCheckRequest(BaseModel):
    email_candidates: list[str]


# --- Selector & Re-editing ---
class SelectionCandidateOut(ORMModel):
    id: str
    asset_id: str
    version_id: str | None = None
    run_id: str | None = None
    relevance_score: float
    quality_score: float
    originality_score: float
    freshness_score: float
    niche_fit_score: float
    total_score: float
    rationale: str
    needs_reedit: bool
    reedit_reason: str | None = None
    decision: str
    decided_at: datetime | None = None
    created_at: datetime


# --- SEO ---
class SeoGenerateRequest(BaseModel):
    asset_id: str
    version_id: str | None = None
    existing_title: str | None = None
    existing_description: str | None = None
    target_language: str = "en"
    languages: list[str] = Field(default_factory=lambda: ["en"])
    made_for_kids: bool = False


class SeoMetadataOut(ORMModel):
    id: str
    asset_id: str
    version_id: str | None = None
    seo_version: int
    title: str
    previous_title: str | None = None
    title_variants: list[str]
    short_description: str | None = None
    description: str
    previous_description: str | None = None
    primary_keywords: list[str] = Field(default_factory=list)
    secondary_keywords: list[str] = Field(default_factory=list)
    long_tail_keywords: list[str] = Field(default_factory=list)
    tags: list[str]
    hashtags: list[str]
    search_intent_suggestions: list[dict[str, Any]] = Field(default_factory=list)
    trending_topic_suggestions: list[dict[str, Any]] = Field(default_factory=list)
    chapters: list[dict[str, Any]] = Field(default_factory=list)
    keyword_relevance_notes: list[dict[str, Any]] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=lambda: ["en"])
    localized_seo: dict[str, Any] = Field(default_factory=dict)
    category_id: str
    category_name: str
    playlist_recommendation: str | None = None
    pinned_comment: str | None = None
    end_screen_plan: dict[str, Any]
    language: str
    made_for_kids: bool
    thumbnail_path: str | None = None
    subtitles_path: str | None = None
    ai_provider: str
    is_current: bool
    created_at: datetime


# --- YouTube Upload & Publishing ---
class UploadJobCreate(BaseModel):
    asset_id: str
    video_version_id: str
    seo_version_id: str
    visibility: str = Field(default="private", pattern="^(private|unlisted|public)$")
    scheduled_publish_at: datetime | None = None
    playlist_id: str | None = None
    authorize_immediately: bool = False
    authorized_by: str | None = None


class UploadJobOut(ORMModel):
    id: str
    asset_id: str
    video_version_id: str
    seo_version_id: str
    oauth_connection_id: str | None = None
    youtube_video_id: str | None = None
    youtube_url: str | None = None
    visibility: str
    scheduled_publish_at: datetime | None = None
    playlist_id: str | None = None
    status: str
    progress_pct: int
    error_message: str | None = None
    recovery_action: str | None = None
    retry_count: int
    authorized_by: str | None = None
    authorized_at: datetime | None = None
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class UploadAuthorizeRequest(BaseModel):
    authorized_by: str = "channel_owner"
    visibility: str | None = Field(default=None, pattern="^(private|unlisted|public)$")
    scheduled_publish_at: datetime | None = None
    execute_now: bool = True


class PublishingHistoryOut(ORMModel):
    id: str
    asset_id: str
    video_version_id: str | None = None
    upload_job_id: str | None = None
    youtube_video_id: str | None = None
    youtube_url: str | None = None
    title: str
    published_at: datetime
    cooldown_until: datetime | None = None
    notes: str | None = None


# --- Analytics & Learning ---
class AnalyticsSnapshotOut(ORMModel):
    id: str
    upload_job_id: str | None = None
    youtube_video_id: str
    snapshot_date: date
    views: int
    watch_time_minutes: float
    avg_view_duration_sec: float
    retention_pct: float
    ctr_pct: float
    subscribers_gained: int
    likes: int
    comments: int
    traffic_sources: dict[str, Any]
    source_mode: str
    created_at: datetime


class LearningInsightOut(ORMModel):
    id: str
    insight_type: str
    title: str
    finding: str
    recommendation: str
    confidence: float
    supporting_metrics: dict[str, Any]
    applied_to_policy: bool
    created_at: datetime


# --- Automation & Logs ---
class AutomationPolicyOut(ORMModel):
    id: str
    name: str
    enabled: bool
    mode: str
    schedule_cadence: str
    schedule_cron: str
    default_visibility: str
    max_uploads_per_run: int
    cooldown_days: int
    min_quality_score: float
    auto_reedit_enabled: bool
    preferred_editing_style: str
    target_niche: str
    preferred_languages: list[str] = Field(default_factory=lambda: ["en"])
    updated_at: datetime


class AutomationPolicyUpdate(BaseModel):
    enabled: bool | None = None
    mode: str | None = Field(default=None, pattern="^(approval_required|authorized_auto)$")
    schedule_cadence: str | None = Field(default=None, pattern="^(daily|weekly|manual)$")
    schedule_cron: str | None = None
    default_visibility: str | None = Field(default=None, pattern="^(private|unlisted|public)$")
    max_uploads_per_run: int | None = Field(default=None, ge=1, le=10)
    cooldown_days: int | None = Field(default=None, ge=0, le=365)
    min_quality_score: float | None = Field(default=None, ge=0, le=100)
    auto_reedit_enabled: bool | None = None
    preferred_editing_style: str | None = Field(
        default=None, pattern="^(cinematic|energetic_yt|clean_tech|podcast|shorts_viral)$"
    )
    target_niche: str | None = None
    preferred_languages: list[str] | None = None


class AutomationRunOut(ORMModel):
    id: str
    policy_id: str | None = None
    trigger_type: str
    status: str
    current_step: str | None = None
    steps_log: list[dict[str, Any]]
    new_files_found: int
    selected_asset_id: str | None = None
    created_version_id: str | None = None
    upload_job_id: str | None = None
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime | None = None


class ActivityLogOut(ORMModel):
    id: str
    level: str
    category: str
    message: str
    details: dict[str, Any]
    resolved: bool
    created_at: datetime


# --- Account, Sync, Assistant & Updates ---
class RegisterRequest(BaseModel):
    email: str
    full_name: str
    password: str = Field(min_length=6)
    device_type: str = Field(default="web", pattern="^(web|desktop)$")


class LoginRequest(BaseModel):
    email: str
    password: str
    device_type: str = Field(default="web", pattern="^(web|desktop)$")


class UserAccountOut(ORMModel):
    id: str
    email: str
    full_name: str
    role: str
    last_device: str | None = None
    last_login_at: datetime | None = None
    created_at: datetime


class AuthTokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserAccountOut


class SyncStateOut(ORMModel):
    id: str
    user_id: str
    theme: str
    selected_languages: list[str]
    channel_settings: dict[str, Any]
    automation_preferences: dict[str, Any]
    desktop_preferences: dict[str, Any]
    last_synced_from: str
    updated_at: datetime


class SyncStateUpdate(BaseModel):
    theme: str | None = Field(default=None, pattern="^(dark|light)$")
    selected_languages: list[str] | None = None
    channel_settings: dict[str, Any] | None = None
    automation_preferences: dict[str, Any] | None = None
    desktop_preferences: dict[str, Any] | None = None
    device_type: str = Field(default="web", pattern="^(web|desktop)$")


class AssistantChatRequest(BaseModel):
    message: str
    languages: list[str] = Field(default_factory=lambda: ["en"])


class AssistantChatResponse(BaseModel):
    reply: str
    provider: str
    suggested_page: str | None = None
    live_context: dict[str, Any]


class CredentialsUpdateRequest(BaseModel):
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str | None = None
    gemini_api_key: str | None = None
    openai_api_key: str | None = None
    hf_api_token: str | None = None


class CredentialsStatusOut(BaseModel):
    google_client_id_set: bool
    google_client_secret_set: bool
    google_client_id_preview: str | None = None
    google_redirect_uri: str
    gemini_api_key_set: bool
    openai_api_key_set: bool
    hf_api_token_set: bool

