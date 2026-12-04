from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..database import get_db
from ..models import BrandingProfile, MediaAsset, PublishingHistory, UploadJob, UserAccount, UserSyncState, VideoVersion
from ..schemas import (
    AuthTokenOut,
    LoginRequest,
    RegisterRequest,
    SyncStateOut,
    SyncStateUpdate,
    UserAccountOut,
)
from ..security import create_access_token, hash_password, verify_access_token, verify_password

router = APIRouter(prefix="/api/account", tags=["account"])


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> UserAccount:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = verify_access_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    user = db.get(UserAccount, payload.get("sub"))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Account inactive or not found")
    return user


@router.post("/register", response_model=AuthTokenOut)
def register_account(req: RegisterRequest, db: Session = Depends(get_db)):
    clean_email = req.email.strip().lower()
    if "@" not in clean_email:
        raise HTTPException(status_code=400, detail="Valid email address required")
    existing = db.query(UserAccount).filter(UserAccount.email == clean_email).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    now = datetime.now(timezone.utc)
    user = UserAccount(
        email=clean_email,
        full_name=req.full_name.strip() or clean_email.split("@")[0],
        password_hash=hash_password(req.password),
        last_device=req.device_type,
        last_login_at=now,
    )
    db.add(user)
    db.flush()

    sync = UserSyncState(user_id=user.id, last_synced_from=req.device_type)
    db.add(sync)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email, req.device_type)
    log_activity(db, "account", f"Registered account '{user.email}' from {req.device_type}", level="audit")
    return AuthTokenOut(access_token=token, user=UserAccountOut.model_validate(user))


@router.post("/login", response_model=AuthTokenOut)
def login_account(req: LoginRequest, db: Session = Depends(get_db)):
    clean_email = req.email.strip().lower()
    user = db.query(UserAccount).filter(UserAccount.email == clean_email).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    user.last_device = req.device_type
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email, req.device_type)
    log_activity(db, "account", f"Signed in '{user.email}' from {req.device_type}", level="audit")
    return AuthTokenOut(access_token=token, user=UserAccountOut.model_validate(user))


@router.get("/me", response_model=UserAccountOut)
def get_me(user: UserAccount = Depends(get_current_user)):
    return user


@router.get("/sync")
def get_sync_snapshot(user: UserAccount = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns synchronized settings and workspace summary for Web & Desktop PC clients."""
    sync = db.query(UserSyncState).filter(UserSyncState.user_id == user.id).first()
    if not sync:
        sync = UserSyncState(user_id=user.id, last_synced_from="web")
        db.add(sync)
        db.commit()
        db.refresh(sync)

    active_brand = db.query(BrandingProfile).filter(BrandingProfile.is_active.is_(True)).first()
    return {
        "sync_state": SyncStateOut.model_validate(sync),
        "workspace_summary": {
            "active_channel": active_brand.channel_name if active_brand else None,
            "total_assets": db.query(MediaAsset).count(),
            "total_versions": db.query(VideoVersion).count(),
            "pending_uploads": db.query(UploadJob).filter(UploadJob.status == "awaiting_approval").count(),
            "published_count": db.query(PublishingHistory).count(),
        },
    }


@router.put("/sync", response_model=SyncStateOut)
def update_sync_state(
    req: SyncStateUpdate,
    user: UserAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sync = db.query(UserSyncState).filter(UserSyncState.user_id == user.id).first()
    if not sync:
        sync = UserSyncState(user_id=user.id)
        db.add(sync)

    if req.theme is not None:
        sync.theme = req.theme
    if req.selected_languages is not None:
        sync.selected_languages = req.selected_languages
    if req.channel_settings is not None:
        sync.channel_settings = req.channel_settings
    if req.automation_preferences is not None:
        sync.automation_preferences = req.automation_preferences
    if req.desktop_preferences is not None:
        sync.desktop_preferences = req.desktop_preferences
    sync.last_synced_from = req.device_type
    db.commit()
    db.refresh(sync)
    return sync
