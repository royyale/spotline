"""Turn an IntentResult into engine actions. Everything here calls the same deterministic handlers
the keyword commands use; the only new behavior is skipping questions already answered."""

import logging

from app.engine import commands
from app.engine.context import EngineContext
from app.engine.intent import CONFIDENT, GUESS, IntentResult, get_classifier
from app.engine.parsing import fmt_date
from app.engine.summary import family_summary
from app.engine.undo import offer_undo
from app.engine.users import clear_state_data, set_state
from app.i18n import t
from app.models import AgeBand, Program, User
from app.sms.adapter import InboundMessage

log = logging.getLogger(__name__)

INTENT_LABEL_KEY = {
    "decode_letter": "intent_label_decode_letter",
    "log_hours": "intent_label_log_hours",
    "hours_status": "intent_label_hours_status",
    "proof_letter": "intent_label_proof_letter",
    "show_dates": "intent_label_show_dates",
    "add_program": "intent_label_add_program",
    "update_child_age": "intent_label_update_child_age",
    "ask_question": "intent_label_ask_question",
    "talk_to_person": "intent_label_talk_to_person",
    "set_goal": "intent_label_set_goal",
    "explore": "intent_label_explore",
    "start_program": "intent_label_start_program",
}


def handle_free_text(ctx: EngineContext, user: User, inbound: InboundMessage) -> bool:
    """Returns True if the text was handled (including a best-guess prompt)."""
    if user.language.value != "en":
        return False  # Spanish stays on keywords until the classifier is evaluated in Spanish
    text = inbound.body or ""
    if not text.strip():
        return False
    result = get_classifier(ctx).classify(text, family_summary(ctx, user), ctx.today)
    if result is None:
        return False
    log.info("intent=%s confidence=%.2f", result.intent, result.confidence)
    if result.intent == "crisis" and result.confidence >= CONFIDENT:
        from app.engine.router import _crisis

        _crisis(ctx, user, "danger", text)
        return True
    if result.kids_ages and result.intent not in ("crisis", "unknown"):
        reflect_kids_ages(ctx, user, result.kids_ages)
        if result.intent in ("yes", "no", "greeting", "update_child_age"):
            if result.intent == "update_child_age":
                from app.engine.onboarding import send_work_rule_summary

                send_work_rule_summary(ctx, user)
            return True
    if result.intent in ("unknown", "yes", "no") or result.confidence < GUESS:
        return False
    if result.confidence < CONFIDENT:
        if result.intent in ("greeting", "menu"):
            run_intent(ctx, user, result, inbound)  # harmless if wrong, so act on a guess
            return True
        set_state(user, "intent_confirm", pending=result.model_dump(mode="json"))
        ctx.send(
            user,
            t("intent_confirm", "en", action=t(INTENT_LABEL_KEY.get(result.intent, "menu"), "en")),
        )
        return True
    run_intent(ctx, user, result, inbound)
    return True


