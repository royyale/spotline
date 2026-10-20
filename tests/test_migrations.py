"""The migrations alone must build every table the models define. The demo console's reset runs
create_all, which hid two missing tables (facts, question_log) until the first fresh deploy
crashed on them (Oct 19)."""

import sqlite3

from alembic.config import Config

from alembic import command
from app.models import Base


def test_alembic_head_creates_every_model_table(tmp_path, monkeypatch):
    db = tmp_path / "fresh.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db}")
    from app.config import get_settings
    from app.db import reset_engine

    get_settings.cache_clear()
    reset_engine()
    try:
        command.upgrade(Config("alembic.ini"), "head")
    finally:
        get_settings.cache_clear()
        reset_engine()
    have = {
        r[0]
        for r in sqlite3.connect(db).execute("select name from sqlite_master where type='table'")
    }
    missing = set(Base.metadata.tables) - have
    assert not missing, f"models define tables no migration creates: {sorted(missing)}"
