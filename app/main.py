"""FastAPI application factory."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)


def run_migrations() -> None:
    """Bring the DB to head on startup so the demo never needs a manual alembic step."""
    from alembic.config import Config

    from alembic import command

    command.upgrade(Config("alembic.ini"), "head")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    scheduler = None
    if settings.app_env != "test":
        run_migrations()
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

    if settings.simulator_enabled:
        from pathlib import Path

        from fastapi.staticfiles import StaticFiles

        from app.simulator.routes import nav_router
        from app.simulator.routes import router as sim_router

        app.mount(
            "/sim/static",
            StaticFiles(directory=str(Path(__file__).parent / "simulator" / "static")),
            name="sim-static",
        )
        app.include_router(sim_router)
        app.include_router(nav_router)

        from app.web.routes import router as web_router

        app.mount(
            "/static",
            StaticFiles(directory=str(Path(__file__).parent / "web" / "static")),
            name="web-static",
        )
        app.include_router(web_router)

    @app.get("/healthz")
    def healthz() -> dict:
        return {"ok": True, "env": settings.app_env}

    return app


app = create_app()