def _intent_confirm(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    from app.engine.parsing import normalize

    pending = IntentResult.model_validate(user.conversation_data.get("pending", {}))
    clear_state_data(user, "active")
    if normalize(inbound.body) in ("1", "YES", "Y", "YEAH", "OK"):
        run_intent(ctx, user, pending, inbound)
        return
    # Anything else: treat it as a fresh message.
    from app.engine.router import _dispatch

    _dispatch(ctx, user, inbound, is_new=False)


commands.STATE_HANDLERS["intent_confirm"] = _intent_confirm


def run_intent(ctx: EngineContext, user: User, r: IntentResult, inbound: InboundMessage) -> None:
    lang = user.language.value
    intent = r.intent

    if intent in ("greeting", "menu"):
        if intent == "greeting" and len((inbound.body or "").split()) >= 4:
            from app.engine.answers import companion_reply

            if companion_reply(ctx, user, inbound.body or ""):
                return
        name = f" {user.first_name}" if user.first_name else ""
        ctx.send(user, t("greeting" if intent == "greeting" else "menu", lang, name=name))
        return
    if intent == "decode_letter":
        commands.COMMANDS["LETTER"](ctx, user, inbound)
        return
    if intent == "hours_status":
        from app.hours.service import status_text

        ctx.send(user, status_text(ctx, user))
        return
    if intent == "proof_letter":
        from app.hours.service import send_proof

        send_proof(ctx, user)
        return
    if intent == "show_dates":
        commands.COMMANDS["DATES"](ctx, user, inbound)
        return
    if intent == "log_hours":
        from app.hours.service import start_logging

        start_logging(ctx, user, r.hours, r.hours_date, r.activity, r.site_name)
        return
    if intent == "add_program":
        _add_program(ctx, user, r)
        return
    if intent == "update_child_age":
        if r.youngest_child_band is None:
            from app.engine.questions import ask

            if not ask(ctx, user, "youngest", _return_to="active"):
                ctx.send(user, t("skipped_ok", lang))
            return
        old = user.youngest_child_age_band.value if user.youngest_child_age_band else None
        user.youngest_child_age_band = AgeBand(r.youngest_child_band)
        from app.engine.onboarding import send_work_rule_summary
        from app.engine.summary import BAND_LABEL

        ctx.send(user, t("child_age_updated", lang, band=BAND_LABEL[r.youngest_child_band]))
        send_work_rule_summary(ctx, user)
        offer_undo(ctx, user, "child_band_changed", old_band=old)
        return
    if intent == "talk_to_person":
        commands.create_handoff(ctx, user, f"Asked for a person: {(inbound.body or '')[:200]}")
        ctx.send(
            user,
            t(
                "handoff_created",
                lang,
                navigator_name=ctx.settings.navigator_name,
                navigator_phone=ctx.settings.navigator_phone,
            ),
        )
        return
    if intent == "ask_question":
        from app.engine.answers import answer_question
        from app.opportunities.explore import try_what_is

        if ctx.settings.explore_enabled and try_what_is(ctx, user, inbound.body or ""):
            return
        answer_question(ctx, user, r.question or inbound.body or "", r.program)
        return
    if intent == "explore":
        from app.opportunities.explore import explore_need, start_explore

        if r.need:
            explore_need(ctx, user, r.need)
        else:
            start_explore(ctx, user)
        return
    if intent == "set_goal":
        from app.opportunities.service import set_goal

        set_goal(ctx, user, r.goal)
        return
    if intent == "renewal_done":
        commands.COMMANDS["DONE"](ctx, user, inbound)
        return
    if intent == "start_program":
        from app.journeys.service import start_from_intent

        start_from_intent(ctx, user, r.program, r.listing_query or inbound.body)
        return
    ctx.send(user, t("unknown", lang))


def reflect_kids_ages(ctx: EngineContext, user: User, ages_text: str) -> None:
    """'my son's 9' -> remember kids_ages (unconfirmed) and set the youngest band if derivable."""

    from app.engine.facts import FACT_KEYS, remember

    remember(ctx, user, "kids_ages", ages_text)
    band = band_from_ages(ages_text)
    if band is not None:
        user.youngest_child_age_band = band
    ctx.send(
        user,
        t("remembered", user.language.value, label=FACT_KEYS["kids_ages"][0], value=ages_text),
    )
    set_state(user, "undo_available", undo={"kind": "fact"})


def _add_program(ctx: EngineContext, user: User, r: IntentResult) -> None:
    from app.engine.onboarding import _add_benefit, _next_date_or_finish
    from app.reminders.service import schedule_reminders

    lang = user.language.value
    if r.program is None:
        commands.COMMANDS["ADD"](ctx, user, InboundMessage(from_phone="", body=""))
        return
    program = Program(r.program)
    label = commands.program_label(ctx, program.value, lang)
    existing = next((b for b in user.benefits if b.program is program), None)
    if r.renewal_date is None:
        if existing is not None:
            ctx.send(user, t("already_have_program", lang, program=label))
            return
        set_state(user, "renewal_date", return_to="active")
        _next_date_or_finish(ctx, user, [program.value])
        return
    if existing is None:
        b = _add_benefit(ctx, user, program.value, r.renewal_date)
        suffix = offer_undo(ctx, user, "benefit_added", benefit_id=b.id)
    else:
        old = existing.renewal_date.isoformat() if existing.renewal_date else None
        existing.renewal_date = r.renewal_date
        ctx.db.flush()
        schedule_reminders(existing, ctx.now, ctx.rules)
        suffix = offer_undo(ctx, user, "benefit_date_changed", benefit_id=existing.id, old_date=old)
    ctx.send(
        user,
        t("celebrate_date_set", lang, program=label, date=fmt_date(r.renewal_date, lang)) + suffix,
    )
    if existing is None:
        from app.engine.onboarding import after_first_win

        after_first_win(ctx, user, programs=[program.value])
        set_state(user, "undo_available", undo={"kind": "benefit_added", "benefit_id": b.id})


def band_from_ages(ages_text: str) -> AgeBand | None:
    """'9 and 15' -> the youngest child's band. Words like 'baby' or 'newborn' count as under 6."""
    import re

    low = (ages_text or "").lower()
    ages = [int(a) for a in re.findall(r"\d{1,2}", low) if int(a) < 30]
    if any(w in low for w in ("baby", "newborn", "infant", "bebe", "bebé", "recien")):
        ages.append(0)
    if not ages:
        return None
    y = min(ages)
    return AgeBand("under_6" if y < 6 else "6_13" if y <= 13 else "14_17" if y <= 17 else "18_plus")
