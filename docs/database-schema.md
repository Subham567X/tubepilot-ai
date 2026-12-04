# Database Schema Reference

Canonical DDL is stored in [`database/schema.sql`](../database/schema.sql) for PostgreSQL 16, and mirrored 1:1 in [`backend/app/models.py`](../backend/app/models.py) via SQLAlchemy 2.0.

## Entity Groups

| Table | Purpose |
| :--- | :--- |
| `oauth_connections` | Encrypted OAuth2 tokens, granted scopes, channel/account metadata |
| `drive_sources` | Connected Google Drive folders, local directories, or uploaded ZIP archives |
| `media_assets` | Discovered files (including inside ZIPs), SHA-256 hashes, duplicates, ffprobe specs |
| `video_analyses` | Technical & storytelling scores, silence intervals, audio/visual issues, copyright risk |
| `video_versions` | Non-destructive edited versions (`v1`, `v2`, Shorts), comparison diffs, approval status |
| `branding_profiles` | Channel names, `@handles`, palettes, generated logo/banner paths, MX email checks |
| `selection_candidates` | Ranked selection runs with multi-factor scores & re-edit flags |
| `seo_metadata_versions` | Versioned titles, descriptions, tags, hashtags, pinned comments, end-screens |
| `upload_jobs` | YouTube Data API upload state machine, scheduled times, retry & recovery info |
| `publishing_history` | Published video log & cooldown window enforcement |
| `analytics_snapshots` | Views, watch time, retention %, CTR %, traffic sources |
| `learning_insights` | Historical performance correlations feeding future SEO & edit policies |
| `automation_policies` | Approval mode vs authorized automation, cadence, cooldown, quality gates |
| `automation_runs` | 12-step pipeline execution records & per-step audit logs |
| `activity_logs` | System audit trail, warnings, and error notifications |
