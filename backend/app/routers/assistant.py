from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AutomationPolicy, BrandingProfile, MediaAsset, UploadJob, VideoVersion
from ..schemas import AssistantChatRequest, AssistantChatResponse
from ..services.ai_engine import AIEngine

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
def chat_with_assistant(req: AssistantChatRequest, db: Session = Depends(get_db)):
    videos = db.query(MediaAsset).filter(MediaAsset.media_type == "video").count()
    versions = db.query(VideoVersion).count()
    awaiting = db.query(UploadJob).filter(UploadJob.status == "awaiting_approval").count()
    brand = db.query(BrandingProfile).filter(BrandingProfile.is_active.is_(True)).first()
    policy = db.query(AutomationPolicy).first()

    ctx = {
        "videos": videos,
        "edited_versions": versions,
        "awaiting_approval_uploads": awaiting,
        "active_channel": brand.channel_name if brand else None,
        "automation_enabled": policy.enabled if policy else False,
        "languages": req.languages,
    }

    q = req.message.lower()
    suggested_page = "dashboard"
    if any(k in q for k in ("thumb", "cover", "image")):
        suggested_page = "thumbnails"
    elif any(k in q for k in ("logo", "icon")):
        suggested_page = "logos"
    elif "banner" in q:
        suggested_page = "banners"
    elif any(k in q for k in ("seo", "title", "tag", "keyword", "hashtag")):
        suggested_page = "seo"
    elif any(k in q for k in ("edit", "cut", "audio", "subtitle", "short")):
        suggested_page = "reedit"
    elif any(k in q for k in ("drive", "zip", "folder", "scan")):
        suggested_page = "drive"
    elif any(k in q for k in ("upload", "publish", "schedule", "calendar")):
        suggested_page = "publisher"
    elif any(k in q for k in ("brand", "email", "bangla", "bengali", "hindi")):
        suggested_page = "branding"

    fallback_reply = (
        f"Live TubePilot Context: {videos} video(s) in library, {versions} edited version(s), "
        f"{awaiting} upload(s) awaiting your approval"
        + (f", active brand '{brand.channel_name}'." if brand else ", no active brand generated yet.")
        + f" Based on your prompt, open **{suggested_page}** to run the next step safely."
    )

    ai_data, provider = AIEngine().generate_json(
        "You are the built-in TubePilot AI Assistant. Be concise, accurate, and grounded in the live workspace context.",
        f"Workspace context: {ctx}. User question: {req.message}. Return JSON with key 'reply'.",
        {"reply": fallback_reply},
    )

    return AssistantChatResponse(
        reply=str(ai_data.get("reply") or fallback_reply),
        provider=provider,
        suggested_page=suggested_page,
        live_context=ctx,
    )
