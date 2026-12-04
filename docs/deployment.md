# Deployment Guide

## Prerequisites
- **PostgreSQL 16** (or use `docker-compose.yml`)
- **Python 3.11+** and **FFmpeg / FFprobe**
- **Node.js 20+**
- **Google Cloud Project** with enabled APIs:
  - Google Drive API
  - YouTube Data API v3
  - YouTube Analytics API
  - OAuth 2.0 Client ID (Web application) with redirect URI `https://<your-backend>/api/auth/google/callback`

## Production Environment Variables
1. Generate a Fernet encryption key for OAuth tokens:
   ```bash
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```
2. Set `TOKEN_ENCRYPTION_KEY` and a strong `OAUTH_STATE_SECRET` in `.env`.
3. Set `DATABASE_URL=postgresql+psycopg://user:password@host:5432/tubepilot`.
4. Initialize PostgreSQL schema using `database/schema.sql` (also auto-created via SQLAlchemy on startup).
5. Optionally configure `STORAGE_BACKEND=s3` with Cloudflare R2, AWS S3, or GCS S3-interop credentials for processed video persistence.

## Running with Docker Compose
```bash
cp .env.example .env
# Edit .env with your secrets and Google OAuth credentials
docker compose up -d --build
```
- Frontend Dashboard: `http://localhost:3000`
- Backend OpenAPI Docs: `http://localhost:8000/docs`
