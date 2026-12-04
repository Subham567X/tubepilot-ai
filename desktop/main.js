const { app, BrowserWindow, Tray, Menu, ipcMain, dialog, Notification, shell } = require("electron");
const path = require("path");
const fs = require("fs");
const net = require("net");
const { execFile, spawn } = require("child_process");

let autoUpdater = null;
try {
  ({ autoUpdater } = require("electron-updater"));
} catch {
  autoUpdater = null;
}

const DEFAULT_PREFS = {
  mode: "standalone", // "standalone" (embedded backend+UI) | "cloud" (custom webUrl/apiUrl)
  webUrl: process.env.TUBEPILOT_WEB_URL || "http://localhost:3000",
  apiUrl: process.env.TUBEPILOT_API_URL || "http://127.0.0.1:8000",
  minimizeToTray: true,
  launchOnStartup: false,
  notificationsEnabled: true,
};

let mainWindow = null;
let splashWindow = null;
let tray = null;
let isQuitting = false;
let pollTimer = null;
let backendProcess = null;
let activeBackendUrl = null;

function prefsPath() {
  return path.join(app.getPath("userData"), "desktop-prefs.json");
}

function loadPrefs() {
  try {
    const p = prefsPath();
    if (fs.existsSync(p)) {
      return { ...DEFAULT_PREFS, ...JSON.parse(fs.readFileSync(p, "utf-8")) };
    }
  } catch {
    // ignore malformed prefs
  }
  return { ...DEFAULT_PREFS };
}

function savePrefs(patch) {
  const next = { ...loadPrefs(), ...patch };
  fs.mkdirSync(path.dirname(prefsPath()), { recursive: true });
  fs.writeFileSync(prefsPath(), JSON.stringify(next, null, 2), "utf-8");

  if (typeof patch.launchOnStartup === "boolean" && process.platform === "win32") {
    app.setLoginItemSettings({ openAtLogin: patch.launchOnStartup });
  }
  return next;
}

function showDesktopNotification(title, body) {
  const prefs = loadPrefs();
  if (prefs.notificationsEnabled && Notification.isSupported()) {
    new Notification({ title, body, icon: path.join(__dirname, "build", "icon.png") }).show();
  }
}

function detectFfmpeg() {
  return new Promise((resolve) => {
    execFile("ffmpeg", ["-version"], { timeout: 4000 }, (err, stdout) => {
      if (!err && stdout) {
        return resolve({ available: true, versionLine: stdout.split(/\r?\n/)[0] });
      }
      return resolve({
        available: false,
        versionLine: "FFmpeg not detected on PATH. Install FFmpeg to enable local video processing.",
      });
    });
  });
}

async function fetchJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function findFreePort(start = 8765) {
  return new Promise((resolve) => {
    const srv = net.createServer();
    srv.unref();
    srv.on("error", () => resolve(findFreePort(start + 1)));
    srv.listen(start, "127.0.0.1", () => {
      const { port } = srv.address();
      srv.close(() => resolve(port));
    });
  });
}

function resolveEmbeddedPaths() {
  const resRoot = app.isPackaged ? process.resourcesPath : path.join(__dirname, "resources");
  const backendExe = path.join(resRoot, "tubepilot-backend", "tubepilot-backend.exe");
  const uiDir = path.join(resRoot, "ui");
  return { resRoot, backendExe, uiDir };
}

async function startEmbeddedBackend() {
  const { backendExe, uiDir } = resolveEmbeddedPaths();
  if (!fs.existsSync(backendExe) || !fs.existsSync(uiDir)) {
    return null;
  }

  const port = await findFreePort(8765);
  const dataDir = path.join(app.getPath("userData"), "data");
  const storageDir = path.join(dataDir, "storage");
  fs.mkdirSync(storageDir, { recursive: true });
  const dbPath = path.join(dataDir, "tubepilot.db").replace(/\\/g, "/");

  const env = {
    ...process.env,
    APP_HOST: "127.0.0.1",
    APP_PORT: String(port),
    DATABASE_URL: `sqlite:///${dbPath}`,
    LOCAL_STORAGE_DIR: storageDir,
    UI_STATIC_DIR: uiDir,
    FRONTEND_URL: `http://127.0.0.1:${port}`,
    BACKEND_PUBLIC_URL: `http://127.0.0.1:${port}`,
  };

  const logFile = path.join(app.getPath("userData"), "backend.log");
  const outFd = fs.openSync(logFile, "a");

  backendProcess = spawn(backendExe, [], {
    cwd: path.dirname(backendExe),
    env,
    windowsHide: true,
    stdio: ["ignore", outFd, outFd],
  });

  const baseUrl = `http://127.0.0.1:${port}`;
  for (let i = 0; i < 85; i++) {
    try {
      await fetchJson(`${baseUrl}/api/health`);
      activeBackendUrl = baseUrl;
      return baseUrl;
    } catch {
      await new Promise((r) => setTimeout(r, 350));
    }
  }
  return null;
}

function stopEmbeddedBackend() {
  if (backendProcess && !backendProcess.killed) {
    try {
      backendProcess.kill();
    } catch {
      // ignore
    }
  }
  backendProcess = null;
}

