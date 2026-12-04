"use client";

import { useState } from "react";
import { Cpu, Film, RefreshCw, Trophy } from "lucide-react";
import type { MediaAsset, SelectionCandidate } from "@/lib/types";

export function VideoLibraryPage({
  assets,
  candidates,
  busy,
  onRank,
  onSelectForAnalyze,
  onSelectForReedit,
}: {
  assets: MediaAsset[];
  candidates: SelectionCandidate[];
  busy: string | null;
  onRank: () => Promise<void>;
  onSelectForAnalyze: (assetId: string) => void;
  onSelectForReedit: (assetId: string) => void;
}) {
  const [query, setQuery] = useState("");
  const videos = assets.filter(
    (a) =>
      a.media_type === "video" &&
      (!query.trim() || a.original_name.toLowerCase().includes(query.toLowerCase()))
  );

  const candidateFor = (assetId: string) => candidates.find((c) => c.asset_id === assetId);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">Video Library & Automatic Video Picker</h2>
          <p className="mt-1 text-sm text-slate-400">
            Browse discovered videos, inspect AI picker scores, avoid duplicate publishing, and send videos to Analyzer or Re-Edit Studio.
          </p>
        </div>
        <div className="flex gap-2">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter videos..."
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          />
          <button
            onClick={onRank}
            disabled={busy !== null}
            className="neon-gradient-btn inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Rank Candidates
          </button>
        </div>
      </div>

      {videos.length === 0 ? (
        <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">
          No videos in library yet. Connect Google Drive, upload a ZIP/MP4, or load the Sample FFmpeg Library.
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {videos.map((v) => {
            const cand = candidateFor(v.id);
            return (
              <div key={v.id} className="glass-card flex flex-col justify-between rounded-2xl p-4">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Film className="h-4 w-4 shrink-0 text-cyan-400" />
                      <span className="truncate text-sm font-semibold text-white">{v.original_name}</span>
                    </div>
                    {v.is_duplicate && (
                      <span className="rounded bg-amber-500/20 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
                        DUPLICATE
                      </span>
                    )}
                  </div>
                  <div className="mt-1 text-xs text-cyan-300">{v.suggested_name}</div>
                  <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-400">
                    <span>{v.width}x{v.height}</span>
                    <span>• {v.duration_sec ? `${v.duration_sec.toFixed(1)}s` : "?"}</span>
                    <span>• Quality {v.quality_score ?? "—"}/100</span>
                    <span>• {v.status}</span>
                  </div>
                  {cand && (
                    <div className="mt-3 rounded-xl border border-white/10 bg-slate-950/60 p-2.5 text-[11px]">
                      <div className="flex items-center justify-between font-semibold text-white">
                        <span className="flex items-center gap-1 text-amber-300">
                          <Trophy className="h-3 w-3" /> Picker Score: {cand.total_score}/100
                        </span>
                        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-cyan-300">
                          {cand.decision}
                        </span>
                      </div>
                      <p className="mt-1 text-slate-400">{cand.rationale}</p>
                    </div>
                  )}
                </div>

                <div className="mt-4 flex gap-2">
                  <button
                    onClick={() => onSelectForAnalyze(v.id)}
                    className="flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-white/10 bg-slate-950/70 py-2 text-xs font-medium text-cyan-300 hover:bg-slate-900"
                  >
                    <Cpu className="h-3.5 w-3.5" /> Analyze
                  </button>
                  <button
                    onClick={() => onSelectForReedit(v.id)}
                    className="flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-violet-500/20 py-2 text-xs font-semibold text-violet-200 hover:bg-violet-500/30"
                  >
                    <Film className="h-3.5 w-3.5" /> Re-Edit
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
