from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import engine, get_db
from ..models import OAuthConnection
from ..schemas import CapabilityStatus

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check():
    return {"status": "ok", "service": "tubepilot-ai-backend"}


@router.get("/capabilities", response_model=CapabilityStatus)
def get_capabilities(db: Session = Depends(get_db)):
    settings = get_settings()
    ffmpeg = settings.resolved_ffmpeg()
    ffprobe = settings.resolved_ffprobe()
    connected_count = db.query(OAuthConnection).filter(OAuthConnection.status == "connected").count()

    requirements = [
        {
            "name": "Google Cloud OAuth 2.0 (Drive + YouTube Data + YouTube Analytics)",
            "configured": settings.google_oauth_configured,
            "connected_accounts": connected_count,
            "required_for": "Scanning remote Google Drive folders, uploading videos/thumbnails/captions to YouTube, and pulling live YouTube Analytics.",
            "setup_note": "Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env with redirect URI http://localhost:8000/api/auth/google/callback.",
            "paid_or_quota": "Free Google Cloud project with YouTube Data API v3 daily quota (10,000 units/day default; unverified apps upload videos as private until Google audit).",
        },
        {
            "name": "FFmpeg & FFprobe Media Pipeline",
            "configured": bool(ffmpeg and ffprobe),
            "connected_accounts": 1 if ffmpeg else 0,
            "required_for": "Video probing, silence/volume/black-frame detection, smart cuts, audio normalization, color grading, Shorts 9:16 conversion, and thumbnail frame capture.",
            "setup_note": ffmpeg or "Install FFmpeg on PATH or set FFMPEG_PATH.",
            "paid_or_quota": "Open-source local binary (free).",
        },
        {
            "name": "AI LLM Provider (Gemini or OpenAI)",
            "configured": settings.ai_provider_name != "local_heuristic",
            "connected_accounts": 1 if settings.ai_provider_name != "local_heuristic" else 0,
            "required_for": "Semantic storytelling critique, advanced branding copy, and richer SEO metadata.",
            "setup_note": f"Active mode: {settings.ai_provider_name}. Set GEMINI_API_KEY or OPENAI_API_KEY in .env to enable cloud LLM synthesis.",
            "paid_or_quota": "External API billing applies when Gemini/OpenAI keys are configured; deterministic local heuristic works offline at zero cost.",
        },
        {
            "name": "Image Generation Provider (Hugging Face FLUX / Compatible API)",
            "configured": settings.image_provider_name != "pillow_studio_fallback",
            "connected_accounts": 1 if settings.image_provider_name != "pillow_studio_fallback" else 0,
            "required_for": "Generative AI background art in Thumbnail Studio, Logo Generator, and Banner Studio.",
            "setup_note": f"Active provider: {settings.image_provider_name}. Set HF_API_TOKEN for FLUX.1-schnell or IMAGE_API_URL + IMAGE_API_KEY.",
            "paid_or_quota": "Hugging Face Inference API has a rate-limited free tier; higher volume or dedicated endpoints require paid plans. Pillow Studio fallback runs offline for free.",
        },
        {
            "name": "PostgreSQL, Redis & Cloud Object Storage (S3/R2)",
            "configured": settings.database_url.startswith("postgresql") or bool(settings.redis_url.strip()),
            "connected_accounts": 1,
            "required_for": "Multi-worker PostgreSQL persistence, Redis task queuing, and durable S3/R2 media storage.",
            "setup_note": f"DB dialect={engine.dialect.name}, redis={'configured' if settings.redis_url.strip() else 'in-process APScheduler'}, storage={settings.storage_backend}.",
            "paid_or_quota": "Managed PostgreSQL/Redis/S3 hosting costs depend on your cloud provider.",
        },
    ]

    return CapabilityStatus(
        ffmpeg_available=bool(ffmpeg),
        ffprobe_available=bool(ffprobe),
        ffmpeg_path=ffmpeg,
        google_oauth_configured=settings.google_oauth_configured,
        ai_provider=settings.ai_provider_name,
        image_provider=settings.image_provider_name,
        database_dialect=engine.dialect.name,
        storage_backend=settings.storage_backend,
        redis_configured=bool(settings.redis_url.strip()),
        external_requirements=requirements,
    )
