"use client";

import { useState } from "react";
import { Copy, Download, Sparkles } from "lucide-react";
import { storageFileUrl } from "@/lib/api";
import type { StudioAsset } from "@/lib/types";

export function LogoStudioPage({
  logos,
  busy,
  onGenerate,
}: {
  logos: StudioAsset[];
  busy: string | null;
  onGenerate: (body: Record<string, unknown>) => Promise<void>;
}) {
  const [channelName, setChannelName] = useState("TubePilot AI");
  const [tagline, setTagline] = useState("Your Channel. Your AI. Your Growth.");
  const [style, setStyle] = useState("modern_tech");
  const [layout, setLayout] = useState("badge");
  const [icon, setIcon] = useState("play_spark");
  const [primary, setPrimary] = useState("#090D1F");
  const [accent, setAccent] = useState("#22D3EE");
  const [secondary, setSecondary] = useState("#8B5CF6");
  const [transparentBg, setTransparentBg] = useState(true);
  const [useExternalAi, setUseExternalAi] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">AI Logo Generator (Transparent PNG + Prompt Studio)</h2>
        <p className="mt-1 text-sm text-slate-400">
          Create minimalist, modern tech, gaming, educational, entertainment, or business logos with transparent backgrounds and reusable AI image prompts.
        </p>
      </div>

      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="grid gap-3 md:grid-cols-4">
          <input
            value={channelName}
            onChange={(e) => setChannelName(e.target.value)}
            placeholder="Channel name"
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          />
          <select
            value={style}
            onChange={(e) => setStyle(e.target.value)}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          >
            <option value="modern_tech">Modern Technology</option>
            <option value="minimalist">Minimalist</option>
            <option value="gaming">Gaming</option>
            <option value="educational">Educational</option>
            <option value="entertainment">Entertainment</option>
            <option value="business">Business</option>
          </select>
          <select
            value={layout}
            onChange={(e) => setLayout(e.target.value)}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          >
            <option value="badge">Rounded Badge</option>
            <option value="monogram">Circle Monogram</option>
            <option value="emblem">Double Emblem</option>
            <option value="split">Wide Split Lockup</option>
          </select>
          <select
            value={icon}
            onChange={(e) => setIcon(e.target.value)}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          >
            <option value="play_spark">Play + Spark Icon</option>
            <option value="bolt">Electric Bolt</option>
            <option value="cube">Isometric Tech Cube</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-4 text-xs text-slate-300">
          <label className="flex items-center gap-1.5">
            <span>Primary</span>
            <input type="color" value={primary} onChange={(e) => setPrimary(e.target.value)} className="h-7 w-9" />
          </label>
          <label className="flex items-center gap-1.5">
            <span>Cyan Accent</span>
            <input type="color" value={accent} onChange={(e) => setAccent(e.target.value)} className="h-7 w-9" />
          </label>
          <label className="flex items-center gap-1.5">
            <span>Purple</span>
            <input type="color" value={secondary} onChange={(e) => setSecondary(e.target.value)} className="h-7 w-9" />
          </label>
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={transparentBg} onChange={(e) => setTransparentBg(e.target.checked)} className="accent-cyan-400" />
            <span>Transparent PNG Background</span>
          </label>
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={useExternalAi} onChange={(e) => setUseExternalAi(e.target.checked)} className="accent-cyan-400" />
            <span>Try Hugging Face FLUX if configured</span>
          </label>
        </div>

        <button
          onClick={() =>
            onGenerate({
              channel_name: channelName,
              tagline,
              niche_style: style,
              layout,
              icon_symbol: icon,
              primary_color: primary,
              accent_color: accent,
              secondary_color: secondary,
              transparent_bg: transparentBg,
              use_external_ai: useExternalAi,
            })
          }
          disabled={busy !== null}
          className="neon-gradient-btn inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold disabled:opacity-50"
        >
          <Sparkles className="h-4 w-4" />
          {busy === "logos" ? "Generating Logo..." : "Generate Channel Logo"}
        </button>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {logos.map((l) => {
          const url = storageFileUrl(l.file_path) || "";
          return (
            <div key={l.id} className="glass-card rounded-2xl p-4">
              <div className="flex items-center gap-4">
                <div className="rounded-xl border border-white/10 bg-[repeating-conic-gradient(#1e293b_0%_25%,#0f172a_0%_50%)] bg-[length:16px_16px] p-2">
                  <img src={url} alt={l.concept_title} className="h-24 w-24 object-contain" />
                </div>
                <div className="min-w-0 flex-1 text-xs">
                  <div className="truncate font-semibold text-white">{l.concept_title}</div>
                  <div className="text-[11px] text-slate-400">
                    {l.width}×{l.height} • {l.transparent_bg ? "Transparent RGBA" : "Solid"} • {l.provider_used}
                  </div>
                  <div className="mt-2 flex gap-2">
                    <a href={url} download className="inline-flex items-center gap-1 rounded-lg bg-cyan-500/20 px-2.5 py-1 text-[11px] text-cyan-300">
                      <Download className="h-3 w-3" /> Download PNG
                    </a>
                    {l.prompt_used && (
                      <button
                        onClick={() => {
                          navigator.clipboard.writeText(l.prompt_used || "");
                          setCopiedId(l.id);
                        }}
                        className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2.5 py-1 text-[11px] text-slate-300"
                      >
                        <Copy className="h-3 w-3" /> {copiedId === l.id ? "Copied" : "Copy Prompt"}
                      </button>
                    )}
                  </div>
                </div>
              </div>
              {l.prompt_used && (
                <p className="mt-3 rounded-lg bg-slate-950/70 p-2 text-[11px] text-slate-400">{l.prompt_used}</p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
