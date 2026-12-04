from __future__ import annotations

import os
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..config import get_settings
from ..database import SessionLocal, get_db
from ..models import AppCredential
from ..schemas import CredentialsStatusOut, CredentialsUpdateRequest
from ..security import TokenCipher

router = APIRouter(prefix="/api/settings", tags=["settings"])

CREDENTIAL_ENV_MAP = {
    "google_client_id": "GOOGLE_CLIENT_ID",
    "google_client_secret": "GOOGLE_CLIENT_SECRET",
    "google_redirect_uri": "GOOGLE_REDIRECT_URI",
    "gemini_api_key": "GEMINI_API_KEY",
    "openai_api_key": "OPENAI_API_KEY",
    "hf_api_token": "HF_API_TOKEN",
}


def load_saved_credentials_into_env() -> None:
    """Loads Fernet-encrypted in-app credentials into process env and refreshes Settings cache."""
    db = SessionLocal()
    try:
        rows = db.query(AppCredential).all()
        if not rows:
            return
        cipher = TokenCipher()
        for row in rows:
            env_name = CREDENTIAL_ENV_MAP.get(row.cred_key)
            if env_name and row.encrypted_value:
                try:
                    val = cipher.decrypt(row.encrypted_value)
                    if val:
                        os.environ[env_name] = val
                except Exception:
                    continue
        get_settings.cache_clear()
    finally:
        db.close()


def effective_redirect_uri(request: Request) -> str:
    settings = get_settings()
    configured_uri = settings.google_redirect_uri.strip()
    default_uri = "http://localhost:8000/api/auth/google/callback"
    if configured_uri and configured_uri != default_uri:
        return configured_uri
    base = str(request.base_url).rstrip("/")
    return f"{base}/api/auth/google/callback"


@router.get("/credentials", response_model=CredentialsStatusOut)
def get_credentials_status(request: Request):
    s = get_settings()
    cid = s.google_client_id.strip()
    preview = f"{cid[:12]}...{cid[-16:]}" if len(cid) > 30 else ("configured" if cid else None)
    return CredentialsStatusOut(
        google_client_id_set=bool(cid),
        google_client_secret_set=bool(s.google_client_secret.strip()),
        google_client_id_preview=preview,
        google_redirect_uri=effective_redirect_uri(request),
        gemini_api_key_set=bool(s.gemini_api_key.strip()),
        openai_api_key_set=bool(s.openai_api_key.strip()),
        hf_api_token_set=bool(s.hf_api_token.strip()),
    )


@router.post("/credentials", response_model=CredentialsStatusOut)
def update_credentials(req: CredentialsUpdateRequest, request: Request, db: Session = Depends(get_db)):
    cipher = TokenCipher()
    updated_keys: list[str] = []

    for field, env_name in CREDENTIAL_ENV_MAP.items():
        raw_val = getattr(req, field, None)
        if raw_val is None:
            continue
        val = raw_val.strip()
        if not val:
            continue
        existing = db.get(AppCredential, field)
        enc = cipher.encrypt(val)
        if existing:
            existing.encrypted_value = enc
        else:
            db.add(AppCredential(cred_key=field, encrypted_value=enc))
        os.environ[env_name] = val
        updated_keys.append(field)

    db.commit()
    get_settings.cache_clear()
    if updated_keys:
        log_activity(db, "settings", f"Updated encrypted credentials ({', '.join(updated_keys)})", level="audit")

    return get_credentials_status(request)
