from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from ..audit import log_activity
from ..config import get_settings
from ..models import MediaAsset, VideoAnalysis
from .ai_engine import AIEngine
from .drive_service import probe_media_file


class VideoAnalyzerService:
    """Inspects videos with FFprobe/FFmpeg filters and AI scoring to detect editing & hook opportunities."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.ai = AIEngine()

    def analyze_asset(self, asset: MediaAsset) -> VideoAnalysis:
        if asset.media_type != "video":
            raise ValueError(f"Asset '{asset.original_name}' is '{asset.media_type}', not a video.")
        if not asset.local_path or not Path(asset.local_path).exists():
            raise FileNotFoundError(f"Video file not accessible locally for '{asset.original_name}'.")

        video_path = Path(asset.local_path)
        probe = probe_media_file(video_path)
        if probe:
            asset.duration_sec = probe.get("duration_sec") or asset.duration_sec
            asset.width = probe.get("width") or asset.width
            asset.height = probe.get("height") or asset.height
            asset.fps = probe.get("fps") or asset.fps
            asset.video_codec = probe.get("video_codec") or asset.video_codec
            asset.audio_codec = probe.get("audio_codec") or asset.audio_codec
            asset.bitrate_kbps = probe.get("bitrate_kbps") or asset.bitrate_kbps
            asset.sample_rate = probe.get("sample_rate") or asset.sample_rate

        duration = float(asset.duration_sec or 0.0)
        has_audio = bool(asset.audio_codec)
        silences = self._detect_silences(video_path, duration) if has_audio else []
        vol_stats = self._detect_volume(video_path) if has_audio else {"mean_volume": None, "max_volume": None}
        black_segments = self._detect_black_frames(video_path)

        audio_issues: list[str] = []
        visual_issues: list[str] = []
        recommendations: list[dict[str, Any]] = []

        # 1. Opening hook check (silence or black screen in first 3s)
        weak_opening = False
        if any(s["start"] <= 0.5 and s["end"] >= 1.5 for s in silences):
            weak_opening = True
            audio_issues.append("Dead air detected in opening 2 seconds (weak hook).")
            recommendations.append({"area": "hook", "priority": "high", "action": "Trim opening silence and start directly on first spoken/action beat."})
        if any(b["start"] <= 0.5 and b["end"] >= 1.0 for b in black_segments):
            weak_opening = True
            visual_issues.append("Black frames detected at video start.")
            recommendations.append({"area": "hook", "priority": "high", "action": "Remove leading black frames and prepend branded 1.5s motion hook."})

        # 2. Pauses / silence ratio
        total_silence = sum(s["duration"] for s in silences)
        silence_ratio = (total_silence / duration) if duration > 0 else 0.0
        if len(silences) >= 2 or silence_ratio > 0.12:
            audio_issues.append(f"Detected {len(silences)} unnecessary pause(s) totaling {total_silence:.1f}s ({silence_ratio*100:.0f}% of runtime).")
            recommendations.append({"area": "pacing", "priority": "high", "action": "Apply smart silence trimming to tighten pacing."})

        # 3. Audio loudness & noise risk
        mean_vol = vol_stats.get("mean_volume")
        max_vol = vol_stats.get("max_volume")
        audio_score = 82.0
        if not has_audio:
            audio_score = 35.0
            audio_issues.append("No audio stream detected.")
            recommendations.append({"area": "audio", "priority": "high", "action": "Add voiceover or background audio track."})
        else:
            if mean_vol is not None and mean_vol < -24.0:
                audio_score -= 22.0
                audio_issues.append(f"Low average loudness ({mean_vol:.1f} dB; YouTube target is -14 LUFS).")
                recommendations.append({"area": "audio", "priority": "high", "action": "Apply EBU R128 loudness normalization (-14 LUFS)."})
            if max_vol is not None and max_vol > -0.3:
                audio_score -= 12.0
                audio_issues.append(f"Audio peaks near clipping ({max_vol:.1f} dB).")
            if (asset.sample_rate or 48000) < 44100:
                audio_score -= 10.0
                audio_issues.append("Low audio sample rate; potential background hiss/noise.")
            recommendations.append({"area": "audio", "priority": "medium", "action": "Apply high-pass filter + FFT noise reduction."})

        # 4. Visual quality
        width = asset.width or 0
        height = asset.height or 0
        fps = asset.fps or 0.0
        visual_score = 80.0
        if height < 720:
            visual_score -= 25.0
            visual_issues.append(f"Sub-HD resolution ({width}x{height}). Upscale/sharpen to 1080p recommended.")
            recommendations.append({"area": "visual", "priority": "high", "action": "Scale and color-correct to crisp 1080p."})
        elif height < 1080:
            visual_score -= 8.0
            visual_issues.append(f"720p source ({width}x{height}); 1080p master recommended.")
        if fps and fps < 24:
            visual_score -= 15.0
            visual_issues.append(f"Low frame rate ({fps} fps) may reduce motion smoothness.")
        recommendations.append({"area": "subtitles", "priority": "medium", "action": "Generate and sync .srt subtitles for accessibility and retention."})
        recommendations.append({"area": "branding", "priority": "medium", "action": "Add branded intro/outro and generate high-contrast thumbnail."})

        hook_score = max(25.0, min(98.0, (55.0 if weak_opening else 84.0) - silence_ratio * 35))
        pacing_score = max(30.0, min(98.0, 90.0 - silence_ratio * 110 - (8.0 if duration > 900 else 0.0)))
        storytelling_score = round((hook_score * 0.45 + pacing_score * 0.35 + audio_score * 0.20), 1)
        overall_score = round((hook_score + pacing_score + audio_score + visual_score + storytelling_score) / 5.0, 1)

        # 5. Copyright & content risk heuristic
        lower_name = asset.original_name.lower()
        copyright_risk = "low"
        copyright_notes = "No obvious copyrighted filename markers detected; always verify third-party music/clips before public release."
        risky_tokens = ["tiktok", "reupload", "copyright", "movie", "trailer", "spotify", "watermark", "pirated"]
        matched_risks = [t for t in risky_tokens if t in lower_name]
        if matched_risks:
            copyright_risk = "high"
            copyright_notes = f"Filename contains potential third-party/copyright indicators ({', '.join(matched_risks)}). Manual clearance required."

        # 6. Optional AI enrichment
        fallback_ai = {
            "storytelling_notes": [
                "Open with the payoff/result in the first 5 seconds before setup context.",
                "Use pattern interrupts or B-roll cuts every 15-25 seconds during explanations.",
                "Close with a focused end-screen CTA linking to a related playlist video.",
            ]
        }
        ai_out, ai_provider = self.ai.generate_json(
            "You are a senior YouTube video retention editor.",
            (
                f"Analyze this video asset: name='{asset.original_name}', duration={duration:.1f}s, "
                f"resolution={width}x{height}, silence_count={len(silences)}, audio_issues={audio_issues}, "
                f"visual_issues={visual_issues}. Return JSON with key 'storytelling_notes' (list of 3 concise edits)."
            ),
            fallback_ai,
        )
        for note in ai_out.get("storytelling_notes", [])[:3]:
            recommendations.append({"area": "storytelling", "priority": "medium", "action": str(note)})

        prev_count = self.db.query(VideoAnalysis).filter(VideoAnalysis.asset_id == asset.id).count()
        analysis = VideoAnalysis(
            asset_id=asset.id,
            analysis_version=prev_count + 1,
            technical_metrics={
                "duration_sec": duration,
                "width": width,
                "height": height,
                "fps": fps,
                "video_codec": asset.video_codec,
                "audio_codec": asset.audio_codec,
                "bitrate_kbps": asset.bitrate_kbps,
                "sample_rate": asset.sample_rate,
                "mean_volume_db": mean_vol,
                "max_volume_db": max_vol,
                "total_silence_sec": round(total_silence, 2),
                "silence_ratio": round(silence_ratio, 3),
                "black_segments": black_segments,
            },
            silence_segments=silences,
            audio_issues=audio_issues,
            visual_issues=visual_issues,
            hook_score=round(hook_score, 1),
            pacing_score=round(pacing_score, 1),
            audio_score=round(max(20.0, min(98.0, audio_score)), 1),
            visual_score=round(max(20.0, min(98.0, visual_score)), 1),
            storytelling_score=storytelling_score,
            overall_score=overall_score,
            copyright_risk_level=copyright_risk,
            copyright_notes=copyright_notes,
            recommendations=recommendations,
            ai_provider=ai_provider if ai_provider != "local_heuristic" else "ffprobe_heuristic",
        )
        asset.quality_score = overall_score
        asset.status = "analyzed"
        self.db.add(analysis)
        self.db.commit()
        self.db.refresh(analysis)

        log_activity(
            self.db,
            "video_analysis",
            f"Analyzed '{asset.original_name}' -> overall {overall_score}/100 ({len(silences)} silences)",
            details={"asset_id": asset.id, "overall_score": overall_score, "copyright_risk": copyright_risk},
        )
        return analysis

    def _detect_silences(self, video_path: Path, total_duration: float) -> list[dict[str, float]]:
        ffmpeg = self.settings.resolved_ffmpeg()
        if not ffmpeg:
            return []
        cmd = [
            ffmpeg, "-hide_banner", "-i", str(video_path),
            "-af", "silencedetect=noise=-32dB:d=0.6",
            "-f", "null", "-",
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90, check=False)
            stderr = proc.stderr or ""
            silences: list[dict[str, float]] = []
            current_start: float | None = None
            for line in stderr.splitlines():
                m_start = re.search(r"silence_start:\s*([0-9.]+)", line)
                if m_start:
                    current_start = float(m_start.group(1))
                m_end = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
                if m_end and current_start is not None:
                    end = float(m_end.group(1))
                    dur = float(m_end.group(2))
                    silences.append({"start": round(current_start, 2), "end": round(end, 2), "duration": round(dur, 2)})
                    current_start = None
            if current_start is not None and total_duration > current_start:
                silences.append({
                    "start": round(current_start, 2),
                    "end": round(total_duration, 2),
                    "duration": round(total_duration - current_start, 2),
                })
            return silences
        except Exception:
            return []

    def _detect_volume(self, video_path: Path) -> dict[str, float | None]:
        ffmpeg = self.settings.resolved_ffmpeg()
        if not ffmpeg:
            return {"mean_volume": None, "max_volume": None}
        cmd = [ffmpeg, "-hide_banner", "-i", str(video_path), "-af", "volumedetect", "-f", "null", "-"]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
            stderr = proc.stderr or ""
            m_mean = re.search(r"mean_volume:\s*([-0-9.]+)\s*dB", stderr)
            m_max = re.search(r"max_volume:\s*([-0-9.]+)\s*dB", stderr)
            return {
                "mean_volume": float(m_mean.group(1)) if m_mean else None,
                "max_volume": float(m_max.group(1)) if m_max else None,
            }
        except Exception:
            return {"mean_volume": None, "max_volume": None}

    def _detect_black_frames(self, video_path: Path) -> list[dict[str, float]]:
        ffmpeg = self.settings.resolved_ffmpeg()
        if not ffmpeg:
            return []
        cmd = [ffmpeg, "-hide_banner", "-i", str(video_path), "-vf", "blackdetect=d=0.4:pix_th=0.10", "-f", "null", "-"]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
            stderr = proc.stderr or ""
            blacks: list[dict[str, float]] = []
            for line in stderr.splitlines():
                m = re.search(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)\s+black_duration:([0-9.]+)", line)
                if m:
                    blacks.append({
                        "start": round(float(m.group(1)), 2),
                        "end": round(float(m.group(2)), 2),
                        "duration": round(float(m.group(3)), 2),
                    })
            return blacks
        except Exception:
            return []
