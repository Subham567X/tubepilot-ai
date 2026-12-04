"use client";

import { useEffect, useState } from "react";
import { Check, Cloud, Copy, KeyRound, OctagonAlert, RefreshCw, Save, ShieldCheck, Unplug } from "lucide-react";
import { api } from "@/lib/api";
import type { ActivityLog, CapabilityStatus, CredentialsStatus, OAuthConnection, UpdateManifest } from "@/lib/types";

export function SettingsPage({
  capabilities,
  connections,
  logs,
  onConnectGoogle,
  onRevokeConnection,
  onResolveLog,
  onCredentialsSaved,
}: {
  capabilities: CapabilityStatus | null;
  connections: OAuthConnection[];
  logs: ActivityLog[];
  onConnectGoogle: () => void;
  onRevokeConnection: (id: string) => Promise<void>;
  onResolveLog: (id: string) => Promise<void>;
  onCredentialsSaved: () => Promise<void>;
}) {
  const [updateInfo, setUpdateInfo] = useState<UpdateManifest | null>(null);
  const [checkingUpdate, setCheckingUpdate] = useState(false);

  const [credStatus, setCredStatus] = useState<CredentialsStatus | null>(null);
  const [clientId, setClientId] = useState("");
  const [clientSecret, setClientSecret] = useState("");
  const [redirectUri, setRedirectUri] = useState("");
  const [geminiKey, setGeminiKey] = useState("");
  const [openaiKey, setOpenaiKey] = useState("");
  const [hfToken, setHfToken] = useState("");
  const [savingCreds, setSavingCreds] = useState(false);
  const [credMsg, setCredMsg] = useState<string | null>(null);
  const [copiedUri, setCopiedUri] = useState(false);

  useEffect(() => {
    api.getCredentials().then((st) => {
      setCredStatus(st);
      setRedirectUri(st.google_redirect_uri);
    }).catch(() => undefined);
  }, []);

  const handleSaveCreds = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingCreds(true);
    setCredMsg(null);
    try {
      const updated = await api.saveCredentials({
        google_client_id: clientId || null,
        google_client_secret: clientSecret || null,
        google_redirect_uri: redirectUri || null,
        gemini_api_key: geminiKey || null,
        openai_api_key: openaiKey || null,
        hf_api_token: hfToken || null,
      });
      setCredStatus(updated);
      setClientId("");
      setClientSecret("");
      setGeminiKey("");
      setOpenaiKey("");
      setHfToken("");
      await onCredentialsSaved();
      setCredMsg("Credentials encrypted & activated immediately. You can click 'Connect Google Account' now.");
    } catch (err) {
      setCredMsg(`Save failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setSavingCreds(false);
    }
  };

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
          Configure encrypted Google OAuth & AI API credentials, manage OAuth connections, and audit system logs.
        </p>
      </div>

      {/* In-App Encrypted Credentials Manager */}
      <form onSubmit={handleSaveCreds} className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
              <KeyRound className="h-4 w-4 text-cyan-400" />
              Google OAuth & AI API Credentials (Encrypted at Rest)
            </h3>
            <p className="text-xs text-slate-400">
              Create a Web OAuth 2.0 Client in{" "}
              <a
                href="https://console.cloud.google.com/apis/credentials"
                target="_blank"
                rel="noreferrer"
                className="text-cyan-300 underline"
              >
                Google Cloud Console
              </a>{" "}
              (enable Google Drive API, YouTube Data API v3, and YouTube Analytics API).
            </p>
          </div>
          {credStatus && (
            <span
              className={`rounded-full px-3 py-1 text-[11px] font-semibold ${
                credStatus.google_client_id_set && credStatus.google_client_secret_set
                  ? "bg-emerald-500/20 text-emerald-300"
                  : "bg-amber-500/20 text-amber-300"
              }`}
            >
              {credStatus.google_client_id_set && credStatus.google_client_secret_set
                ? `Google OAuth Ready (${credStatus.google_client_id_preview})`
                : "Google OAuth Needs Client ID & Secret"}
            </span>
          )}
        </div>

        {credStatus && (
          <div className="glass-card flex flex-wrap items-center justify-between gap-2 rounded-xl p-3 text-xs">
            <div>
              <span className="font-semibold text-cyan-300">Authorized Redirect URI to add in Google Cloud: </span>
              <code className="text-white">{credStatus.google_redirect_uri}</code>
            </div>
            <button
              type="button"
              onClick={() => {
                navigator.clipboard.writeText(credStatus.google_redirect_uri);
                setCopiedUri(true);
                setTimeout(() => setCopiedUri(false), 1500);
              }}
              className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200"
            >
              {copiedUri ? <Check className="h-3 w-3 text-emerald-400" /> : <Copy className="h-3 w-3" />}
              Copy URI
            </button>
          </div>
        )}

        <div className="grid gap-3 md:grid-cols-2 text-xs">
          <input
            value={clientId}
            onChange={(e) => setClientId(e.target.value)}
            placeholder={credStatus?.google_client_id_set ? "Google Client ID (already set — paste to replace)" : "GOOGLE_CLIENT_ID (*.apps.googleusercontent.com)"}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white"
          />
          <input
            type="password"
            value={clientSecret}
            onChange={(e) => setClientSecret(e.target.value)}
            placeholder={credStatus?.google_client_secret_set ? "Google Client Secret (already set — paste to replace)" : "GOOGLE_CLIENT_SECRET"}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white"
          />
          <input
            value={redirectUri}
            onChange={(e) => setRedirectUri(e.target.value)}
            placeholder="GOOGLE_REDIRECT_URI"
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white"
          />
          <input
            type="password"
            value={geminiKey}
            onChange={(e) => setGeminiKey(e.target.value)}
            placeholder={credStatus?.gemini_api_key_set ? "GEMINI_API_KEY (set — paste to replace)" : "Optional GEMINI_API_KEY"}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white"
          />
          <input
            type="password"
            value={openaiKey}
            onChange={(e) => setOpenaiKey(e.target.value)}
            placeholder={credStatus?.openai_api_key_set ? "OPENAI_API_KEY (set — paste to replace)" : "Optional OPENAI_API_KEY"}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white"
          />
          <input
            type="password"
            value={hfToken}
            onChange={(e) => setHfToken(e.target.value)}
            placeholder={credStatus?.hf_api_token_set ? "HF_API_TOKEN (set — paste to replace)" : "Optional HF_API_TOKEN (FLUX free-tier images)"}
            className="rounded-xl border border-white/15 bg-slate-950/70 px-3 py-2 text-white"
          />
        </div>

        {credMsg && <div className="rounded-xl border border-cyan-400/30 bg-cyan-950/40 p-2.5 text-xs text-cyan-200">{credMsg}</div>}

        <div className="flex flex-wrap gap-2">
          <button
            type="submit"
            disabled={savingCreds}
            className="neon-gradient-btn inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-bold disabled:opacity-50"
          >
            <Save className="h-3.5 w-3.5" /> {savingCreds ? "Saving..." : "Save & Activate Credentials"}
          </button>
          <button
            type="button"
            onClick={onConnectGoogle}
            className="inline-flex items-center gap-1.5 rounded-xl border border-cyan-400/30 bg-cyan-500/15 px-4 py-2 text-xs font-semibold text-cyan-300"
          >
            <Cloud className="h-3.5 w-3.5" /> Connect Google OAuth
          </button>
        </div>
      </form>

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
