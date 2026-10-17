"""Create and send renewal reminders. The scheduler job (worker) calls `send_due_reminders`."""

import logging
from datetime import UTC, datetime, time

from sqlalchemy import select

from app.clock import CHICAGO
from app.i18n import t
from app.models import Benefit, Reminder, ReminderKind
from app.rules import upcoming_reminders
from app.rules.loader import Rules

log = logging.getLogger(__name__)

SEND_HOUR_LOCAL = 10  # 10am Chicago, a humane time to get a text
QUIET_START, QUIET_END = 21, 8  # VOICE.md section 5: no unprompted texts 9pm to 8am


def in_quiet_hours(now: datetime) -> bool:
    hour = now.astimezone(CHICAGO).hour
    return hour >= QUIET_START or hour < QUIET_END


def schedule_reminders(benefit: Benefit, now: datetime, rules: Rules) -> list[Reminder]:
    """Replace any unsent reminders for this benefit with a fresh schedule."""
    benefit.reminders = [r for r in benefit.reminders if r.sent_at is not None]
    if benefit.renewal_date is None:
        return []
    today = now.astimezone(CHICAGO).date()
    created = []
    for slot in upcoming_reminders(benefit.renewal_date, today, rules):
        # Stored in UTC: SQLite keeps naive values, so every write must use one zone.
        send_at = datetime.combine(slot.send_on, time(SEND_HOUR_LOCAL), tzinfo=CHICAGO).astimezone(
            UTC
        )
        r = Reminder(kind=ReminderKind(slot.kind), send_at=send_at, created_at=now)
        benefit.reminders.append(r)
        created.append(r)
    return created


def due_reminders(db, now: datetime) -> list[Reminder]:
    stmt = (
        select(Reminder)
        .join(Benefit)
        .where(Reminder.sent_at.is_(None), Reminder.send_at <= now)
        .order_by(Reminder.send_at)
    )
    return list(db.scalars(stmt))


def send_due_reminders(ctx) -> int:
    """Send every reminder whose time has come. Returns how many went out."""
    from app.engine.parsing import fmt_date

    if in_quiet_hours(ctx.now):
        return 0
    sent = 0
    for r in due_reminders(ctx.db, ctx.now):
        user = r.benefit.user
        if user.opted_out_at or user.deleted_at or user.consent_at is None:
            r.sent_at = ctx.now  # never send; mark handled so it doesn't loop
            continue
        lang = user.language.value
        prog = ctx.rules.program(r.benefit.program.value)
        days = (r.benefit.renewal_date - ctx.today).days
        body = t(
            f"reminder_{r.kind.value}",
            lang,
            name=user.first_name or "",
            program=getattr(prog.name, lang),
            date=fmt_date(r.benefit.renewal_date, lang),
            days=days,
            how=prog.renewal.how,
            phone=prog.help_phone,
            navigator_name=ctx.settings.navigator_name,
            navigator_phone=ctx.settings.navigator_phone,
        )
        ctx.send(user, body)
        r.sent_at = ctx.now
        sent += 1
    ctx.flush()
    ctx.db.commit()
    return sent
