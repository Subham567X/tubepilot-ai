"use client";

import {
  Activity,
  CheckCircle2,
  Cloud,
  Film,
  HardDrive,
  Play,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  UploadCloud,
  Wrench,
} from "lucide-react";
import type {
  ActivityLog,
  AutomationPolicy,
  AutomationRun,
  CapabilityStatus,
  DriveSource,
  MediaAsset,
  OAuthConnection,
  SelectionCandidate,
  UploadJob,
  VideoVersion,
} from "@/lib/types";
import type { PageKey } from "./Sidebar";

export function DashboardPage({
  capabilities,
  connections,
  sources,
  assets,
  versions,
  candidates,
  uploads,
  runs,
  logs,
  policy,
  busy,
  onGenerateSampleKit,
  onRunPipeline,
  onConnectGoogle,
  onNavigate,
}: {
  capabilities: CapabilityStatus | null;
  connections: OAuthConnection[];
  sources: DriveSource[];
  assets: MediaAsset[];
  versions: VideoVersion[];
  candidates: SelectionCandidate[];
  uploads: UploadJob[];
  runs: AutomationRun[];
  logs: ActivityLog[];
  policy: AutomationPolicy | null;
  busy: string | null;
  onGenerateSampleKit: () => void;
  onRunPipeline: () => void;
  onConnectGoogle: () => void;
  onNavigate: (page: PageKey) => void;
}) {
  const connectedChannels = connections.filter((c) => c.status === "connected");
  const totalBytes = assets.reduce((acc, a) => acc + (a.size_bytes || 0), 0);
  const totalMB = (totalBytes / (1024 * 1024)).toFixed(2);
  const videosAnalyzed = assets.filter((a) => a.media_type === "video" && a.status !== "discovered").length;
  const readyForPublishing = versions.filter((v) => v.approval_status === "approved" || v.approval_status === "pending_review").length;
  const requiringReedit = candidates.filter((c) => c.needs_reedit).length;
  const latestRun = runs[0];

  return (
    <div className="space-y-6">
      {/* Hero Banner */}
      <div className="glass-panel relative overflow-hidden rounded-2xl p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-cyan-500/15 px-3 py-1 text-[11px] font-semibold text-cyan-300 ring-1 ring-cyan-400/30">
              <Sparkles className="h-3 w-3" /> TubePilot AI Platform
            </span>
            <h2 className="mt-2 text-2xl font-bold tracking-tight text-white">
              Your Channel. Your AI. Your Growth.
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              Unified multilingual branding, Drive & ZIP intelligence, FFmpeg Re-Edit Studio, Thumbnail/Logo/Banner generation, and authorized YouTube publishing.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <button
              onClick={onConnectGoogle}
              disabled={busy !== null}
              className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-slate-950/70 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-900"
            >
              <Cloud className="h-4 w-4 text-cyan-400" />
              Connect Google OAuth
            </button>
            <button
              onClick={onGenerateSampleKit}
              disabled={busy !== null}
              className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-slate-950/70 px-3.5 py-2 text-xs font-semibold text-amber-300 hover:bg-slate-900"
            >
              <RefreshCw className="h-4 w-4" />
              {busy === "sample" ? "Generating..." : "Load Sample FFmpeg Library"}
            </button>
            <button
              onClick={onRunPipeline}
              disabled={busy !== null}
              className="neon-gradient-btn inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold shadow-lg shadow-cyan-500/20 disabled:opacity-50"
            >
              <Play className="h-4 w-4" />
              {busy === "pipeline" ? "Running 15-Step Pipeline..." : "Run 15-Step Automation"}
            </button>
          </div>
        </div>
      </div>

      {/* 8 Requested Dashboard Widgets */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <WidgetCard
          title="Connected Channels"
          value={connectedChannels.length}
          subtitle={connectedChannels[0]?.channel_title || connectedChannels[0]?.account_email || "Click to authorize via OAuth 2.0"}
          icon={<Cloud className="h-4 w-4 text-cyan-400" />}
          onClick={() => onNavigate("settings")}
        />
        <WidgetCard
          title="Drive Storage Overview"
          value={`${totalMB} MB`}
          subtitle={`${sources.length} source(s) • ${assets.length} total files`}
          icon={<HardDrive className="h-4 w-4 text-violet-400" />}
          onClick={() => onNavigate("drive")}
        />
        <WidgetCard
          title="Total Videos Analyzed"
          value={videosAnalyzed}
          subtitle={`${assets.filter((a) => a.media_type === "video").length} video(s) discovered`}
          icon={<Film className="h-4 w-4 text-sky-400" />}
          onClick={() => onNavigate("analyzer")}
        />
        <WidgetCard
          title="Videos Ready for Publishing"
          value={readyForPublishing}
          subtitle="Edited & packaged versions"
          icon={<UploadCloud className="h-4 w-4 text-emerald-400" />}
          onClick={() => onNavigate("publisher")}
        />
        <WidgetCard
          title="Videos Requiring Re-Editing"
          value={requiringReedit}
          subtitle="Measurable hook/audio/caption upgrades"
          icon={<Wrench className="h-4 w-4 text-amber-400" />}
          onClick={() => onNavigate("reedit")}
        />
        <WidgetCard
          title="Recent Uploads"
          value={uploads.length}
          subtitle={`${uploads.filter((u) => u.status === "awaiting_approval").length} awaiting approval`}
          icon={<CheckCircle2 className="h-4 w-4 text-emerald-300" />}
          onClick={() => onNavigate("publisher")}
        />
        <WidgetCard
          title="Automation Status"
          value={policy?.enabled ? "Active" : "Paused"}
          subtitle={latestRun ? `Last run: ${latestRun.status} (${latestRun.current_step || ""})` : `Mode: ${policy?.mode || "approval_required"}`}
          icon={<ShieldCheck className="h-4 w-4 text-cyan-300" />}
          onClick={() => onNavigate("scheduler")}
        />
        <WidgetCard
          title="Recent AI Activities"
          value={logs.length}
          subtitle={logs[0]?.message.slice(0, 48) || "Ready for first scan"}
          icon={<Activity className="h-4 w-4 text-violet-300" />}
          onClick={() => onNavigate("settings")}
        />
      </div>

      {/* External API & Capability Transparency */}
      <div className="glass-panel rounded-2xl p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-white">System Providers & External API Requirements</h3>
            <p className="text-xs text-slate-400">
              Real status of local FFmpeg/Pillow engines and external Google, AI LLM, and Image API integrations.
            </p>
          </div>
          {capabilities && (
            <span className="rounded-full border border-white/10 bg-slate-950/70 px-3 py-1 text-[11px] text-cyan-200">
              AI: {capabilities.ai_provider} • Image: {capabilities.image_provider}
            </span>
          )}
        </div>
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {capabilities?.external_requirements.map((req) => (
            <div key={req.name} className="glass-card rounded-xl p-3.5 text-xs">
              <div className="flex items-start justify-between gap-2">
                <span className="font-semibold text-white">{req.name}</span>
                <span
                  className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                    req.configured ? "bg-emerald-500/20 text-emerald-300" : "bg-amber-500/20 text-amber-300"
                  }`}
                >
                  {req.configured ? "Ready" : "Optional / Setup"}
                </span>
              </div>
              <p className="mt-1.5 text-slate-400">{req.required_for}</p>
              <p className="mt-1.5 text-[11px] text-slate-500">{req.paid_or_quota}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Recent AI Activities Feed */}
      <div className="glass-panel rounded-2xl p-5">
        <h3 className="mb-3 text-sm font-semibold text-white">Live AI Activity Feed</h3>
        {logs.length === 0 ? (
          <p className="text-xs text-slate-500">No events recorded yet.</p>
        ) : (
          <div className="grid gap-2 md:grid-cols-2">
            {logs.slice(0, 8).map((l) => (
              <div key={l.id} className="glass-card flex items-start justify-between gap-2 rounded-xl p-3 text-xs">
                <div className="min-w-0">
                  <span className="mr-2 rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-cyan-300">
                    {l.category}
                  </span>
                  <span className="text-slate-200">{l.message}</span>
                </div>
                <span className="shrink-0 text-[10px] text-slate-500">{l.level}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function WidgetCard({
  title,
  value,
  subtitle,
  icon,
  onClick,
}: {
  title: string;
  value: string | number;
  subtitle: string;
  icon: React.ReactNode;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className="glass-card group rounded-2xl p-4 text-left transition hover:border-cyan-400/40 hover:bg-slate-900/80"
    >
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">{title}</span>
        {icon}
      </div>
      <div className="mt-2 text-2xl font-bold text-white group-hover:text-cyan-200">{value}</div>
      <div className="mt-1 truncate text-xs text-slate-400">{subtitle}</div>
    </button>
  );
}
