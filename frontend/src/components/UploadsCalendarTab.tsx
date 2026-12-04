"use client";

import { useState } from "react";
import { Calendar, CheckCircle, RotateCcw, UploadCloud, XCircle } from "lucide-react";
import type { MediaAsset, PublishingHistory, SeoMetadataVersion, UploadJob, VideoVersion } from "@/lib/types";

export function UploadsCalendarTab({
  assets,
  versions,
  seoList,
  uploads,
  history,
  busy,
  onCreateUpload,
  onAuthorizeUpload,
  onRetryUpload,
  onCancelUpload,
}: {
  assets: MediaAsset[];
  versions: VideoVersion[];
  seoList: SeoMetadataVersion[];
  uploads: UploadJob[];
  history: PublishingHistory[];
  busy: string | null;
  onCreateUpload: (body: Record<string, unknown>) => Promise<void>;
  onAuthorizeUpload: (jobId: string, body: Record<string, unknown>) => Promise<void>;
  onRetryUpload: (jobId: string) => Promise<void>;
  onCancelUpload: (jobId: string) => Promise<void>;
}) {
  const [assetId, setAssetId] = useState("");
  const [visibility, setVisibility] = useState<"private" | "unlisted" | "public">("private");
  const [scheduleAt, setScheduleAt] = useState("");
  const [authorizeNow, setAuthorizeNow] = useState(false);

  const videos = assets.filter((a) => a.media_type === "video");
  const activeAssetId = assetId || videos[0]?.id || "";
  const matchedVersion = versions.find((v) => v.asset_id === activeAssetId);
  const matchedSeo = seoList.find((s) => s.asset_id === activeAssetId && s.is_current) || seoList.find((s) => s.asset_id === activeAssetId);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">YouTube Upload Manager & Publishing Calendar</h2>
        <p className="mt-1 text-sm text-slate-400">
          Prepare, schedule, authorize, monitor, and recover YouTube Data API v3 uploads. Unapproved jobs never publish automatically.
        </p>
      </div>

      {/* Prepare Upload */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
        <h3 className="flex items-center gap-2 text-base font-semibold text-white">
          <UploadCloud className="h-4 w-4 text-sky-400" />
          Queue Video for YouTube Publishing
        </h3>
        <div className="mt-3 grid gap-3 md:grid-cols-3">
          <select
            value={activeAssetId}
            onChange={(e) => setAssetId(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
          >
            {videos.length === 0 && <option value="">No videos</option>}
            {videos.map((v) => (
              <option key={v.id} value={v.id}>{v.original_name}</option>
            ))}
          </select>
          <select
            value={visibility}
            onChange={(e) => setVisibility(e.target.value as "private" | "unlisted" | "public")}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
          >
            <option value="private">Private (Recommended for review)</option>
            <option value="unlisted">Unlisted</option>
            <option value="public">Public</option>
          </select>
          <input
            type="datetime-local"
            value={scheduleAt}
            onChange={(e) => setScheduleAt(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
          />
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="text-slate-400">
            Version: <strong className="text-slate-200">{matchedVersion ? matchedVersion.version_label : "Missing (edit in Studio first)"}</strong> •
            SEO: <strong className="text-slate-200">{matchedSeo ? matchedSeo.title : "Missing (generate in SEO first)"}</strong>
          </div>
          <label className="flex items-center gap-2 text-slate-300">
            <input type="checkbox" checked={authorizeNow} onChange={(e) => setAuthorizeNow(e.target.checked)} className="accent-sky-400" />
            Authorize immediate YouTube API upload
          </label>
        </div>

        <button
          onClick={() =>
            matchedVersion &&
            matchedSeo &&
            onCreateUpload({
              asset_id: activeAssetId,
              video_version_id: matchedVersion.id,
              seo_version_id: matchedSeo.id,
              visibility,
              scheduled_publish_at: scheduleAt ? new Date(scheduleAt).toISOString() : null,
              authorize_immediately: authorizeNow,
              authorized_by: authorizeNow ? "dashboard_user" : null,
            })
          }
          disabled={busy !== null || !matchedVersion || !matchedSeo}
          className="mt-4 rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-400 disabled:opacity-50"
        >
          Prepare Upload Job
        </button>
      </div>

      {/* Upload Jobs Queue */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
        <h3 className="mb-3 text-base font-semibold text-white">Upload Queue & Recovery ({uploads.length})</h3>
        {uploads.length === 0 ? (
          <p className="text-sm text-slate-500">No upload jobs queued yet.</p>
        ) : (
          <div className="space-y-3">
            {uploads.map((job) => (
              <div key={job.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-semibold text-white">Upload {job.id.slice(0, 8)}</span>
                    <span className="ml-2 rounded bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-sky-300">{job.status}</span>
                    <span className="ml-2 text-slate-400">Visibility: {job.visibility} • Progress: {job.progress_pct}%</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {job.status === "awaiting_approval" && (
                      <button
                        onClick={() => onAuthorizeUpload(job.id, { authorized_by: "dashboard_user", execute_now: true })}
                        className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-2.5 py-1 font-semibold text-emerald-300 hover:bg-emerald-500/30"
                      >
                        <CheckCircle className="h-3.5 w-3.5" /> Authorize & Upload
                      </button>
                    )}
                    {job.status === "failed" && (
                      <button
                        onClick={() => onRetryUpload(job.id)}
                        className="inline-flex items-center gap-1 rounded bg-amber-500/20 px-2.5 py-1 font-semibold text-amber-300 hover:bg-amber-500/30"
                      >
                        <RotateCcw className="h-3.5 w-3.5" /> Retry Upload
                      </button>
                    )}
                    {job.status !== "published" && job.status !== "cancelled" && (
                      <button
                        onClick={() => onCancelUpload(job.id)}
                        className="inline-flex items-center gap-1 rounded bg-slate-800 px-2.5 py-1 text-slate-300 hover:bg-slate-700"
                      >
                        <XCircle className="h-3.5 w-3.5" /> Cancel
                      </button>
                    )}
                  </div>
                </div>
                {job.error_message && (
                  <div className="mt-2 rounded border border-rose-500/30 bg-rose-950/30 p-2.5 text-rose-200">
                    <div><strong>Error:</strong> {job.error_message}</div>
                    {job.recovery_action && <div className="mt-1 text-amber-300"><strong>Recovery:</strong> {job.recovery_action}</div>}
                  </div>
                )}
                {job.youtube_url && (
                  <a href={job.youtube_url} target="_blank" rel="noreferrer" className="mt-2 inline-block text-sky-400 hover:underline">
                    {job.youtube_url}
                  </a>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Publishing Calendar & History */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
        <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-white">
          <Calendar className="h-4 w-4 text-emerald-400" />
          Publishing Calendar & History ({history.length})
        </h3>
        {history.length === 0 ? (
          <p className="text-sm text-slate-500">No published videos recorded yet. Cooldown enforcement starts automatically after first publish.</p>
        ) : (
          <div className="space-y-2">
            {history.map((h) => (
              <div key={h.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
                <div>
                  <div className="font-semibold text-white">{h.title}</div>
                  <div className="text-slate-400">
                    Published {new Date(h.published_at).toLocaleString()} • Cooldown until{" "}
                    {h.cooldown_until ? new Date(h.cooldown_until).toLocaleDateString() : "N/A"}
                  </div>
                </div>
                {h.youtube_url && (
                  <a href={h.youtube_url} target="_blank" rel="noreferrer" className="text-sky-400 hover:underline">
                    Watch on YouTube
                  </a>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
