"use client";

import { useEffect, useState } from "react";
import { Pause, Play, Shield, Square } from "lucide-react";
import type { AutomationPolicy, AutomationRun } from "@/lib/types";

export function SchedulerPage({
  policy,
  runs,
  selectedLanguages,
  busy,
  onUpdatePolicy,
  onRunNow,
  onPause,
  onResume,
  onStop,
}: {
  policy: AutomationPolicy | null;
  runs: AutomationRun[];
  selectedLanguages: string[];
  busy: string | null;
  onUpdatePolicy: (body: Partial<AutomationPolicy>) => Promise<void>;
  onRunNow: () => Promise<void>;
  onPause: () => Promise<void>;
  onResume: () => Promise<void>;
  onStop: () => Promise<void>;
}) {
  const [enabled, setEnabled] = useState(policy?.enabled ?? false);
  const [mode, setMode] = useState<"approval_required" | "authorized_auto">(policy?.mode ?? "approval_required");
  const [cadence, setCadence] = useState<"daily" | "weekly" | "manual">(policy?.schedule_cadence ?? "daily");
  const [visibility, setVisibility] = useState<"private" | "unlisted" | "public">(policy?.default_visibility ?? "private");
  const [cooldownDays, setCooldownDays] = useState(policy?.cooldown_days ?? 30);
  const [minScore, setMinScore] = useState(policy?.min_quality_score ?? 55);
  const [style, setStyle] = useState(policy?.preferred_editing_style ?? "energetic_yt");
  const [niche, setNiche] = useState(policy?.target_niche ?? "Technology & AI Tutorials");

  useEffect(() => {
    if (!policy) return;
    setEnabled(policy.enabled);
    setMode(policy.mode);
    setCadence(policy.schedule_cadence);
    setVisibility(policy.default_visibility);
    setCooldownDays(policy.cooldown_days);
    setMinScore(policy.min_quality_score);
    setStyle(policy.preferred_editing_style);
    setNiche(policy.target_niche);
  }, [policy]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">15-Step AI Automation Scheduler</h2>
          <p className="mt-1 text-sm text-slate-400">
            Automates Drive scan, video analysis, smart picking, measurable re-editing, thumbnails, multilingual SEO, authorized publishing, and analytics learning.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={onRunNow}
            disabled={busy !== null}
            className="neon-gradient-btn inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-bold disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" /> {busy === "pipeline" ? "Running..." : "Run 15-Step Cycle"}
          </button>
          <button
            onClick={policy?.enabled ? onPause : onResume}
            disabled={busy !== null}
            className="inline-flex items-center gap-1.5 rounded-xl border border-amber-400/30 bg-amber-500/15 px-3.5 py-2 text-xs font-semibold text-amber-300"
          >
            <Pause className="h-3.5 w-3.5" /> {policy?.enabled ? "Pause Schedule" : "Resume Schedule"}
          </button>
          <button
            onClick={onStop}
            className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/30 bg-rose-500/15 px-3.5 py-2 text-xs font-semibold text-rose-300"
          >
            <Square className="h-3.5 w-3.5" /> Emergency Stop
          </button>
        </div>
      </div>

      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Shield className="h-4 w-4 text-cyan-400" />
          Policy & Authorization Rules (Languages: {selectedLanguages.map((l) => l.toUpperCase()).join(", ")})
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <label className="glass-card flex items-center gap-2 rounded-xl px-3 py-2 text-xs text-white">
            <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} className="accent-cyan-400" />
            <span>Enable Background Schedule</span>
          </label>
          <select value={mode} onChange={(e) => setMode(e.target.value as "approval_required" | "authorized_auto")} className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white">
            <option value="approval_required">Approval Mode (Recommended)</option>
            <option value="authorized_auto">Authorized Auto-Publish Mode</option>
          </select>
          <select value={cadence} onChange={(e) => setCadence(e.target.value as "daily" | "weekly" | "manual")} className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white">
            <option value="daily">Daily Schedule</option>
            <option value="weekly">Weekly Schedule</option>
            <option value="manual">Manual Trigger Only</option>
          </select>
          <select value={visibility} onChange={(e) => setVisibility(e.target.value as "private" | "unlisted" | "public")} className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white">
            <option value="private">Visibility: Private</option>
            <option value="unlisted">Visibility: Unlisted</option>
            <option value="public">Visibility: Public</option>
          </select>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
          <div>
            <label className="text-slate-400">Cooldown Days</label>
            <input type="number" value={cooldownDays} onChange={(e) => setCooldownDays(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white" />
          </div>
          <div>
            <label className="text-slate-400">Min Quality Score</label>
            <input type="number" value={minScore} onChange={(e) => setMinScore(Number(e.target.value))} className="mt-1 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white" />
          </div>
          <div>
            <label className="text-slate-400">Preferred Edit Style</label>
            <select value={style} onChange={(e) => setStyle(e.target.value as AutomationPolicy["preferred_editing_style"])} className="mt-1 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white">
              <option value="energetic_yt">Energetic YouTube</option>
              <option value="cinematic">Cinematic</option>
              <option value="clean_tech">Clean Tech</option>
              <option value="podcast">Podcast</option>
            </select>
          </div>
          <div>
            <label className="text-slate-400">Channel Niche</label>
            <input value={niche} onChange={(e) => setNiche(e.target.value)} className="mt-1 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white" />
          </div>
        </div>

        <button
          onClick={() =>
            onUpdatePolicy({
              enabled,
              mode,
              schedule_cadence: cadence,
              default_visibility: visibility,
              cooldown_days: cooldownDays,
              min_quality_score: minScore,
              preferred_editing_style: style,
              target_niche: niche,
              preferred_languages: selectedLanguages,
            })
          }
          disabled={busy !== null}
          className="rounded-xl border border-cyan-400/40 bg-cyan-500/15 px-4 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25"
        >
          Save Scheduler Policy
        </button>
      </div>

      <div className="glass-panel rounded-2xl p-5">
        <h3 className="mb-3 text-sm font-semibold text-white">15-Step Execution History ({runs.length})</h3>
        {runs.length === 0 ? (
          <p className="text-xs text-slate-500">No pipeline runs executed yet.</p>
        ) : (
          <div className="space-y-3">
            {runs.slice(0, 6).map((r) => (
              <div key={r.id} className="glass-card rounded-xl p-4 text-xs">
                <div className="flex items-center justify-between font-semibold text-white">
                  <span>Run {r.id.slice(0, 8)} ({r.trigger_type})</span>
                  <span className="rounded bg-cyan-500/15 px-2 py-0.5 text-[11px] text-cyan-300">{r.status}</span>
                </div>
                <div className="mt-2 grid gap-1 sm:grid-cols-2">
                  {r.steps_log.map((s, i) => (
                    <div key={i} className="text-[11px] text-slate-300">
                      <span className="font-semibold text-violet-300">{s.step}:</span> {s.detail}
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
