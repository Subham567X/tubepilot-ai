from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Any

import dns.resolver
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..models import BrandingProfile
from ..schemas import BrandingGenerateRequest, BrandingLocalizationUpdate
from .ai_engine import AIEngine
from .multilingual_catalog import SUPPORTED_LANGUAGES, build_localized_branding_fallback
from .storage import StorageService


class BrandingService:
    """Advanced multilingual YouTube branding generator, asset renderer, and honest email recommender."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.ai = AIEngine()
        self.storage = StorageService()

    def generate_branding(self, req: BrandingGenerateRequest) -> BrandingProfile:
        langs = [l.strip().lower() for l in (req.languages or ["en"]) if l.strip()] or ["en"]
        primary_lang = langs[0]

        slug_words = [w for w in re.split(r"[^a-zA-Z0-9]+", req.niche) if len(w) > 2][:2]
        base_name = "".join(w.capitalize() for w in slug_words) or "TubePilot"
        channel_name = f"{base_name} Studio"
        slug = re.sub(r"[^a-z0-9]", "", channel_name.lower()) or "tubepilot"
        handle = f"@{slug}"
        username = f"{slug}_official"

        # Generate per-language localizations
        localized_content: dict[str, Any] = {}
        used_provider = "local_heuristic"
        for lang in langs:
            fb_loc = build_localized_branding_fallback(
                lang=lang,
                channel_name=channel_name,
                niche=req.niche,
                audience=req.target_audience,
                tone=req.tone,
                keywords=req.preferred_keywords,
            )
            lang_name = SUPPORTED_LANGUAGES.get(lang, {}).get("name", lang)
            sys_p = f"You are a native {lang_name} YouTube brand strategist."
            usr_p = (
                f"Generate natural, culturally appropriate YouTube channel branding in {lang_name} (code={lang}) "
                f"for niche='{req.niche}', target_audience='{req.target_audience}', tone='{req.tone}', keywords={req.preferred_keywords}. "
                "Return JSON with keys: channel_names (list of 3), tagline, description, about_text, channel_intro, "
                "target_audience_profile, brand_voice, brand_identity, category, keywords (list)."
            )
            loc_data, prov = self.ai.generate_json(sys_p, usr_p, fb_loc)
            if prov != "local_heuristic":
                used_provider = prov
            localized_content[lang] = {
                "language_code": lang,
                "language_name": lang_name,
                "channel_names": loc_data.get("channel_names", fb_loc["channel_names"]),
                "tagline": str(loc_data.get("tagline") or fb_loc["tagline"]),
                "description": str(loc_data.get("description") or fb_loc["description"]),
                "about_text": str(loc_data.get("about_text") or fb_loc["about_text"]),
                "channel_intro": str(loc_data.get("channel_intro") or fb_loc["channel_intro"]),
                "target_audience_profile": str(loc_data.get("target_audience_profile") or fb_loc["target_audience_profile"]),
                "brand_voice": str(loc_data.get("brand_voice") or fb_loc["brand_voice"]),
                "brand_identity": str(loc_data.get("brand_identity") or fb_loc["brand_identity"]),
                "category": str(loc_data.get("category") or fb_loc["category"]),
                "keywords": [str(k) for k in loc_data.get("keywords", fb_loc["keywords"])][:15],
            }

        primary_loc = localized_content[primary_lang]
        chosen_name = str((primary_loc["channel_names"] or [channel_name])[0])[:255]
        clean_slug = re.sub(r"[^a-z0-9]", "", chosen_name.lower()) or slug
        handle = f"@{clean_slug}"
        username = f"{clean_slug}_official"

        palette = {
            "primary": "#050816",
            "secondary": "#0F172A",
            "accent": "#22D3EE",
            "electric_purple": "#8B5CF6",
            "highlight": "#F59E0B",
            "text": "#F8FAFC",
        }

        suggested_emails = self._build_brand_email_candidates(clean_slug, req.custom_domain)
        email_checks = self.check_email_candidates(suggested_emails)

        logo_path, banner_path, template_path = self._render_brand_assets(
            channel_name=chosen_name,
            tagline=primary_loc["tagline"],
            handle=handle,
            palette=palette,
        )

        self.db.query(BrandingProfile).update({BrandingProfile.is_active: False})

        profile = BrandingProfile(
            channel_name=chosen_name,
            handle=handle,
            username=username,
            tagline=primary_loc["tagline"][:255],
            description=primary_loc["description"],
            about_text=primary_loc["about_text"],
            channel_intro=primary_loc["channel_intro"],
            target_audience_profile=primary_loc["target_audience_profile"],
            brand_voice=primary_loc["brand_voice"],
            brand_identity=primary_loc["brand_identity"],
            niche=req.niche,
            languages=langs,
            localized_content=localized_content,
            social_links=req.social_links or {"youtube": handle, "x": handle},
            keywords=primary_loc["keywords"],
            categories=[primary_loc["category"], "Education", "Howto & Style"],
            color_palette=palette,
            visual_identity={
                "typography": "Space Grotesk / Inter + Noto Sans Multilingual",
                "thumbnail_style": "High-contrast neon cyber scrim with electric purple/cyan hierarchy",
                "banner_layout": "2560x1440 with 1546x423 mobile safe zone",
                "alternative_names": primary_loc["channel_names"],
            },
            suggested_emails=suggested_emails,
            email_check_results=email_checks,
            logo_path=str(logo_path),
            banner_path=str(banner_path),
            thumbnail_template_path=str(template_path),
            ai_provider=used_provider,
            is_active=True,
        )
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)

        log_activity(
            self.db,
            "branding",
            f"Generated multilingual branding '{profile.channel_name}' for languages={langs}",
            details={"profile_id": profile.id, "languages": langs, "ai_provider": used_provider},
        )
        return profile

    def update_localization(self, profile: BrandingProfile, lang: str, patch: BrandingLocalizationUpdate) -> BrandingProfile:
        locs = dict(profile.localized_content or {})
        current = dict(locs.get(lang) or {})
        for k, v in patch.model_dump(exclude_none=True).items():
            if k == "channel_name":
                names = list(current.get("channel_names") or [])
                current["channel_names"] = [v, *[n for n in names if n != v]]
            else:
                current[k] = v
        locs[lang] = current
        profile.localized_content = locs
        if lang == (profile.languages[0] if profile.languages else "en"):
            if patch.channel_name:
                profile.channel_name = patch.channel_name
            if patch.tagline:
                profile.tagline = patch.tagline
            if patch.description:
                profile.description = patch.description
            if patch.about_text:
                profile.about_text = patch.about_text
            if patch.channel_intro:
                profile.channel_intro = patch.channel_intro
        self.db.commit()
        self.db.refresh(profile)
        return profile

    @staticmethod
    def _build_brand_email_candidates(slug: str, custom_domain: str | None) -> list[str]:
        candidates = [
            f"{slug}.media@gmail.com",
            f"{slug}.official@gmail.com",
            f"{slug}.studio@gmail.com",
            f"contact.{slug}@gmail.com",
        ]
        if custom_domain and custom_domain.strip():
            dom = custom_domain.strip().lower()
            candidates = [f"hello@{dom}", f"media@{dom}", f"studio@{dom}", *candidates]
        return candidates

    def check_email_candidates(self, candidates: list[str]) -> list[dict[str, Any]]:
        """Checks syntax and DNS MX records without falsely claiming mailbox creation or ownership."""
        results: list[dict[str, Any]] = []
        email_re = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

        for email in candidates:
            clean = email.strip().lower()
            valid_syntax = bool(email_re.match(clean))
            domain = clean.split("@", 1)[1] if "@" in clean else ""
            mx_records: list[str] = []
            domain_has_mx = False

            if valid_syntax and domain:
                try:
                    answers = dns.resolver.resolve(domain, "MX", lifetime=2.5)
                    mx_records = [str(r.exchange).rstrip(".") for r in answers]
                    domain_has_mx = len(mx_records) > 0
                except Exception:
                    domain_has_mx = False

            if not valid_syntax:
                availability = "invalid_syntax"
                guidance = "Fix email syntax before checking."
            elif domain in {"gmail.com", "outlook.com", "yahoo.com"}:
                availability = "provider_verification_required"
                guidance = (
                    "Public mailbox availability APIs are not exposed by free webmail providers. "
                    "Complete official signup & verification at accounts.google.com/SignUp."
                )
            elif domain_has_mx:
                availability = "domain_mx_active_mailbox_unverified"
                guidance = (
                    f"Domain '{domain}' has active MX records ({', '.join(mx_records[:2])}). "
                    "Provision & verify this mailbox inside Google Workspace or your mail host."
                )
            else:
                availability = "domain_unregistered_or_no_mx"
                guidance = (
                    f"No MX records detected for '{domain}'. Register the domain and configure MX / Google Workspace."
                )

            results.append({
                "email": clean,
                "valid_syntax": valid_syntax,
                "domain": domain,
                "domain_has_mx": domain_has_mx,
                "mx_records": mx_records[:3],
                "status": availability,
                "verified_ownership": False,
                "authorization_workflow_url": (
                    "https://accounts.google.com/SignUp"
                    if domain == "gmail.com"
                    else "https://workspace.google.com/"
                ),
                "guidance": guidance,
            })
        return results

    def _render_brand_assets(
        self,
        channel_name: str,
        tagline: str,
        handle: str,
        palette: dict[str, Any],
    ) -> tuple[Path, Path, Path]:
        primary = str(palette.get("primary", "#050816"))
        secondary = str(palette.get("secondary", "#0F172A"))
        accent = str(palette.get("accent", "#22D3EE"))
        purple = str(palette.get("electric_purple", "#8B5CF6"))
        text_col = str(palette.get("text", "#F8FAFC"))

        uid = uuid.uuid4().hex[:6]
        font_xl = self._load_font(120)
        font_lg = self._load_font(68)
        font_md = self._load_font(38)

        logo_path = self.storage.path_for("branding", f"logo-{uid}.png")
        logo = Image.new("RGB", (512, 512), primary)
        dl = ImageDraw.Draw(logo)
        dl.rounded_rectangle([(28, 28), (484, 484)], radius=96, fill=secondary, outline=accent, width=10)
        initials = "".join([w[0].upper() for w in channel_name.split()[:2]]) or "TP"
        dl.text((155, 160), initials, fill=accent, font=font_xl)
        dl.rectangle([(120, 336), (392, 350)], fill=purple)
        dl.text((112, 372), handle[:18], fill=text_col, font=self._load_font(28))
        logo.save(logo_path, format="PNG")

        banner_path = self.storage.path_for("branding", f"banner-{uid}.png")
        banner = Image.new("RGB", (2560, 1440), primary)
        dbn = ImageDraw.Draw(banner)
        dbn.rectangle([(0, 508), (2560, 931)], fill=secondary)
        dbn.rectangle([(507, 508), (2053, 520)], fill=accent)
        dbn.rectangle([(507, 919), (2053, 931)], fill=purple)
        dbn.text((620, 610), channel_name[:28], fill=text_col, font=self._load_font(92))
        dbn.text((624, 735), tagline[:64], fill=accent, font=font_md)
        dbn.text((624, 800), f"{handle}  •  Subscribe for Weekly Uploads", fill=text_col, font=self._load_font(30))
        banner.save(banner_path, format="PNG")

        template_path = self.storage.path_for("branding", f"thumb-template-{uid}.png")
        tmpl = Image.new("RGB", (1280, 720), primary)
        dt = ImageDraw.Draw(tmpl)
        dt.rectangle([(0, 0), (18, 720)], fill=accent)
        dt.rectangle([(18, 0), (660, 720)], fill=secondary)
        dt.text((60, 210), "HOOK TITLE", fill=text_col, font=font_lg)
        dt.text((60, 300), "GOES HERE", fill=purple, font=font_lg)
        dt.rounded_rectangle([(60, 540), (420, 608)], radius=12, fill=accent)
        dt.text((84, 558), channel_name.upper()[:20], fill=primary, font=self._load_font(28))
        tmpl.save(template_path, format="PNG")

        return logo_path, banner_path, template_path

    @staticmethod
    def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
        for candidate in (
            "C:/Windows/Fonts/NirmalaB.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ):
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                continue
        return ImageFont.load_default()
