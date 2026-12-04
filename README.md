# TubePilot AI — Ultimate YouTube Automation Platform

> **"Your Channel. Your AI. Your Growth."**

TubePilot AI is a full-stack AI-powered YouTube automation platform built with **Next.js (TypeScript + Tailwind CSS)**, **FastAPI (Python)**, **PostgreSQL 16** (with zero-config SQLite local fallback), **Redis**, **FFmpeg / FFprobe**, **Pillow / Hugging Face FLUX**, **Google Drive API v3**, **YouTube Data API v3**, and **YouTube Analytics API v2**.

## Upgraded Capabilities

1. **Global Multilingual Control Center & Multilingual Branding AI**: Supports Bengali (`bn`), Hindi (`hi`), English (`en`), Urdu (`ur`), Arabic (`ar`), Spanish (`es`), French (`fr`), Portuguese (`pt`), Tamil (`ta`), Telugu (`te`), and custom languages — generating localized channel names, descriptions, About sections, taglines, keywords, brand identity, target audience profiles, brand voice, and channel intros with separate Copy & Edit per language.
2. **Multilingual SEO Keyword Studio**: Generates SEO titles, short & long descriptions, primary/secondary/long-tail keywords, tags, hashtags, search-intent suggestions, chapters, pinned comments, and live YouTube `mostPopular` trend angles when connected (never inventing fake search-volume statistics).
3. **AI Re-Edit Studio & 3-Way Comparison**: Non-destructive FFmpeg re-editing (smart silence cutting, `-14 LUFS` audio normalization + noise reduction, transitions, color/brightness grading, Shorts `9:16` extraction, `.srt` subtitles) with side-by-side **Original Video vs Previous Edit vs New AI Edit** comparison and measurable-improvement gating.
4. **AI Thumbnail Studio, Logo Generator & Banner Generator**:
   - **Thumbnail Studio**: 1280×720 A/B variations from video keyframes or cyber gradients, editable Bengali/Hindi/English text, colors, subject positioning, and optional Hugging Face FLUX (`HF_API_TOKEN`) with Pillow fallback.
   - **Logo Generator**: Minimalist, modern tech, gaming, educational, entertainment, and business presets with transparent RGBA PNG (`512×512`) exports and reusable AI prompts.
   - **Banner Generator**: 2560×1440 YouTube channel art with toggleable mobile (`1546×423`) and desktop (`2560×423`) safe-area guides and multilingual taglines.
5. **Brand Email Recommendation System**: Suggests professional email candidates, validates syntax and live DNS MX records, links to official provider signup workflows, and never falsely claims created ownership.
6. **Smart Drive Manager & Automatic Video Picker**: Google Drive OAuth (`drive.readonly`), recursive folder & nested `.zip` scanning (with Zip-Slip guard), SHA-256 duplicate detection, FFprobe metadata, folder/file naming recommendations, cooldown enforcement, and continuous re-edit flagging.
7. **Authorized YouTube Publisher, 15-Step Automation Engine & Analytics**: Official YouTube Data API v3 upload/schedule/retry/recovery, YouTube Analytics API v2 sync + learning insights, and Pause/Resume/Stop/Approval controls across a 14-page futuristic dark UI.

## Quick Start

### Backend (FastAPI + FFmpeg)
```powershell
cd backend
pip install -r requirements.txt
copy ..\.env.example ..\.env
uvicorn app.main:app --reload --port 8000
```

### Frontend (Next.js)
```powershell
cd frontend
npm install
npm run dev
```

### Docker Compose (PostgreSQL 16 + Redis 7 + FastAPI + Next.js)
```powershell
copy .env.example .env
docker compose up --build
```

## Documentation
- [Architecture Overview](docs/architecture.md)
- [Database Schema](docs/database-schema.md)
- [External API Requirements, Free Tiers & Quotas](docs/api-requirements.md)
- [Deployment Guide](docs/deployment.md)
