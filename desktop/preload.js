const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("tubepilotDesktop", {
  platform: process.platform,
  getPrefs: () => ipcRenderer.invoke("desktop:get-prefs"),
  savePrefs: (patch) => ipcRenderer.invoke("desktop:save-prefs", patch),
  pickMediaOrFolder: (mode) => ipcRenderer.invoke("desktop:pick-path", mode),
  checkFfmpeg: () => ipcRenderer.invoke("desktop:check-ffmpeg"),
  checkUpdates: () => ipcRenderer.invoke("desktop:check-updates"),
  notify: (title, body) => ipcRenderer.invoke("desktop:notify", { title, body }),
  getBackendStatus: () => ipcRenderer.invoke("desktop:backend-status"),
  openExternal: (url) => ipcRenderer.invoke("desktop:open-external", url),
});
