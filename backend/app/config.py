from __future__ import annotations

import os
import shutil
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    frontend_url: str = "http://localhost:3000"
    backend_public_url: str = "http://localhost:8000"

    # Security
    token_encryption_key: str = ""
    oauth_state_secret: str = "tubepilot-dev-oauth-state-secret"

    # Database (PostgreSQL in prod/Docker, SQLite fallback in zero-config dev)
    database_url: str = "sqlite:///./data/tubepilot.db"
    redis_url: str = ""

    # Storage
    storage_backend: str = "local"
    local_storage_dir: str = "./data/storage"
    s3_bucket: str = ""
    s3_endpoint_url: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_region: str = "auto"

    # Google OAuth 2.0 (Drive + YouTube Data + YouTube Analytics)
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/auth/google/callback"

    # AI Models
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Image Generation Providers
    hf_api_token: str = ""
    hf_image_model: str = "black-forest-labs/FLUX.1-schnell"
    image_api_url: str = ""
    image_api_key: str = ""

    # App release metadata
    app_version: str = "1.2.0"
    github_repository: str = "Subham567X/tubepilot-ai"
    ui_static_dir: str = ""

    # FFmpeg
    ffmpeg_path: str = ""
    ffprobe_path: str = ""

    def resolved_ffmpeg(self) -> str | None:
        if self.ffmpeg_path and Path(self.ffmpeg_path).exists():
            return self.ffmpeg_path
        found = shutil.which("ffmpeg")
        if found:
            return found
        # Common Windows winget location fallback
        winget_root = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
        if winget_root.exists():
            for exe in winget_root.rglob("ffmpeg.exe"):
                return str(exe)
        return None

    def resolved_ffprobe(self) -> str | None:
        if self.ffprobe_path and Path(self.ffprobe_path).exists():
            return self.ffprobe_path
        found = shutil.which("ffprobe")
        if found:
            return found
        winget_root = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
        if winget_root.exists():
            for exe in winget_root.rglob("ffprobe.exe"):
                return str(exe)
        return None

    @property
    def google_oauth_configured(self) -> bool:
        return bool(self.google_client_id.strip() and self.google_client_secret.strip())

    @property
    def ai_provider_name(self) -> str:
        if self.gemini_api_key.strip():
            return f"gemini:{self.gemini_model}"
        if self.openai_api_key.strip():
            return f"openai:{self.openai_model}"
        return "local_heuristic"

    @property
    def image_provider_name(self) -> str:
        if self.hf_api_token.strip():
            return f"huggingface:{self.hf_image_model}"
        if self.image_api_url.strip() and self.image_api_key.strip():
            return "custom_image_api"
        return "pillow_studio_fallback"

    def ensure_dirs(self) -> None:
        Path(self.local_storage_dir).mkdir(parents=True, exist_ok=True)
        for sub in ("uploads", "archives", "edited", "shorts", "thumbnails", "subtitles", "branding", "logos", "banners"):
            (Path(self.local_storage_dir) / sub).mkdir(parents=True, exist_ok=True)
        if self.database_url.startswith("sqlite:///"):
            db_path = Path(self.database_url.replace("sqlite:///", "", 1))
            db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings
