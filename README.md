# Spotline

SMS-first "mailbox that moves with you" for Chicago families experiencing housing instability.
See `docs/PLAN.md` for the full plan and `CLAUDE.md` for working rules.

## Setup

```bash
brew install uv            # once
uv sync                    # creates .venv and installs everything
cp .env.example .env       # then fill in keys (see comments in the file)
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Simulator: http://127.0.0.1:8000/sim. Demo script in `docs/DEMO.md`. Migrations run on startup.

## Develop

```bash
uv run pytest -q
uv run ruff check . && uv run ruff format .
uv run alembic revision --autogenerate -m "describe change"
```

The demo runs on SQLite (`DATABASE_URL=sqlite:///./spotline.db`). The pilot runs on Postgres:
set `DATABASE_URL=postgresql+psycopg://...` and the same migrations apply.
