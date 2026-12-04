"use client";

import { useState } from "react";
import { Download, Palette } from "lucide-react";
import { storageFileUrl } from "@/lib/api";
import type { StudioAsset } from "@/lib/types";

export function BannerStudioPage({
  banners,
  selectedLanguages,
  busy,
  onGenerate,
}: {
  banners: StudioAsset[];
  selectedLanguages: string[];
  busy: string | null;
  onGenerate: (body: Record<string, unknown>) => Promise<void>;
}) {
  const [channelName, setChannelName] = useState("TubePilot AI");
  const [tagline, setTagline] = useState("Your Channel. Your AI. Your Growth.");
  const [lang, setLang] = useState(selectedLanguages[0] || "en");
  const [ytHandle, setYtHandle] = useState("@tubepilotai");
  const [xHandle, setXHandle] = useState("@tubepilotai");
  const [variation, setVariation] = useState("cyber_grid");
  const [showGuides, setShowGuides] = useState(true);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">YouTube Banner Generator (2560×1440 + Safe-Area Preview)</h2>
        <p className="mt-1 text-sm text-slate-400">
          Build official 2560×1440 YouTube channel art with mobile (1546×423) and desktop safe-area previews, social handles, and multilingual adaptation.
        </p>
      </div>

      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="grid gap-3 md:grid-cols-3">
          <input
            value={channelName}
            onChange={(e) => setChannelName(e.target.value)}
            placeholder="Channel name"
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          />
          <input
            value={tagline}
            onChange={(e) => setTagline(e.target.value)}
            placeholder="Tagline (EN / BN / HI)"
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          />
          <select
            value={lang}
            onChange={(e) => setLang(e.target.value)}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          >
            {["en", "bn", "hi", "ur", "ar", "es", "fr", "pt", "ta", "te"].map((c) => (
              <option key={c} value={c}>{c.toUpperCase()}</option>
            ))}
          </select>
        </div>

        <div className="grid gap-3 md:grid-cols-3">
          <input
            value={ytHandle}
            onChange={(e) => setYtHandle(e.target.value)}
            placeholder="YouTube @handle"
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          />
          <input
            value={xHandle}
            onChange={(e) => setXHandle(e.target.value)}
            placeholder="Social handle"
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          />
          <select
            value={variation}
            onChange={(e) => setVariation(e.target.value)}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          >
            <option value="cyber_grid">Cyber Grid Lighting</option>
            <option value="minimal_studio">Minimal Dark Studio</option>
            <option value="creator_gradient">Creator Gradient</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-slate-300">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={showGuides} onChange={(e) => setShowGuides(e.target.checked)} className="accent-cyan-400" />
            <span>Render Mobile (1546×423) & Desktop (2560×423) safe-zone overlay guides on preview</span>
          </label>
          <button
            onClick={() =>
              onGenerate({
                channel_name: channelName,
                tagline,
                language: lang,
                social_handles: { youtube: ytHandle, social: xHandle },
                variation,
                show_safe_guides: showGuides,
              })
            }
            disabled={busy !== null}
            className="neon-gradient-btn inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold disabled:opacity-50"
          >
            <Palette className="h-4 w-4" />
            {busy === "banners" ? "Rendering Banner..." : "Generate 2560×1440 Banner"}
          </button>
        </div>
      </div>

      <div className="space-y-4">
        {banners.map((b) => {
          const url = storageFileUrl(b.file_path) || "";
          return (
            <div key={b.id} className="glass-card rounded-2xl p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div>
                  <span className="font-semibold text-white">{b.concept_title}</span>
                  <span className="ml-2 text-slate-400">{b.width}×{b.height} • {b.provider_used}</span>
                </div>
                <a href={url} download className="inline-flex items-center gap-1 rounded-lg bg-cyan-500/20 px-3 py-1.5 text-xs font-semibold text-cyan-300">
                  <Download className="h-3.5 w-3.5" /> Download 2560×1440 PNG
                </a>
              </div>
              <img src={url} alt={b.concept_title} className="w-full rounded-xl border border-white/10" />
            </div>
          );
        })}
      </div>
    </div>
  );
}
