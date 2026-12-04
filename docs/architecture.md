# TubePilot AI — System Architecture

## Overview

TubePilot AI is a full-stack YouTube channel automation, video intelligence, FFmpeg editing, SEO optimization, and authorized publishing platform built around a modular clean architecture:

```mermaid
flowchart LR
    UI["Next.js Dashboard (Port 3000)"] -->|"REST JSON + Media Stream"| API["FastAPI Backend (Port 8000)"]
    API -->|"Fernet Encrypted Tokens"| SEC["Security & OAuth2 Guard"]
    API -->|"Drive & ZIP Scanner"| DRV["Drive Intelligence Engine"]
    API -->|"FFprobe + FFmpeg"| VID["Video Analyzer & Editor"]
    API -->|"LLM / Heuristic Fallback"| AI["AI Engine (Gemini / OpenAI / Local)"]
    API -->|"APScheduler"| SCH["12-Step Automation Worker"]
    DRV -->|"OAuth2"| GDRIVE["Google Drive API v3"]
    API -->|"OAuth2"| YT["YouTube Data API v3 & Analytics API"]
    API -->|"SQLAlchemy 2.0"| DB["PostgreSQL 16 (or SQLite dev fallback)"]
    VID -->|"Processed Versions, SRT, PNG"| ST["Managed Storage (Local / S3-R2)"]
```

## Core Components

### 1. Security & Authorization Layer (`backend/app/security.py`)
- **OAuth 2.0 + HMAC State Protection**: Generates signed CSRF state tokens for Google Drive and YouTube OAuth flows.
- **Token Encryption at Rest**: Encrypts OAuth access and refresh tokens with `cryptography.fernet.Fernet` before persisting to `oauth_connections`.
- **Policy Enforcement**:
  - `approval_required` (default): All uploads pause at `awaiting_approval` until an authorized user approves.
  - `authorized_auto`: Requires explicit policy opt-in, active YouTube OAuth scopes, minimum quality threshold, and cooldown enforcement.
- **Non-Destructive Guarantee**: Original source files in Google Drive or local libraries are never deleted or overwritten.

### 2. Google Drive & Archive Intelligence (`backend/app/services/drive_service.py`)
- Recursively traverses Google Drive folders (via `google-api-python-client`) or local/uploaded library folders.
- Opens `.zip` archives using Python's `zipfile`, safely validates archive member paths (preventing Zip Slip path traversal), computes SHA-256 hashes for deduplication, and extracts/inspects nested media files.
- Classifies assets (`video`, `image`, `audio`, `document`, `archive`, `other`) and generates structured file rename & production folder hierarchy recommendations.

### 3. Video Analysis & FFmpeg Editing Pipeline (`video_analyzer.py` & `video_editor.py`)
- Uses `ffprobe` for stream telemetry (codec, resolution, fps, bitrate, duration, sample rate) and `ffmpeg` filters (`silencedetect`, `volumedetect`, `blackdetect`) to detect pauses, audio clipping/low volume, and black frames.
- Produces non-destructive versioned outputs (`v1`, `v2`, ...) with:
  - Smart pause trimming (`silencedetect` segment concatenation)
  - Audio enhancement (`highpass`, `afftdn` noise reduction, `loudnorm` EBU R128)
  - Style-driven color correction (`cinematic`, `energetic_yt`, `clean_tech`, `podcast`, `shorts_viral`)
  - Optional intro/outro cards via FFmpeg `drawtext`/filter_complex
  - Aspect ratio conversion (`16:9`, `9:16` vertical Shorts with blurred pillar-fill, `1:1`)
  - `.srt` subtitle generation and optional burned-in captions
  - Keyframe extraction + Pillow branded thumbnail rendering

### 4. Selection, Re-Editing, SEO, Upload & Analytics Learning
- **Selector (`selector_service.py`)**: Scores videos on relevance, technical quality, originality (duplicate penalty), freshness, niche fit, and cooldown history.
- **Continuous Re-Editing**: Evaluates existing edited versions for retention/hook/caption/thumbnail upgrade opportunities without replacing originals.
- **SEO (`seo_service.py`)**: Generates titles + A/B variants, timestamps/CTA descriptions, tags, hashtags, category, pinned comment, end-screen plan, and preserves every revision in `seo_metadata_versions`.
- **YouTube Integration (`youtube_service.py`)**: Official YouTube Data API v3 resumable upload, thumbnail upload, caption upload, playlist assignment, scheduled `publishAt`, retry/recovery tracking, and YouTube Analytics API v2 ingestion.
- **Scheduler (`scheduler_service.py`)**: Runs the 12-step automation cycle daily/weekly via APScheduler with live step logs, pause/resume/stop, and error alerting.
