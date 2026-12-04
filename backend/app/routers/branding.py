from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import BrandingProfile
from ..schemas import BrandingGenerateRequest, BrandingLocalizationUpdate, BrandingProfileOut, EmailCheckRequest
from ..services.branding_service import BrandingService
from ..services.multilingual_catalog import SUPPORTED_LANGUAGES

router = APIRouter(prefix="/api/branding", tags=["branding"])


@router.get("/languages")
def list_supported_languages():
    return {"languages": [{"code": k, **v} for k, v in SUPPORTED_LANGUAGES.items()]}


@router.get("/profiles", response_model=list[BrandingProfileOut])
def list_branding_profiles(db: Session = Depends(get_db)):
    return db.query(BrandingProfile).order_by(BrandingProfile.created_at.desc()).all()


@router.post("/generate", response_model=BrandingProfileOut)
def generate_branding(req: BrandingGenerateRequest, db: Session = Depends(get_db)):
    return BrandingService(db).generate_branding(req)


@router.patch("/profiles/{profile_id}/localization/{lang}", response_model=BrandingProfileOut)
def update_branding_localization(
    profile_id: str,
    lang: str,
    patch: BrandingLocalizationUpdate,
    db: Session = Depends(get_db),
):
    profile = db.get(BrandingProfile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Branding profile not found")
    return BrandingService(db).update_localization(profile, lang.lower(), patch)


@router.post("/profiles/{profile_id}/activate", response_model=BrandingProfileOut)
def activate_profile(profile_id: str, db: Session = Depends(get_db)):
    profile = db.get(BrandingProfile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Branding profile not found")
    db.query(BrandingProfile).update({BrandingProfile.is_active: False})
    profile.is_active = True
    db.commit()
    db.refresh(profile)
    return profile


@router.post("/check-email")
def check_email_availability(req: EmailCheckRequest, db: Session = Depends(get_db)):
    return {"results": BrandingService(db).check_email_candidates(req.email_candidates)}
