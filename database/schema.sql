-- TubePilot AI - PostgreSQL 16 Canonical Database Schema
-- Aligns 1:1 with backend/app/models.py

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS oauth_connections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider VARCHAR(32) NOT NULL, -- 'google_drive' | 'youtube' | 'google_combined'
    account_email VARCHAR(255),
    account_name VARCHAR(255),
    channel_id VARCHAR(128),
    channel_title VARCHAR(255),
    scopes JSONB NOT NULL DEFAULT '[]'::jsonb,
    encrypted_access_token TEXT NOT NULL,
    encrypted_refresh_token TEXT,
    token_expiry TIMESTAMPTZ,
    status VARCHAR(32) NOT NULL DEFAULT 'connected', -- 'connected' | 'revoked' | 'expired' | 'error'
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_oauth_provider_status ON oauth_connections(provider, status);

CREATE TABLE IF NOT EXISTS drive_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_type VARCHAR(32) NOT NULL, -- 'google_drive' | 'local_folder' | 'uploaded_archive'
    name VARCHAR(255) NOT NULL,
    root_ref TEXT NOT NULL,
    oauth_connection_id UUID REFERENCES oauth_connections(id) ON DELETE SET NULL,
    auto_scan_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    last_scanned_at TIMESTAMPTZ,
    folder_structure_suggestion JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS media_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID NOT NULL REFERENCES drive_sources(id) ON DELETE CASCADE,
    external_id VARCHAR(255),
    parent_folder TEXT NOT NULL DEFAULT '/',
    archive_path TEXT,
    original_name VARCHAR(512) NOT NULL,
    suggested_name VARCHAR(512),
    suggested_folder TEXT,
    media_type VARCHAR(32) NOT NULL, -- 'video' | 'image' | 'audio' | 'document' | 'archive' | 'other'
    mime_type VARCHAR(128),
    size_bytes BIGINT NOT NULL DEFAULT 0,
    sha256_hash VARCHAR(64),
    is_duplicate BOOLEAN NOT NULL DEFAULT FALSE,
    duplicate_of_id UUID REFERENCES media_assets(id) ON DELETE SET NULL,
    local_path TEXT,
    duration_sec DOUBLE PRECISION,
    width INTEGER,
    height INTEGER,
    fps DOUBLE PRECISION,
    video_codec VARCHAR(64),
    audio_codec VARCHAR(64),
    bitrate_kbps INTEGER,
    sample_rate INTEGER,
    language VARCHAR(32),
    topic_summary TEXT,
    quality_score DOUBLE PRECISION,
    status VARCHAR(32) NOT NULL DEFAULT 'discovered', -- 'discovered' | 'analyzed' | 'edited' | 'published' | 'archived'
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_media_assets_source_type ON media_assets(source_id, media_type);
CREATE INDEX IF NOT EXISTS idx_media_assets_sha256 ON media_assets(sha256_hash);
CREATE INDEX IF NOT EXISTS idx_media_assets_status ON media_assets(status);

CREATE TABLE IF NOT EXISTS video_analyses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id UUID NOT NULL REFERENCES media_assets(id) ON DELETE CASCADE,
    analysis_version INTEGER NOT NULL DEFAULT 1,
    technical_metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    silence_segments JSONB NOT NULL DEFAULT '[]'::jsonb,
    audio_issues JSONB NOT NULL DEFAULT '[]'::jsonb,
    visual_issues JSONB NOT NULL DEFAULT '[]'::jsonb,
    hook_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    pacing_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    audio_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    visual_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    storytelling_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    overall_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    copyright_risk_level VARCHAR(32) NOT NULL DEFAULT 'low', -- 'low' | 'medium' | 'high' | 'unknown'
    copyright_notes TEXT,
    recommendations JSONB NOT NULL DEFAULT '[]'::jsonb,
    ai_provider VARCHAR(64) NOT NULL DEFAULT 'ffprobe_heuristic',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_video_analyses_asset ON video_analyses(asset_id, analysis_version DESC);

