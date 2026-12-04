from __future__ import annotations

import io
import math
import subprocess
import uuid
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..config import get_settings
from ..models import MediaAsset, StudioAsset
from ..schemas import BannerStudioRequest, LogoStudioRequest, ThumbnailStudioRequest
from .storage import StorageService


class VisualStudioService:
    """Unified studio for AI/Pillow Thumbnail generation, Logo concepts (transparent RGBA), and 2560x1440 YouTube Banners."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.storage = StorageService()

    def _try_external_image_api(self, prompt: str, width: int, height: int) -> tuple[Image.Image | None, str]:
        if self.settings.hf_api_token.strip():
            url = f"https://router.huggingface.co/hf-inference/models/{self.settings.hf_image_model}"
            headers = {"Authorization": f"Bearer {self.settings.hf_api_token.strip()}"}
            try:
                with httpx.Client(timeout=45.0) as client:
                    resp = client.post(url, headers=headers, json={"inputs": prompt})
                    if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("image/"):
                        img = Image.open(io.BytesIO(resp.content)).convert("RGBA").resize((width, height))
                        return img, f"huggingface:{self.settings.hf_image_model}"
            except Exception:
                pass

        if self.settings.image_api_url.strip() and self.settings.image_api_key.strip():
            try:
                headers = {"Authorization": f"Bearer {self.settings.image_api_key.strip()}"}
                with httpx.Client(timeout=45.0) as client:
                    resp = client.post(
                        self.settings.image_api_url.strip(),
                        headers=headers,
                        json={"prompt": prompt, "width": width, "height": height},
                    )
                    if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("image/"):
                        img = Image.open(io.BytesIO(resp.content)).convert("RGBA").resize((width, height))
                        return img, "custom_image_api"
            except Exception:
                pass
        return None, "pillow_studio_fallback"

    def generate_thumbnails(self, req: ThumbnailStudioRequest) -> list[StudioAsset]:
        media = self.db.get(MediaAsset, req.asset_id) if req.asset_id else None
        variant_group = f"thumb-{uuid.uuid4().hex[:8]}"
        created: list[StudioAsset] = []

        # Extract video frame once if requested & available
        extracted_frame: Image.Image | None = None
        if media and media.local_path and Path(media.local_path).exists():
            ffmpeg = self.settings.resolved_ffmpeg()
            if ffmpeg:
                tmp_frame = self.storage.path_for("thumbnails", f"frame-{uuid.uuid4().hex[:6]}.jpg")
                seek = min(max(0.5, (media.duration_sec or 4.0) * 0.3), 12.0)
                proc = subprocess.run(
                    [ffmpeg, "-y", "-hide_banner", "-ss", f"{seek:.2f}", "-i", media.local_path, "-vframes", "1", "-q:v", "2", str(tmp_frame)],
                    capture_output=True,
                    timeout=30,
                    check=False,
                )
                if proc.returncode == 0 and tmp_frame.exists():
                    extracted_frame = Image.open(tmp_frame).convert("RGBA").resize((1280, 720))
                    tmp_frame.unlink(missing_ok=True)

        variation_configs = [
            {"label": "Variant A — Electric Split", "pos": req.subject_position, "bg": req.background_style, "accent": req.accent_color},
            {"label": "Variant B — Purple High-Contrast", "pos": "left" if req.subject_position == "right" else "right", "bg": "studio_dark", "accent": req.secondary_color},
            {"label": "Variant C — Bold Spotlight", "pos": "center", "bg": "warm_contrast", "accent": "#F59E0B"},
            {"label": "Variant D — Video Frame Grade", "pos": req.subject_position, "bg": "video_frame", "accent": req.accent_color},
        ]

        for idx in range(req.variations):
            cfg = variation_configs[idx % len(variation_configs)]
            prompt = (
                f"YouTube thumbnail 16:9 composition for '{req.topic}', high contrast, dramatic rim lighting, "
                f"clean focal subject on {cfg['pos']}, {cfg['accent']} accent glow, space for bold text '{req.headline_text}', ultra sharp"
            )
            bg_img: Image.Image | None = None
            provider_used = "pillow_studio_fallback"

            if req.use_external_ai and idx == 0:
                bg_img, provider_used = self._try_external_image_api(prompt, 1280, 720)

            if bg_img is None:
                if cfg["bg"] == "video_frame" and extracted_frame is not None:
                    bg_img = extracted_frame.copy()
                else:
                    bg_img = self._build_gradient_canvas(1280, 720, req.primary_color, cfg["accent"], req.secondary_color, cfg["bg"])

            rendered = self._compose_thumbnail_overlay(
                canvas=bg_img,
                headline=req.headline_text,
                sub_text=req.sub_text,
                accent=cfg["accent"],
                secondary=req.secondary_color,
                subject_position=cfg["pos"],
                extracted_frame=extracted_frame if cfg["bg"] != "video_frame" else None,
            )

            out_name = f"thumb-{variant_group}-v{idx + 1}.png"
            out_path = self.storage.path_for("thumbnails", out_name)
            rendered.convert("RGB").save(out_path, format="PNG")

            sa = StudioAsset(
                asset_kind="thumbnail",
                related_media_id=media.id if media else None,
                language=req.language,
                style_preset=req.style_preset,
                concept_title=cfg["label"],
                prompt_used=prompt,
                provider_used=provider_used,
                file_path=str(out_path),
                storage_url=self.storage.public_url_for(out_path),
                width=1280,
                height=720,
                transparent_bg=False,
                variant_group=variant_group,
                config_json={
                    "headline_text": req.headline_text,
                    "sub_text": req.sub_text,
                    "subject_position": cfg["pos"],
                    "primary_color": req.primary_color,
                    "accent_color": cfg["accent"],
                    "secondary_color": req.secondary_color,
                    "background_style": cfg["bg"],
                },
                is_selected=(idx == 0),
            )
            self.db.add(sa)
            created.append(sa)

        self.db.commit()
        for c in created:
            self.db.refresh(c)
        log_activity(self.db, "thumbnail_studio", f"Generated {len(created)} thumbnail variation(s) for '{req.topic}'")
        return created

    def generate_logo(self, req: LogoStudioRequest) -> StudioAsset:
        prompt = (
            f"Clean vector-style YouTube channel logo icon for '{req.channel_name}', style={req.niche_style}, "
            f"layout={req.layout}, symbol={req.icon_symbol}, palette {req.primary_color} + {req.accent_color} + {req.secondary_color}, "
            f"centered symmetrical mark, crisp edges, {'transparent background' if req.transparent_bg else 'dark studio backdrop'}"
        )
        provider_used = "pillow_studio_fallback"
        ai_img: Image.Image | None = None
        if req.use_external_ai:
            ai_img, provider_used = self._try_external_image_api(prompt, 512, 512)

        if ai_img is not None:
            canvas = ai_img
        else:
            bg = (0, 0, 0, 0) if req.transparent_bg else self._hex_to_rgba(req.primary_color, 255)
            canvas = Image.new("RGBA", (512, 512), bg)
            draw = ImageDraw.Draw(canvas)

            # Outer badge / shape per layout
            if req.layout in {"badge", "emblem"}:
                draw.rounded_rectangle([(32, 32), (480, 480)], radius=108, fill=self._hex_to_rgba(req.primary_color, 245), outline=req.accent_color, width=10)
                draw.rounded_rectangle([(52, 52), (460, 460)], radius=90, outline=req.secondary_color, width=3)
            elif req.layout == "monogram":
                draw.ellipse([(32, 32), (480, 480)], fill=self._hex_to_rgba(req.primary_color, 245), outline=req.accent_color, width=10)
            else:
                draw.rounded_rectangle([(24, 96), (488, 416)], radius=56, fill=self._hex_to_rgba(req.primary_color, 245), outline=req.secondary_color, width=8)

            # Icon symbol mark
            self._draw_icon_symbol(draw, req.icon_symbol, req.accent_color, req.secondary_color)

            initials = "".join(w[0].upper() for w in req.channel_name.split()[:2]) or "TP"
            font_xl = self._load_font(96)
            font_sm = self._load_font(26)
            draw.text((186, 224), initials, fill="#FFFFFF", font=font_xl)
            draw.text((110, 355), req.channel_name.upper()[:18], fill=req.accent_color, font=font_sm)

        out_path = self.storage.path_for("logos", f"logo-{req.niche_style}-{uuid.uuid4().hex[:6]}.png")
        canvas.save(out_path, format="PNG")

        sa = StudioAsset(
            asset_kind="logo",
            language="en",
            style_preset=req.niche_style,
            concept_title=f"{req.channel_name} ({req.niche_style} / {req.layout})",
            prompt_used=prompt,
            provider_used=provider_used,
            file_path=str(out_path),
            storage_url=self.storage.public_url_for(out_path),
            width=512,
            height=512,
            transparent_bg=req.transparent_bg,
            config_json=req.model_dump(),
            is_selected=True,
        )
        self.db.add(sa)
        self.db.commit()
        self.db.refresh(sa)
        log_activity(self.db, "logo_studio", f"Generated logo '{sa.concept_title}' (transparent={req.transparent_bg})")
        return sa

    def generate_banner(self, req: BannerStudioRequest) -> StudioAsset:
        prompt = (
            f"2560x1440 YouTube channel banner art, futuristic dark navy {req.primary_color} background with {req.accent_color} cyan "
            f"and {req.secondary_color} electric purple ambient light waves, clean center safe area for text '{req.channel_name}'"
        )
        provider_used = "pillow_studio_fallback"
        base_img: Image.Image | None = None
        if req.use_external_ai:
            base_img, provider_used = self._try_external_image_api(prompt, 2560, 1440)

        if base_img is None:
            base_img = self._build_gradient_canvas(2560, 1440, req.primary_color, req.accent_color, req.secondary_color, "gradient_cyber")

        draw = ImageDraw.Draw(base_img)
        # Desktop safe band (2560x423 centered vertically: y=508..931)
        draw.rectangle([(0, 508), (2560, 931)], fill=self._hex_to_rgba(req.primary_color, 200))
        draw.rectangle([(507, 508), (2053, 518)], fill=req.accent_color)
        draw.rectangle([(507, 921), (2053, 931)], fill=req.secondary_color)

        # Mobile & TV safe area (1546x423 centered: x=507..2053)
        draw.text((590, 588), req.channel_name[:30], fill="#FFFFFF", font=self._load_font(96))
        draw.text((594, 718), req.tagline[:64], fill=req.accent_color, font=self._load_font(42))

        socials_str = "  •  ".join([f"{k.upper()}: {v}" for k, v in req.social_handles.items() if v])
        if socials_str:
            draw.text((594, 800), socials_str[:80], fill="#CBD5E1", font=self._load_font(28))

        if req.show_safe_guides:
            draw.rectangle([(507, 508), (2053, 931)], outline="#22D3EE", width=4)
            draw.text((520, 472), "MOBILE & TV SAFE ZONE (1546x423)", fill="#22D3EE", font=self._load_font(24))
            draw.rectangle([(2, 508), (2558, 931)], outline="#8B5CF6", width=4)
            draw.text((24, 472), "DESKTOP SAFE BAND (2560x423)", fill="#8B5CF6", font=self._load_font(24))

        out_path = self.storage.path_for("banners", f"banner-{req.variation}-{uuid.uuid4().hex[:6]}.png")
        base_img.convert("RGB").save(out_path, format="PNG")

        sa = StudioAsset(
            asset_kind="banner",
            language=req.language,
            style_preset=req.variation,
            concept_title=f"{req.channel_name} Banner ({req.language.upper()})",
            prompt_used=prompt,
            provider_used=provider_used,
            file_path=str(out_path),
            storage_url=self.storage.public_url_for(out_path),
            width=2560,
            height=1440,
            transparent_bg=False,
            config_json=req.model_dump(),
            is_selected=True,
        )
        self.db.add(sa)
        self.db.commit()
        self.db.refresh(sa)
        log_activity(self.db, "banner_studio", f"Generated 2560x1440 banner '{sa.concept_title}'")
        return sa

    def _compose_thumbnail_overlay(
        self,
        canvas: Image.Image,
        headline: str,
        sub_text: str,
        accent: str,
        secondary: str,
        subject_position: str,
        extracted_frame: Image.Image | None,
    ) -> Image.Image:
        overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
        dov = ImageDraw.Draw(overlay)

        # Smart subject card when video frame is composited opposite to text
        if extracted_frame is not None:
            thumb_w, thumb_h = 540, 440
            subj = extracted_frame.resize((thumb_w, thumb_h))
            sx = 680 if subject_position == "right" else (60 if subject_position == "left" else 370)
            sy = 140
            dov.rounded_rectangle([(sx - 8, sy - 8), (sx + thumb_w + 8, sy + thumb_h + 8)], radius=24, fill=self._hex_to_rgba(accent, 210))
            canvas.paste(subj, (sx, sy))

        # Scrim behind typography
        if subject_position == "left":
            dov.rectangle([(600, 0), (1280, 720)], fill=(5, 8, 22, 195))
            tx = 640
        elif subject_position == "center":
            dov.rectangle([(80, 380), (1200, 680)], fill=(5, 8, 22, 200))
            tx = 120
        else:
            dov.rectangle([(0, 0), (700, 720)], fill=(5, 8, 22, 195))
            tx = 56

        dov.rectangle([(0, 0), (14, 720)], fill=self._hex_to_rgba(accent, 255))
        dov.rectangle([(14, 0), (22, 720)], fill=self._hex_to_rgba(secondary, 255))
        out = Image.alpha_composite(canvas.convert("RGBA"), overlay)

        draw = ImageDraw.Draw(out)
        font_xl = self._load_font(68)
        font_md = self._load_font(30)

        words = headline.split()
        lines: list[str] = []
        cur = ""
        for w in words:
            if len(cur) + len(w) + 1 <= 15:
                cur = f"{cur} {w}".strip()
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)

        y = 140 if subject_position != "center" else 420
        for line in lines[:3]:
            draw.text((tx + 4, y + 4), line, fill="#000000", font=font_xl)
            draw.text((tx, y), line, fill="#FFFFFF", font=font_xl)
            y += 86

        if sub_text.strip():
            pill_y = min(615, y + 18)
            draw.rounded_rectangle([(tx, pill_y), (tx + 380, pill_y + 56)], radius=12, fill=accent)
            draw.text((tx + 20, pill_y + 12), sub_text.upper()[:24], fill="#050816", font=font_md)

        return out

    def _build_gradient_canvas(
        self,
        width: int,
        height: int,
        primary: str,
        accent: str,
        secondary: str,
        style: str,
    ) -> Image.Image:
        base = Image.new("RGBA", (width, height), self._hex_to_rgba(primary, 255))
        draw = ImageDraw.Draw(base)
        c1 = self._hex_to_rgba(accent, 70)
        c2 = self._hex_to_rgba(secondary, 85)
        if style == "warm_contrast":
            c1 = (245, 158, 11, 80)
            c2 = (239, 68, 68, 70)

        # Ambient radial glow circles
        draw.ellipse([(-int(width * 0.15), -int(height * 0.2)), (int(width * 0.55), int(height * 0.75))], fill=c2)
        draw.ellipse([(int(width * 0.45), int(height * 0.2)), (int(width * 1.15), int(height * 1.15))], fill=c1)

        # Subtle futuristic grid lines
        step = max(60, width // 20)
        for x in range(0, width, step):
            draw.line([(x, 0), (x, height)], fill=(255, 255, 255, 14), width=1)
        for y in range(0, height, step):
            draw.line([(0, y), (width, y)], fill=(255, 255, 255, 14), width=1)
        return base

    @staticmethod
    def _draw_icon_symbol(draw: ImageDraw.ImageDraw, symbol: str, accent: str, secondary: str) -> None:
        if symbol == "bolt":
            draw.polygon([(270, 96), (205, 198), (255, 198), (235, 260), (310, 156), (258, 156)], fill=accent)
        elif symbol == "cube":
            draw.polygon([(256, 98), (322, 134), (256, 170), (190, 134)], fill=accent)
            draw.polygon([(190, 138), (254, 174), (254, 232), (190, 196)], fill=secondary)
        else:
            # Play spark icon
            draw.polygon([(220, 108), (220, 206), (312, 157)], fill=accent)
            draw.ellipse([(300, 98), (324, 122)], fill=secondary)

    @staticmethod
    def _hex_to_rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
        h = hex_color.lstrip("#")
        if len(h) != 6:
            return (5, 8, 22, alpha)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)

    @staticmethod
    def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
        for candidate in (
            "C:/Windows/Fonts/NirmalaB.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ):
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                continue
        return ImageFont.load_default()
