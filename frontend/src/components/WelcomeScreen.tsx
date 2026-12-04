"use client";

import { ArrowRight, LogIn, Sparkles } from "lucide-react";

export function WelcomeScreen({
  onEnterStudio,
  onOpenLogin,
}: {
  onEnterStudio: () => void;
  onOpenLogin: () => void;
}) {
  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden p-6 text-center">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(34,211,238,0.14),transparent_55%)]" />

      <div className="glass-panel relative z-10 max-w-2xl rounded-3xl p-8 sm:p-12">
        <div className="mx-auto mb-6 flex h-24 w-24 items-center justify-center rounded-3xl border border-cyan-400/30 bg-slate-950/80 p-3 shadow-2xl shadow-cyan-500/20 animate-float-slow">
          <img src="/brand/tubepilot-logo.svg" alt="TubePilot AI" className="h-full w-full" />
        </div>

        <span className="inline-flex items-center gap-1.5 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-3 py-1 text-xs font-semibold text-cyan-300">
          <Sparkles className="h-3.5 w-3.5" /> TubePilot AI v1.2.0 • Web & Desktop Sync
        </span>

        <h1 className="mt-4 bg-gradient-to-r from-cyan-300 via-sky-200 to-violet-300 bg-clip-text text-4xl font-extrabold tracking-tight text-transparent sm:text-5xl">
          TubePilot AI
        </h1>
        <p className="mt-2 text-base font-semibold text-cyan-300">
          Your Channel. Your AI. Your Growth.
        </p>
        <p className="mx-auto mt-4 max-w-lg text-sm leading-relaxed text-slate-400">
          Intelligent Google Drive & ZIP analysis, FFmpeg Re-Edit Studio, multilingual branding & SEO, AI Thumbnail/Logo/Banner studios, and authorized YouTube publishing.
        </p>

        <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
          <button
            onClick={onOpenLogin}
            className="neon-gradient-btn inline-flex items-center gap-2 rounded-xl px-6 py-3 text-sm font-bold shadow-lg shadow-cyan-500/25"
          >
            <LogIn className="h-4 w-4" />
            Sign In / Sync Account
          </button>
          <button
            onClick={onEnterStudio}
            className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-slate-950/70 px-6 py-3 text-sm font-semibold text-slate-200 hover:bg-slate-900"
          >
            Launch Local Workspace
            <ArrowRight className="h-4 w-4 text-cyan-400" />
          </button>
        </div>
      </div>
    </div>
  );
}
