"use client";

import { useState } from "react";
import { Copy, SearchCheck, Sparkles } from "lucide-react";
import type { MediaAsset, SeoMetadataVersion, VideoVersion } from "@/lib/types";

export function SeoStudioPage({
  assets,
  versions,
  seoList,
  selectedLanguages,
  busy,
  onGenerateSeo,
}: {
  assets: MediaAsset[];
  versions: VideoVersion[];
  seoList: SeoMetadataVersion[];
  selectedLanguages: string[];
  busy: string | null;
  onGenerateSeo: (body: Record<string, unknown>) => Promise<void>;
}) {
  const videos = assets.filter((a) => a.media_type === "video");
  const [assetId, setAssetId] = useState("");
  const [existingTitle, setExistingTitle] = useState("");
  const [existingDesc, setExistingDesc] = useState("");
  const [madeForKids, setMadeForKids] = useState(false);

  const activeAssetId = assetId || videos[0]?.id || "";
  const matchedVer = versions.find((v) => v.asset_id === activeAssetId);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Multilingual SEO Keyword Studio</h2>
        <p className="mt-1 text-sm text-slate-400">
          Generates titles, long & short descriptions, primary/secondary/long-tail keywords, tags, hashtags, chapters, search-intent & reliable trend notes across {selectedLanguages.map((l) => l.toUpperCase()).join(", ")}. Never invents fake search-volume statistics.
        </p>
      </div>

      <div className="glass-panel rounded-2xl p-5 space-y-3">
        <div className="grid gap-3 md:grid-cols-2">
          <select
            value={activeAssetId}
            onChange={(e) => setAssetId(e.target.value)}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          >
            {videos.length === 0 && <option value="">No videos found</option>}
            {videos.map((v) => (
              <option key={v.id} value={v.id}>{v.original_name}</option>
            ))}
          </select>
          <input
            value={existingTitle}
            onChange={(e) => setExistingTitle(e.target.value)}
            placeholder="Optional weak title to critique & upgrade"
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          />
        </div>
        <textarea
          rows={2}
          value={existingDesc}
          onChange={(e) => setExistingDesc(e.target.value)}
          placeholder="Optional existing description to audit..."
          className="w-full rounded-xl border border-white/15 bg-slate-950/70 p-2.5 text-xs text-white"
        />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input type="checkbox" checked={madeForKids} onChange={(e) => setMadeForKids(e.target.checked)} className="accent-cyan-400" />
            Made for Kids
          </label>
          <button
            onClick={() =>
              activeAssetId &&
              onGenerateSeo({
                asset_id: activeAssetId,
                version_id: matchedVer?.id || null,
                existing_title: existingTitle || null,
                existing_description: existingDesc || null,
                target_language: selectedLanguages[0] || "en",
                languages: selectedLanguages,
                made_for_kids: madeForKids,
              })
            }
            disabled={busy !== null || !activeAssetId}
            className="neon-gradient-btn inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            {busy === "seo" ? "Generating SEO..." : `Generate SEO (${selectedLanguages.map((l) => l.toUpperCase()).join("+")})`}
          </button>
        </div>
      </div>

      <div className="space-y-4">
        {seoList.map((s) => (
          <div key={s.id} className="glass-panel rounded-2xl p-5 space-y-4 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <SearchCheck className="h-4 w-4 text-emerald-400" />
                <span className="text-base font-bold text-white">{s.title}</span>
                <span className="rounded bg-cyan-500/15 px-2 py-0.5 text-[10px] font-semibold text-cyan-300">
                  SEO v{s.seo_version} • {s.languages?.join("+").toUpperCase()}
                </span>
              </div>
              <button
                onClick={() => navigator.clipboard.writeText(`${s.title}\n\n${s.description}\n\n${s.hashtags.join(" ")}`)}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200"
              >
                <Copy className="h-3 w-3" /> Copy Full Pack
              </button>
            </div>

            {s.short_description && (
              <div className="glass-card rounded-xl p-3">
                <span className="font-semibold text-cyan-300">Short Description: </span>
                <span className="text-slate-200">{s.short_description}</span>
              </div>
            )}

            <div className="grid gap-3 md:grid-cols-3">
              <div className="glass-card rounded-xl p-3">
                <div className="mb-1.5 font-semibold text-cyan-300">Primary Keywords</div>
                <div className="flex flex-wrap gap-1">
                  {s.primary_keywords?.map((k) => <span key={k} className="rounded bg-slate-800 px-2 py-0.5 text-[11px]">{k}</span>)}
                </div>
              </div>
              <div className="glass-card rounded-xl p-3">
                <div className="mb-1.5 font-semibold text-violet-300">Secondary Keywords</div>
                <div className="flex flex-wrap gap-1">
                  {s.secondary_keywords?.map((k) => <span key={k} className="rounded bg-slate-800 px-2 py-0.5 text-[11px]">{k}</span>)}
                </div>
              </div>
              <div className="glass-card rounded-xl p-3">
                <div className="mb-1.5 font-semibold text-emerald-300">Long-Tail Keywords</div>
                <div className="flex flex-wrap gap-1">
                  {s.long_tail_keywords?.map((k) => <span key={k} className="rounded bg-slate-800 px-2 py-0.5 text-[11px]">{k}</span>)}
                </div>
              </div>
            </div>

            {Object.keys(s.localized_seo || {}).length > 0 && (
              <div className="grid gap-3 md:grid-cols-2">
                {Object.entries(s.localized_seo).map(([code, loc]) => (
                  <div key={code} className="glass-card rounded-xl p-3 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-cyan-300">{loc.language_name} ({code.toUpperCase()})</span>
                      <button
                        onClick={() => navigator.clipboard.writeText(`${loc.title}\n\n${loc.description}`)}
                        className="text-[10px] text-slate-300 underline"
                      >
                        Copy {code.toUpperCase()}
                      </button>
                    </div>
                    <div className="font-semibold text-white">{loc.title}</div>
                    <p className="whitespace-pre-line text-slate-300">{loc.description}</p>
                    <div className="text-[11px] text-violet-300">{loc.hashtags?.join(" ")}</div>
                  </div>
                ))}
              </div>
            )}

            <div className="grid gap-3 md:grid-cols-2">
              <div className="glass-card rounded-xl p-3">
                <div className="mb-1 font-semibold text-white">Chapters & Pinned Comment</div>
                {s.chapters?.map((ch) => (
                  <div key={ch.time} className="text-slate-300">{ch.time} — {ch.label}</div>
                ))}
                {s.pinned_comment && <div className="mt-2 text-cyan-200">Pinned: {s.pinned_comment}</div>}
              </div>
              <div className="glass-card rounded-xl p-3">
                <div className="mb-1 font-semibold text-white">Optimization & Trend Notes (No Fake Volumes)</div>
                {s.keyword_relevance_notes?.map((n, i) => (
                  <div key={i} className="text-slate-300">• <strong>{n.check}:</strong> {n.detail}</div>
                ))}
                {s.trending_topic_suggestions?.slice(0, 2).map((t, i) => (
                  <div key={i} className="mt-1 text-amber-200">• Trend ({t.source}): {t.topic}</div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
