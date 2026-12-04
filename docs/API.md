# TubePilot AI — REST API Reference

Base URL (local): `http://127.0.0.1:8000` (Interactive OpenAPI docs at `/docs`).

## Health & Capabilities
- `GET /api/health` — Liveness probe.
- `GET /api/capabilities` — Reports FFmpeg/FFprobe availability, Google OAuth configuration, AI provider, Image provider, DB dialect, and Redis status.

## Account, Sync & Updates
- `POST /api/account/register` — Register Web/Desktop owner account.
- `POST /api/account/login` — Authenticate and issue HMAC-signed bearer token.
- `GET /api/account/me` — Current authenticated account.
- `GET /api/account/sync` & `PUT /api/account/sync` — Synchronize theme, languages, channel settings, and desktop preferences.
- `GET /api/updates/latest` — Check latest release version, notes, signature policy, and rollback instructions.
- `POST /api/assistant/chat` — Context-aware AI Assistant grounded in live DB stats.

## Google OAuth & Drive Intelligence
- `GET /api/auth/google/start` & `GET /api/auth/google/callback` — Google Drive & YouTube OAuth 2.0 flow.
- `GET /api/auth/connections` & `POST /api/auth/connections/{id}/revoke`
- `GET/POST /api/drive/sources`, `POST /api/drive/sources/{id}/scan`, `POST /api/drive/upload`, `POST /api/drive/generate-sample-kit`
- `GET /api/drive/assets`, `POST /api/drive/assets/{id}/rename`

## Video Analysis, Re-Edit & Studios
- `POST /api/videos/assets/{id}/analyze`, `GET /api/videos/assets/{id}/analyses`
- `POST /api/videos/assets/{id}/edit`, `GET /api/videos/assets/{id}/comparison` (3-way comparison)
- `GET /api/studio/assets`, `POST /api/studio/thumbnails`, `POST /api/studio/logos`, `POST /api/studio/banners`

## Multilingual Branding, SEO, Publisher, Scheduler & Analytics
- `GET /api/branding/languages`, `POST /api/branding/generate`, `PATCH /api/branding/profiles/{id}/localization/{lang}`, `POST /api/branding/check-email`
- `POST /api/seo/generate`, `GET /api/seo/assets/{id}/history`, `GET /api/seo/all`
- `POST /api/selector/rank`, `GET /api/selector/candidates`, `GET /api/selector/reedit-queue`
- `GET/POST /api/youtube/uploads`, `POST /api/youtube/uploads/{id}/authorize`, `POST /api/youtube/uploads/{id}/retry`, `GET /api/youtube/history`
- `GET/PATCH /api/automation/policy`, `POST /api/automation/run-now`, `POST /api/automation/pause`, `POST /api/automation/resume`, `POST /api/automation/stop`
- `GET /api/analytics/snapshots`, `POST /api/analytics/sync`, `GET /api/analytics/insights`