CREATE TABLE IF NOT EXISTS video_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id UUID NOT NULL REFERENCES media_assets(id) ON DELETE CASCADE,
    version_number INTEGER NOT NULL,
    version_label VARCHAR(128) NOT NULL,
    editing_style VARCHAR(64) NOT NULL, -- 'cinematic' | 'energetic_yt' | 'clean_tech' | 'podcast' | 'shorts_viral'
    aspect_ratio VARCHAR(16) NOT NULL DEFAULT '16:9',
    is_short BOOLEAN NOT NULL DEFAULT FALSE,
    file_path TEXT NOT NULL,
    storage_url TEXT,
    duration_sec DOUBLE PRECISION,
    width INTEGER,
    height INTEGER,
    lufs DOUBLE PRECISION,
    subtitles_path TEXT,
    thumbnail_path TEXT,
    improvements_applied JSONB NOT NULL DEFAULT '[]'::jsonb,
    comparison_metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    approval_status VARCHAR(32) NOT NULL DEFAULT 'pending_review', -- 'pending_review' | 'approved' | 'rejected' | 'superseded'
    created_by_automation BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_video_versions_asset ON video_versions(asset_id, version_number DESC);

CREATE TABLE IF NOT EXISTS branding_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    channel_name VARCHAR(255) NOT NULL,
    handle VARCHAR(128) NOT NULL,
    username VARCHAR(128) NOT NULL,
    tagline VARCHAR(255),
    description TEXT NOT NULL,
    about_text TEXT NOT NULL,
    channel_intro TEXT,
    target_audience_profile TEXT,
    brand_voice TEXT,
    brand_identity TEXT,
    niche VARCHAR(128) NOT NULL,
    languages JSONB NOT NULL DEFAULT '["en"]'::jsonb,
    localized_content JSONB NOT NULL DEFAULT '{}'::jsonb,
    social_links JSONB NOT NULL DEFAULT '{}'::jsonb,
    keywords JSONB NOT NULL DEFAULT '[]'::jsonb,
    categories JSONB NOT NULL DEFAULT '[]'::jsonb,
    color_palette JSONB NOT NULL DEFAULT '{}'::jsonb,
    visual_identity JSONB NOT NULL DEFAULT '{}'::jsonb,
    suggested_emails JSONB NOT NULL DEFAULT '[]'::jsonb,
    email_check_results JSONB NOT NULL DEFAULT '[]'::jsonb,
    logo_path TEXT,
    banner_path TEXT,
    thumbnail_template_path TEXT,
    ai_provider VARCHAR(64) NOT NULL DEFAULT 'local_synthesizer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS studio_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_kind VARCHAR(32) NOT NULL, -- 'thumbnail' | 'logo' | 'banner'
    related_media_id UUID REFERENCES media_assets(id) ON DELETE SET NULL,
    language VARCHAR(32) NOT NULL DEFAULT 'en',
    style_preset VARCHAR(64) NOT NULL DEFAULT 'modern_tech',
    concept_title VARCHAR(255) NOT NULL,
    prompt_used TEXT,
    provider_used VARCHAR(64) NOT NULL DEFAULT 'pillow_studio_fallback',
    file_path TEXT NOT NULL,
    storage_url TEXT,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    transparent_bg BOOLEAN NOT NULL DEFAULT FALSE,
    variant_group VARCHAR(64),
    config_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_selected BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_studio_assets_kind ON studio_assets(asset_kind, created_at DESC);

