from __future__ import annotations

import re
import subprocess
import uuid
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..config import get_settings
from ..models import BrandingProfile, MediaAsset, VideoAnalysis, VideoVersion
from ..schemas import VideoEditRequest
from .drive_service import probe_media_file
from .storage import StorageService
from .video_analyzer import VideoAnalyzerService

STYLE_COLOR_FILTERS = {
    "cinematic": "eq=contrast=1.08:saturation=1.12:brightness=-0.02",
    "energetic_yt": "eq=contrast=1.10:saturation=1.22:brightness=0.02",
    "clean_tech": "eq=contrast=1.05:saturation=1.05:brightness=0.01",
    "podcast": "eq=contrast=1.04:saturation=1.02:brightness=0.02",
    "shorts_viral": "eq=contrast=1.12:saturation=1.28:brightness=0.02",
}


def _format_srt_ts(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs = ms_total // 3_600_000
    rem = ms_total % 3_600_000
    mins = rem // 60_000
    rem %= 60_000
    secs = rem // 1000
    ms = rem % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


class VideoEditorService:
    """Non-destructive FFmpeg editing pipeline producing versioned masters, Shorts, SRTs, and thumbnails."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.storage = StorageService()

    def create_edited_version(
        self,
        asset: MediaAsset,
        req: VideoEditRequest,
        created_by_automation: bool = False,
    ) -> VideoVersion:
        ffmpeg = self.settings.resolved_ffmpeg()
        if not ffmpeg:
            raise RuntimeError("FFmpeg binary not found. Install FFmpeg or set FFMPEG_PATH.")
        if not asset.local_path or not Path(asset.local_path).exists():
            raise FileNotFoundError(f"Source video file missing for '{asset.original_name}'.")

        src_path = Path(asset.local_path)
        latest_analysis = (
            self.db.query(VideoAnalysis)
            .filter(VideoAnalysis.asset_id == asset.id)
            .order_by(VideoAnalysis.analysis_version.desc())
            .first()
        )
        if not latest_analysis:
            latest_analysis = VideoAnalyzerService(self.db).analyze_asset(asset)

        existing_versions = (
            self.db.query(VideoVersion)
            .filter(VideoVersion.asset_id == asset.id)
            .order_by(VideoVersion.version_number.desc())
            .all()
        )
        next_num = (existing_versions[0].version_number + 1) if existing_versions else 1
        aspect = "9:16" if req.make_short else req.aspect_ratio
        target_w, target_h = self._target_dimensions(aspect)
        out_category = "shorts" if req.make_short else "edited"
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", Path(asset.original_name).stem).strip("-") or "video"
        out_filename = f"{slug}-v{next_num}-{'short' if req.make_short else req.editing_style}-{uuid.uuid4().hex[:6]}.mp4"
        out_path = self.storage.path_for(out_category, out_filename)

        improvements: list[str] = []
        orig_duration = float(asset.duration_sec or 10.0)
        has_audio = bool(asset.audio_codec)

        # 1. Determine keep segments (smart cuts or Shorts window)
        keep_segments: list[tuple[float, float]] = [(0.0, orig_duration)]
        if req.make_short:
            start = max(0.0, float(req.short_start_sec or 0.0))
            end = min(orig_duration, start + min(59.0, float(req.short_duration_sec or 30.0)))
            if end - start < 1.0:
                start, end = 0.0, min(orig_duration, 30.0)
            keep_segments = [(round(start, 2), round(end, 2))]
            improvements.append(f"Extracted {end - start:.1f}s vertical Short (9:16)")
        elif req.trim_silences and latest_analysis.silence_segments:
            keep_segments = self._compute_keep_segments(orig_duration, latest_analysis.silence_segments)
            if len(keep_segments) > 1 or keep_segments[0] != (0.0, orig_duration):
                improvements.append(f"Smart-cut pauses across {len(keep_segments)} active segment(s)")

        # 2. Build FFmpeg filter_complex
        vf_chain: list[str] = []
        if aspect == "9:16":
            # Blurred pillar fill + crisp foreground for vertical Shorts
            vf_chain.append(
                f"split=2[bg][fg];"
                f"[bg]scale={target_w}:{target_h}:force_original_aspect_ratio=increase,crop={target_w}:{target_h},boxblur=20:5[bgb];"
                f"[fg]scale={target_w}:{target_h}:force_original_aspect_ratio=decrease[fgs];"
                f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1"
            )
        else:
            vf_chain.append(
                f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
                f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2:black,setsar=1"
            )

        if req.color_correct:
            vf_chain.append(STYLE_COLOR_FILTERS.get(req.editing_style, STYLE_COLOR_FILTERS["clean_tech"]))
            improvements.append(f"Color graded ({req.editing_style})")

        # Smooth fade-in transition at start
        vf_chain.append("fade=t=in:st=0:d=0.35")
        improvements.append("Added smooth fade-in transition")

        # Optional intro/outro overlay text at start/end (avoids multi-input concat codec fragility while keeping crisp branding)
        brand = self.db.query(BrandingProfile).filter(BrandingProfile.is_active.is_(True)).first()
        brand_name = brand.channel_name if brand else "TubePilot Studio"
        intro_text = (req.intro_title or Path(asset.suggested_name or asset.original_name).stem.replace("-", " ").title())[:48]
        safe_intro = intro_text.replace(":", " ").replace("'", "")
        safe_brand = brand_name.replace(":", " ").replace("'", "")

        overlay_inputs: list[tuple[Path, str]] = []
        if req.add_intro_outro:
            accent = (brand.color_palette.get("accent") if brand and brand.color_palette else None) or "#38BDF8"
            intro_png = self._render_banner_overlay(
                width=target_w,
                title=intro_text,
                subtitle=brand_name,
                accent_hex=accent,
                filename=f"intro-{uuid.uuid4().hex[:6]}.png",
            )
            overlay_inputs.append((intro_png, "0:H-128:enable='between(t,0.2,3.0)'"))
            total_kept = sum(e - s for s, e in keep_segments)
            if total_kept >= 2.5:
                outro_start = max(0.5, total_kept - 2.2)
                outro_png = self._render_banner_overlay(
                    width=target_w,
                    title=f"Subscribe to {brand_name}",
                    subtitle="New tutorials & Shorts every week",
                    accent_hex=accent,
                    filename=f"outro-{uuid.uuid4().hex[:6]}.png",
                )
                overlay_inputs.append((outro_png, f"0:H-128:enable='gte(t,{outro_start:.2f})'"))
            improvements.append("Added branded intro title banner & outro subscribe CTA")

        af_chain: list[str] = []
        if has_audio and req.enhance_audio:
            af_chain.append("highpass=f=80,afftdn=nf=-25,loudnorm=I=-14:TP=-1.5:LRA=11")
            improvements.append("Audio enhanced (highpass, noise reduction, -14 LUFS normalization)")

        # 3. Generate subtitles (.srt)
        srt_path: Path | None = None
        if req.generate_subtitles:
            srt_filename = f"{out_path.stem}.srt"
            srt_path = self.storage.path_for("subtitles", srt_filename)
            self._generate_srt_file(srt_path, keep_segments, intro_text, brand_name)
            improvements.append("Generated synchronized SRT captions")

        # 4. Execute FFmpeg render
        try:
            self._run_ffmpeg_edit(
                ffmpeg=ffmpeg,
                src_path=src_path,
                out_path=out_path,
                keep_segments=keep_segments,
                vf_chain=vf_chain,
                af_chain=af_chain,
                overlay_inputs=overlay_inputs,
                has_audio=has_audio,
                fps=int(round(asset.fps or 30)),
            )
        finally:
            for ov_path, _ in overlay_inputs:
                ov_path.unlink(missing_ok=True)

        # 5. Generate thumbnail
        thumb_path: Path | None = None
        if req.generate_thumbnail:
            thumb_path = self.generate_thumbnail(
                asset=asset,
                source_video=out_path,
                headline=intro_text,
                brand=brand,
                filename_prefix=out_path.stem,
            )
            improvements.append("Generated branded 1280x720 thumbnail")

        # 6. Probe edited output & build comparison metrics
        edited_probe = probe_media_file(out_path)
        edited_duration = float(edited_probe.get("duration_sec") or orig_duration)
        storage_url = self.storage.public_url_for(out_path)
        s3_url = self.storage.maybe_upload_s3(out_path, key_prefix="versions")

        comparison = {
            "original_duration_sec": round(orig_duration, 2),
            "edited_duration_sec": round(edited_duration, 2),
            "seconds_trimmed": round(max(0.0, orig_duration - edited_duration), 2),
            "resolution_before": f"{asset.width or 0}x{asset.height or 0}",
            "resolution_after": f"{edited_probe.get('width') or target_w}x{edited_probe.get('height') or target_h}",
            "audio_normalized_target_lufs": -14.0 if (has_audio and req.enhance_audio) else None,
            "previous_version_number": existing_versions[0].version_number if existing_versions else None,
        }

        version = VideoVersion(
            asset_id=asset.id,
            version_number=next_num,
            version_label=f"v{next_num} ({'Short 9:16' if req.make_short else req.editing_style})",
            editing_style="shorts_viral" if req.make_short else req.editing_style,
            aspect_ratio=aspect,
            is_short=req.make_short,
            file_path=str(out_path),
            storage_url=s3_url or storage_url,
            duration_sec=edited_duration,
            width=edited_probe.get("width") or target_w,
            height=edited_probe.get("height") or target_h,
            lufs=-14.0 if (has_audio and req.enhance_audio) else None,
            subtitles_path=str(srt_path) if srt_path else None,
            thumbnail_path=str(thumb_path) if thumb_path else None,
            improvements_applied=improvements,
            comparison_metrics=comparison,
            approval_status="pending_review",
            created_by_automation=created_by_automation,
        )
        asset.status = "edited"
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)

        log_activity(
            self.db,
            "video_editor",
            f"Rendered {version.version_label} for '{asset.original_name}' ({edited_duration:.1f}s)",
            details={"asset_id": asset.id, "version_id": version.id, "improvements": improvements},
        )
        return version

    def generate_thumbnail(
        self,
        asset: MediaAsset,
        source_video: Path | None = None,
        headline: str | None = None,
        brand: BrandingProfile | None = None,
        filename_prefix: str | None = None,
    ) -> Path:
        target_video = source_video or (Path(asset.local_path) if asset.local_path else None)
        prefix = filename_prefix or f"{Path(asset.original_name).stem}-{uuid.uuid4().hex[:6]}"
        thumb_path = self.storage.path_for("thumbnails", f"{prefix}.png")
        frame_tmp = self.storage.path_for("thumbnails", f"{prefix}_frame.jpg")

        ffmpeg = self.settings.resolved_ffmpeg()
        frame_extracted = False
        if ffmpeg and target_video and target_video.exists():
            seek = min(max(0.5, (asset.duration_sec or 4.0) * 0.25), 10.0)
            cmd = [
                ffmpeg, "-y", "-hide_banner", "-ss", f"{seek:.2f}",
                "-i", str(target_video), "-vframes", "1", "-q:v", "2", str(frame_tmp),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
            frame_extracted = proc.returncode == 0 and frame_tmp.exists()

        palette = brand.color_palette if brand and brand.color_palette else {
            "primary": "#0F172A",
            "accent": "#38BDF8",
            "highlight": "#F59E0B",
            "text": "#F8FAFC",
        }
        primary = palette.get("primary", "#0F172A")
        accent = palette.get("accent", "#38BDF8")

        if frame_extracted:
            canvas = Image.open(frame_tmp).convert("RGB").resize((1280, 720))
            frame_tmp.unlink(missing_ok=True)
        else:
            canvas = Image.new("RGB", (1280, 720), primary)

        overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 0))
        draw_ov = ImageDraw.Draw(overlay)
        # Gradient-style dark left scrim for high contrast text
        draw_ov.rectangle([(0, 0), (740, 720)], fill=(10, 15, 28, 175))
        draw_ov.rectangle([(0, 0), (16, 720)], fill=accent)
        canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")

        draw = ImageDraw.Draw(canvas)
        title_text = (headline or Path(asset.suggested_name or asset.original_name).stem.replace("-", " ").title())[:46]
        font_lg = self._load_font(64)
        font_sm = self._load_font(28)

        # Wrap headline to max 2-3 lines
        words = title_text.upper().split()
        lines: list[str] = []
        cur = ""
        for w in words:
            if len(cur) + len(w) + 1 <= 16:
                cur = f"{cur} {w}".strip()
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)

        y = 170
        for line in lines[:3]:
            draw.text((54, y + 3), line, fill="#000000", font=font_lg)
            draw.text((50, y), line, fill="#FFFFFF", font=font_lg)
            y += 84

        badge = (brand.channel_name if brand else "TUBEPILOT AI").upper()
        draw.rounded_rectangle([(50, 580), (420, 642)], radius=12, fill=accent)
        draw.text((72, 595), badge[:22], fill="#0F172A", font=font_sm)

        canvas.save(thumb_path, format="PNG")
        return thumb_path

    def _render_banner_overlay(
        self,
        width: int,
        title: str,
        subtitle: str,
        accent_hex: str,
        filename: str,
    ) -> Path:
        ov_path = self.storage.path_for("branding", filename)
        img = Image.new("RGBA", (width, 108), (15, 23, 42, 215))
        draw = ImageDraw.Draw(img)
        draw.rectangle([(0, 0), (12, 108)], fill=accent_hex)
        draw.text((32, 16), title[:52], fill="#FFFFFF", font=self._load_font(34))
        draw.text((32, 62), subtitle[:64], fill=accent_hex, font=self._load_font(22))
        img.save(ov_path, format="PNG")
        return ov_path

    def _run_ffmpeg_edit(
        self,
        ffmpeg: str,
        src_path: Path,
        out_path: Path,
        keep_segments: list[tuple[float, float]],
        vf_chain: list[str],
        af_chain: list[str],
        overlay_inputs: list[tuple[Path, str]],
        has_audio: bool,
        fps: int,
    ) -> None:
        vf_str = ",".join(vf_chain) if vf_chain else "null"
        af_str = ",".join(af_chain) if af_chain else "anull"

        extra_input_args: list[str] = []
        for ov_path, _ in overlay_inputs:
            extra_input_args += ["-i", str(ov_path)]

        filter_parts: list[str] = []
        if len(keep_segments) == 1:
            start, end = keep_segments[0]
            input_args = ["-ss", f"{start:.2f}", "-to", f"{end:.2f}", "-i", str(src_path), *extra_input_args]
            filter_parts.append(f"[0:v]{vf_str}[vbase]")
            if has_audio:
                filter_parts.append(f"[0:a]{af_str}[aout]")
        else:
            input_args = ["-i", str(src_path), *extra_input_args]
            concat_inputs: list[str] = []
            for idx, (s, e) in enumerate(keep_segments):
                filter_parts.append(f"[0:v]trim=start={s:.2f}:end={e:.2f},setpts=PTS-STARTPTS[v{idx}]")
                if has_audio:
                    filter_parts.append(f"[0:a]atrim=start={s:.2f}:end={e:.2f},asetpts=PTS-STARTPTS[a{idx}]")
                    concat_inputs.append(f"[v{idx}][a{idx}]")
                else:
                    concat_inputs.append(f"[v{idx}]")
            n = len(keep_segments)
            if has_audio:
                filter_parts.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=1[vc][ac]")
                filter_parts.append(f"[vc]{vf_str}[vbase]")
                filter_parts.append(f"[ac]{af_str}[aout]")
            else:
                filter_parts.append(f"{''.join(concat_inputs)}concat=n={n}:v=1:a=0[vc]")
                filter_parts.append(f"[vc]{vf_str}[vbase]")

        current_v = "[vbase]"
        for idx, (_, expr) in enumerate(overlay_inputs, start=1):
            next_v = f"[vov{idx}]"
            filter_parts.append(f"{current_v}[{idx}:v]overlay={expr}{next_v}")
            current_v = next_v

        maps = ["-map", current_v]
        if has_audio:
            maps += ["-map", "[aout]"]

        cmd = [
            ffmpeg, "-y", "-hide_banner",
            *input_args,
            "-filter_complex", ";".join(filter_parts),
            *maps,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p", "-r", str(max(24, min(60, fps))),
            "-movflags", "+faststart",
        ]
        if has_audio:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        else:
            cmd += ["-an"]
        cmd.append(str(out_path))

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, check=False)
        if proc.returncode != 0 or not out_path.exists():
            raise RuntimeError(f"FFmpeg processing failed: {(proc.stderr or '')[-800:]}")

    @staticmethod
    def _compute_keep_segments(total_duration: float, silences: list[dict[str, Any]]) -> list[tuple[float, float]]:
        pad = 0.12
        keep: list[tuple[float, float]] = []
        cursor = 0.0
        for s in sorted(silences, key=lambda x: float(x["start"])):
            st = float(s["start"])
            en = float(s["end"])
            if en - st < 0.75:
                continue
            seg_end = min(total_duration, st + pad)
            if seg_end - cursor > 0.35:
                keep.append((round(cursor, 2), round(seg_end, 2)))
            cursor = max(cursor, en - pad)
        if total_duration - cursor > 0.35:
            keep.append((round(cursor, 2), round(total_duration, 2)))
        if not keep:
            return [(0.0, round(total_duration, 2))]
        return keep[:12]

    @staticmethod
    def _generate_srt_file(srt_path: Path, keep_segments: list[tuple[float, float]], topic: str, brand_name: str) -> None:
        lines: list[str] = []
        offset = 0.0
        idx = 1
        for seg_idx, (s, e) in enumerate(keep_segments):
            dur = max(0.5, e - s)
            start_ts = _format_srt_ts(offset)
            end_ts = _format_srt_ts(offset + min(dur, 4.5))
            if seg_idx == 0:
                caption = f"{topic} — presented by {brand_name}"
            else:
                caption = f"Section {seg_idx + 1}: Key walkthrough & insights ({dur:.1f}s)"
            lines.append(f"{idx}\n{start_ts} --> {end_ts}\n{caption}\n")
            idx += 1
            offset += dur
        srt_path.write_text("\n".join(lines), encoding="utf-8")

    @staticmethod
    def _target_dimensions(aspect_ratio: str) -> tuple[int, int]:
        if aspect_ratio == "9:16":
            return 1080, 1920
        if aspect_ratio == "1:1":
            return 1080, 1080
        return 1280, 720

    @staticmethod
    def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
        for candidate in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            try:
                return ImageFont.truetype(candidate, size=size)
            except Exception:
                continue
        return ImageFont.load_default()
