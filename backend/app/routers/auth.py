from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..config import get_settings
from ..database import get_db
from ..models import OAuthConnection
from ..schemas import OAuthConnectionOut, OAuthStartResponse
from ..security import verify_oauth_state
from ..services.drive_service import (
    GOOGLE_OAUTH_SCOPES,
    exchange_google_oauth_code,
    get_google_auth_start_url,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/google/start", response_model=OAuthStartResponse)
def start_google_oauth(provider: str = Query(default="google_combined")):
    url, scopes, configured = get_google_auth_start_url(provider=provider)
    note = (
        "Open authorization_url in your browser to grant Google Drive & YouTube OAuth scopes."
        if configured
        else "Google OAuth client credentials are not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env."
    )
    return OAuthStartResponse(
        authorization_url=url,
        provider=provider,
        scopes=scopes,
        configured=configured,
        note=note,
    )


@router.get("/google/callback")
def google_oauth_callback(code: str = Query(...), state: str = Query(...), db: Session = Depends(get_db)):
    try:
        state_data = verify_oauth_state(state)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    conn = exchange_google_oauth_code(db, code=code, provider=state_data.get("provider", "google_combined"))
    settings = get_settings()
    redirect_target = f"{settings.frontend_url.rstrip('/')}/?oauth=connected&connection_id={conn.id}"
    return RedirectResponse(url=redirect_target)


@router.get("/connections", response_model=list[OAuthConnectionOut])
def list_connections(db: Session = Depends(get_db)):
    return db.query(OAuthConnection).order_by(OAuthConnection.created_at.desc()).all()


@router.post("/connections/{connection_id}/revoke", response_model=OAuthConnectionOut)
def revoke_connection(connection_id: str, db: Session = Depends(get_db)):
    conn = db.get(OAuthConnection, connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="OAuth connection not found")
    conn.status = "revoked"
    conn.encrypted_access_token = ""
    conn.encrypted_refresh_token = None
    db.commit()
    db.refresh(conn)
    log_activity(db, "oauth", f"Revoked OAuth connection {conn.account_email or conn.id}", level="audit")
    return conn
