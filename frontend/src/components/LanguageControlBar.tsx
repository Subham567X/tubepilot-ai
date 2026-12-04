"use client";

import { Globe2 } from "lucide-react";
import type { LanguageOption } from "@/lib/types";

const DEFAULT_LANGS: LanguageOption[] = [
  { code: "en", name: "English", native: "English", dir: "ltr" },
  { code: "bn", name: "Bengali", native: "বাংলা", dir: "ltr" },
  { code: "hi", name: "Hindi", native: "हिन्दी", dir: "ltr" },
  { code: "ur", name: "Urdu", native: "اردو", dir: "rtl" },
  { code: "ar", name: "Arabic", native: "العربية", dir: "rtl" },
  { code: "es", name: "Spanish", native: "Español", dir: "ltr" },
  { code: "fr", name: "French", native: "Français", dir: "ltr" },
  { code: "pt", name: "Portuguese", native: "Português", dir: "ltr" },
  { code: "ta", name: "Tamil", native: "தமிழ்", dir: "ltr" },
  { code: "te", name: "Telugu", native: "తెలుగు", dir: "ltr" },
];

export function LanguageControlBar({
  selectedLanguages,
  onToggleLanguage,
  availableLanguages,
}: {
  selectedLanguages: string[];
  onToggleLanguage: (code: string) => void;
  availableLanguages: LanguageOption[];
}) {
  const langs = availableLanguages.length > 0 ? availableLanguages : DEFAULT_LANGS;

  return (
    <div className="glass-panel mb-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-3">
      <div className="flex items-center gap-2.5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-violet-500/20 text-violet-300 ring-1 ring-violet-400/30">
          <Globe2 className="h-4 w-4" />
        </div>
        <div>
          <div className="text-xs font-semibold text-white">Multilingual Control Center</div>
          <div className="text-[11px] text-slate-400">
            Active: {selectedLanguages.map((c) => c.toUpperCase()).join(", ")} — drives Branding, SEO, Thumbnails & Banners
          </div>
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {langs.map((l) => {
          const active = selectedLanguages.includes(l.code);
          return (
            <button
              key={l.code}
              onClick={() => onToggleLanguage(l.code)}
              className={`rounded-lg px-2.5 py-1 text-xs font-medium transition ${
                active
                  ? "bg-gradient-to-r from-cyan-400/25 to-violet-500/25 text-cyan-200 ring-1 ring-cyan-400/50"
                  : "border border-white/10 bg-slate-950/60 text-slate-400 hover:text-slate-200"
              }`}
              title={l.name}
            >
              {l.native} <span className="text-[10px] opacity-70">({l.code})</span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
