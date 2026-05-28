"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import evidence, evidence_v2_preview, health, phase2, runs
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.loaders.bootstrap import ensure_product_brief, ensure_seed_ingredients


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Seed reference data only. Run `alembic upgrade head` before starting the app."""
    settings = get_settings()
    try:
        log = logging.getLogger("app.startup")
        log.info(
            "startup_flags environment=%s require_auth=%s auth_mode=%s agent_mode=%s "
            "retrieval_mode=%s enable_evidence_v2_preview=%s enable_export_claim_guards=%s "
            "enable_pilot_upload=%s",
            settings.environment,
            settings.require_auth,
            settings.auth_mode,
            settings.agent_mode,
            settings.retrieval_mode,
            settings.enable_evidence_v2_preview,
            settings.enable_export_claim_guards,
            settings.enable_pilot_upload,
        )
        if settings.enable_evidence_v2_preview:
            log.warning("evidence_v2_preview_enabled internal_only=true")
        if settings.enable_export_claim_guards:
            log.warning("export_claim_guards_enabled internal_only=true")
        if settings.retrieval_mode == "live_optional":
            log.warning("retrieval_mode_live_optional enabled=true")
    except Exception:  # pragma: no cover
        # Logging must not affect startup or runtime behavior.
        pass
    db = SessionLocal()
    try:
        ensure_product_brief(db, settings)
        ensure_seed_ingredients(db, settings)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="Fasting Drink Research API",
        description="Robin-inspired multi-agent ingredient research (mock mode; Phase 2/4 retrieval preview)",
        version="0.3.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(health.router, prefix="/api")
    application.include_router(runs.router, prefix="/api")
    application.include_router(phase2.router, prefix="/api")
    application.include_router(evidence.router, prefix="/api")
    application.include_router(evidence_v2_preview.router, prefix="/api")
    if settings.enable_pilot_upload:
        from app.api.routes import pilot  # noqa: WPS433

        application.include_router(pilot.router, prefix="/api")
    return application


app = create_app()
