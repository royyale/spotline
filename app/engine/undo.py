"""One-tap undo for actions taken from extracted text. 'Reply NO to fix.' opens a short window:
the next text, if it is NO, reverts; anything else closes the window and is handled normally."""

import logging
from datetime import date

from app.engine import commands
from app.engine.context import EngineContext
from app.engine.users import clear_state_data, set_state
from app.i18n import t
from app.models import AgeBand, Benefit, HoursEntry, User
from app.reminders.service import schedule_reminders
from app.sms.adapter import InboundMessage

log = logging.getLogger(__name__)

NO_WORDS = {"NO", "N", "NOPE", "WRONG", "NO THATS WRONG", "FIX", "UNDO"}


def offer_undo(ctx: EngineContext, user: User, kind: str, **payload) -> str:
    """Record what to revert and return the suffix to append to the confirmation."""
    set_state(user, "undo_available", undo={"kind": kind, **payload})
    return " " + t("undo_hint", user.language.value)


def _undo_available(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    from app.engine.facts import confirm_pending, forget_pending
    from app.engine.parsing import normalize
    from app.engine.router import _dispatch

    undo = dict(user.conversation_data.get("undo") or {})
    clear_state_data(user, "active")
    if normalize(inbound.body) not in NO_WORDS:
        confirm_pending(user, ctx.now)  # they saw it and didn't object: now it's theirs
        _dispatch(ctx, user, inbound, is_new=False)
        return
    lang = user.language.value
    kind = undo.get("kind")
    if kind == "fact":
        forget_pending(user)
        ctx.send(user, t("delete_cancel", lang))
        return
    if kind == "benefit_added":
        b = ctx.db.get(Benefit, undo["benefit_id"])
        if b is not None:
            label = commands.program_label(ctx, b.program.value, lang)
            user.benefits.remove(b)  # delete-orphan cascade removes the row and its reminders
            ctx.db.flush()
            ctx.send(user, t("undo_benefit_removed", lang, program=label))
            return
    elif kind == "benefit_date_changed":
        b = ctx.db.get(Benefit, undo["benefit_id"])
        if b is not None:
            old = undo.get("old_date")
            b.renewal_date = date.fromisoformat(old) if old else None
            ctx.db.flush()
            schedule_reminders(b, ctx.now, ctx.rules)
            ctx.send(
                user,
                t(
                    "undo_date_restored",
                    lang,
                    program=commands.program_label(ctx, b.program.value, lang),
                ),
            )
            return
    elif kind == "hours_logged":
        e = ctx.db.get(HoursEntry, undo["entry_id"])
        if e is not None:
            hours = e.hours
            user.hours_entries.remove(e)
            ctx.db.flush()
            ctx.send(user, t("undo_hours_removed", lang, hours=f"{hours:g}"))
            return
    elif kind == "child_band_changed":
        from app.engine.summary import BAND_LABEL

        old = undo.get("old_band")
        user.youngest_child_age_band = AgeBand(old) if old else None
        ctx.send(user, t("undo_band_restored", lang, band=BAND_LABEL.get(old, "unknown")))
        return
    ctx.send(user, t("undo_nothing", lang))


commands.STATE_HANDLERS["undo_available"] = _undo_available
