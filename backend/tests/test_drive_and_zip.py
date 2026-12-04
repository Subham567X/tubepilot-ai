from __future__ import annotations

import subprocess
import zipfile
from pathlib import Path

from app.config import get_settings


def test_drive_local_and_zip_recursive_scan_with_duplicates(client, isolated_env: Path):
    settings = get_settings()
    ffmpeg = settings.resolved_ffmpeg()
    assert ffmpeg is not None, "FFmpeg is required for media test"

    lib = isolated_env / "media_library"
    sub = lib / "NestedFolder"
    sub.mkdir(parents=True)

    vid1 = lib / "raw_intro_clip.mp4"
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner",
            "-f", "lavfi", "-i", "testsrc=size=640x360:rate=25:duration=2",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(vid1),
        ],
        check=True,
        capture_output=True,
        timeout=30,
    )

    # Duplicate copy in subfolder
    dup_vid = sub / "raw_intro_clip_duplicate.mp4"
    dup_vid.write_bytes(vid1.read_bytes())

    # ZIP archive containing an image, a script, and a Zip-Slip malicious entry that must be ignored
    zpath = lib / "assets_pack.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("scripts/outline.txt", "Hook, demo, CTA")
        zf.writestr("../../evil_escape.txt", "should not escape extraction root")

    create_resp = client.post(
        "/api/drive/sources",
        json={"source_type": "local_folder", "name": "Test Library", "root_ref": str(lib)},
    )
    assert create_resp.status_code == 200
    source_id = create_resp.json()["id"]

    scan_resp = client.post(f"/api/drive/sources/{source_id}/scan")
    assert scan_resp.status_code == 200
    scan_data = scan_resp.json()
    assert scan_data["discovered"] >= 4
    assert scan_data["duplicates"] == 1
    assert scan_data["zip_members"] >= 1
    assert not (isolated_env / "evil_escape.txt").exists()

    assets = client.get("/api/drive/assets").json()
    videos = [a for a in assets if a["media_type"] == "video"]
    assert len(videos) == 2
    assert any(v["is_duplicate"] for v in videos)
    assert all(v["suggested_name"] for v in videos)
