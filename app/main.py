"""FastAPI application factory."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    scheduler = None
    if settings.scheduler_enabled:
        from app.reminders.worker import build_scheduler

        scheduler = build_scheduler()
        scheduler.start()
        log.info("scheduler started")
    yield
    if scheduler is not None:
        scheduler.shutdown(wait=False)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Spotline", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings

    from app.sms.webhook import router as sms_router

    app.include_router(sms_router)

    @app.get("/healthz")
    def healthz() -> dict:
        return {"ok": True, "env": settings.app_env}

    return app


app = create_app()
