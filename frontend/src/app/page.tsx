"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type {
  ActivityLog,
  AnalyticsSnapshot,
  AutomationPolicy,
  AutomationRun,
  BrandingProfile,
  CapabilityStatus,
  DriveSource,
  LanguageOption,
  LearningInsight,
  MediaAsset,
  OAuthConnection,
  PublishingHistory,
  SelectionCandidate,
  SeoMetadataVersion,
  StudioAsset,
  UploadJob,
  UserAccount,
  VideoVersion,
} from "@/lib/types";
import { AnalyticsTab } from "@/components/AnalyticsTab";
import { AssistantPage } from "@/components/AssistantPage";
import { BannerStudioPage } from "@/components/BannerStudioPage";
import { DashboardPage } from "@/components/DashboardPage";
import { DriveScannerTab } from "@/components/DriveScannerTab";
import { LanguageControlBar } from "@/components/LanguageControlBar";
import { LoginView } from "@/components/LoginView";
import { LogoStudioPage } from "@/components/LogoStudioPage";
import { MultilingualBrandingPage } from "@/components/MultilingualBrandingPage";
import { ReEditStudioPage } from "@/components/ReEditStudioPage";
import { SchedulerPage } from "@/components/SchedulerPage";
import { SeoStudioPage } from "@/components/SeoStudioPage";
import { SettingsPage } from "@/components/SettingsPage";
import { Sidebar, type PageKey } from "@/components/Sidebar";
import { ThumbnailStudioPage } from "@/components/ThumbnailStudioPage";
import { UploadsCalendarTab } from "@/components/UploadsCalendarTab";
import { VideoAnalyzerPage } from "@/components/VideoAnalyzerPage";
import { VideoLibraryPage } from "@/components/VideoLibraryPage";
import { WelcomeScreen } from "@/components/WelcomeScreen";

