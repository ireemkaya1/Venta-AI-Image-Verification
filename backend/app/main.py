"""FastAPI application entry point."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .routers.analysis_router import router as analysis_router
from .services.feature_analysis_service import validate_surf_at_startup
from .utils.db_record_utils import ensure_analysis_record_columns


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app() -> FastAPI:
    # Fail fast in production SURF mode before accepting any requests
    validate_surf_at_startup()
    ensure_analysis_record_columns()

    settings = get_settings()

    app = FastAPI(
        title="Vanta Image Forgery API",
        description=(
            "REST API powering the Vanta iOS app. Accepts image uploads, "
            "runs a multi-algorithm forgery analysis pipeline and persists "
            "results to PostgreSQL."
        ),
        version="1.0.0",
    )

    allow_origins = settings.cors_origins or ["*"]
    allow_credentials = "*" not in allow_origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.mount(
        "/uploads",
        StaticFiles(directory=str(settings.uploads_path), check_dir=False),
        name="uploads",
    )

    app.include_router(analysis_router)

    @app.get("/health", tags=["meta"])
    def health() -> dict:
        return {"status": "ok", "disclaimer": settings.disclaimer}

    return app


app = create_app()
