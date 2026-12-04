"use client";

import { useState } from "react";
import { ArrowLeft, Laptop, Lock, Mail, User } from "lucide-react";
import { api } from "@/lib/api";
import type { UserAccount } from "@/lib/types";

export function LoginView({
  isDesktop,
  onAuthenticated,
  onSkip,
}: {
  isDesktop: boolean;
  onAuthenticated: (user: UserAccount, token: string) => void;
  onSkip: () => void;
}) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const deviceType = isDesktop ? "desktop" : "web";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res =
        mode === "register"
          ? await api.registerAccount({ email, full_name: fullName, password, device_type: deviceType })
          : await api.loginAccount({ email, password, device_type: deviceType });
      localStorage.setItem("tubepilot_token", res.access_token);
      onAuthenticated(res.user, res.access_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center p-6">
      <div className="glass-panel w-full max-w-md rounded-3xl p-7">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img src="/brand/tubepilot-logo.svg" alt="TubePilot AI" className="h-10 w-10" />
            <div>
              <h2 className="text-lg font-bold text-white">TubePilot Account Sync</h2>
              <p className="text-xs text-slate-400">Sync Web & Desktop settings securely</p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-cyan-500/15 px-2.5 py-1 text-[10px] font-semibold text-cyan-300">
            <Laptop className="h-3 w-3" /> {deviceType.toUpperCase()}
          </span>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-2 rounded-xl bg-slate-950/60 p-1 text-xs">
          <button
            onClick={() => setMode("login")}
            className={`rounded-lg py-2 font-semibold ${mode === "login" ? "bg-cyan-500/20 text-cyan-200" : "text-slate-400"}`}
          >
            Sign In
          </button>
          <button
            onClick={() => setMode("register")}
            className={`rounded-lg py-2 font-semibold ${mode === "register" ? "bg-violet-500/20 text-violet-200" : "text-slate-400"}`}
          >
            Create Account
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-3 text-xs">
          {mode === "register" && (
            <div className="relative">
              <User className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <input
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Full Name"
                className="w-full rounded-xl border border-white/15 bg-slate-950/70 py-2.5 pl-9 pr-3 text-white"
              />
            </div>
          )}
          <div className="relative">
            <Mail className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              required
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full rounded-xl border border-white/15 bg-slate-950/70 py-2.5 pl-9 pr-3 text-white"
            />
          </div>
          <div className="relative">
            <Lock className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              required
              minLength={6}
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password (min 6 characters)"
              className="w-full rounded-xl border border-white/15 bg-slate-950/70 py-2.5 pl-9 pr-3 text-white"
            />
          </div>

          {error && <div className="rounded-xl border border-rose-500/40 bg-rose-950/40 p-2.5 text-rose-200">{error}</div>}

          <button
            type="submit"
            disabled={loading}
            className="neon-gradient-btn w-full rounded-xl py-2.5 text-sm font-bold disabled:opacity-50"
          >
            {loading ? "Authenticating..." : mode === "login" ? "Sign In & Sync" : "Create Account & Sync"}
          </button>
        </form>

        <button
          onClick={onSkip}
          className="mt-4 inline-flex w-full items-center justify-center gap-1.5 text-xs text-slate-400 hover:text-cyan-300"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Continue without account sync
        </button>
      </div>
    </div>
  );
}
