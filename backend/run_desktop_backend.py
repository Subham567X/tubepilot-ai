"""Standalone desktop backend launcher bundled via PyInstaller for TubePilot AI Desktop."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import uvicorn

from app.main import app


def main() -> None:
    host = os.environ.get("APP_HOST", "127.0.0.1")
    port = int(os.environ.get("APP_PORT", "8765"))
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    if getattr(sys, "frozen", False) and not os.environ.get("UI_STATIC_DIR"):
        candidate = Path(sys.executable).resolve().parent.parent / "ui"
        if candidate.exists():
            os.environ["UI_STATIC_DIR"] = str(candidate)
    main()
