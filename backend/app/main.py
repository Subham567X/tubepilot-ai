from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .database import init_db
from .routers import (
    account,
    analytics,
    assistant,
    auth,
    automation,
    branding,
    drive,
    health,
    selector,
    seo,
    settings as settings_router,
    studio,
    updates,
    videos,
    youtube,
)
from .routers.settings import load_saved_credentials_into_env
from .services.scheduler_service import scheduler_service


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.ensure_dirs()
    init_db()
    load_saved_credentials_into_env()
    scheduler_service.start()
    try:
        yield
    finally:
        scheduler_service.shutdown()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="TubePilot AI",
        description="AI YouTube Automation, Google Drive Intelligence, FFmpeg Editing & Authorized Publishing Platform",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    storage_dir = Path(settings.local_storage_dir).resolve()
    storage_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/storage", StaticFiles(directory=str(storage_dir)), name="storage")

    for r in (
        health.router,
        account.router,
        assistant.router,
        updates.router,
        auth.router,
        drive.router,
        videos.router,
        branding.router,
        selector.router,
        seo.router,
        settings_router.router,
        studio.router,
        youtube.router,
        analytics.router,
        automation.router,
    ):
        app.include_router(r)

    if settings.ui_static_dir:
        ui_dir = Path(settings.ui_static_dir).resolve()
        if ui_dir.exists() and ui_dir.is_dir():
            app.mount("/", StaticFiles(directory=str(ui_dir), html=True), name="ui")

    return app


app = create_app()
