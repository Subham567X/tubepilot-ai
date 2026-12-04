# External API Requirements, Quotas & Permissions

TubePilot AI runs local media analysis, FFmpeg video editing, branding PNG synthesis, and deterministic SEO/selection workflows out-of-the-box. Connecting external cloud services unlocks remote Drive scanning, LLM semantic reasoning, and live YouTube publishing/analytics:

| Integration | Required Credentials / Setup | Permissions / Scopes | Quotas, Verification & Billing Notes |
| :--- | :--- | :--- | :--- |
| **Google Drive API v3** | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` | `drive.readonly` | Free in Google Cloud Console. Read-only scope guarantees TubePilot never deletes or overwrites original Drive files. |
| **YouTube Data API v3** | Same Google Cloud OAuth 2.0 Web Client | `youtube.upload`, `youtube.readonly` | Default quota: 10,000 units/day (video upload ≈ 1,600 units). **Important**: Unverified Google OAuth apps can only upload videos as `private` until Google completes API compliance audit. |
| **YouTube Analytics API v2** | Same Google Cloud OAuth 2.0 Web Client | `yt-analytics.readonly` | Free for channel owners; CTR/impressions require sufficient traffic thresholds in YouTube Studio. |
| **Gemini or OpenAI (Optional)** | `GEMINI_API_KEY` or `OPENAI_API_KEY` | API key | Paid usage billed by Google AI / OpenAI per token. When omitted, TubePilot uses local deterministic multilingual templates and FFprobe telemetry. |
| **Hugging Face FLUX / Image API (Optional)** | `HF_API_TOKEN` (`HF_IMAGE_MODEL=black-forest-labs/FLUX.1-schnell`) or `IMAGE_API_URL` + `IMAGE_API_KEY` | Inference token | Hugging Face Inference API provides a rate-limited free tier; larger volume or dedicated endpoints require paid plans. Pillow Studio fallback runs offline for free. |
| **Redis & S3 / R2 Storage (Optional)** | `REDIS_URL`, `STORAGE_BACKEND=s3`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | Bucket write/read | Paid managed Redis/S3 hosting for distributed workers and remote media storage. In-process APScheduler + local storage work out of the box. |
| **Brand Email Creation** | Custom domain registrar / Google Workspace | User verification required | TubePilot checks syntax & DNS MX records only; you must complete Gmail or Google Workspace signup and domain verification yourself. |