CREATE TABLE IF NOT EXISTS automation_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(128) NOT NULL DEFAULT 'Default Channel Policy',
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    mode VARCHAR(32) NOT NULL DEFAULT 'approval_required', -- 'approval_required' | 'authorized_auto'
    schedule_cadence VARCHAR(32) NOT NULL DEFAULT 'daily', -- 'daily' | 'weekly' | 'manual'
    schedule_cron VARCHAR(64) NOT NULL DEFAULT '0 9 * * *',
    default_visibility VARCHAR(32) NOT NULL DEFAULT 'private', -- 'private' | 'unlisted' | 'public'
    max_uploads_per_run INTEGER NOT NULL DEFAULT 1,
    cooldown_days INTEGER NOT NULL DEFAULT 30,
    min_quality_score DOUBLE PRECISION NOT NULL DEFAULT 55.0,
    auto_reedit_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    preferred_editing_style VARCHAR(64) NOT NULL DEFAULT 'energetic_yt',
    target_niche VARCHAR(128) NOT NULL DEFAULT 'Technology & AI Tutorials',
    preferred_languages JSONB NOT NULL DEFAULT '["en"]'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS automation_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    policy_id UUID REFERENCES automation_policies(id) ON DELETE SET NULL,
    trigger_type VARCHAR(32) NOT NULL DEFAULT 'manual', -- 'scheduled' | 'manual'
    status VARCHAR(32) NOT NULL DEFAULT 'running', -- 'running' | 'completed' | 'awaiting_approval' | 'failed' | 'stopped'
    current_step VARCHAR(128),
    steps_log JSONB NOT NULL DEFAULT '[]'::jsonb,
    new_files_found INTEGER NOT NULL DEFAULT 0,
    selected_asset_id UUID REFERENCES media_assets(id) ON DELETE SET NULL,
    created_version_id UUID REFERENCES video_versions(id) ON DELETE SET NULL,
    upload_job_id UUID,
    error_message TEXT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS selection_candidates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id UUID NOT NULL REFERENCES media_assets(id) ON DELETE CASCADE,
    version_id UUID REFERENCES video_versions(id) ON DELETE SET NULL,
    run_id UUID REFERENCES automation_runs(id) ON DELETE SET NULL,
    relevance_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    quality_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    originality_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    freshness_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    niche_fit_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    total_score DOUBLE PRECISION NOT NULL DEFAULT 0,
    rationale TEXT NOT NULL,
    needs_reedit BOOLEAN NOT NULL DEFAULT FALSE,
    reedit_reason TEXT,
    decision VARCHAR(32) NOT NULL DEFAULT 'queued', -- 'selected' | 'queued' | 'awaiting_approval' | 'approved' | 'rejected' | 'published' | 'skipped_cooldown'
    decided_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_selection_candidates_score ON selection_candidates(total_score DESC);

