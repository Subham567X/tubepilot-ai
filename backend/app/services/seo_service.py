from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from googleapiclient.discovery import build
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..models import BrandingProfile, MediaAsset, OAuthConnection, SeoMetadataVersion, VideoVersion
from ..schemas import SeoGenerateRequest
from .ai_engine import AIEngine
from .drive_service import get_valid_google_credentials
from .multilingual_catalog import SUPPORTED_LANGUAGES, build_localized_seo_fallback


class SeoService:
    """Multilingual YouTube SEO engine supporting Bengali, Hindi, English, mixed-language tags, and strict zero-hallucination stats."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.ai = AIEngine()

    def generate_seo(self, req: SeoGenerateRequest) -> SeoMetadataVersion:
        asset = self.db.get(MediaAsset, req.asset_id)
        if not asset:
            raise ValueError("Media asset not found")

        version = self.db.get(VideoVersion, req.version_id) if req.version_id else (
            self.db.query(VideoVersion)
            .filter(VideoVersion.asset_id == asset.id)
            .order_by(VideoVersion.version_number.desc())
            .first()
        )
        brand = self.db.query(BrandingProfile).filter(BrandingProfile.is_active.is_(True)).first()
        niche = brand.niche if brand else "Technology & AI"
        channel_name = brand.channel_name if brand else "TubePilot Studio"

        langs = [l.strip().lower() for l in (req.languages or [req.target_language or "en"]) if l.strip()] or ["en"]
        primary_lang = langs[0]

        clean_topic = re.sub(r"[_\-\.]+", " ", Path(asset.suggested_name or asset.original_name).stem).strip().title()
        is_short = bool(version and version.is_short) or bool(asset.duration_sec and asset.duration_sec <= 60)

        # Build localized SEO for each selected language
        localized_seo: dict[str, Any] = {}
        used_provider = "local_heuristic"
        combined_primary: list[str] = []
        combined_secondary: list[str] = []
        combined_long_tail: list[str] = []
        combined_hashtags: list[str] = []

        for lang in langs:
            fb_loc = build_localized_seo_fallback(lang, clean_topic, niche, channel_name, is_short)
            lang_name = SUPPORTED_LANGUAGES.get(lang, {}).get("name", lang)
            ai_loc, prov = self.ai.generate_json(
                f"You are a YouTube SEO strategist writing native {lang_name}. Never invent search-volume statistics.",
                (
                    f"Generate YouTube SEO metadata in {lang_name} (code={lang}) for topic='{clean_topic}', "
                    f"niche='{niche}', channel='{channel_name}', is_short={is_short}. "
                    "Return JSON with title (<=100 chars), short_description, description, primary_keywords (list), "
                    "secondary_keywords (list), long_tail_keywords (list), hashtags (list), pinned_comment, playlist_name."
                ),
                fb_loc,
            )
            if prov != "local_heuristic":
                used_provider = prov

            entry = {
                "language_code": lang,
                "language_name": lang_name,
                "title": str(ai_loc.get("title") or fb_loc["title"])[:100],
                "short_description": str(ai_loc.get("short_description") or fb_loc["short_description"]),
                "description": str(ai_loc.get("description") or fb_loc["description"]),
                "primary_keywords": [str(k) for k in ai_loc.get("primary_keywords", fb_loc["primary_keywords"])],
                "secondary_keywords": [str(k) for k in ai_loc.get("secondary_keywords", fb_loc["secondary_keywords"])],
                "long_tail_keywords": [str(k) for k in ai_loc.get("long_tail_keywords", fb_loc["long_tail_keywords"])],
                "hashtags": [str(h) if str(h).startswith("#") else f"#{h}" for h in ai_loc.get("hashtags", fb_loc["hashtags"])][:5],
                "pinned_comment": str(ai_loc.get("pinned_comment") or fb_loc["pinned_comment"]),
                "playlist_name": str(ai_loc.get("playlist_name") or fb_loc["playlist_name"]),
            }
            localized_seo[lang] = entry
            combined_primary.extend(entry["primary_keywords"])
            combined_secondary.extend(entry["secondary_keywords"])
            combined_long_tail.extend(entry["long_tail_keywords"])
            combined_hashtags.extend(entry["hashtags"])

        primary_entry = localized_seo[primary_lang]
        dur = float((version.duration_sec if version else asset.duration_sec) or 60.0)
        chapters = [
            {"time": "00:00", "label": "Hook & Core Outcome"},
            {"time": f"00:{int(min(45, max(5, dur * 0.25))):02d}", "label": f"{clean_topic} Step-by-Step"},
            {"time": f"00:{int(min(58, max(10, dur * 0.75))):02d}", "label": "Key Takeaways & Next Episode"},
        ]

        search_intents = [
            {"intent": "how_to", "query_pattern": f"How to {clean_topic} step by step", "fit": "High tutorial intent"},
            {"intent": "comparison_workflow", "query_pattern": f"Best workflow for {clean_topic}", "fit": "Decision & tool research"},
            {"intent": "localized_search", "query_pattern": f"{clean_topic} ({', '.join(langs)})", "fit": "Multilingual discovery"},
        ]
        trending_topics = self._fetch_reliable_trends(niche)
        relevance_notes = [
            {
                "check": "Title length & hook placement",
                "status": "good" if 28 <= len(primary_entry["title"]) <= 70 else "tune",
                "detail": f"{len(primary_entry['title'])} chars (sweet spot 35-70 chars for mobile feed visibility).",
            },
            {
                "check": "Mixed-language keyword coverage",
                "status": "good" if len(langs) > 1 else "info",
                "detail": f"Generated {len(list(dict.fromkeys(combined_primary + combined_secondary)))} keywords across {langs}. Search-volume numbers are omitted unless connected to an external keyword dataset.",
            },
            *[{"check": "Existing metadata audit", "status": "warning", "detail": n} for n in self._evaluate_existing_metadata(req.existing_title, req.existing_description)],
        ]

        prev_records = (
            self.db.query(SeoMetadataVersion)
            .filter(SeoMetadataVersion.asset_id == asset.id)
            .order_by(SeoMetadataVersion.seo_version.desc())
            .all()
        )
        for p in prev_records:
            p.is_current = False

        next_seo_ver = (prev_records[0].seo_version + 1) if prev_records else 1
        prev_title = req.existing_title or (prev_records[0].title if prev_records else None)
        prev_desc = req.existing_description or (prev_records[0].description if prev_records else None)

        all_tags = list(dict.fromkeys([*combined_primary, *combined_secondary, *combined_long_tail]))[:30]
        seo = SeoMetadataVersion(
            asset_id=asset.id,
            version_id=version.id if version else None,
            seo_version=next_seo_ver,
            title=primary_entry["title"][:100],
            previous_title=prev_title,
            title_variants=[v["title"] for v in localized_seo.values()][:5] or [primary_entry["title"]],
            short_description=primary_entry["short_description"],
            description=primary_entry["description"],
            previous_description=prev_desc,
            primary_keywords=list(dict.fromkeys(combined_primary))[:15],
            secondary_keywords=list(dict.fromkeys(combined_secondary))[:15],
            long_tail_keywords=list(dict.fromkeys(combined_long_tail))[:15],
            tags=all_tags,
            hashtags=list(dict.fromkeys(combined_hashtags))[:6],
            search_intent_suggestions=search_intents,
            trending_topic_suggestions=trending_topics,
            chapters=chapters,
            keyword_relevance_notes=relevance_notes,
            languages=langs,
            localized_seo=localized_seo,
            category_id="28",
            category_name="Science & Technology",
            playlist_recommendation=primary_entry["playlist_name"],
            pinned_comment=primary_entry["pinned_comment"],
            end_screen_plan={
                "best_for_viewer_slot": "Last 15 seconds (top-left)",
                "playlist_slot": f"{primary_entry['playlist_name']} (top-right)",
                "subscribe_element": "Bottom-center channel watermark",
            },
            language=primary_lang,
            made_for_kids=req.made_for_kids,
            thumbnail_path=version.thumbnail_path if version else None,
            subtitles_path=version.subtitles_path if version else None,
            ai_provider=used_provider,
            is_current=True,
        )
        self.db.add(seo)
        self.db.commit()
        self.db.refresh(seo)

        log_activity(
            self.db,
            "seo",
            f"Generated multilingual SEO v{seo.seo_version} ({langs}) for '{asset.original_name}'",
            details={"seo_id": seo.id, "asset_id": asset.id, "languages": langs},
        )
        return seo

    def _fetch_reliable_trends(self, niche: str) -> list[dict[str, Any]]:
        """Uses live YouTube mostPopular API when OAuth connected; never invents fake search volumes."""
        conn = self.db.query(OAuthConnection).filter(OAuthConnection.status == "connected").first()
        if conn:
            try:
                creds = get_valid_google_credentials(self.db, conn)
                yt = build("youtube", "v3", credentials=creds)
                resp = yt.videos().list(part="snippet", chart="mostPopular", videoCategoryId="28", maxResults=5).execute()
                items = resp.get("items", [])
                if items:
                    return [
                        {
                            "topic": it["snippet"]["title"],
                            "source": "youtube_mostPopular_api",
                            "note": "Live YouTube category chart snapshot (no fabricated volume metrics).",
                        }
                        for it in items
                    ]
            except Exception:
                pass
        return [
            {
                "topic": f"Step-by-step {niche} automation breakdown",
                "source": "editorial_angle_no_live_trend_feed",
                "note": "Connect YouTube OAuth to pull live chart topics; search-volume statistics are intentionally omitted.",
            },
            {
                "topic": f"Before vs After workflow comparison in {niche}",
                "source": "editorial_angle_no_live_trend_feed",
                "note": "High-retention comparison format.",
            },
        ]

    @staticmethod
    def _evaluate_existing_metadata(title: str | None, description: str | None) -> list[str]:
        notes: list[str] = []
        if title is not None:
            if len(title.strip()) < 25:
                notes.append("Existing title is under 25 characters and lacks search keywords/value hook.")
            elif len(title.strip()) > 70:
                notes.append("Existing title exceeds 70 characters and may truncate in YouTube mobile feeds.")
        if description is not None and len(description.strip()) < 100:
            notes.append("Existing description is thin (<100 chars) and lacks chapters, context, and keywords.")
        return notes
