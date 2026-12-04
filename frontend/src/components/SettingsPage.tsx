"use client";

import { useState } from "react";
import { Cloud, OctagonAlert, RefreshCw, ShieldCheck, Unplug } from "lucide-react";
import { api } from "@/lib/api";
import type { ActivityLog, CapabilityStatus, OAuthConnection, UpdateManifest } from "@/lib/types";

export function SettingsPage({
  capabilities,
  connections,
  logs,
  onConnectGoogle,
  onRevokeConnection,
  onResolveLog,
}: {
  capabilities: CapabilityStatus | null;
  connections: OAuthConnection[];
  logs: ActivityLog[];
  onConnectGoogle: () => void;
  onRevokeConnection: (id: string) => Promise<void>;
  onResolveLog: (id: string) => Promise<void>;
}) {
  const [updateInfo, setUpdateInfo] = useState<UpdateManifest | null>(null);
  const [checkingUpdate, setCheckingUpdate] = useState(false);

  const checkUpdates = async () => {
    setCheckingUpdate(true);
    try {
      setUpdateInfo(await api.checkUpdates("1.2.0"));
    } finally {
      setCheckingUpdate(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Settings, OAuth Security & Activity Logs</h2>
        <p className="mt-1 text-sm text-slate-400">
          Manage Fernet-encrypted OAuth 2.0 connections, inspect external API/quota requirements, and audit system logs.
        </p>
      </div>

      {/* OAuth Connections */}
      <div className="glass-panel rounded-2xl p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
              <ShieldCheck className="h-4 w-4 text-cyan-400" />
              Google Drive & YouTube OAuth 2.0 Connections
            </h3>
            <p className="text-xs text-slate-400">
              Tokens are encrypted with Fernet at rest. Passwords are never requested or stored.
            </p>
          </div>
          <button
            onClick={onConnectGoogle}
            className="neon-gradient-btn inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold"
          >
            <Cloud className="h-3.5 w-3.5" /> Connect Google Account
          </button>
        </div>

        {connections.length === 0 ? (
          <p className="text-xs text-slate-500">No Google OAuth accounts connected yet.</p>
        ) : (
          <div className="space-y-2">
            {connections.map((c) => (
              <div key={c.id} className="glass-card flex flex-wrap items-center justify-between gap-2 rounded-xl p-3 text-xs">
                <div>
                  <div className="font-semibold text-white">
                    {c.account_email || c.provider} {c.channel_title ? `• ${c.channel_title}` : ""}
                  </div>
                  <div className="text-slate-400">Status: {c.status} • Scopes: {c.scopes.length}</div>
                </div>
                {c.status === "connected" && (
                  <button
                    onClick={() => onRevokeConnection(c.id)}
                    className="inline-flex items-center gap-1 rounded-lg bg-rose-500/20 px-2.5 py-1 text-rose-300"
                  >
                    <Unplug className="h-3.5 w-3.5" /> Revoke
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* External API Requirements */}
      <div className="glass-panel rounded-2xl p-5">
        <h3 className="mb-3 text-sm font-semibold text-white">External Integrations, Keys, Free Tiers & Quotas</h3>
        <div className="grid gap-3 md:grid-cols-2">
          {capabilities?.external_requirements.map((r) => (
            <div key={r.name} className="glass-card rounded-xl p-3.5 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-white">{r.name}</span>
                <span className={`rounded-full px-2 py-0.5 text-[10px] ${r.configured ? "bg-emerald-500/20 text-emerald-300" : "bg-amber-500/20 text-amber-300"}`}>
                  {r.configured ? "Configured" : "Needs Env Key"}
                </span>
              </div>
              <p className="mt-1 text-slate-400">{r.setup_note}</p>
              <p className="mt-1 text-[11px] text-slate-500">{r.paid_or_quota}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Live Release & Update Verification */}
      <div className="glass-panel rounded-2xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold text-white">Application Updates & Release Integrity</h3>
            <p className="text-xs text-slate-400">
              Verifies latest releases from GitHub Releases API or manifest; untrusted updates are never installed.
            </p>
          </div>
          <button
            onClick={checkUpdates}
            disabled={checkingUpdate}
            className="inline-flex items-center gap-1.5 rounded-xl border border-cyan-400/30 bg-cyan-500/15 px-3.5 py-2 text-xs font-semibold text-cyan-300"
          >
            <RefreshCw className="h-3.5 w-3.5" /> {checkingUpdate ? "Checking..." : "Check for Updates"}
          </button>
        </div>
        {updateInfo && (
          <div className="glass-card mt-3 rounded-xl p-3 text-xs space-y-1">
            <div className="font-semibold text-white">
              Installed: v{updateInfo.current_version} • Latest: v{updateInfo.latest_version} ({updateInfo.source})
            </div>
            <div className="text-slate-300">{updateInfo.release_notes}</div>
            <div className="text-slate-400">Policy: {updateInfo.signature_policy}</div>
            <div className="text-slate-400">Rollback: {updateInfo.rollback_guidance}</div>
          </div>
        )}
      </div>

      {/* Activity & Error Logs */}
      <div className="glass-panel rounded-2xl p-5">
        <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
          <OctagonAlert className="h-4 w-4 text-amber-400" />
          System Audit & Error Notifications ({logs.length})
        </h3>
        <div className="max-h-96 space-y-2 overflow-y-auto pr-1">
          {logs.map((l) => (
            <div
              key={l.id}
              className={`flex items-start justify-between gap-2 rounded-xl border p-2.5 text-xs ${
                l.level === "error" && !l.resolved
                  ? "border-rose-500/40 bg-rose-950/30"
                  : "border-white/10 bg-slate-950/60"
              }`}
            >
              <div>
                <span className="mr-2 rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-cyan-300">{l.category}</span>
                <span className="text-slate-200">{l.message}</span>
              </div>
              {l.level === "error" && !l.resolved && (
                <button
                  onClick={() => onResolveLog(l.id)}
                  className="shrink-0 rounded bg-slate-800 px-2 py-0.5 text-[10px] text-emerald-300"
                >
                  Resolve
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