CREATE TABLE IF NOT EXISTS seo_metadata_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id UUID NOT NULL REFERENCES media_assets(id) ON DELETE CASCADE,
    version_id UUID REFERENCES video_versions(id) ON DELETE SET NULL,
    seo_version INTEGER NOT NULL DEFAULT 1,
    title VARCHAR(100) NOT NULL,
    previous_title VARCHAR(255),
    title_variants JSONB NOT NULL DEFAULT '[]'::jsonb,
    short_description TEXT,
    description TEXT NOT NULL,
    previous_description TEXT,
    primary_keywords JSONB NOT NULL DEFAULT '[]'::jsonb,
    secondary_keywords JSONB NOT NULL DEFAULT '[]'::jsonb,
    long_tail_keywords JSONB NOT NULL DEFAULT '[]'::jsonb,
    tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    hashtags JSONB NOT NULL DEFAULT '[]'::jsonb,
    search_intent_suggestions JSONB NOT NULL DEFAULT '[]'::jsonb,
    trending_topic_suggestions JSONB NOT NULL DEFAULT '[]'::jsonb,
    chapters JSONB NOT NULL DEFAULT '[]'::jsonb,
    keyword_relevance_notes JSONB NOT NULL DEFAULT '[]'::jsonb,
    languages JSONB NOT NULL DEFAULT '["en"]'::jsonb,
    localized_seo JSONB NOT NULL DEFAULT '{}'::jsonb,
    category_id VARCHAR(32) NOT NULL DEFAULT '28',
    category_name VARCHAR(64) NOT NULL DEFAULT 'Science & Technology',
    playlist_recommendation VARCHAR(255),
    pinned_comment TEXT,
    end_screen_plan JSONB NOT NULL DEFAULT '{}'::jsonb,
    language VARCHAR(32) NOT NULL DEFAULT 'en',
    made_for_kids BOOLEAN NOT NULL DEFAULT FALSE,
    thumbnail_path TEXT,
    subtitles_path TEXT,
    ai_provider VARCHAR(64) NOT NULL DEFAULT 'local_synthesizer',
    is_current BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS upload_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id UUID NOT NULL REFERENCES media_assets(id) ON DELETE CASCADE,
    video_version_id UUID NOT NULL REFERENCES video_versions(id) ON DELETE CASCADE,
    seo_version_id UUID NOT NULL REFERENCES seo_metadata_versions(id) ON DELETE CASCADE,
    oauth_connection_id UUID REFERENCES oauth_connections(id) ON DELETE SET NULL,
    youtube_video_id VARCHAR(64),
    youtube_url TEXT,
    visibility VARCHAR(32) NOT NULL DEFAULT 'private', -- 'private' | 'unlisted' | 'public'
    scheduled_publish_at TIMESTAMPTZ,
    playlist_id VARCHAR(128),
    status VARCHAR(32) NOT NULL DEFAULT 'awaiting_approval', -- 'draft' | 'awaiting_approval' | 'scheduled' | 'uploading' | 'processing' | 'published' | 'failed' | 'cancelled'
    progress_pct INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    recovery_action TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0,
    authorized_by VARCHAR(128),
    authorized_at TIMESTAMPTZ,
    published_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS publishing_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id UUID NOT NULL REFERENCES media_assets(id) ON DELETE CASCADE,
    video_version_id UUID REFERENCES video_versions(id) ON DELETE SET NULL,
    upload_job_id UUID REFERENCES upload_jobs(id) ON DELETE SET NULL,
    youtube_video_id VARCHAR(64),
    youtube_url TEXT,
    title VARCHAR(255) NOT NULL,
    published_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    cooldown_until TIMESTAMPTZ,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS analytics_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    upload_job_id UUID REFERENCES upload_jobs(id) ON DELETE SET NULL,
    youtube_video_id VARCHAR(64) NOT NULL,
    snapshot_date DATE NOT NULL DEFAULT CURRENT_DATE,
    views INTEGER NOT NULL DEFAULT 0,
    watch_time_minutes DOUBLE PRECISION NOT NULL DEFAULT 0,
    avg_view_duration_sec DOUBLE PRECISION NOT NULL DEFAULT 0,
    retention_pct DOUBLE PRECISION NOT NULL DEFAULT 0,
    ctr_pct DOUBLE PRECISION NOT NULL DEFAULT 0,
    subscribers_gained INTEGER NOT NULL DEFAULT 0,
    likes INTEGER NOT NULL DEFAULT 0,
    comments INTEGER NOT NULL DEFAULT 0,
    traffic_sources JSONB NOT NULL DEFAULT '{}'::jsonb,
    source_mode VARCHAR(32) NOT NULL DEFAULT 'youtube_analytics_api',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS learning_insights (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    insight_type VARCHAR(64) NOT NULL, -- 'hook_retention' | 'ctr_title' | 'editing_style' | 'duration_sweet_spot'
    title VARCHAR(255) NOT NULL,
    finding TEXT NOT NULL,
    recommendation TEXT NOT NULL,
    confidence DOUBLE PRECISION NOT NULL DEFAULT 0.5,
    supporting_metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    applied_to_policy BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS activity_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    level VARCHAR(16) NOT NULL DEFAULT 'info', -- 'info' | 'warning' | 'error' | 'audit'
    category VARCHAR(64) NOT NULL,
    message TEXT NOT NULL,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    resolved BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_activity_logs_level_created ON activity_logs(level, created_at DESC);

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    password_hash TEXT NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'owner',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_device VARCHAR(32),
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_sync_states (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    theme VARCHAR(16) NOT NULL DEFAULT 'dark',
    selected_languages JSONB NOT NULL DEFAULT '["en"]'::jsonb,
    channel_settings JSONB NOT NULL DEFAULT '{}'::jsonb,
    automation_preferences JSONB NOT NULL DEFAULT '{}'::jsonb,
    desktop_preferences JSONB NOT NULL DEFAULT '{}'::jsonb,
    last_synced_from VARCHAR(32) NOT NULL DEFAULT 'web',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS app_credentials (
    cred_key VARCHAR(64) PRIMARY KEY,
    encrypted_value TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