async function createWindows() {
  const prefs = loadPrefs();
  const iconPath = path.join(__dirname, "build", "icon.ico");

  splashWindow = new BrowserWindow({
    width: 460,
    height: 320,
    frame: false,
    transparent: false,
    resizable: false,
    icon: iconPath,
    webPreferences: { contextIsolation: true, nodeIntegration: false },
  });
  splashWindow.loadFile(path.join(__dirname, "splash.html"));

  let targetUrl = prefs.webUrl;
  if (prefs.mode !== "cloud") {
    const embeddedUrl = await startEmbeddedBackend();
    if (embeddedUrl) {
      targetUrl = embeddedUrl;
    }
  }

  mainWindow = new BrowserWindow({
    width: 1380,
    height: 880,
    minWidth: 960,
    minHeight: 640,
    show: false,
    title: "TubePilot AI Desktop",
    icon: iconPath,
    backgroundColor: "#050816",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  mainWindow.loadURL(targetUrl).catch(() => {
    mainWindow.loadFile(path.join(__dirname, "desktop-shell.html"));
  });

  mainWindow.webContents.on("did-fail-load", () => {
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.loadFile(path.join(__dirname, "desktop-shell.html"));
    }
  });

  mainWindow.once("ready-to-show", () => {
    setTimeout(() => {
      if (splashWindow && !splashWindow.isDestroyed()) splashWindow.close();
      if (mainWindow && !mainWindow.isDestroyed()) mainWindow.show();
    }, 500);
  });

  mainWindow.on("close", (e) => {
    const latestPrefs = loadPrefs();
    if (!isQuitting && latestPrefs.minimizeToTray) {
      e.preventDefault();
      mainWindow.hide();
      showDesktopNotification("TubePilot AI Desktop", "Minimized to system tray. Background automation remains active.");
    }
  });
}

function createTray() {
  const trayIcon = path.join(__dirname, "build", "icon.png");
  tray = new Tray(trayIcon);
  tray.setToolTip("TubePilot AI Desktop");
  const contextMenu = Menu.buildFromTemplate([
    { label: "Open TubePilot AI", click: () => mainWindow && mainWindow.show() },
    {
      label: "Open Standalone App",
      click: () => {
        if (mainWindow && activeBackendUrl) {
          mainWindow.loadURL(activeBackendUrl);
          mainWindow.show();
        }
      },
    },
    {
      label: "Desktop Connection & FFmpeg Settings",
      click: () => {
        if (mainWindow) {
          mainWindow.loadFile(path.join(__dirname, "desktop-shell.html"));
          mainWindow.show();
        }
      },
    },
    { type: "separator" },
    { label: "Check for Updates", click: () => checkForUpdates(true) },
    {
      label: "Quit TubePilot AI",
      click: () => {
        isQuitting = true;
        stopEmbeddedBackend();
        app.quit();
      },
    },
  ]);
  tray.setContextMenu(contextMenu);
  tray.on("double-click", () => mainWindow && mainWindow.show());
}

async function checkForUpdates(interactive = false) {
  const prefs = loadPrefs();
  const apiBase = activeBackendUrl || prefs.apiUrl;
  if (autoUpdater && app.isPackaged) {
    try {
      const result = await autoUpdater.checkForUpdates();
      return { source: "electron-updater", updateInfo: result?.updateInfo || null };
    } catch (err) {
      return { source: "electron-updater", error: String(err) };
    }
  }
  try {
    const manifest = await fetchJson(`${apiBase}/api/updates/latest?current_version=${app.getVersion()}`);
    if (interactive && manifest.update_available) {
      showDesktopNotification("TubePilot Update Available", `Version ${manifest.latest_version} is available.`);
    }
    return manifest;
  } catch (err) {
    return { current_version: app.getVersion(), error: `Update check failed: ${String(err)}` };
  }
}

function registerIpc() {
  ipcMain.handle("desktop:get-prefs", () => ({ ...loadPrefs(), activeBackendUrl }));
  ipcMain.handle("desktop:save-prefs", (_e, patch) => savePrefs(patch));
  ipcMain.handle("desktop:check-ffmpeg", () => detectFfmpeg());
  ipcMain.handle("desktop:check-updates", () => checkForUpdates(true));
  ipcMain.handle("desktop:notify", (_e, { title, body }) => showDesktopNotification(title, body));
  ipcMain.handle("desktop:open-external", (_e, url) => shell.openExternal(url));

  ipcMain.handle("desktop:pick-path", async (_e, mode) => {
    const props = mode === "folder" ? ["openDirectory"] : ["openFile", "multiSelections"];
    const res = await dialog.showOpenDialog(mainWindow, { properties: props });
    return res.canceled ? [] : res.filePaths;
  });

  ipcMain.handle("desktop:backend-status", async () => {
    const prefs = loadPrefs();
    const apiBase = activeBackendUrl || prefs.apiUrl;
    try {
      const [health, uploads] = await Promise.all([
        fetchJson(`${apiBase}/api/health`),
        fetchJson(`${apiBase}/api/youtube/uploads`),
      ]);
      return { connected: true, apiBase, health, uploadCount: Array.isArray(uploads) ? uploads.length : 0 };
    } catch (err) {
      return { connected: false, apiBase, error: String(err) };
    }
  });
}

app.whenReady().then(async () => {
  app.setAppUserModelId("ai.tubepilot.desktop");
  registerIpc();
  createTray();
  await createWindows();

  pollTimer = setInterval(async () => {
    const prefs = loadPrefs();
    const apiBase = activeBackendUrl || prefs.apiUrl;
    try {
      const runs = await fetchJson(`${apiBase}/api/automation/runs`);
      if (Array.isArray(runs) && runs[0]?.status === "awaiting_approval" && tray) {
        tray.setToolTip("TubePilot AI — Upload awaiting your approval");
      }
    } catch {
      // backend offline
    }
  }, 60_000);
});

app.on("before-quit", () => {
  isQuitting = true;
  if (pollTimer) clearInterval(pollTimer);
  stopEmbeddedBackend();
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin" && isQuitting) {
    app.quit();
  }
});
