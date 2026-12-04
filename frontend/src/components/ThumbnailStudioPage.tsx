"use client";

import { useState } from "react";
import { CheckCircle2, Download, Image as ImageIcon, Sparkles } from "lucide-react";
import { storageFileUrl } from "@/lib/api";
import type { MediaAsset, StudioAsset } from "@/lib/types";

export function ThumbnailStudioPage({
  assets,
  thumbnails,
  selectedLanguages,
  busy,
  onGenerate,
  onSelectThumb,
}: {
  assets: MediaAsset[];
  thumbnails: StudioAsset[];
  selectedLanguages: string[];
  busy: string | null;
  onGenerate: (body: Record<string, unknown>) => Promise<void>;
  onSelectThumb: (id: string) => Promise<void>;
}) {
  const videos = assets.filter((a) => a.media_type === "video");
  const [assetId, setAssetId] = useState("");
  const [topic, setTopic] = useState("AI YouTube Automation Pipeline");
  const [headline, setHeadline] = useState("10X FASTER WORKFLOW");
  const [subText, setSubText] = useState("STEP BY STEP");
  const [lang, setLang] = useState(selectedLanguages[0] || "en");
  const [pos, setPos] = useState("right");
  const [bgStyle, setBgStyle] = useState("gradient_cyber");
  const [accent, setAccent] = useState("#22D3EE");
  const [secondary, setSecondary] = useState("#8B5CF6");
  const [variations, setVariations] = useState(3);
  const [useExternalAi, setUseExternalAi] = useState(false);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">AI Thumbnail Studio (1280×720 A/B Generator)</h2>
        <p className="mt-1 text-sm text-slate-400">
          Generate multiple 16:9 thumbnail variations from video keyframes or cyber lighting, edit Bengali/Hindi/English text, colors, subject placement, and download PNGs.
        </p>
      </div>

      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="grid gap-3 md:grid-cols-3">
          <div>
            <label className="text-[11px] text-slate-400">Source Video (optional keyframe)</label>
            <select
              value={assetId}
              onChange={(e) => setAssetId(e.target.value)}
              className="mt-1 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
            >
              <option value="">No video (pure studio canvas)</option>
              {videos.map((v) => (
                <option key={v.id} value={v.id}>{v.original_name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-[11px] text-slate-400">Main Topic</label>
            <input
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              className="mt-1 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
            />
          </div>
          <div>
            <label className="text-[11px] text-slate-400">Language</label>
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="mt-1 w-full rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
            >
              {["en", "bn", "hi", "ur", "ar", "es", "fr", "pt", "ta", "te"].map((c) => (
                <option key={c} value={c}>{c.toUpperCase()}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid gap-3 md:grid-cols-4">
          <input
            value={headline}
            onChange={(e) => setHeadline(e.target.value)}
            placeholder="Thumbnail headline (EN/BN/HI)"
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white md:col-span-2"
          />
          <input
            value={subText}
            onChange={(e) => setSubText(e.target.value)}
            placeholder="Badge sub-text"
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          />
          <select
            value={pos}
            onChange={(e) => setPos(e.target.value)}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          >
            <option value="right">Subject Right / Text Left</option>
            <option value="left">Subject Left / Text Right</option>
            <option value="center">Center Spotlight</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-4 text-xs text-slate-300">
          <select
            value={bgStyle}
            onChange={(e) => setBgStyle(e.target.value)}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          >
            <option value="gradient_cyber">Cyber Gradient Lighting</option>
            <option value="video_frame">Extracted Video Keyframe</option>
            <option value="studio_dark">Studio Dark</option>
            <option value="warm_contrast">Warm High-Contrast</option>
          </select>
          <label className="flex items-center gap-1.5">
            <span>Cyan Accent</span>
            <input type="color" value={accent} onChange={(e) => setAccent(e.target.value)} className="h-7 w-9 rounded bg-transparent" />
          </label>
          <label className="flex items-center gap-1.5">
            <span>Purple Glow</span>
            <input type="color" value={secondary} onChange={(e) => setSecondary(e.target.value)} className="h-7 w-9 rounded bg-transparent" />
          </label>
          <label className="flex items-center gap-1.5">
            <span>A/B Variations:</span>
            <select
              value={variations}
              onChange={(e) => setVariations(Number(e.target.value))}
              className="rounded-lg border border-white/15 bg-slate-950/70 px-2 py-1 text-white"
            >
              {[1, 2, 3, 4].map((n) => <option key={n} value={n}>{n}</option>)}
            </select>
          </label>
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={useExternalAi} onChange={(e) => setUseExternalAi(e.target.checked)} className="accent-cyan-400" />
            <span>Try Hugging Face FLUX API if configured (free-tier rate-limited; Pillow fallback offline)</span>
          </label>
        </div>

        <button
          onClick={() =>
            onGenerate({
              asset_id: assetId || null,
              topic,
              headline_text: headline,
              sub_text: subText,
              language: lang,
              subject_position: pos,
              background_style: bgStyle,
              accent_color: accent,
              secondary_color: secondary,
              variations,
              use_external_ai: useExternalAi,
            })
          }
          disabled={busy !== null}
          className="neon-gradient-btn inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold disabled:opacity-50"
        >
          <Sparkles className="h-4 w-4" />
          {busy === "thumbnails" ? "Rendering Thumbnails..." : "Generate Thumbnail Variations"}
        </button>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {thumbnails.map((t) => {
          const url = storageFileUrl(t.file_path) || "";
          return (
            <div key={t.id} className="glass-card overflow-hidden rounded-2xl p-3">
              <img src={url} alt={t.concept_title} className="aspect-video w-full rounded-xl border border-white/10 object-cover" />
              <div className="mt-3 flex items-center justify-between text-xs">
                <div>
                  <div className="font-semibold text-white">{t.concept_title}</div>
                  <div className="text-[11px] text-slate-400">{t.width}×{t.height} • {t.provider_used}</div>
                </div>
                <div className="flex gap-1.5">
                  <button
                    onClick={() => onSelectThumb(t.id)}
                    className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-medium ${
                      t.is_selected ? "bg-emerald-500/20 text-emerald-300" : "bg-slate-800 text-slate-300"
                    }`}
                  >
                    <CheckCircle2 className="h-3 w-3" /> {t.is_selected ? "Primary" : "Select"}
                  </button>
                  <a href={url} download className="inline-flex items-center gap-1 rounded-lg bg-cyan-500/20 px-2.5 py-1 text-[11px] text-cyan-300">
                    <Download className="h-3 w-3" /> PNG
                  </a>
                </div>
              </div>
            </div>
          );
        })}
        {thumbnails.length === 0 && (
          <div className="glass-panel col-span-full flex flex-col items-center justify-center rounded-2xl p-10 text-slate-400">
            <ImageIcon className="mb-2 h-8 w-8 text-cyan-400/60" />
            <p className="text-sm">Generate A/B thumbnail concepts above to preview and download 1280×720 PNGs.</p>
          </div>
        )}
      </div>
    </div>
  );
}
