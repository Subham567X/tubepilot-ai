"use client";

import { BarChart3, Lightbulb, RefreshCw } from "lucide-react";
import type { AnalyticsSnapshot, LearningInsight } from "@/lib/types";

export function AnalyticsTab({
  snapshots,
  insights,
  busy,
  onSync,
  onApplyInsight,
}: {
  snapshots: AnalyticsSnapshot[];
  insights: LearningInsight[];
  busy: string | null;
  onSync: () => Promise<void>;
  onApplyInsight: (id: string) => Promise<void>;
}) {
  const totalViews = snapshots.reduce((s, x) => s + x.views, 0);
  const totalWatchMins = snapshots.reduce((s, x) => s + x.watch_time_minutes, 0);
  const avgRetention = snapshots.length ? snapshots.reduce((s, x) => s + x.retention_pct, 0) / snapshots.length : 0;
  const avgCtr = snapshots.length ? snapshots.reduce((s, x) => s + x.ctr_pct, 0) / snapshots.length : 0;
  const totalSubs = snapshots.reduce((s, x) => s + x.subscribers_gained, 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">YouTube Analytics & AI Learning Loop</h2>
          <p className="mt-1 text-sm text-slate-400">
            Ingests views, watch time, audience retention, CTR, and traffic sources from YouTube Analytics API to refine editing and SEO strategy.
          </p>
        </div>
        <button
          onClick={onSync}
          disabled={busy !== null}
          className="inline-flex items-center gap-2 rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-400 disabled:opacity-50"
        >
          <RefreshCw className="h-4 w-4" />
          Sync YouTube Analytics
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {[
          ["Views", totalViews.toLocaleString()],
          ["Watch Time", `${totalWatchMins.toFixed(1)} min`],
          ["Avg Retention", `${avgRetention.toFixed(1)}%`],
          ["Avg CTR", `${avgCtr.toFixed(2)}%`],
          ["Subscribers Gained", `+${totalSubs}`],
        ].map(([label, val]) => (
          <div key={String(label)} className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="text-xs text-slate-400">{label}</div>
            <div className="mt-1 text-xl font-bold text-white">{val}</div>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 text-xs text-slate-400">
        <strong className="text-slate-200">Honesty Policy:</strong> Historical analytics inform editing, thumbnail, and SEO recommendations only. TubePilot AI never guarantees views or subscriber growth.
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-white">
            <Lightbulb className="h-4 w-4 text-amber-400" />
            AI Learning Recommendations ({insights.length})
          </h3>
          {insights.length === 0 ? (
            <p className="text-sm text-slate-500">Sync YouTube Analytics after publishing videos to generate performance-driven insights.</p>
          ) : (
            <div className="space-y-3">
              {insights.map((ins) => (
                <div key={ins.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-white">{ins.title}</span>
                    <span className="text-sky-300">{Math.round(ins.confidence * 100)}% conf.</span>
                  </div>
                  <p className="mt-1 text-slate-400">{ins.finding}</p>
                  <p className="mt-1.5 text-emerald-300">{ins.recommendation}</p>
                  <button
                    onClick={() => onApplyInsight(ins.id)}
                    disabled={ins.applied_to_policy}
                    className="mt-2 rounded bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200 hover:bg-slate-700 disabled:opacity-50"
                  >
                    {ins.applied_to_policy ? "Applied to Automation Policy" : "Apply to Policy"}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-white">
            <BarChart3 className="h-4 w-4 text-sky-400" />
            Video Performance Snapshots ({snapshots.length})
          </h3>
          {snapshots.length === 0 ? (
            <p className="text-sm text-slate-500">No YouTube Analytics snapshots synced yet.</p>
          ) : (
            <div className="space-y-2">
              {snapshots.map((s) => (
                <div key={s.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
                  <div className="flex items-center justify-between font-semibold text-white">
                    <span>Video {s.youtube_video_id}</span>
                    <span>{s.snapshot_date}</span>
                  </div>
                  <div className="mt-1 text-slate-400">
                    {s.views} views • {s.retention_pct.toFixed(1)}% retention • {s.ctr_pct.toFixed(2)}% CTR • {s.watch_time_minutes.toFixed(1)} min watch time
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
