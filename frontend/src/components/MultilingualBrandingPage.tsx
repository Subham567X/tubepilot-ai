"use client";

import { useState } from "react";
import { Check, Copy, ExternalLink, Languages, MailCheck, Save, Sparkles } from "lucide-react";
import type { BrandingProfile } from "@/lib/types";

export function MultilingualBrandingPage({
  profiles,
  selectedLanguages,
  busy,
  onGenerate,
  onSaveLocalization,
  onCheckEmails,
}: {
  profiles: BrandingProfile[];
  selectedLanguages: string[];
  busy: string | null;
  onGenerate: (body: Record<string, unknown>) => Promise<void>;
  onSaveLocalization: (profileId: string, lang: string, body: Record<string, unknown>) => Promise<void>;
  onCheckEmails: (candidates: string[]) => Promise<BrandingProfile["email_check_results"]>;
}) {
  const [niche, setNiche] = useState("AI Automation, Tech & Creator Growth");
  const [audience, setAudience] = useState("Creators, developers, and digital builders");
  const [tone, setTone] = useState("Clear, futuristic, trustworthy, practical");
  const [keywords, setKeywords] = useState("ai automation, youtube growth, video editing, tutorials");
  const [customDomain, setCustomDomain] = useState("");
  const [activeLangTab, setActiveLangTab] = useState<string>("");
  const [editDraft, setEditDraft] = useState<Record<string, string>>({});
  const [copiedField, setCopiedField] = useState<string | null>(null);
  const [emailInput, setEmailInput] = useState("tubepilot.media@gmail.com, tubepilot.official@gmail.com, tubepilot.studio@gmail.com, contact.tubepilot@gmail.com");
  const [emailResults, setEmailResults] = useState<BrandingProfile["email_check_results"] | null>(null);

  const active = profiles.find((p) => p.is_active) || profiles[0] || null;
  const availableLocKeys = active ? Object.keys(active.localized_content || {}) : [];
  const currentLang = (activeLangTab && availableLocKeys.includes(activeLangTab) ? activeLangTab : availableLocKeys[0]) || "en";
  const currentLoc = active?.localized_content?.[currentLang];

  const copyText = (key: string, val: string) => {
    navigator.clipboard.writeText(val);
    setCopiedField(key);
    setTimeout(() => setCopiedField(null), 1500);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Advanced Multilingual Branding & Brand Email System</h2>
        <p className="mt-1 text-sm text-slate-400">
          Generates natural channel names, descriptions, About sections, taglines, brand identity, audience profiles, and intros across {selectedLanguages.map((l) => l.toUpperCase()).join(", ")}, with separate copy & edit per language.
        </p>
      </div>

      <div className="glass-panel rounded-2xl p-5 space-y-3">
        <div className="grid gap-3 md:grid-cols-2">
          <input value={niche} onChange={(e) => setNiche(e.target.value)} placeholder="Channel niche" className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white" />
          <input value={audience} onChange={(e) => setAudience(e.target.value)} placeholder="Target audience" className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white" />
          <input value={tone} onChange={(e) => setTone(e.target.value)} placeholder="Brand voice & personality" className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white" />
          <input value={customDomain} onChange={(e) => setCustomDomain(e.target.value)} placeholder="Optional custom domain (e.g. tubepilot.io)" className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white" />
        </div>
        <input value={keywords} onChange={(e) => setKeywords(e.target.value)} placeholder="Preferred keywords (comma-separated)" className="w-full rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white" />
        <button
          onClick={() =>
            onGenerate({
              niche,
              target_audience: audience,
              tone,
              preferred_keywords: keywords.split(",").map((k) => k.trim()).filter(Boolean),
              custom_domain: customDomain || null,
              languages: selectedLanguages,
            })
          }
          disabled={busy !== null}
          className="neon-gradient-btn inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-bold disabled:opacity-50"
        >
          <Sparkles className="h-4 w-4" />
          {busy === "branding" ? "Generating Multilingual Package..." : `Generate Branding for (${selectedLanguages.map((l) => l.toUpperCase()).join(", ")})`}
        </button>
      </div>

      {active && currentLoc && (
        <div className="glass-panel rounded-2xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Languages className="h-4 w-4 text-cyan-400" />
              <span className="text-sm font-semibold text-white">{active.channel_name} ({active.handle})</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {availableLocKeys.map((code) => (
                <button
                  key={code}
                  onClick={() => {
                    setActiveLangTab(code);
                    setEditDraft({});
                  }}
                  className={`rounded-lg px-3 py-1 text-xs font-semibold ${
                    currentLang === code
                      ? "bg-gradient-to-r from-cyan-500/25 to-violet-500/25 text-cyan-200 ring-1 ring-cyan-400/50"
                      : "bg-slate-950/60 text-slate-400"
                  }`}
                >
                  {active.localized_content[code]?.language_name || code.toUpperCase()} ({code})
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            {(
              [
                ["tagline", "Channel Tagline", currentLoc.tagline],
                ["channel_intro", "Channel Introduction", currentLoc.channel_intro],
                ["description", "Channel Description", currentLoc.description],
                ["about_text", "SEO About Section", currentLoc.about_text],
                ["brand_identity", "Brand Identity", currentLoc.brand_identity],
                ["target_audience_profile", "Target Audience Profile", currentLoc.target_audience_profile],
                ["brand_voice", "Brand Voice & Personality", currentLoc.brand_voice],
                ["category", "Channel Category", currentLoc.category],
              ] as const
            ).map(([field, label, originalVal]) => {
              const value = editDraft[field] ?? originalVal ?? "";
              return (
                <div key={field} className="glass-card rounded-xl p-3 text-xs">
                  <div className="mb-1.5 flex items-center justify-between">
                    <span className="font-semibold text-cyan-300">{label} ({currentLang.toUpperCase()})</span>
                    <div className="flex gap-1.5">
                      <button
                        onClick={() => copyText(`${currentLang}-${field}`, value)}
                        className="inline-flex items-center gap-1 rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-200 hover:bg-slate-700"
                      >
                        {copiedField === `${currentLang}-${field}` ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
                        Copy
                      </button>
                    </div>
                  </div>
                  <textarea
                    rows={field === "description" || field === "about_text" ? 3 : 2}
                    value={value}
                    onChange={(e) => setEditDraft((prev) => ({ ...prev, [field]: e.target.value }))}
                    className="w-full rounded-lg border border-white/10 bg-slate-950/70 p-2 text-xs text-slate-100"
                  />
                </div>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="text-xs text-slate-400">
              <strong className="text-slate-200">Channel Name Ideas:</strong> {currentLoc.channel_names?.join(" • ")}
            </div>
            <button
              onClick={() => Object.keys(editDraft).length > 0 && onSaveLocalization(active.id, currentLang, editDraft)}
              disabled={Object.keys(editDraft).length === 0 || busy !== null}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500/20 px-3.5 py-2 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/30 disabled:opacity-40"
            >
              <Save className="h-3.5 w-3.5" /> Save {currentLang.toUpperCase()} Edits
            </button>
          </div>
        </div>
      )}

      {/* Brand Email Recommendation System */}
      <div className="glass-panel rounded-2xl p-5">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
          <MailCheck className="h-4 w-4 text-cyan-400" />
          Brand Email Recommendation & Availability System
        </h3>
        <p className="mt-1 text-xs text-slate-400">
          Validates syntax and DNS MX records and provides secure provider signup links. TubePilot AI never claims an email has been created until provider verification completes.
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          <input
            value={emailInput}
            onChange={(e) => setEmailInput(e.target.value)}
            className="min-w-[260px] flex-1 rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-xs text-white"
          />
          <button
            onClick={async () => setEmailResults(await onCheckEmails(emailInput.split(",").map((s) => s.trim()).filter(Boolean)))}
            className="rounded-xl border border-cyan-400/30 bg-cyan-500/15 px-4 py-2 text-xs font-semibold text-cyan-300"
          >
            Check DNS / Availability
          </button>
        </div>

        <div className="mt-4 grid gap-3 md:grid-cols-2">
          {(emailResults || active?.email_check_results || []).map((em) => (
            <div key={em.email} className="glass-card rounded-xl p-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-white">{em.email}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-amber-300">{em.status}</span>
              </div>
              <p className="mt-1 text-slate-400">{em.guidance}</p>
              <a href={em.authorization_workflow_url} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1 text-cyan-300 hover:underline">
                Open Official Provider Signup <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