export default function TubePilotDashboard() {
  const [stage, setStage] = useState<"welcome" | "login" | "app">("welcome");
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [user, setUser] = useState<UserAccount | null>(null);
  const [isDesktop, setIsDesktop] = useState(false);

  const [page, setPage] = useState<PageKey>("dashboard");
  const [busy, setBusy] = useState<string | null>(null);
  const [banner, setBanner] = useState<{ type: "info" | "error"; text: string } | null>(null);
  const [selectedLanguages, setSelectedLanguages] = useState<string[]>(["en", "bn", "hi"]);
  const [availableLanguages, setAvailableLanguages] = useState<LanguageOption[]>([]);
  const [activeVideoId, setActiveVideoId] = useState<string>("");

  const [capabilities, setCapabilities] = useState<CapabilityStatus | null>(null);
  const [connections, setConnections] = useState<OAuthConnection[]>([]);
  const [sources, setSources] = useState<DriveSource[]>([]);
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [versions, setVersions] = useState<VideoVersion[]>([]);
  const [profiles, setProfiles] = useState<BrandingProfile[]>([]);
  const [studioAssets, setStudioAssets] = useState<StudioAsset[]>([]);
  const [candidates, setCandidates] = useState<SelectionCandidate[]>([]);
  const [reeditQueue, setReeditQueue] = useState<SelectionCandidate[]>([]);
  const [seoList, setSeoList] = useState<SeoMetadataVersion[]>([]);
  const [uploads, setUploads] = useState<UploadJob[]>([]);
  const [history, setHistory] = useState<PublishingHistory[]>([]);
  const [snapshots, setSnapshots] = useState<AnalyticsSnapshot[]>([]);
  const [insights, setInsights] = useState<LearningInsight[]>([]);
  const [policy, setPolicy] = useState<AutomationPolicy | null>(null);
  const [runs, setRuns] = useState<AutomationRun[]>([]);
  const [logs, setLogs] = useState<ActivityLog[]>([]);

  useEffect(() => {
    const desktopBridge = (window as unknown as { tubepilotDesktop?: unknown }).tubepilotDesktop;
    setIsDesktop(Boolean(desktopBridge));

    const savedTheme = (localStorage.getItem("tubepilot_theme") as "dark" | "light" | null) || "dark";
    setTheme(savedTheme);
    document.documentElement.setAttribute("data-theme", savedTheme);

    const token = localStorage.getItem("tubepilot_token");
    if (token) {
      api.getMe().then((u) => {
        setUser(u);
        setStage("app");
        api.getSync().then((s) => {
          if (s.sync_state.theme) {
            setTheme(s.sync_state.theme);
            document.documentElement.setAttribute("data-theme", s.sync_state.theme);
          }
          if (s.sync_state.selected_languages?.length) {
            setSelectedLanguages(s.sync_state.selected_languages);
          }
        }).catch(() => undefined);
      }).catch(() => localStorage.removeItem("tubepilot_token"));
    }
  }, []);

  const toggleTheme = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    localStorage.setItem("tubepilot_theme", next);
    document.documentElement.setAttribute("data-theme", next);
    if (user) {
      api.updateSync({ theme: next, device_type: isDesktop ? "desktop" : "web" }).catch(() => undefined);
    }
  };

  const refreshAll = useCallback(async () => {
    try {
      const [
        cap,
        conns,
        srcs,
        ast,
        vers,
        profs,
        langsResp,
        studio,
        cands,
        reedit,
        seos,
        ups,
        hist,
        snaps,
        ins,
        pol,
        rns,
        lgs,
      ] = await Promise.all([
        api.capabilities(),
        api.connections(),
        api.sources(),
        api.assets(),
        api.allVersions(),
        api.brandingProfiles(),
        api.languages(),
        api.studioAssets(),
        api.candidates(),
        api.reeditQueue(),
        api.allSeo(),
        api.uploads(),
        api.publishingHistory(),
        api.snapshots(),
        api.insights(),
        api.policy(),
        api.runs(),
        api.logs(),
      ]);
      setCapabilities(cap);
      setConnections(conns);
      setSources(srcs);
      setAssets(ast);
      setVersions(vers);
      setProfiles(profs);
      setAvailableLanguages(langsResp.languages || []);
      setStudioAssets(studio);
      setCandidates(cands);
      setReeditQueue(reedit);
      setSeoList(seos);
      setUploads(ups);
      setHistory(hist);
      setSnapshots(snaps);
      setInsights(ins);
      setPolicy(pol);
      setRuns(rns);
      setLogs(lgs);
    } catch (err) {
      setBanner({
        type: "error",
        text: `Backend connection failed: ${err instanceof Error ? err.message : String(err)}. Start FastAPI on port 8000.`,
      });
    }
  }, []);

  useEffect(() => {
    if (stage === "app") refreshAll();
  }, [stage, refreshAll]);

  const toggleLanguage = (code: string) => {
    setSelectedLanguages((prev) => {
      const next = prev.includes(code)
        ? (prev.length > 1 ? prev.filter((c) => c !== code) : prev)
        : [...prev, code];
      if (user) {
        api.updateSync({ selected_languages: next, device_type: isDesktop ? "desktop" : "web" }).catch(() => undefined);
      }
      return next;
    });
  };

  const runAction = async (tag: string, fn: () => Promise<void>, successText?: string) => {
    setBusy(tag);
    setBanner(null);
    try {
      await fn();
      await refreshAll();
      if (successText) setBanner({ type: "info", text: successText });
    } catch (err) {
      setBanner({ type: "error", text: err instanceof Error ? err.message : String(err) });
    } finally {
      setBusy(null);
    }
  };

  const handleConnectGoogle = async () => {
    try {
      const res = await api.googleOAuthStart();
      if (!res.configured) {
        setPage("settings");
        setBanner({
          type: "error",
          text: `${res.note} Paste your Google Client ID & Secret below and click Save & Activate Credentials.`,
        });
        return;
      }
      window.open(res.authorization_url, "_blank", "noopener,noreferrer");
    } catch (err) {
      setBanner({ type: "error", text: err instanceof Error ? err.message : String(err) });
    }
  };

  if (stage === "welcome") {
    return (
      <WelcomeScreen
        onEnterStudio={() => setStage("app")}
        onOpenLogin={() => setStage("login")}
      />
    );
  }

  if (stage === "login") {
    return (
      <LoginView
        isDesktop={isDesktop}
        onAuthenticated={(u) => {
          setUser(u);
          setStage("app");
        }}
        onSkip={() => setStage("app")}
      />
    );
  }

  const unresolvedAlerts = logs.filter((l) => l.level === "error" && !l.resolved).length;
  const thumbnails = studioAssets.filter((s) => s.asset_kind === "thumbnail");
  const logos = studioAssets.filter((s) => s.asset_kind === "logo");
  const banners = studioAssets.filter((s) => s.asset_kind === "banner");

  return (
    <div className="flex min-h-screen flex-col lg:flex-row">
      <Sidebar
        activePage={page}
        onSelect={setPage}
        unresolvedAlerts={unresolvedAlerts}
        automationEnabled={policy?.enabled ?? false}
        theme={theme}
        onToggleTheme={toggleTheme}
        user={user}
        onOpenLogin={() => setStage("login")}
        onSignOut={() => {
          localStorage.removeItem("tubepilot_token");
          setUser(null);
        }}
      />

      <main className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8">
        <LanguageControlBar
          selectedLanguages={selectedLanguages}
          onToggleLanguage={toggleLanguage}
          availableLanguages={availableLanguages}
        />

        {banner && (
          <div
            className={`mb-5 flex items-center justify-between rounded-xl border px-4 py-3 text-xs ${
              banner.type === "error"
                ? "border-rose-500/40 bg-rose-950/50 text-rose-200"
                : "border-cyan-400/40 bg-cyan-950/40 text-cyan-200"
            }`}
          >
            <span>{banner.text}</span>
            <button onClick={() => setBanner(null)} className="ml-4 underline opacity-80">
              Dismiss
            </button>
          </div>
        )}

        {page === "dashboard" && (
          <DashboardPage
            capabilities={capabilities}
            connections={connections}
            sources={sources}
            assets={assets}
            versions={versions}
            candidates={candidates}
            uploads={uploads}
            runs={runs}
            logs={logs}
            policy={policy}
            busy={busy}
            onConnectGoogle={handleConnectGoogle}
            onGenerateSampleKit={() =>
              runAction("sample", async () => {
                await api.generateSampleKit();
              }, "Generated & scanned local FFmpeg sample library (videos, duplicates, and nested ZIP archive).")
            }
            onRunPipeline={() =>
              runAction("pipeline", async () => {
                await api.runAutomationNow();
              }, "Completed 15-step automation pipeline run.")
            }
            onNavigate={setPage}
          />
        )}

        {page === "assistant" && (
          <AssistantPage selectedLanguages={selectedLanguages} onNavigate={setPage} />
        )}

        {page === "drive" && (
          <DriveScannerTab
            sources={sources}
            assets={assets}
            connections={connections}
            busy={busy}
            onCreateSource={(body) =>
              runAction("source", async () => {
                const src = await api.createSource(body);
                await api.scanSource(src.id);
              }, "Source connected and scanned.")
            }
            onScanSource={(id) =>
              runAction("scan", async () => {
                await api.scanSource(id);
              }, "Source rescan finished.")
            }
            onUploadFile={(file, sourceName) =>
              runAction("upload", async () => {
                await api.uploadFile(file, sourceName);
              }, `Uploaded and scanned '${file.name}'.`)
            }
            onRenameAsset={(id, confirmDestructive, newName) =>
              runAction("rename", async () => {
                await api.renameAsset(id, { confirm_destructive_rename: confirmDestructive, new_name: newName });
              }, "Updated asset naming suggestion.")
            }
            onAnalyzeAsset={(id) =>
              runAction("analyze", async () => {
                await api.analyzeVideo(id);
                setActiveVideoId(id);
                setPage("analyzer");
              }, "Video analysis complete.")
            }
          />
        )}

        {page === "library" && (
          <VideoLibraryPage
            assets={assets}
            candidates={candidates}
            busy={busy}
            onRank={() =>
              runAction("rank", async () => {
                await api.rankCandidates();
              }, "Ranked all video candidates.")
            }
            onSelectForAnalyze={(id) => {
              setActiveVideoId(id);
              setPage("analyzer");
            }}
            onSelectForReedit={(id) => {
              setActiveVideoId(id);
              setPage("reedit");
            }}
          />
        )}

        {page === "analyzer" && (
          <VideoAnalyzerPage
            assets={assets}
            selectedAssetId={activeVideoId}
            onSelectAsset={setActiveVideoId}
            busy={busy}
            onAnalyze={(id) =>
              runAction("analyze", async () => {
                await api.analyzeVideo(id);
              }, "Video diagnostic analysis complete.")
            }
            onSendToReedit={(id) => {
              setActiveVideoId(id);
              setPage("reedit");
            }}
          />
        )}

        {page === "reedit" && (
          <ReEditStudioPage
            assets={assets}
            versions={versions}
            reeditQueue={reeditQueue}
            selectedAssetId={activeVideoId}
            onSelectAsset={setActiveVideoId}
            busy={busy}
            onEdit={(assetId, body) =>
              runAction("edit", async () => {
                await api.editVideo(assetId, body);
              }, "Rendered new non-destructive AI edit.")
            }
            onApproveVersion={(versionId, status) =>
              runAction("approve", async () => {
                await api.setVersionApproval(versionId, status);
              }, `Marked version ${status}.`)
            }
          />
        )}

        {page === "thumbnails" && (
          <ThumbnailStudioPage
            assets={assets}
            thumbnails={thumbnails}
            selectedLanguages={selectedLanguages}
            busy={busy}
            onGenerate={(body) =>
              runAction("thumbnails", async () => {
                await api.generateThumbnails(body);
              }, "Generated 16:9 thumbnail variations.")
            }
            onSelectThumb={(id) =>
              runAction("select_thumb", async () => {
                await api.selectStudioAsset(id);
              }, "Selected primary thumbnail.")
            }
          />
        )}

        {page === "logos" && (
          <LogoStudioPage
            logos={logos}
            busy={busy}
            onGenerate={(body) =>
              runAction("logos", async () => {
                await api.generateLogo(body);
              }, "Generated channel logo concept & AI prompt.")
            }
          />
        )}

        {page === "banners" && (
          <BannerStudioPage
            banners={banners}
            selectedLanguages={selectedLanguages}
            busy={busy}
            onGenerate={(body) =>
              runAction("banners", async () => {
                await api.generateBanner(body);
              }, "Generated 2560×1440 YouTube channel banner.")
            }
          />
        )}

        {page === "branding" && (
          <MultilingualBrandingPage
            profiles={profiles}
            selectedLanguages={selectedLanguages}
            busy={busy}
            onGenerate={(body) =>
              runAction("branding", async () => {
                await api.generateBranding(body);
              }, "Generated multilingual branding package.")
            }
            onSaveLocalization={(profileId, lang, body) =>
              runAction("save_loc", async () => {
                await api.updateBrandingLocalization(profileId, lang, body);
              }, `Saved ${lang.toUpperCase()} branding edits.`)
            }
            onCheckEmails={(list) => api.checkEmails(list).then((r) => r.results)}
          />
        )}

        {page === "seo" && (
          <SeoStudioPage
            assets={assets}
            versions={versions}
            seoList={seoList}
            selectedLanguages={selectedLanguages}
            busy={busy}
            onGenerateSeo={(body) =>
              runAction("seo", async () => {
                await api.generateSeo(body);
              }, "Generated multilingual SEO pack.")
            }
          />
        )}

        {page === "publisher" && (
          <UploadsCalendarTab
            assets={assets}
            versions={versions}
            seoList={seoList}
            uploads={uploads}
            history={history}
            busy={busy}
            onCreateUpload={(body) =>
              runAction("upload_job", async () => {
                await api.createUpload(body);
              }, "Prepared YouTube upload job.")
            }
            onAuthorizeUpload={(jobId, body) =>
              runAction("auth_upload", async () => {
                await api.authorizeUpload(jobId, body);
              }, "Processed authorized upload.")
            }
            onRetryUpload={(jobId) =>
              runAction("retry_upload", async () => {
                await api.retryUpload(jobId);
              }, "Retried upload job.")
            }
            onCancelUpload={(jobId) =>
              runAction("cancel_upload", async () => {
                await api.cancelUpload(jobId);
              }, "Cancelled upload job.")
            }
          />
        )}

        {page === "scheduler" && (
          <SchedulerPage
            policy={policy}
            runs={runs}
            selectedLanguages={selectedLanguages}
            busy={busy}
            onUpdatePolicy={(body) =>
              runAction("policy", async () => {
                await api.updatePolicy(body);
              }, "Saved scheduler policy.")
            }
            onRunNow={() =>
              runAction("pipeline", async () => {
                await api.runAutomationNow();
              }, "Completed 15-step automation run.")
            }
            onPause={() =>
              runAction("pause", async () => {
                await api.pauseAutomation();
              }, "Automation schedule paused.")
            }
            onResume={() =>
              runAction("resume", async () => {
                await api.resumeAutomation();
              }, "Automation schedule resumed.")
            }
            onStop={() =>
              runAction("stop", async () => {
                await api.stopAutomation();
              }, "Automation stopped.")
            }
          />
        )}

        {page === "analytics" && (
          <AnalyticsTab
            snapshots={snapshots}
            insights={insights}
            busy={busy}
            onSync={() =>
              runAction("sync_analytics", async () => {
                await api.syncAnalytics();
              }, "Analytics sync completed.")
            }
            onApplyInsight={(id) =>
              runAction("apply_insight", async () => {
                await api.applyInsight(id);
              }, "Applied learning insight to automation policy.")
            }
          />
        )}

        {page === "settings" && (
          <SettingsPage
            capabilities={capabilities}
            connections={connections}
            logs={logs}
            onConnectGoogle={handleConnectGoogle}
            onRevokeConnection={(id) =>
              runAction("revoke", async () => {
                await api.revokeConnection(id);
              }, "Revoked OAuth connection.")
            }
            onResolveLog={(id) =>
              runAction("resolve", async () => {
                await api.resolveLog(id);
              })
            }
            onCredentialsSaved={refreshAll}
          />
        )}
      </main>
    </div>
  );
}
