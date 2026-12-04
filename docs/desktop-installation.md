# TubePilot AI Desktop — Windows Installation & Update Guide

## System Requirements
- **OS**: Windows 10 or Windows 11 (64-bit)
- **Media Engine**: FFmpeg (`ffmpeg.exe` & `ffprobe.exe` on `PATH` for local video processing)
- **Backend Connection**: Local TubePilot FastAPI server (`http://127.0.0.1:8000`) or your deployed HTTPS backend URL.

## Installation (Windows Installer `.exe` & Portable)
1. **NSIS Installer (`desktop/dist/TubePilot-AI-Desktop-1.2.0-Setup-x64.exe`)**:
   - Double-click the installer, choose your install folder, and optionally enable Desktop / Start Menu shortcuts.
   - Launch **TubePilot AI Desktop** from the Start Menu.
2. **Portable Build (`desktop/dist/TubePilot-AI-Desktop-1.2.0-portable-x64.exe`)**:
   - Run directly from any folder without modifying Windows Registry or Program Files.

## Desktop Features
- **System Tray**: Closing the window minimizes TubePilot AI Desktop to the Windows System Tray; right-click the tray icon to open the studio, check updates, or quit.
- **Launch on Startup**: Disabled by default; enable in the Desktop Control Center (`desktop-shell.html`) to register Windows login startup.
- **Security**: `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, and zero backend OAuth/encryption secrets stored in the Electron bundle.

## Updates, Signatures & Rollback
- Updates are checked via `electron-updater` (signed GitHub Releases) or `/api/updates/latest`.
- Untrusted/unsigned updates are never auto-installed.
- **Rollback**: Uninstall via **Windows Settings → Apps → TubePilot AI Desktop**, then install the previous signed release installer. Your database and preferences remain preserved.

## Uninstallation
- Open **Windows Settings → Apps → Installed apps**, select **TubePilot AI Desktop**, and click **Uninstall**.
