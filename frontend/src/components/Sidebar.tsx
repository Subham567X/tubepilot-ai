"use client";

import {
  BarChart3,
  Bot,
  CalendarClock,
  Cpu,
  Film,
  FolderSearch,
  Image as ImageIcon,
  Languages,
  LayoutDashboard,
  Library,
  LogIn,
  Moon,
  Palette,
  SearchCheck,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
  UploadCloud,
} from "lucide-react";
import type { UserAccount } from "@/lib/types";

export type PageKey =
  | "dashboard"
  | "assistant"
  | "drive"
  | "library"
  | "analyzer"
  | "reedit"
  | "thumbnails"
  | "logos"
  | "banners"
  | "branding"
  | "seo"
  | "publisher"
  | "scheduler"
  | "analytics"
  | "settings";

const NAV_GROUPS: Array<{
  title: string;
  items: Array<{ key: PageKey; label: string; icon: React.ComponentType<{ className?: string }> }>;
}> = [
  {
    title: "Command",
    items: [
      { key: "dashboard", label: "Dashboard", icon: LayoutDashboard },
      { key: "assistant", label: "AI Assistant", icon: Bot },
      { key: "drive", label: "Drive Manager", icon: FolderSearch },
      { key: "library", label: "Video Library", icon: Library },
    ],
  },
  {
    title: "AI Video & Re-Edit",
    items: [
      { key: "analyzer", label: "AI Video Analyzer", icon: Cpu },
      { key: "reedit", label: "Re-Edit Studio", icon: Film },
    ],
  },
  {
    title: "Creative Studios",
    items: [
      { key: "thumbnails", label: "Thumbnail Studio", icon: ImageIcon },
      { key: "logos", label: "Logo Generator", icon: Sparkles },
      { key: "banners", label: "Banner Generator", icon: Palette },
    ],
  },
  {
    title: "Growth & Multilingual",
    items: [
      { key: "branding", label: "Multilingual Branding", icon: Languages },
      { key: "seo", label: "SEO Keyword Studio", icon: SearchCheck },
      { key: "publisher", label: "YouTube Publisher", icon: UploadCloud },
      { key: "scheduler", label: "Automation Scheduler", icon: CalendarClock },
      { key: "analytics", label: "Analytics", icon: BarChart3 },
      { key: "settings", label: "Settings", icon: Settings },
    ],
  },
];

export function Sidebar({
  activePage,
  onSelect,
  unresolvedAlerts,
  automationEnabled,
  theme,
  onToggleTheme,
  user,
  onOpenLogin,
  onSignOut,
}: {
  activePage: PageKey;
  onSelect: (page: PageKey) => void;
  unresolvedAlerts: number;
  automationEnabled: boolean;
  theme: "dark" | "light";
  onToggleTheme: () => void;
  user: UserAccount | null;
  onOpenLogin: () => void;
  onSignOut: () => void;
}) {
  return (
    <aside className="glass-panel flex w-full flex-col border-b border-white/10 p-4 lg:sticky lg:top-0 lg:h-screen lg:w-68 lg:overflow-y-auto lg:border-r lg:border-b-0">
      <div className="mb-4 flex items-center justify-between gap-2 px-1">
        <div className="flex items-center gap-2.5">
          <img src="/brand/tubepilot-logo.svg" alt="TubePilot AI" className="h-9 w-9 shrink-0" />
          <div>
            <h1 className="bg-gradient-to-r from-cyan-400 via-sky-300 to-violet-400 bg-clip-text text-base font-bold tracking-tight text-transparent">
              TubePilot AI
            </h1>
            <p className="text-[10px] font-medium text-slate-400">Your Channel. Your AI. Your Growth.</p>
          </div>
        </div>
        <button
          onClick={onToggleTheme}
          title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          className="rounded-lg border border-white/15 bg-slate-950/60 p-1.5 text-slate-300 hover:text-cyan-300"
        >
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>
      </div>

      <div className="space-y-4">
        {NAV_GROUPS.map((group) => (
          <div key={group.title}>
            <div className="mb-1 px-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
              {group.title}
            </div>
            <nav className="grid grid-cols-2 gap-1 sm:grid-cols-3 lg:flex lg:flex-col">
              {group.items.map(({ key, label, icon: Icon }) => {
                const active = activePage === key;
                return (
                  <button
                    key={key}
                    onClick={() => onSelect(key)}
                    className={`flex items-center justify-between rounded-xl px-3 py-2 text-left text-xs font-medium transition ${
                      active
                        ? "bg-gradient-to-r from-cyan-500/20 to-violet-500/20 text-cyan-300 ring-1 ring-cyan-400/35"
                        : "text-slate-400 hover:bg-white/5 hover:text-slate-100"
                    }`}
                  >
                    <span className="flex items-center gap-2.5 truncate">
                      <Icon className={`h-4 w-4 shrink-0 ${active ? "text-cyan-300" : "text-slate-500"}`} />
                      <span className="truncate">{label}</span>
                    </span>
                    {key === "settings" && unresolvedAlerts > 0 && (
                      <span className="ml-2 rounded-full bg-rose-500/25 px-1.5 py-0.5 text-[10px] font-semibold text-rose-300">
                        {unresolvedAlerts}
                      </span>
                    )}
                  </button>
                );
              })}
            </nav>
          </div>
        ))}
      </div>

      <div className="mt-5 space-y-2 rounded-xl border border-white/10 bg-slate-950/60 p-3 text-xs lg:mt-auto">
        {user ? (
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="truncate font-semibold text-white">{user.full_name}</div>
              <div className="truncate text-[10px] text-cyan-300">Synced ({user.last_device || "web"})</div>
            </div>
            <button onClick={onSignOut} className="text-[10px] text-slate-400 underline hover:text-rose-300">
              Sign out
            </button>
          </div>
        ) : (
          <button
            onClick={onOpenLogin}
            className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-cyan-500/15 py-1.5 text-[11px] font-semibold text-cyan-300 hover:bg-cyan-500/25"
          >
            <LogIn className="h-3.5 w-3.5" /> Sign In / Sync Account
          </button>
        )}

        <div className="flex items-center justify-between border-t border-white/10 pt-2">
          <span className="flex items-center gap-1.5 text-slate-400">
            <ShieldCheck className="h-3.5 w-3.5 text-cyan-400" />
            Engine
          </span>
          <span className={`font-semibold ${automationEnabled ? "text-emerald-400" : "text-amber-300"}`}>
            {automationEnabled ? "Scheduled" : "Approval Mode"}
          </span>
        </div>
      </div>
    </aside>
  );
}
