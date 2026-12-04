import type {
  ActivityLog,
  AnalyticsSnapshot,
  AssistantResponse,
  AutomationPolicy,
  AutomationRun,
  BrandingProfile,
  CapabilityStatus,
  CredentialsStatus,
  DriveSource,
  LanguageOption,
  LearningInsight,
  MediaAsset,
  OAuthConnection,
  PublishingHistory,
  SelectionCandidate,
  SeoMetadataVersion,
  StudioAsset,
  SyncState,
  UpdateManifest,
  UploadJob,
  UserAccount,
  VideoAnalysis,
  VideoComparison,
  VideoVersion,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ||
  (typeof window !== "undefined" &&
  window.location.protocol.startsWith("http") &&
  window.location.port !== "3000"
    ? window.location.origin
    : "http://localhost:8000");

export function storageFileUrl(localPath: string | null | undefined): string | null {
  if (!localPath) return null;
  const normalized = localPath.replace(/\\/g, "/");
  const idx = normalized.lastIndexOf("/storage/");
  if (idx !== -1) {
    return `${API_BASE}${normalized.slice(idx)}`;
  }
  if (normalized.startsWith("/storage/")) {
    return `${API_BASE}${normalized}`;
  }
  return null;
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const token = typeof window !== "undefined" ? localStorage.getItem("tubepilot_token") : null;
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      msg = err.detail || JSON.stringify(err);
    } catch {
      msg = await res.text();
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  capabilities: () => req<CapabilityStatus>("/api/capabilities"),

  // Auth
  googleOAuthStart: () =>
    req<{ authorization_url: string; configured: boolean; note: string; scopes: string[] }>(
      "/api/auth/google/start"
    ),
  connections: () => req<OAuthConnection[]>("/api/auth/connections"),
  revokeConnection: (id: string) =>
    req<OAuthConnection>(`/api/auth/connections/${id}/revoke`, { method: "POST" }),

  // Drive & Assets
  sources: () => req<DriveSource[]>("/api/drive/sources"),
  createSource: (body: {
    source_type: string;
    name: string;
    root_ref: string;
    oauth_connection_id?: string | null;
  }) => req<DriveSource>("/api/drive/sources", { method: "POST", body: JSON.stringify(body) }),
  scanSource: (id: string) => req<Record<string, unknown>>(`/api/drive/sources/${id}/scan`, { method: "POST" }),
  generateSampleKit: () => req<Record<string, unknown>>("/api/drive/generate-sample-kit", { method: "POST" }),
  uploadFile: (file: File, sourceName: string) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("source_name", sourceName);
    return req<Record<string, unknown>>("/api/drive/upload", { method: "POST", body: fd });
  },
  assets: () => req<MediaAsset[]>("/api/drive/assets"),
  renameAsset: (id: string, body: { confirm_destructive_rename: boolean; new_name?: string }) =>
    req<MediaAsset>(`/api/drive/assets/${id}/rename`, { method: "POST", body: JSON.stringify(body) }),

  // Video Analysis, Re-Edit & 3-Way Comparison
  analyzeVideo: (assetId: string) =>
    req<VideoAnalysis>(`/api/videos/assets/${assetId}/analyze`, { method: "POST" }),
  analyses: (assetId: string) => req<VideoAnalysis[]>(`/api/videos/assets/${assetId}/analyses`),
  editVideo: (assetId: string, body: Record<string, unknown>) =>
    req<VideoVersion>(`/api/videos/assets/${assetId}/edit`, { method: "POST", body: JSON.stringify(body) }),
  allVersions: () => req<VideoVersion[]>("/api/videos/versions"),
  compareVersions: (assetId: string) => req<VideoComparison>(`/api/videos/assets/${assetId}/comparison`),
  setVersionApproval: (versionId: string, approval_status: string) =>
    req<VideoVersion>(`/api/videos/versions/${versionId}/approval`, {
      method: "PATCH",
      body: JSON.stringify({ approval_status }),
    }),

  // Multilingual Branding & Emails
  languages: () => req<{ languages: LanguageOption[] }>("/api/branding/languages"),
  brandingProfiles: () => req<BrandingProfile[]>("/api/branding/profiles"),
  generateBranding: (body: Record<string, unknown>) =>
    req<BrandingProfile>("/api/branding/generate", { method: "POST", body: JSON.stringify(body) }),
  updateBrandingLocalization: (profileId: string, lang: string, body: Record<string, unknown>) =>
    req<BrandingProfile>(`/api/branding/profiles/${profileId}/localization/${lang}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  activateBranding: (id: string) =>
    req<BrandingProfile>(`/api/branding/profiles/${id}/activate`, { method: "POST" }),
  checkEmails: (email_candidates: string[]) =>
    req<{ results: BrandingProfile["email_check_results"] }>("/api/branding/check-email", {
      method: "POST",
      body: JSON.stringify({ email_candidates }),
    }),

  // Visual Studios (Thumbnail / Logo / Banner)
  studioAssets: (assetKind?: string) =>
    req<StudioAsset[]>(`/api/studio/assets${assetKind ? `?asset_kind=${assetKind}` : ""}`),
  generateThumbnails: (body: Record<string, unknown>) =>
    req<StudioAsset[]>("/api/studio/thumbnails", { method: "POST", body: JSON.stringify(body) }),
  generateLogo: (body: Record<string, unknown>) =>
    req<StudioAsset>("/api/studio/logos", { method: "POST", body: JSON.stringify(body) }),
  generateBanner: (body: Record<string, unknown>) =>
    req<StudioAsset>("/api/studio/banners", { method: "POST", body: JSON.stringify(body) }),
  selectStudioAsset: (id: string) =>
    req<StudioAsset>(`/api/studio/assets/${id}/select`, { method: "POST" }),

  // Selector & Multilingual SEO
  rankCandidates: () => req<SelectionCandidate[]>("/api/selector/rank", { method: "POST" }),
  candidates: () => req<SelectionCandidate[]>("/api/selector/candidates"),
  reeditQueue: () => req<SelectionCandidate[]>("/api/selector/reedit-queue"),
  generateSeo: (body: Record<string, unknown>) =>
    req<SeoMetadataVersion>("/api/seo/generate", { method: "POST", body: JSON.stringify(body) }),
  allSeo: () => req<SeoMetadataVersion[]>("/api/seo/all"),

  // YouTube Uploads & History
  uploads: () => req<UploadJob[]>("/api/youtube/uploads"),
  createUpload: (body: Record<string, unknown>) =>
    req<UploadJob>("/api/youtube/uploads", { method: "POST", body: JSON.stringify(body) }),
  authorizeUpload: (jobId: string, body: Record<string, unknown>) =>
    req<UploadJob>(`/api/youtube/uploads/${jobId}/authorize`, { method: "POST", body: JSON.stringify(body) }),
  retryUpload: (jobId: string) => req<UploadJob>(`/api/youtube/uploads/${jobId}/retry`, { method: "POST" }),
  cancelUpload: (jobId: string) => req<UploadJob>(`/api/youtube/uploads/${jobId}/cancel`, { method: "POST" }),
  publishingHistory: () => req<PublishingHistory[]>("/api/youtube/history"),

  // Analytics & Learning
  snapshots: () => req<AnalyticsSnapshot[]>("/api/analytics/snapshots"),
  syncAnalytics: () => req<Record<string, unknown>>("/api/analytics/sync", { method: "POST" }),
  insights: () => req<LearningInsight[]>("/api/analytics/insights"),
  applyInsight: (id: string) => req<LearningInsight>(`/api/analytics/insights/${id}/apply`, { method: "POST" }),

  // Automation & Logs
  policy: () => req<AutomationPolicy>("/api/automation/policy"),
  updatePolicy: (body: Partial<AutomationPolicy>) =>
    req<AutomationPolicy>("/api/automation/policy", { method: "PATCH", body: JSON.stringify(body) }),
  runAutomationNow: () => req<AutomationRun>("/api/automation/run-now", { method: "POST" }),
  pauseAutomation: () => req<AutomationPolicy>("/api/automation/pause", { method: "POST" }),
  resumeAutomation: () => req<AutomationPolicy>("/api/automation/resume", { method: "POST" }),
  stopAutomation: () => req<{ stopped: boolean }>("/api/automation/stop", { method: "POST" }),
  runs: () => req<AutomationRun[]>("/api/automation/runs"),
  logs: () => req<ActivityLog[]>("/api/automation/logs"),
  resolveLog: (id: string) => req<ActivityLog>(`/api/automation/logs/${id}/resolve`, { method: "POST" }),

  // Account, Web/Desktop Sync, AI Assistant & Updates
  registerAccount: (body: { email: string; full_name: string; password: string; device_type: string }) =>
    req<{ access_token: string; user: UserAccount }>("/api/account/register", { method: "POST", body: JSON.stringify(body) }),
  loginAccount: (body: { email: string; password: string; device_type: string }) =>
    req<{ access_token: string; user: UserAccount }>("/api/account/login", { method: "POST", body: JSON.stringify(body) }),
  getMe: () => req<UserAccount>("/api/account/me"),
  getSync: () => req<{ sync_state: SyncState; workspace_summary: Record<string, unknown> }>("/api/account/sync"),
  updateSync: (body: Record<string, unknown>) =>
    req<SyncState>("/api/account/sync", { method: "PUT", body: JSON.stringify(body) }),
  assistantChat: (message: string, languages: string[]) =>
    req<AssistantResponse>("/api/assistant/chat", { method: "POST", body: JSON.stringify({ message, languages }) }),
  checkUpdates: (currentVersion?: string) =>
    req<UpdateManifest>(`/api/updates/latest${currentVersion ? `?current_version=${encodeURIComponent(currentVersion)}` : ""}`),
  getCredentials: () => req<CredentialsStatus>("/api/settings/credentials"),
  saveCredentials: (body: Record<string, string | null>) =>
    req<CredentialsStatus>("/api/settings/credentials", { method: "POST", body: JSON.stringify(body) }),
};
