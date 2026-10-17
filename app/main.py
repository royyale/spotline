"""FastAPI application factory."""

import logging

from fastapi import FastAPI

from app.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="Spotline", version="0.1.0")
    app.state.settings = settings

    @app.get("/healthz")
    def healthz() -> dict:
        return {"ok": True, "env": settings.app_env}

    return app


app = create_app()
