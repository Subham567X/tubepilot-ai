"use client";

import { useEffect, useState } from "react";
import { Cpu, ShieldAlert, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import type { MediaAsset, VideoAnalysis } from "@/lib/types";

export function VideoAnalyzerPage({
  assets,
  selectedAssetId,
  onSelectAsset,
  busy,
  onAnalyze,
  onSendToReedit,
}: {
  assets: MediaAsset[];
  selectedAssetId: string;
  onSelectAsset: (id: string) => void;
  busy: string | null;
  onAnalyze: (assetId: string) => Promise<void>;
  onSendToReedit: (assetId: string) => void;
}) {
  const videos = assets.filter((a) => a.media_type === "video");
  const activeId = selectedAssetId || videos[0]?.id || "";
  const activeAsset = videos.find((v) => v.id === activeId) || null;
  const [analyses, setAnalyses] = useState<VideoAnalysis[]>([]);

  useEffect(() => {
    if (!activeId) return;
    api.analyses(activeId).then(setAnalyses).catch(() => setAnalyses([]));
  }, [activeId]);

  const latest = analyses[0] || null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">AI Video Analyzer</h2>
          <p className="mt-1 text-sm text-slate-400">
            FFprobe stream telemetry, silence/pause detection, audio loudness, weak-opening detection, copyright risk, and AI storytelling critique.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            value={activeId}
            onChange={(e) => onSelectAsset(e.target.value)}
            className="rounded-xl border border-white/15 bg-slate-950/80 px-3 py-2 text-sm text-white"
          >
            {videos.length === 0 && <option value="">No videos found</option>}
            {videos.map((v) => (
              <option key={v.id} value={v.id}>{v.original_name}</option>
            ))}
          </select>
          {activeAsset && (
            <button
              onClick={async () => {
                await onAnalyze(activeAsset.id);
                setAnalyses(await api.analyses(activeAsset.id));
              }}
              disabled={busy !== null}
              className="neon-gradient-btn inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-bold"
            >
              <Cpu className="h-4 w-4" />
              {busy === "analyze" ? "Analyzing..." : "Run Deep Analysis"}
            </button>
          )}
        </div>
      </div>

      {!activeAsset ? (
        <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">
          Select or scan a video asset to analyze.
        </div>
      ) : !latest ? (
        <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">
          No analysis stored for <strong>{activeAsset.original_name}</strong> yet. Click &ldquo;Run Deep Analysis&rdquo;.
        </div>
      ) : (
        <div className="space-y-5">
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
            {[
              ["Overall", latest.overall_score],
              ["Hook", latest.hook_score],
              ["Pacing", latest.pacing_score],
              ["Audio", latest.audio_score],
              ["Visual", latest.visual_score],
              ["Storytelling", latest.storytelling_score],
            ].map(([lbl, val]) => (
              <div key={String(lbl)} className="glass-card rounded-2xl p-4 text-center">
                <div className="text-[11px] uppercase tracking-wider text-slate-400">{lbl}</div>
                <div className="mt-1 text-2xl font-bold text-cyan-300">{val}</div>
              </div>
            ))}
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
            <div className="glass-panel rounded-2xl p-5 space-y-3 text-xs">
              <div className="flex items-center gap-2 text-sm font-semibold text-white">
                <ShieldAlert className={`h-4 w-4 ${latest.copyright_risk_level === "high" ? "text-rose-400" : "text-emerald-400"}`} />
                Copyright & Technical Diagnostics ({latest.ai_provider})
              </div>
              <p className="text-slate-300">{latest.copyright_notes}</p>
              <div className="rounded-xl border border-white/10 bg-slate-950/60 p-3">
                <div className="font-semibold text-amber-300">Detected Silences ({latest.silence_segments.length})</div>
                {latest.silence_segments.length === 0 ? (
                  <p className="mt-1 text-slate-400">No long dead-air segments detected.</p>
                ) : (
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {latest.silence_segments.map((s, i) => (
                      <span key={i} className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
                        {s.start}s → {s.end}s ({s.duration}s)
                      </span>
                    ))}
                  </div>
                )}
              </div>
              {[...latest.audio_issues, ...latest.visual_issues].map((iss, i) => (
                <div key={i} className="text-amber-200">• {iss}</div>
              ))}
            </div>

            <div className="glass-panel rounded-2xl p-5 space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-sm font-semibold text-white">
                  <Sparkles className="h-4 w-4 text-violet-400" />
                  Actionable Improvement Plan
                </span>
                <button
                  onClick={() => onSendToReedit(activeAsset.id)}
                  className="rounded-lg bg-violet-500/20 px-3 py-1.5 text-xs font-semibold text-violet-200 hover:bg-violet-500/30"
                >
                  Open in Re-Edit Studio →
                </button>
              </div>
              <div className="space-y-2">
                {latest.recommendations.map((r, i) => (
                  <div key={i} className="glass-card rounded-xl p-3">
                    <span className="mr-2 rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-cyan-300">
                      {r.area}
                    </span>
                    <span className="text-slate-200">{r.action}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
