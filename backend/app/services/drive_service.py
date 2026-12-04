from __future__ import annotations

import hashlib
import io
import json
import mimetypes
import re
import subprocess
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..config import get_settings
from ..models import DriveSource, MediaAsset, OAuthConnection
from ..security import TokenCipher, sign_oauth_state
from .storage import StorageService

GOOGLE_OAUTH_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".ts", ".flv"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg"}
AUDIO_EXTS = {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"}
DOC_EXTS = {".txt", ".md", ".pdf", ".docx", ".doc", ".srt", ".vtt", ".csv", ".json"}
ARCHIVE_EXTS = {".zip"}


def classify_media_type(filename: str, mime_type: str | None = None) -> str:
    ext = Path(filename).suffix.lower()
    if ext in VIDEO_EXTS or (mime_type and mime_type.startswith("video/")):
        return "video"
    if ext in IMAGE_EXTS or (mime_type and mime_type.startswith("image/")):
        return "image"
    if ext in AUDIO_EXTS or (mime_type and mime_type.startswith("audio/")):
        return "audio"
    if ext in ARCHIVE_EXTS or mime_type in {"application/zip", "application/x-zip-compressed"}:
        return "archive"
    if ext in DOC_EXTS or (mime_type and (mime_type.startswith("text/") or "document" in mime_type or "pdf" in mime_type)):
        return "document"
    return "other"


def suggest_meaningful_name(original_name: str, media_type: str, width: int | None = None, height: int | None = None, duration_sec: float | None = None) -> tuple[str, str]:
    stem = Path(original_name).stem
    ext = Path(original_name).suffix.lower()
    cleaned = re.sub(r"[_\-\.]+", " ", stem)
    cleaned = re.sub(r"\b(IMG|VID|MOV|DSC|REC|SCREEN|CLIP|FINAL|COPY|V\d+)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        cleaned = f"Untagged {media_type.title()} Asset"
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", cleaned).strip("-").lower() or "asset"

    if media_type == "video":
        is_vertical = bool(width and height and height > width)
        short_tag = "-short" if (is_vertical or (duration_sec is not None and duration_sec <= 60)) else ""
        res_tag = f"-{height}p" if height else ""
        folder = "/03_YouTube_Shorts" if short_tag else "/01_Raw_Footage"
        return f"{slug}{short_tag}{res_tag}{ext}", folder
    if media_type == "image":
        return f"{slug}-visual{ext}", "/04_Thumbnails_And_Branding"
    if media_type == "audio":
        return f"{slug}-audio{ext}", "/05_Audio_And_Subtitles"
    if media_type == "document":
        return f"{slug}-notes{ext}", "/06_Scripts_And_Docs"
    if media_type == "archive":
        return f"{slug}-bundle{ext}", "/99_Archives_Review"
    return f"{slug}{ext}", "/99_Archives_Review"


def build_recommended_folder_tree(assets: list[MediaAsset]) -> dict[str, Any]:
    buckets: dict[str, list[str]] = {
        "/01_Raw_Footage": [],
        "/02_Edited_Masters": [],
        "/03_YouTube_Shorts": [],
        "/04_Thumbnails_And_Branding": [],
        "/05_Audio_And_Subtitles": [],
        "/06_Scripts_And_Docs": [],
        "/99_Archives_Review": [],
    }
    for asset in assets:
        target = asset.suggested_folder or "/99_Archives_Review"
        buckets.setdefault(target, []).append(asset.suggested_name or asset.original_name)
    return {
        "recommended_root": "TubePilot_Production_Library",
        "folders": {k: {"count": len(v), "sample_files": v[:10]} for k, v in buckets.items()},
    }


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def probe_media_file(file_path: Path) -> dict[str, Any]:
    settings = get_settings()
    ffprobe = settings.resolved_ffprobe()
    if not ffprobe or not file_path.exists():
        return {}
    cmd = [
        ffprobe,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(file_path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        if proc.returncode != 0 or not proc.stdout.strip():
            return {}
        data = json.loads(proc.stdout)
        streams = data.get("streams", [])
        fmt = data.get("format", {})
        v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

        fps = None
        if v_stream and v_stream.get("r_frame_rate") and "/" in str(v_stream["r_frame_rate"]):
            num, den = v_stream["r_frame_rate"].split("/", 1)
            if float(den) > 0:
                fps = round(float(num) / float(den), 2)

        duration = None
        if fmt.get("duration"):
            duration = round(float(fmt["duration"]), 2)
        elif v_stream and v_stream.get("duration"):
            duration = round(float(v_stream["duration"]), 2)

        bitrate_kbps = int(int(fmt["bit_rate"]) / 1000) if fmt.get("bit_rate") else None
        return {
            "duration_sec": duration,
            "width": int(v_stream["width"]) if v_stream and v_stream.get("width") else None,
            "height": int(v_stream["height"]) if v_stream and v_stream.get("height") else None,
            "fps": fps,
            "video_codec": v_stream.get("codec_name") if v_stream else None,
            "audio_codec": a_stream.get("codec_name") if a_stream else None,
            "bitrate_kbps": bitrate_kbps,
            "sample_rate": int(a_stream["sample_rate"]) if a_stream and a_stream.get("sample_rate") else None,
        }
    except Exception:
        return {}


def build_google_oauth_flow(state: str | None = None, redirect_uri: str | None = None) -> Flow:
    settings = get_settings()
    effective_redirect = (redirect_uri or settings.google_redirect_uri).strip()
    client_config = {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [effective_redirect],
        }
    }
    return Flow.from_client_config(
        client_config,
        scopes=GOOGLE_OAUTH_SCOPES,
        state=state,
        redirect_uri=effective_redirect,
    )


def get_google_auth_start_url(provider: str = "google_combined", redirect_uri: str | None = None) -> tuple[str, list[str], bool]:
    settings = get_settings()
    if not settings.google_oauth_configured:
        return "", GOOGLE_OAUTH_SCOPES, False
    effective_redirect = (redirect_uri or settings.google_redirect_uri).strip()
    state = sign_oauth_state({"provider": provider, "redirect_uri": effective_redirect})
    flow = build_google_oauth_flow(state=state, redirect_uri=effective_redirect)
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return auth_url, GOOGLE_OAUTH_SCOPES, True


def exchange_google_oauth_code(
    db: Session,
    code: str,
    provider: str = "google_combined",
    redirect_uri: str | None = None,
) -> OAuthConnection:
    settings = get_settings()
    cipher = TokenCipher()
    effective_redirect = (redirect_uri or settings.google_redirect_uri).strip()
    flow = build_google_oauth_flow(redirect_uri=effective_redirect)
    flow.fetch_token(code=code)
    creds = flow.credentials

    account_email = None
    account_name = None
    channel_id = None
    channel_title = None
    try:
        oauth2_svc = build("oauth2", "v2", credentials=creds)
        userinfo = oauth2_svc.userinfo().get().execute()
        account_email = userinfo.get("email")
        account_name = userinfo.get("name")
    except Exception:
        pass

    try:
        yt_svc = build("youtube", "v3", credentials=creds)
        ch_resp = yt_svc.channels().list(part="snippet", mine=True).execute()
        items = ch_resp.get("items", [])
        if items:
            channel_id = items[0]["id"]
            channel_title = items[0]["snippet"].get("title")
    except Exception:
        pass

    conn = OAuthConnection(
        provider=provider,
        account_email=account_email,
        account_name=account_name,
        channel_id=channel_id,
        channel_title=channel_title,
        scopes=list(creds.scopes or GOOGLE_OAUTH_SCOPES),
        encrypted_access_token=cipher.encrypt(creds.token),
        encrypted_refresh_token=cipher.encrypt(creds.refresh_token) if creds.refresh_token else None,
        token_expiry=creds.expiry.replace(tzinfo=timezone.utc) if creds.expiry else None,
        status="connected",
        metadata_json={"redirect_uri": settings.google_redirect_uri},
    )
    db.add(conn)
    db.commit()
    db.refresh(conn)
    log_activity(db, "oauth", f"Connected Google OAuth account ({account_email or 'unknown'})", level="audit", details={"provider": provider, "channel_id": channel_id})
    return conn


def get_valid_google_credentials(db: Session, conn: OAuthConnection) -> Credentials:
    settings = get_settings()
    cipher = TokenCipher()
    access_token = cipher.decrypt(conn.encrypted_access_token)
    refresh_token = cipher.decrypt(conn.encrypted_refresh_token) if conn.encrypted_refresh_token else None
    creds = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=conn.scopes,
    )
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        conn.encrypted_access_token = cipher.encrypt(creds.token)
        if creds.expiry:
            conn.token_expiry = creds.expiry.replace(tzinfo=timezone.utc)
        conn.status = "connected"
        db.commit()
    return creds


class DriveScannerService:
    """Scans Google Drive, local directories, and nested ZIP archives safely without altering originals."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.storage = StorageService()

    def scan_source(self, source: DriveSource) -> dict[str, Any]:
        if source.source_type == "google_drive":
            result = self._scan_google_drive(source)
        elif source.source_type == "local_folder":
            result = self._scan_local_folder(source)
        elif source.source_type == "uploaded_archive":
            result = self._scan_uploaded_archive(source)
        else:
            raise ValueError(f"Unsupported source_type: {source.source_type}")

        assets = self.db.query(MediaAsset).filter(MediaAsset.source_id == source.id).all()
        source.folder_structure_suggestion = build_recommended_folder_tree(assets)
        source.last_scanned_at = datetime.now(timezone.utc)
        self.db.commit()

        log_activity(
            self.db,
            "drive_scanner",
            f"Scanned '{source.name}' ({source.source_type}): {result['discovered']} new, {result['duplicates']} duplicates",
            details=result,
        )
        return result

    def _register_file(
        self,
        source: DriveSource,
        local_file: Path | None,
        original_name: str,
        parent_folder: str,
        size_bytes: int,
        mime_type: str | None = None,
        external_id: str | None = None,
        archive_path: str | None = None,
        sha256_hash: str | None = None,
    ) -> tuple[MediaAsset, bool]:
        existing = self.db.query(MediaAsset).filter(
            MediaAsset.source_id == source.id,
            MediaAsset.original_name == original_name,
            MediaAsset.parent_folder == parent_folder,
            MediaAsset.archive_path == archive_path,
        ).first()
        if existing:
            return existing, False

        media_type = classify_media_type(original_name, mime_type)
        if not sha256_hash and local_file and local_file.exists():
            sha256_hash = compute_sha256(local_file)

        dup_of = None
        if sha256_hash:
            dup_of = (
                self.db.query(MediaAsset)
                .filter(MediaAsset.sha256_hash == sha256_hash)
                .order_by(MediaAsset.discovered_at.asc())
                .first()
            )

        probe = probe_media_file(local_file) if (local_file and media_type in {"video", "audio"}) else {}
        suggested_name, suggested_folder = suggest_meaningful_name(
            original_name,
            media_type,
            probe.get("width"),
            probe.get("height"),
            probe.get("duration_sec"),
        )
        quality_score = self._estimate_initial_quality(media_type, probe, size_bytes)
        topic_summary = self._infer_topic_from_filename(original_name, parent_folder, media_type, probe)

        asset = MediaAsset(
            source_id=source.id,
            external_id=external_id,
            parent_folder=parent_folder,
            archive_path=archive_path,
            original_name=original_name,
            suggested_name=suggested_name,
            suggested_folder=suggested_folder,
            media_type=media_type,
            mime_type=mime_type or mimetypes.guess_type(original_name)[0],
            size_bytes=size_bytes,
            sha256_hash=sha256_hash,
            is_duplicate=dup_of is not None,
            duplicate_of_id=dup_of.id if dup_of else None,
            local_path=str(local_file.resolve()) if local_file else None,
            duration_sec=probe.get("duration_sec"),
            width=probe.get("width"),
            height=probe.get("height"),
            fps=probe.get("fps"),
            video_codec=probe.get("video_codec"),
            audio_codec=probe.get("audio_codec"),
            bitrate_kbps=probe.get("bitrate_kbps"),
            sample_rate=probe.get("sample_rate"),
            language="en",
            topic_summary=topic_summary,
            quality_score=quality_score,
            status="discovered",
        )
        self.db.add(asset)
        self.db.commit()
        self.db.refresh(asset)
        return asset, True

    def _inspect_zip_path(self, source: DriveSource, zip_path: Path, parent_folder: str, archive_prefix: str = "") -> dict[str, int]:
        counts = {"discovered": 0, "duplicates": 0, "zip_members": 0}
        if not zipfile.is_zipfile(zip_path):
            return counts

        extract_root = self.storage.root / "archives" / source.id / zip_path.stem
        extract_root.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_path, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                member_name = info.filename
                # Zip Slip traversal guard
                resolved_target = (extract_root / member_name).resolve()
                if not str(resolved_target).startswith(str(extract_root.resolve())):
                    continue
                resolved_target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, resolved_target.open("wb") as dst:
                    dst.write(src.read())

                counts["zip_members"] += 1
                arc_ref = f"{archive_prefix}{zip_path.name}!/{member_name}"
                asset, created = self._register_file(
                    source=source,
                    local_file=resolved_target,
                    original_name=Path(member_name).name,
                    parent_folder=parent_folder,
                    size_bytes=info.file_size,
                    archive_path=arc_ref,
                )
                if created:
                    counts["discovered"] += 1
                    if asset.is_duplicate:
                        counts["duplicates"] += 1

                if Path(member_name).suffix.lower() == ".zip":
                    nested = self._inspect_zip_path(source, resolved_target, parent_folder, archive_prefix=f"{arc_ref}->")
                    counts["discovered"] += nested["discovered"]
                    counts["duplicates"] += nested["duplicates"]
                    counts["zip_members"] += nested["zip_members"]
        return counts

    def _scan_local_folder(self, source: DriveSource) -> dict[str, Any]:
        root = Path(source.root_ref).resolve()
        if not root.exists() or not root.is_dir():
            raise FileNotFoundError(f"Local folder does not exist: {root}")

        discovered = 0
        duplicates = 0
        zip_members = 0
        total_seen = 0

        for item in root.rglob("*"):
            if item.is_dir():
                continue
            total_seen += 1
            rel_parent = "/" + item.parent.relative_to(root).as_posix()
            if rel_parent == "/.":
                rel_parent = "/"

            asset, created = self._register_file(
                source=source,
                local_file=item,
                original_name=item.name,
                parent_folder=rel_parent,
                size_bytes=item.stat().st_size,
            )
            if created:
                discovered += 1
                if asset.is_duplicate:
                    duplicates += 1

            if item.suffix.lower() == ".zip":
                z_res = self._inspect_zip_path(source, item, rel_parent)
                discovered += z_res["discovered"]
                duplicates += z_res["duplicates"]
                zip_members += z_res["zip_members"]

        return {
            "total_seen": total_seen,
            "discovered": discovered,
            "duplicates": duplicates,
            "zip_members": zip_members,
        }

    def _scan_uploaded_archive(self, source: DriveSource) -> dict[str, Any]:
        target = Path(source.root_ref).resolve()
        if not target.exists():
            raise FileNotFoundError(f"Uploaded file not found: {target}")
        if target.suffix.lower() == ".zip":
            asset, created = self._register_file(
                source=source,
                local_file=target,
                original_name=target.name,
                parent_folder="/",
                size_bytes=target.stat().st_size,
            )
            z_res = self._inspect_zip_path(source, target, "/")
            return {
                "total_seen": 1 + z_res["zip_members"],
                "discovered": (1 if created else 0) + z_res["discovered"],
                "duplicates": (1 if (created and asset.is_duplicate) else 0) + z_res["duplicates"],
                "zip_members": z_res["zip_members"],
            }
        asset, created = self._register_file(
            source=source,
            local_file=target,
            original_name=target.name,
            parent_folder="/",
            size_bytes=target.stat().st_size,
        )
        return {
            "total_seen": 1,
            "discovered": 1 if created else 0,
            "duplicates": 1 if (created and asset.is_duplicate) else 0,
            "zip_members": 0,
        }

    def _scan_google_drive(self, source: DriveSource) -> dict[str, Any]:
        if not source.oauth_connection_id:
            raise ValueError("Google Drive source requires an active oauth_connection_id")
        conn = self.db.get(OAuthConnection, source.oauth_connection_id)
        if not conn or conn.status != "connected":
            raise ValueError("Google OAuth connection is missing or disconnected")

        creds = get_valid_google_credentials(self.db, conn)
        drive = build("drive", "v3", credentials=creds)

        root_folder_id = source.root_ref or "root"
        discovered = 0
        duplicates = 0
        zip_members = 0
        total_seen = 0

        def walk_folder(folder_id: str, folder_path: str) -> None:
            nonlocal discovered, duplicates, zip_members, total_seen
            page_token = None
            query = f"'{folder_id}' in parents and trashed = false"
            while True:
                resp = (
                    drive.files()
                    .list(
                        q=query,
                        spaces="drive",
                        fields="nextPageToken, files(id, name, mimeType, size, sha256Checksum, md5Checksum)",
                        pageToken=page_token,
                        pageSize=100,
                    )
                    .execute()
                )
                for f in resp.get("files", []):
                    mime = f.get("mimeType", "")
                    name = f.get("name", "unnamed")
                    fid = f["id"]
                    if mime == "application/vnd.google-apps.folder":
                        walk_folder(fid, f"{folder_path.rstrip('/')}/{name}")
                        continue

                    total_seen += 1
                    size = int(f.get("size", 0) or 0)
                    media_type = classify_media_type(name, mime)
                    local_copy: Path | None = None

                    # Download videos, audio, and ZIP archives into managed cache so FFmpeg & ZIP inspector work locally
                    # without modifying Drive originals.
                    if media_type in {"video", "audio", "archive"} and size <= 512 * 1024 * 1024:
                        local_copy = self._download_drive_file(drive, fid, f"{fid}_{name}")

                    asset, created = self._register_file(
                        source=source,
                        local_file=local_copy,
                        original_name=name,
                        parent_folder=folder_path,
                        size_bytes=size,
                        mime_type=mime,
                        external_id=fid,
                        sha256_hash=f.get("sha256Checksum"),
                    )
                    if created:
                        discovered += 1
                        if asset.is_duplicate:
                            duplicates += 1

                    if media_type == "archive" and local_copy and local_copy.exists():
                        z_res = self._inspect_zip_path(source, local_copy, folder_path)
                        discovered += z_res["discovered"]
                        duplicates += z_res["duplicates"]
                        zip_members += z_res["zip_members"]

                page_token = resp.get("nextPageToken")
                if not page_token:
                    break

        walk_folder(root_folder_id, "/")
        return {
            "total_seen": total_seen,
            "discovered": discovered,
            "duplicates": duplicates,
            "zip_members": zip_members,
        }

    def _download_drive_file(self, drive: Any, file_id: str, target_name: str) -> Path:
        dest = self.storage.path_for("uploads", target_name)
        if dest.exists() and dest.stat().st_size > 0:
            return dest
        request = drive.files().get_media(fileId=file_id)
        with dest.open("wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        return dest

    @staticmethod
    def _estimate_initial_quality(media_type: str, probe: dict[str, Any], size_bytes: int) -> float:
        if media_type != "video":
            return 70.0 if size_bytes > 0 else 20.0
        score = 50.0
        height = probe.get("height") or 0
        fps = probe.get("fps") or 0
        duration = probe.get("duration_sec") or 0
        if height >= 1080:
            score += 25
        elif height >= 720:
            score += 15
        elif height > 0:
            score += 5
        if fps >= 30:
            score += 10
        if probe.get("audio_codec"):
            score += 10
        if duration >= 15:
            score += 5
        return min(100.0, round(score, 1))

    @staticmethod
    def _infer_topic_from_filename(name: str, folder: str, media_type: str, probe: dict[str, Any]) -> str:
        clean = re.sub(r"[_\-\.]+", " ", Path(name).stem).strip()
        dur = probe.get("duration_sec")
        dur_str = f"{dur:.1f}s" if dur else "unknown duration"
        res_str = f"{probe.get('width')}x{probe.get('height')}" if probe.get("width") else "unknown resolution"
        return f"{media_type.title()} '{clean}' in {folder} ({res_str}, {dur_str})"
