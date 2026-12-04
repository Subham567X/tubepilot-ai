# TubePilot AI Desktop — Windows Installation & Update Guide

**TubePilot AI Desktop** (`v1.2.0`) is a **self-contained Windows PC application** that bundles:
- Native Electron desktop shell (Splash screen, System Tray, Notifications, Local folder picker, Auto-Updater)
- Compiled FastAPI + SQLAlchemy + SQLite backend (`tubepilot-backend.exe`) — **no Python installation required**
- Static Next.js 15-page Studio UI (`resources/ui`) — **no Node.js or terminal required**

## System Requirements
- **OS**: Windows 10 or Windows 11 (64-bit)
- **Media Engine**: FFmpeg (`ffmpeg.exe` & `ffprobe.exe` on `PATH` or installed via `winget install Gyan.FFmpeg` for video editing/analysis)
- **Optional Cloud Mode**: Switch from *Standalone Embedded Desktop Engine* to *Remote Cloud URL* inside Desktop Settings (`Tray → Desktop Connection & FFmpeg Settings`) to point at your Vercel/Render deployment.

## Installation (Windows Installer `.exe` & Portable)
1. **NSIS Setup Installer (`desktop/dist/TubePilot-AI-Desktop-1.2.0-Setup-x64.exe`, ~194 MB)**:
   - Double-click the installer, choose your install folder, and launch **TubePilot AI Desktop** from the Start Menu or Desktop shortcut.
   - Data & processed video versions are stored safely in `%APPDATA%\tubepilot-ai-desktop\data\`.
2. **Portable Executable (`desktop/dist/TubePilot-AI-Desktop-1.2.0-portable-x64.exe`, ~131 MB)**:
   - Run directly from any folder with zero installation steps.

## Desktop Features
- **Zero-Terminal Standalone Launch**: Double-clicking the app automatically starts the embedded backend on a free `127.0.0.1` port (`8765+`), loads the full UI, and terminates the backend cleanly on Quit.
- **System Tray**: Closing the window minimizes TubePilot AI Desktop to the Windows System Tray; right-click the tray icon to open the studio, switch connection mode, check updates, or quit.
- **Security**: `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, and zero backend OAuth/encryption secrets stored in the bundle.

## Updates, Signatures & Rollback
- Updates are checked via `electron-updater` (signed GitHub Releases on `Subham567X/tubepilot-ai`) or `/api/updates/latest`.
- Untrusted/unsigned updates are never auto-installed.
- **Rollback**: Uninstall via **Windows Settings → Apps → TubePilot AI Desktop**, then install the previous signed release installer. Your local database and storage under `%APPDATA%\tubepilot-ai-desktop\data\` remain preserved.
