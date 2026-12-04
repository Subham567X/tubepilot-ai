# Live Website Deployment Guide

TubePilot AI is configured for production deployment across **Vercel** (Next.js frontend), **Render / Railway** (FastAPI + FFmpeg backend), **Managed PostgreSQL 16**, and **Redis 7**.

## 1. GitHub Repository Setup (`tubepilot-ai`)
1. Create an empty repository named `tubepilot-ai` on GitHub (without README/license).
2. Add your remote and push both `main` and `develop` branches:
   ```bash
   git remote add origin https://github.com/<your-username>/tubepilot-ai.git
   git push -u origin main
   git push -u origin develop
   ```
3. Never commit `.env`, OAuth tokens, `.fernet.key`, or private media files.

## 2. Backend Hosting (Render or Railway)
- **Render**: Connect your `tubepilot-ai` GitHub repository and deploy directly using [`render.yaml`](../render.yaml). It provisions:
  - `tubepilot-postgres` (Managed PostgreSQL 16)
  - `tubepilot-redis` (Redis 7)
  - `tubepilot-backend` (Docker container with Python 3.11 + FFmpeg, health check `/api/health`)
- **Railway**: Connect `tubepilot-ai` using [`railway.json`](../railway.json) and add PostgreSQL + Redis plugins.
- Set `FRONTEND_URL`, `BACKEND_PUBLIC_URL`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GOOGLE_REDIRECT_URI=https://<your-backend-domain>/api/auth/google/callback`.
- Initialize/migrate schema using `database/schema.sql` (`psql "$DATABASE_URL" -f database/schema.sql`) and `init_db()` additive startup checks.

## 3. Frontend Hosting (Vercel)
1. Import `tubepilot-ai` into Vercel with root directory set to `frontend/` (uses [`frontend/vercel.json`](../frontend/vercel.json)).
2. Set environment variable `NEXT_PUBLIC_API_URL=https://<your-backend-domain>`.
3. Configure your custom domain in Vercel and Render/Railway (automatic HTTPS via TLS certificates).

## 4. Automated GitHub Actions CI/CD
- CI ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) runs `pytest`, `pip-audit`, `npm audit`, `npm run lint`, and `npm run build` on every push/PR to `main` and `develop`.
- CD ([`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml)) triggers automatically on merges to `main` once you add these repository secrets in GitHub Settings → Secrets and variables → Actions:
  - `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`
  - `RENDER_DEPLOY_HOOK_URL`

## 5. Production Database Backups
- Enable automated daily PostgreSQL snapshots on Render/Railway (or run `pg_dump "$DATABASE_URL" | gzip > tubepilot_$(date +%F).sql.gz` via scheduled cron to encrypted S3/R2 storage).
