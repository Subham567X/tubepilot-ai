const { app, BrowserWindow, Tray, Menu, ipcMain, dialog, Notification, shell } = require("electron");
const path = require("path");
const fs = require("fs");
const { execFile } = require("child_process");

let autoUpdater = null;
try {
  ({ autoUpdater } = require("electron-updater"));
} catch {
  autoUpdater = null;
}

const DEFAULT_PREFS = {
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
    // ignore malformed prefs and fall back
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

function createWindows() {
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

  mainWindow = new BrowserWindow({
    width: 1360,
    height: 860,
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

  mainWindow.loadURL(prefs.webUrl).catch(() => {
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
    }, 900);
  });

  mainWindow.on("close", (e) => {
    const latestPrefs = loadPrefs();
    if (!isQuitting && latestPrefs.minimizeToTray) {
      e.preventDefault();
      mainWindow.hide();
      showDesktopNotification("TubePilot AI Desktop", "Minimized to system tray. Background automation remains monitored.");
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
      label: "Local Desktop Control Center",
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
        app.quit();
      },
    },
  ]);
  tray.setContextMenu(contextMenu);
  tray.on("double-click", () => mainWindow && mainWindow.show());
}

async function checkForUpdates(interactive = false) {
  const prefs = loadPrefs();
  if (autoUpdater && app.isPackaged) {
    try {
      const result = await autoUpdater.checkForUpdates();
      return { source: "electron-updater", updateInfo: result?.updateInfo || null };
    } catch (err) {
      return { source: "electron-updater", error: String(err) };
    }
  }
  try {
    const manifest = await fetchJson(`${prefs.apiUrl}/api/updates/latest?current_version=${app.getVersion()}`);
    if (interactive && manifest.update_available) {
      showDesktopNotification("TubePilot Update Available", `Version ${manifest.latest_version} is available.`);
    }
    return manifest;
  } catch (err) {
    return { current_version: app.getVersion(), error: `Update check failed: ${String(err)}` };
  }
}

function registerIpc() {
  ipcMain.handle("desktop:get-prefs", () => loadPrefs());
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
    try {
      const [health, uploads] = await Promise.all([
        fetchJson(`${prefs.apiUrl}/api/health`),
        fetchJson(`${prefs.apiUrl}/api/youtube/uploads`),
      ]);
      return { connected: true, health, uploadCount: Array.isArray(uploads) ? uploads.length : 0 };
    } catch (err) {
      return { connected: false, error: String(err) };
    }
  });
}

app.whenReady().then(() => {
  app.setAppUserModelId("ai.tubepilot.desktop");
  registerIpc();
  createWindows();
  createTray();

  pollTimer = setInterval(async () => {
    const prefs = loadPrefs();
    try {
      const runs = await fetchJson(`${prefs.apiUrl}/api/automation/runs`);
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
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin" && isQuitting) {
    app.quit();
  }
});
