from __future__ import annotations

import httpx
from fastapi import APIRouter

from ..config import get_settings

router = APIRouter(prefix="/api/updates", tags=["updates"])


@router.get("/latest")
def check_latest_release(current_version: str | None = None):
    settings = get_settings()
    latest_version = settings.app_version
    release_url = ""
    release_notes = "TubePilot AI v1.2.0: Unique brand logo kit, Account auth + Web/Desktop sync, AI Assistant, and Windows Desktop installer."
    source = "local_manifest"

    if settings.github_repository.strip():
        repo = settings.github_repository.strip()
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(
                    f"https://api.github.com/repos/{repo}/releases/latest",
                    headers={"Accept": "application/vnd.github+json"},
                )
                if resp.status_code == 200:
                    data = resp.json()
                    latest_version = str(data.get("tag_name") or latest_version).lstrip("v")
                    release_url = str(data.get("html_url") or "")
                    release_notes = str(data.get("body") or release_notes)[:800]
                    source = "github_releases_api"
        except Exception:
            pass

    update_available = bool(current_version and current_version.lstrip("v") != latest_version)
    return {
        "current_version": current_version or settings.app_version,
        "latest_version": latest_version,
        "update_available": update_available,
        "source": source,
        "release_url": release_url,
        "release_notes": release_notes,
        "signature_policy": "Only install signed GitHub Release artifacts verified by electron-updater.",
        "rollback_guidance": "If an update causes issues, uninstall via Windows Apps & Features and install the previous signed release tag from GitHub Releases; local database & storage under AppData remain preserved.",
    }
