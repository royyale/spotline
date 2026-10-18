"""APScheduler worker. Runs inside the web process for v1 (one Fly/Render instance).

Jobs: send due reminders every minute; expire old document images once an hour.
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.clock import get_clock
from app.config import get_settings
from app.db import session_factory
from app.engine.context import EngineContext
from app.reminders.service import send_due_reminders
from app.rules import get_rules
from app.sms import get_sms_adapter

log = logging.getLogger(__name__)


def make_context(db) -> EngineContext:
    from app.engine.voice import build_rewriter

    return EngineContext(
        db=db,
        sms=get_sms_adapter(),
        now=get_clock().now(),
        settings=get_settings(),
        rules=get_rules(),
        voice=build_rewriter(get_settings()),
    )


def reminders_job() -> int:
    from app.journeys.service import send_due_checkins

    with session_factory()() as db:
        n = send_due_reminders(make_context(db))
        n += send_due_checkins(make_context(db))
    if n:
        log.info("sent %d reminder(s)", n)
    return n


def expire_documents_job() -> int:
    from app.decoder.storage import expire_documents

    with session_factory()() as db:
        n = expire_documents(db, get_clock().now())
        db.commit()
    if n:
        log.info("expired %d document(s)", n)
    return n


def nudges_job() -> int:
    from app.opportunities.service import run_nudges

    with session_factory()() as db:
        n = run_nudges(make_context(db))
    if n:
        log.info("sent %d nudge(s)", n)
    return n


def build_scheduler() -> BackgroundScheduler:
    sched = BackgroundScheduler(timezone="America/Chicago")
    sched.add_job(reminders_job, "interval", seconds=60, id="reminders", max_instances=1)
    sched.add_job(expire_documents_job, "interval", hours=1, id="expire_documents", max_instances=1)
    sched.add_job(nudges_job, "cron", hour=10, minute=30, id="nudges", max_instances=1)
    return sched
