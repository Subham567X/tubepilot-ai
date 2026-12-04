export interface LanguageOption {
  code: string;
  name: string;
  native: string;
  dir: string;
}

export interface CapabilityRequirement {
  name: string;
  configured: boolean;
  connected_accounts: number;
  required_for: string;
  setup_note: string;
  paid_or_quota: string;
}

export interface CapabilityStatus {
  ffmpeg_available: boolean;
  ffprobe_available: boolean;
  ffmpeg_path: string | null;
  google_oauth_configured: boolean;
  ai_provider: string;
  image_provider: string;
  database_dialect: string;
  storage_backend: string;
  redis_configured: boolean;
  external_requirements: CapabilityRequirement[];
}

export interface OAuthConnection {
  id: string;
  provider: string;
  account_email: string | null;
  account_name: string | null;
  channel_id: string | null;
  channel_title: string | null;
  scopes: string[];
  token_expiry: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface DriveSource {
  id: string;
  source_type: "google_drive" | "local_folder" | "uploaded_archive";
  name: string;
  root_ref: string;
  oauth_connection_id: string | null;
  auto_scan_enabled: boolean;
  last_scanned_at: string | null;
  folder_structure_suggestion: {
    recommended_root?: string;
    folders?: Record<string, { count: number; sample_files: string[] }>;
  };
  created_at: string;
}

export interface MediaAsset {
  id: string;
  source_id: string;
  external_id: string | null;
  parent_folder: string;
  archive_path: string | null;
  original_name: string;
  suggested_name: string | null;
  suggested_folder: string | null;
  media_type: "video" | "image" | "audio" | "document" | "archive" | "other";
  mime_type: string | null;
  size_bytes: number;
  sha256_hash: string | null;
  is_duplicate: boolean;
  duplicate_of_id: string | null;
  local_path: string | null;
  duration_sec: number | null;
  width: number | null;
  height: number | null;
  fps: number | null;
  video_codec: string | null;
  audio_codec: string | null;
  bitrate_kbps: number | null;
  sample_rate: number | null;
  language: string | null;
  topic_summary: string | null;
  quality_score: number | null;
  status: string;
  discovered_at: string;
  updated_at: string;
}

export interface VideoAnalysis {
  id: string;
  asset_id: string;
  analysis_version: number;
  technical_metrics: Record<string, unknown>;
  silence_segments: Array<{ start: number; end: number; duration: number }>;
  audio_issues: string[];
  visual_issues: string[];
  hook_score: number;
  pacing_score: number;
  audio_score: number;
  visual_score: number;
  storytelling_score: number;
  overall_score: number;
  copyright_risk_level: string;
  copyright_notes: string | null;
  recommendations: Array<{ area: string; priority: string; action: string }>;
  ai_provider: string;
  created_at: string;
}

export interface VideoVersion {
  id: string;
  asset_id: string;
  version_number: number;
  version_label: string;
  editing_style: string;
  aspect_ratio: string;
  is_short: boolean;
  file_path: string;
  storage_url: string | null;
  duration_sec: number | null;
  width: number | null;
  height: number | null;
  lufs: number | null;
  subtitles_path: string | null;
  thumbnail_path: string | null;
  improvements_applied: string[];
  comparison_metrics: Record<string, unknown>;
  approval_status: "pending_review" | "approved" | "rejected" | "superseded";
  created_by_automation: boolean;
  created_at: string;
}

export interface VideoComparison {
  asset: {
    id: string;
    original_name: string;
    duration_sec: number | null;
    width: number | null;
    height: number | null;
    quality_score: number | null;
    media_url: string;
  };
  previous_edit: VideoVersion | null;
  new_edit: VideoVersion | null;
  total_versions: number;
}

export interface LocalizedBrandingEntry {
  language_code: string;
  language_name: string;
  channel_names: string[];
  tagline: string;
  description: string;
  about_text: string;
  channel_intro: string;
  target_audience_profile: string;
  brand_voice: string;
  brand_identity: string;
  category: string;
  keywords: string[];
}

export interface BrandingProfile {
  id: string;
  channel_name: string;
  handle: string;
  username: string;
  tagline: string | null;
  description: string;
  about_text: string;
  channel_intro: string | null;
  target_audience_profile: string | null;
  brand_voice: string | null;
  brand_identity: string | null;
  niche: string;
  languages: string[];
  localized_content: Record<string, LocalizedBrandingEntry>;
  social_links: Record<string, string>;
  keywords: string[];
  categories: string[];
  color_palette: Record<string, string>;
  visual_identity: Record<string, unknown>;
  suggested_emails: string[];
  email_check_results: Array<{
    email: string;
    valid_syntax: boolean;
    domain: string;
    domain_has_mx: boolean;
    mx_records: string[];
    status: string;
    verified_ownership: boolean;
    authorization_workflow_url: string;
    guidance: string;
  }>;
  logo_path: string | null;
  banner_path: string | null;
  thumbnail_template_path: string | null;
  ai_provider: string;
  is_active: boolean;
  created_at: string;
}

export interface StudioAsset {
  id: string;
  asset_kind: "thumbnail" | "logo" | "banner";
  related_media_id: string | null;
  language: string;
  style_preset: string;
  concept_title: string;
  prompt_used: string | null;
  provider_used: string;
  file_path: string;
  storage_url: string | null;
  width: number;
  height: number;
  transparent_bg: boolean;
  variant_group: string | null;
  config_json: Record<string, unknown>;
  is_selected: boolean;
  created_at: string;
}

export interface SelectionCandidate {
  id: string;
  asset_id: string;
  version_id: string | null;
  run_id: string | null;
  relevance_score: number;
  quality_score: number;
  originality_score: number;
  freshness_score: number;
  niche_fit_score: number;
  total_score: number;
  rationale: string;
  needs_reedit: boolean;
  reedit_reason: string | null;
  decision: string;
  decided_at: string | null;
  created_at: string;
}

export interface SeoMetadataVersion {
  id: string;
  asset_id: string;
  version_id: string | null;
  seo_version: number;
  title: string;
  previous_title: string | null;
  title_variants: string[];
  short_description: string | null;
  description: string;
  previous_description: string | null;
  primary_keywords: string[];
  secondary_keywords: string[];
  long_tail_keywords: string[];
  tags: string[];
  hashtags: string[];
  search_intent_suggestions: Array<{ intent: string; query_pattern: string; fit: string }>;
  trending_topic_suggestions: Array<{ topic: string; source: string; note: string }>;
  chapters: Array<{ time: string; label: string }>;
  keyword_relevance_notes: Array<{ check: string; status: string; detail: string }>;
  languages: string[];
  localized_seo: Record<
    string,
    {
      language_code: string;
      language_name: string;
      title: string;
      short_description: string;
      description: string;
      primary_keywords: string[];
      secondary_keywords: string[];
      long_tail_keywords: string[];
      hashtags: string[];
      pinned_comment: string;
      playlist_name: string;
    }
  >;
  category_id: string;
  category_name: string;
  playlist_recommendation: string | null;
  pinned_comment: string | null;
  end_screen_plan: Record<string, string>;
  language: string;
  made_for_kids: boolean;
  thumbnail_path: string | null;
  subtitles_path: string | null;
  ai_provider: string;
  is_current: boolean;
  created_at: string;
}

export interface UploadJob {
  id: string;
  asset_id: string;
  video_version_id: string;
  seo_version_id: string;
  oauth_connection_id: string | null;
  youtube_video_id: string | null;
  youtube_url: string | null;
  visibility: "private" | "unlisted" | "public";
  scheduled_publish_at: string | null;
  playlist_id: string | null;
  status: string;
  progress_pct: number;
  error_message: string | null;
  recovery_action: string | null;
  retry_count: number;
  authorized_by: string | null;
  authorized_at: string | null;
  published_at: string | null;
  created_at: string;
}

export interface PublishingHistory {
  id: string;
  asset_id: string;
  video_version_id: string | null;
  upload_job_id: string | null;
  youtube_video_id: string | null;
  youtube_url: string | null;
  title: string;
  published_at: string;
  cooldown_until: string | null;
  notes: string | null;
}

export interface AnalyticsSnapshot {
  id: string;
  upload_job_id: string | null;
  youtube_video_id: string;
  snapshot_date: string;
  views: number;
  watch_time_minutes: number;
  avg_view_duration_sec: number;
  retention_pct: number;
  ctr_pct: number;
  subscribers_gained: number;
  likes: number;
  comments: number;
  traffic_sources: Record<string, number>;
  source_mode: string;
}

export interface LearningInsight {
  id: string;
  insight_type: string;
  title: string;
  finding: string;
  recommendation: string;
  confidence: number;
  supporting_metrics: Record<string, unknown>;
  applied_to_policy: boolean;
  created_at: string;
}

export interface AutomationPolicy {
  id: string;
  name: string;
  enabled: boolean;
  mode: "approval_required" | "authorized_auto";
  schedule_cadence: "daily" | "weekly" | "manual";
  schedule_cron: string;
  default_visibility: "private" | "unlisted" | "public";
  max_uploads_per_run: number;
  cooldown_days: number;
  min_quality_score: number;
  auto_reedit_enabled: boolean;
  preferred_editing_style: "cinematic" | "energetic_yt" | "clean_tech" | "podcast" | "shorts_viral";
  target_niche: string;
  preferred_languages: string[];
  updated_at: string;
}

export interface AutomationRun {
  id: string;
  policy_id: string | null;
  trigger_type: string;
  status: string;
  current_step: string | null;
  steps_log: Array<{ step: string; status: string; detail: string; timestamp: string }>;
  new_files_found: number;
  selected_asset_id: string | null;
  created_version_id: string | null;
  upload_job_id: string | null;
  error_message: string | null;
  started_at: string;
  completed_at: string | null;
}

export interface ActivityLog {
  id: string;
  level: "info" | "warning" | "error" | "audit";
  category: string;
  message: string;
  details: Record<string, unknown>;
  resolved: boolean;
  created_at: string;
}

export interface UserAccount {
  id: string;
  email: string;
  full_name: string;
  role: string;
  last_device: string | null;
  last_login_at: string | null;
  created_at: string;
}

export interface SyncState {
  id: string;
  user_id: string;
  theme: "dark" | "light";
  selected_languages: string[];
  channel_settings: Record<string, unknown>;
  automation_preferences: Record<string, unknown>;
  desktop_preferences: Record<string, unknown>;
  last_synced_from: string;
  updated_at: string;
}

export interface AssistantResponse {
  reply: string;
  provider: string;
  suggested_page: string | null;
  live_context: Record<string, unknown>;
}

export interface UpdateManifest {
  current_version: string;
  latest_version: string;
  update_available: boolean;
  source: string;
  release_url: string;
  release_notes: string;
  signature_policy: string;
  rollback_guidance: string;
}

export interface CredentialsStatus {
  google_client_id_set: boolean;
  google_client_secret_set: boolean;
  google_client_id_preview: string | null;
  google_redirect_uri: string;
  gemini_api_key_set: boolean;
  openai_api_key_set: boolean;
  hf_api_token_set: boolean;
}
