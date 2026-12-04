"use client";

import { useState } from "react";
import { Archive, FolderTree, RefreshCw, Upload } from "lucide-react";
import type { DriveSource, MediaAsset, OAuthConnection } from "@/lib/types";

export function DriveScannerTab({
  sources,
  assets,
  connections,
  busy,
  onCreateSource,
  onScanSource,
  onUploadFile,
  onRenameAsset,
  onAnalyzeAsset,
}: {
  sources: DriveSource[];
  assets: MediaAsset[];
  connections: OAuthConnection[];
  busy: string | null;
  onCreateSource: (body: { source_type: string; name: string; root_ref: string; oauth_connection_id?: string | null }) => void;
  onScanSource: (id: string) => void;
  onUploadFile: (file: File, sourceName: string) => void;
  onRenameAsset: (id: string, confirmDestructive: boolean, newName?: string) => void;
  onAnalyzeAsset: (id: string) => void;
}) {
  const [sourceType, setSourceType] = useState<"google_drive" | "local_folder">("local_folder");
  const [name, setName] = useState("Creator Drive Workspace");
  const [rootRef, setRootRef] = useState("root");
  const [connId, setConnId] = useState("");
  const [filterType, setFilterType] = useState("all");
  const [uploadName, setUploadName] = useState("Uploaded ZIP / Media Pack");

  const activeConns = connections.filter((c) => c.status === "connected");
  const filteredAssets = filterType === "all" ? assets : assets.filter((a) => a.media_type === filterType);
  const latestSuggestedTree = sources.find((s) => s.folder_structure_suggestion?.folders)?.folder_structure_suggestion;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Google Drive & ZIP Archive Intelligence</h2>
        <p className="mt-1 text-sm text-slate-400">
          Recursively scans folders, subfolders, and nested ZIP archives, detects duplicates via SHA-256, and proposes clean naming without touching originals.
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Connect Folder / Google Drive */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h3 className="text-base font-semibold text-white">Add Source Folder</h3>
          <div className="mt-3 grid gap-3">
            <div className="grid grid-cols-2 gap-2">
              <select
                value={sourceType}
                onChange={(e) => setSourceType(e.target.value as "google_drive" | "local_folder")}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="local_folder">Local Media Directory</option>
                <option value="google_drive">Google Drive Folder (OAuth)</option>
              </select>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Source label"
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              />
            </div>
            <input
              value={rootRef}
              onChange={(e) => setRootRef(e.target.value)}
              placeholder={sourceType === "google_drive" ? "Google Drive Folder ID (or 'root')" : "Absolute local folder path"}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            {sourceType === "google_drive" && (
              <select
                value={connId}
                onChange={(e) => setConnId(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value="">Select connected Google OAuth account...</option>
                {activeConns.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.account_email || c.channel_title || c.id}
                  </option>
                ))}
              </select>
            )}
            <button
              onClick={() =>
                onCreateSource({
                  source_type: sourceType,
                  name,
                  root_ref: rootRef,
                  oauth_connection_id: sourceType === "google_drive" ? connId || null : null,
                })
              }
              disabled={busy !== null || !name.trim() || !rootRef.trim()}
              className="rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-sky-400 disabled:opacity-50"
            >
              Connect & Save Source
            </button>
          </div>
        </div>

        {/* Upload Video or ZIP directly */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h3 className="flex items-center gap-2 text-base font-semibold text-white">
            <Archive className="h-4 w-4 text-sky-400" />
            Upload Video or ZIP Archive for Recursive Inspection
          </h3>
          <p className="mt-1 text-xs text-slate-400">
            Supports MP4/MOV/MKV/Audio/Docs and nested .zip bundles with Zip-Slip path protection.
          </p>
          <div className="mt-3 space-y-3">
            <input
              value={uploadName}
              onChange={(e) => setUploadName(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              placeholder="Archive / Upload batch name"
            />
            <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-slate-700 bg-slate-950/60 p-5 text-sm text-slate-300 hover:border-sky-500/50">
              <Upload className="h-4 w-4 text-sky-400" />
              <span>{busy === "upload" ? "Uploading & scanning..." : "Choose .zip, .mp4, .mov, or media file"}</span>
              <input
                type="file"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) onUploadFile(file, uploadName);
                }}
              />
            </label>
          </div>
        </div>
      </div>

      {/* Connected Sources */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
        <h3 className="mb-3 text-base font-semibold text-white">Connected Sources ({sources.length})</h3>
        {sources.length === 0 ? (
          <p className="text-sm text-slate-500">No sources connected yet. Add a folder, upload a ZIP, or load the Sample FFmpeg Library from Overview.</p>
        ) : (
          <div className="grid gap-3 md:grid-cols-2">
            {sources.map((s) => (
              <div key={s.id} className="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/70 p-3.5">
                <div className="min-w-0">
                  <div className="truncate text-sm font-semibold text-white">{s.name}</div>
                  <div className="truncate text-xs text-slate-400">
                    {s.source_type} • {s.root_ref}
                  </div>
                </div>
                <button
                  onClick={() => onScanSource(s.id)}
                  disabled={busy !== null}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-sky-300 hover:bg-slate-800"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Rescan
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Recommended Professional Folder Structure */}
      {latestSuggestedTree?.folders && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h3 className="mb-3 flex items-center gap-2 text-base font-semibold text-white">
            <FolderTree className="h-4 w-4 text-emerald-400" />
            AI Recommended Folder Structure ({latestSuggestedTree.recommended_root})
          </h3>
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            {Object.entries(latestSuggestedTree.folders).map(([folder, info]) => (
              <div key={folder} className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
                <div className="flex items-center justify-between font-semibold text-sky-300">
                  <span>{folder}</span>
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">{info.count}</span>
                </div>
                <ul className="mt-1.5 space-y-0.5 text-[11px] text-slate-400">
                  {info.sample_files.slice(0, 3).map((f) => (
                    <li key={f} className="truncate">• {f}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Asset Table */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-base font-semibold text-white">Discovered Files ({filteredAssets.length})</h3>
          <div className="flex flex-wrap gap-1.5">
            {["all", "video", "image", "audio", "document", "archive"].map((t) => (
              <button
                key={t}
                onClick={() => setFilterType(t)}
                className={`rounded-lg px-2.5 py-1 text-xs font-medium capitalize ${
                  filterType === t ? "bg-sky-500 text-slate-950" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                }`}
              >
                {t}
              </button>
            ))}
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2 pr-3">Original File</th>
                <th className="py-2 pr-3">Suggested Name & Folder</th>
                <th className="py-2 pr-3">Type / Specs</th>
                <th className="py-2 pr-3">Quality / Status</th>
                <th className="py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {filteredAssets.map((a) => (
                <tr key={a.id} className="hover:bg-slate-950/40">
                  <td className="py-2.5 pr-3">
                    <div className="font-medium text-white">{a.original_name}</div>
                    <div className="text-[11px] text-slate-500">
                      {a.archive_path ? `ZIP: ${a.archive_path}` : a.parent_folder}
                    </div>
                  </td>
                  <td className="py-2.5 pr-3">
                    <div className="text-sky-300">{a.suggested_name}</div>
                    <div className="text-[11px] text-slate-500">{a.suggested_folder}</div>
                  </td>
                  <td className="py-2.5 pr-3 text-slate-300">
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase">{a.media_type}</span>
                    {a.width && a.height ? ` ${a.width}x${a.height}` : ""}
                    {a.duration_sec ? ` • ${a.duration_sec.toFixed(1)}s` : ""}
                    {a.is_duplicate && (
                      <span className="ml-1.5 rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] text-amber-300">
                        DUPLICATE
                      </span>
                    )}
                  </td>
                  <td className="py-2.5 pr-3">
                    <span className="font-semibold text-slate-200">{a.quality_score ?? "—"}/100</span>
                    <div className="text-[11px] text-slate-500">{a.status}</div>
                  </td>
                  <td className="py-2.5 text-right">
                    <div className="inline-flex gap-1.5">
                      {a.media_type === "video" && (
                        <button
                          onClick={() => onAnalyzeAsset(a.id)}
                          className="rounded bg-sky-500/15 px-2.5 py-1 text-[11px] font-medium text-sky-300 hover:bg-sky-500/25"
                        >
                          Analyze
                        </button>
                      )}
                      <button
                        onClick={() => onRenameAsset(a.id, false, a.suggested_name || undefined)}
                        className="rounded bg-slate-800 px-2.5 py-1 text-[11px] text-slate-300 hover:bg-slate-700"
                      >
                        Keep Suggestion
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
