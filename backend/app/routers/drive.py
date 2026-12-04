from __future__ import annotations

import subprocess
import uuid
import zipfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..audit import log_activity
from ..config import get_settings
from ..database import get_db
from ..models import DriveSource, MediaAsset
from ..schemas import DriveSourceCreate, DriveSourceOut, MediaAssetOut, RenameApplyRequest
from ..services.drive_service import DriveScannerService
from ..services.storage import StorageService

router = APIRouter(prefix="/api/drive", tags=["drive"])


@router.get("/sources", response_model=list[DriveSourceOut])
def list_sources(db: Session = Depends(get_db)):
    return db.query(DriveSource).order_by(DriveSource.created_at.desc()).all()


@router.post("/sources", response_model=DriveSourceOut)
def create_source(req: DriveSourceCreate, db: Session = Depends(get_db)):
    if req.source_type == "local_folder":
        target = Path(req.root_ref).resolve()
        if not target.exists() or not target.is_dir():
            raise HTTPException(status_code=400, detail=f"Local folder does not exist: {target}")
    src = DriveSource(
        source_type=req.source_type,
        name=req.name,
        root_ref=req.root_ref,
        oauth_connection_id=req.oauth_connection_id,
        auto_scan_enabled=req.auto_scan_enabled,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    log_activity(db, "drive_scanner", f"Added source '{src.name}' ({src.source_type})")
    return src


@router.post("/sources/{source_id}/scan")
def scan_source(source_id: str, db: Session = Depends(get_db)):
    src = db.get(DriveSource, source_id)
    if not src:
        raise HTTPException(status_code=404, detail="Source not found")
    try:
        result = DriveScannerService(db).scan_source(src)
        return {"source_id": src.id, **result, "folder_structure_suggestion": src.folder_structure_suggestion}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/upload")
async def upload_media_or_zip(
    file: UploadFile = File(...),
    source_name: str = Form(default="Uploaded Media Pack"),
    db: Session = Depends(get_db),
):
    storage = StorageService()
    safe_name = f"{uuid.uuid4().hex[:6]}_{Path(file.filename or 'upload.bin').name}"
    saved_path, _ = storage.save_stream("uploads", safe_name, file.file)

    src = DriveSource(
        source_type="uploaded_archive",
        name=source_name or file.filename or "Uploaded Archive",
        root_ref=str(saved_path),
        auto_scan_enabled=True,
    )
    db.add(src)
    db.commit()
    db.refresh(src)

    scan_res = DriveScannerService(db).scan_source(src)
    return {
        "source": DriveSourceOut.model_validate(src),
        "scan": scan_res,
    }


@router.get("/assets", response_model=list[MediaAssetOut])
def list_assets(
    media_type: str | None = None,
    source_id: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(MediaAsset)
    if media_type:
        q = q.filter(MediaAsset.media_type == media_type)
    if source_id:
        q = q.filter(MediaAsset.source_id == source_id)
    return q.order_by(MediaAsset.discovered_at.desc()).all()


@router.post("/assets/{asset_id}/rename", response_model=MediaAssetOut)
def rename_asset(asset_id: str, req: RenameApplyRequest, db: Session = Depends(get_db)):
    asset = db.get(MediaAsset, asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    target_name = req.new_name or asset.suggested_name
    if not target_name:
        raise HTTPException(status_code=400, detail="No target name provided")

    if not req.confirm_destructive_rename:
        asset.suggested_name = target_name
        db.commit()
        db.refresh(asset)
        return asset

    # Only rename managed local copy if explicitly confirmed; never mutate Google Drive original
    if asset.external_id:
        raise HTTPException(
            status_code=400,
            detail="Remote Google Drive originals are never overwritten without explicit Drive write scope and confirmation. Updating suggested_name only.",
        )
    if asset.local_path and Path(asset.local_path).exists():
        p = Path(asset.local_path)
        new_path = p.with_name(Path(target_name).name)
        p.rename(new_path)
        asset.local_path = str(new_path)
        asset.original_name = new_path.name
        db.commit()
        db.refresh(asset)
        log_activity(db, "drive_scanner", f"Renamed local copy to '{new_path.name}'", level="audit")
    return asset


@router.post("/generate-sample-kit")
def generate_local_test_kit(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Generates real test MP4 videos + WAV audio + nested ZIP archive via FFmpeg for immediate local testing."""
    settings = get_settings()
    ffmpeg = settings.resolved_ffmpeg()
    if not ffmpeg:
        raise HTTPException(status_code=400, detail="FFmpeg not available to generate media files.")

    kit_dir = Path(settings.local_storage_dir).resolve() / "sample_workspace_library"
    kit_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = kit_dir / "Raw_Clips"
    raw_dir.mkdir(exist_ok=True)

    clip1 = raw_dir / "VID_2026_ai_workflow_demo.mp4"
    clip2 = raw_dir / "IMG_clip_short_tip.mp4"
    dup_clip = raw_dir / "VID_2026_ai_workflow_demo_copy.mp4"
    notes_file = raw_dir / "episode_outline.md"
    zip_path = kit_dir / "creator_bundle.zip"

    # Generate 6-second clip with 1.5s initial silence + spoken-like tone + 1.2s mid pause + tone
    if not clip1.exists():
        cmd1 = [
            ffmpeg, "-y", "-hide_banner",
            "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=6",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=6",
            "-af", "volume=enable='between(t,0,1.5)':volume=0,volume=enable='between(t,3.0,4.2)':volume=0,volume=-18dB",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(clip1),
        ]
        subprocess.run(cmd1, capture_output=True, check=True, timeout=60)

    if not clip2.exists():
        cmd2 = [
            ffmpeg, "-y", "-hide_banner",
            "-f", "lavfi", "-i", "smptebars=size=1080x1920:rate=30:duration=4",
            "-f", "lavfi", "-i", "sine=frequency=523:duration=4",
            "-af", "volume=-16dB",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(clip2),
        ]
        subprocess.run(cmd2, capture_output=True, check=True, timeout=60)

    dup_clip.write_bytes(clip1.read_bytes())
    notes_file.write_text("# Episode Outline\n- Hook: Automate YouTube uploads safely\n- Demo: Drive + FFmpeg\n", encoding="utf-8")

    # Also build a ZIP containing a bonus video + script to verify recursive ZIP scanning
    bonus_vid = kit_dir / "bonus_tutorial_pack.mp4"
    if not bonus_vid.exists():
        cmd3 = [
            ffmpeg, "-y", "-hide_banner",
            "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=30:duration=5",
            "-f", "lavfi", "-i", "sine=frequency=330:duration=5",
            "-af", "volume=-22dB",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(bonus_vid),
        ]
        subprocess.run(cmd3, capture_output=True, check=True, timeout=60)

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(bonus_vid, arcname="archive_footage/bonus_ai_automation_guide.mp4")
        zf.writestr("archive_footage/readme.txt", "Packaged B-roll and tutorial asset.")
    bonus_vid.unlink(missing_ok=True)

    existing_src = db.query(DriveSource).filter(DriveSource.root_ref == str(kit_dir)).first()
    if not existing_src:
        existing_src = DriveSource(
            source_type="local_folder",
            name="Local Creator Media Library (Sample FFmpeg Kit)",
            root_ref=str(kit_dir),
            auto_scan_enabled=True,
        )
        db.add(existing_src)
        db.commit()
        db.refresh(existing_src)

    scan_res = DriveScannerService(db).scan_source(existing_src)
    return {
        "source": DriveSourceOut.model_validate(existing_src),
        "scan": scan_res,
    }
