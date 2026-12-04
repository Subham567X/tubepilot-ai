"use client";

import { useEffect, useState } from "react";
import { Check, Clapperboard, Download, Scissors, Wand2 } from "lucide-react";
import { API_BASE, api, storageFileUrl } from "@/lib/api";
import type { MediaAsset, SelectionCandidate, VideoComparison, VideoVersion } from "@/lib/types";

export function ReEditStudioPage({
  assets,
  versions,
  reeditQueue,
  selectedAssetId,
  onSelectAsset,
  busy,
  onEdit,
  onApproveVersion,
}: {
  assets: MediaAsset[];
  versions: VideoVersion[];
  reeditQueue: SelectionCandidate[];
  selectedAssetId: string;
  onSelectAsset: (id: string) => void;
  busy: string | null;
  onEdit: (assetId: string, body: Record<string, unknown>) => Promise<void>;
  onApproveVersion: (versionId: string, status: string) => Promise<void>;
}) {
  const videos = assets.filter((a) => a.media_type === "video");
  const activeId = selectedAssetId || videos[0]?.id || "";
  const activeAsset = videos.find((v) => v.id === activeId) || null;
  const [comparison, setComparison] = useState<VideoComparison | null>(null);

  const [style, setStyle] = useState("energetic_yt");
  const [aspect, setAspect] = useState("16:9");
  const [trimSilences, setTrimSilences] = useState(true);
  const [enhanceAudio, setEnhanceAudio] = useState(true);
  const [colorCorrect, setColorCorrect] = useState(true);
  const [addIntroOutro, setAddIntroOutro] = useState(true);
  const [genSubs, setGenSubs] = useState(true);
  const [genThumb, setGenThumb] = useState(true);

  useEffect(() => {
    if (!activeId) return;
    api.compareVersions(activeId).then(setComparison).catch(() => setComparison(null));
  }, [activeId, versions.length]);

  const assetVersions = versions.filter((v) => v.asset_id === activeId);

  const runEdit = async (makeShort: boolean) => {
    if (!activeAsset) return;
    await onEdit(activeAsset.id, {
      editing_style: makeShort ? "shorts_viral" : style,
      aspect_ratio: makeShort ? "9:16" : aspect,
      trim_silences: trimSilences,
      enhance_audio: enhanceAudio,
      color_correct: colorCorrect,
      add_intro_outro: addIntroOutro,
      generate_subtitles: genSubs,
      generate_thumbnail: genThumb,
      make_short: makeShort,
      short_duration_sec: 30,
    });
    setComparison(await api.compareVersions(activeAsset.id));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">AI Re-Edit Studio & 3-Way Comparison</h2>
          <p className="mt-1 text-sm text-slate-400">
            Non-destructive FFmpeg re-editing with smart cuts, -14 LUFS audio clarity, transitions, Shorts extraction, and Original vs Previous vs New AI Edit comparison.
          </p>
        </div>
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
      </div>

      {reeditQueue.length > 0 && (
        <div className="glass-panel rounded-2xl p-4">
          <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-amber-300">
            Detected Re-Edit Opportunities ({reeditQueue.length})
          </div>
          <div className="grid gap-2 md:grid-cols-2">
            {reeditQueue.slice(0, 4).map((q) => {
              const name = assets.find((a) => a.id === q.asset_id)?.original_name || q.asset_id.slice(0, 8);
              return (
                <button
                  key={q.id}
                  onClick={() => onSelectAsset(q.asset_id)}
                  className="glass-card rounded-xl p-2.5 text-left text-xs hover:border-amber-400/40"
                >
                  <div className="font-semibold text-white">{name}</div>
                  <div className="text-amber-300">{q.reedit_reason}</div>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {!activeAsset ? (
        <div className="glass-panel rounded-2xl p-8 text-center text-sm text-slate-400">
          Load or scan a video to open Re-Edit Studio.
        </div>
      ) : (
        <>
          <div className="glass-panel rounded-2xl p-5">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
              <Wand2 className="h-4 w-4 text-cyan-400" /> FFmpeg Re-Edit Pipeline Controls
            </h3>
            <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <select
                value={style}
                onChange={(e) => setStyle(e.target.value)}
                className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
              >
                <option value="energetic_yt">Energetic YouTube</option>
                <option value="cinematic">Cinematic Grade</option>
                <option value="clean_tech">Clean Tech Tutorial</option>
                <option value="podcast">Podcast</option>
                <option value="shorts_viral">Shorts Viral</option>
              </select>
              <select
                value={aspect}
                onChange={(e) => setAspect(e.target.value)}
                className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
              >
                <option value="16:9">16:9 Landscape</option>
                <option value="9:16">9:16 Vertical Shorts</option>
                <option value="1:1">1:1 Square</option>
              </select>
              <button
                onClick={() => runEdit(false)}
                disabled={busy !== null}
                className="neon-gradient-btn inline-flex items-center justify-center gap-1.5 rounded-xl px-4 py-2 text-xs font-bold disabled:opacity-50"
              >
                <Clapperboard className="h-4 w-4" />
                {busy === "edit" ? "Rendering..." : "Render New AI Edit"}
              </button>
              <button
                onClick={() => runEdit(true)}
                disabled={busy !== null}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-amber-400/30 bg-amber-500/15 px-3 py-2 text-xs font-semibold text-amber-300 hover:bg-amber-500/25 disabled:opacity-50"
              >
                <Scissors className="h-4 w-4" /> Extract 9:16 Short
              </button>
            </div>
            <div className="mt-3 flex flex-wrap gap-2 text-xs text-slate-300">
              {[
                ["Smart-cut pauses", trimSilences, setTrimSilences],
                ["Audio clarity (-14 LUFS)", enhanceAudio, setEnhanceAudio],
                ["Color & brightness", colorCorrect, setColorCorrect],
                ["Intro & outro cards", addIntroOutro, setAddIntroOutro],
                ["Sync .SRT subtitles", genSubs, setGenSubs],
                ["Auto thumbnail", genThumb, setGenThumb],
              ].map(([lbl, checked, setter]) => (
                <label key={String(lbl)} className="glass-card flex items-center gap-2 rounded-lg px-2.5 py-1.5">
                  <input
                    type="checkbox"
                    checked={Boolean(checked)}
                    onChange={(e) => (setter as (v: boolean) => void)(e.target.checked)}
                    className="accent-cyan-400"
                  />
                  <span>{String(lbl)}</span>
                </label>
              ))}
            </div>
          </div>

          {/* 3-Way Comparison: Original Video vs Previous Edit vs New AI Edit */}
          <div className="glass-panel rounded-2xl p-5">
            <h3 className="mb-4 text-sm font-semibold text-white">
              3-Way Comparison: Original Video vs Previous Edit vs New AI Edit
            </h3>
            <div className="grid gap-4 lg:grid-cols-3">
              {/* 1. Original */}
              <div className="glass-card rounded-xl p-3">
                <div className="mb-2 text-[11px] font-semibold uppercase text-slate-400">
                  1. Original Video (Protected)
                </div>
                <video controls className="aspect-video w-full rounded-lg bg-black" src={`${API_BASE}/api/videos/assets/${activeAsset.id}/media`} />
                <div className="mt-2 text-xs text-slate-400">
                  {activeAsset.width}x{activeAsset.height} • {activeAsset.duration_sec?.toFixed(2)}s
                </div>
              </div>

              {/* 2. Previous Edit */}
              <div className="glass-card rounded-xl p-3">
                <div className="mb-2 text-[11px] font-semibold uppercase text-violet-300">
                  2. Previous Edit {comparison?.previous_edit ? `(${comparison.previous_edit.version_label})` : ""}
                </div>
                {comparison?.previous_edit ? (
                  <>
                    <video controls className="aspect-video w-full rounded-lg bg-black" src={storageFileUrl(comparison.previous_edit.file_path) || ""} />
                    <div className="mt-2 text-xs text-slate-400">
                      {comparison.previous_edit.width}x{comparison.previous_edit.height} • {comparison.previous_edit.duration_sec?.toFixed(2)}s
                    </div>
                  </>
                ) : (
                  <div className="flex aspect-video items-center justify-center rounded-lg border border-dashed border-white/10 text-xs text-slate-500">
                    Render at least 2 versions to compare Previous vs New AI Edit.
                  </div>
                )}
              </div>

              {/* 3. New AI Edit */}
              <div className="glass-card rounded-xl p-3">
                <div className="mb-2 flex items-center justify-between text-[11px] font-semibold uppercase text-cyan-300">
                  <span>3. New AI Edit {comparison?.new_edit ? `(${comparison.new_edit.version_label})` : ""}</span>
                  {comparison?.new_edit && (
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-white">
                      {comparison.new_edit.approval_status}
                    </span>
                  )}
                </div>
                {comparison?.new_edit ? (
                  <>
                    <video controls className="aspect-video w-full rounded-lg bg-black" src={storageFileUrl(comparison.new_edit.file_path) || ""} />
                    <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-300">
                      <span>{comparison.new_edit.width}x{comparison.new_edit.height} • {comparison.new_edit.duration_sec?.toFixed(2)}s</span>
                      <div className="flex gap-1.5">
                        {comparison.new_edit.subtitles_path && (
                          <a href={`${API_BASE}/api/videos/versions/${comparison.new_edit.id}/subtitles`} className="inline-flex items-center gap-1 rounded bg-slate-800 px-2 py-1 text-[10px] text-cyan-300">
                            <Download className="h-3 w-3" /> .SRT
                          </a>
                        )}
                        <button
                          onClick={() => onApproveVersion(comparison.new_edit!.id, "approved")}
                          className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-2 py-1 text-[10px] font-semibold text-emerald-300"
                        >
                          <Check className="h-3 w-3" /> Approve
                        </button>
                      </div>
                    </div>
                  </>
                ) : (
                  <div className="flex aspect-video items-center justify-center rounded-lg border border-dashed border-white/10 text-xs text-slate-500">
                    Click &ldquo;Render New AI Edit&rdquo; above.
                  </div>
                )}
              </div>
            </div>
          </div>

          {assetVersions.length > 0 && (
            <div className="glass-panel rounded-2xl p-5">
              <h3 className="mb-3 text-sm font-semibold text-white">Version History ({assetVersions.length})</h3>
              <div className="space-y-2">
                {assetVersions.map((ver) => (
                  <div key={ver.id} className="glass-card flex flex-wrap items-center justify-between gap-2 rounded-xl p-3 text-xs">
                    <div>
                      <div className="font-semibold text-white">{ver.version_label} ({ver.aspect_ratio}, {ver.duration_sec?.toFixed(2)}s)</div>
                      <div className="text-slate-400">{ver.improvements_applied.join(" • ")}</div>
                    </div>
                    <span className="rounded bg-slate-800 px-2 py-1 text-[11px] text-cyan-300">{ver.approval_status}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
