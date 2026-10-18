"""Value-first onboarding (VOICE.md section 2). No form, no sign-up questionnaire.

Door 1: a case manager adds first name + phone; Spotline texts a warm hello naming the referrer.
Door 2: the family texts HI. Either way: YES / SÍ records consent and picks the language, then a
four-item menu. The first win (a renewal date watched, a letter explained, something for the
kids) comes before any profile question, and every question says why and allows skip.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from app.engine.context import EngineContext
from app.engine.parsing import (
    AGE_BAND_BY_NUMBER,
    PROGRAM_BY_NUMBER,
    fmt_date,
    normalize,
    parse_date,
    parse_number_list,
)
from app.engine.users import clear_state_data, create_user, set_state
from app.i18n import t
from app.models import (
    AgeBand,
    Benefit,
    BenefitSource,
    BenefitStatus,
    FactSource,
    Language,
    User,
)
from app.reminders.service import schedule_reminders
from app.rules import WorkStatus, work_requirement_status

YES_WORDS = {
    "YES",
    "Y",
    "YEAH",
    "YEP",
    "YUP",
    "OK",
    "OKAY",
    "SURE",
    "START",
    "SI",
    "S",
    "CLARO",
    "DALE",
}
SPANISH_YES = {"SI", "S", "CLARO", "DALE"}
ONBOARDING_STATES = {"invited", "hello", "menu", "q_program", "q_youngest", "q_kids_ages", "q_name"}


def program_label(ctx: EngineContext, program_key: str, lang: str) -> str:
    return getattr(ctx.rules.program(program_key).name, lang)


# --- Doors ---------------------------------------------------------------------------


CONSENT_LINE = {
    "en": "Reply YES to start (or SÍ para español). Text STOP anytime to end.",
    "es": "Responde SÍ para empezar. Escribe STOP cuando quieras para terminar.",
}


def start(ctx: EngineContext, user: User, text: str = "") -> None:
    """Door 2: they texted first. If they opened with a real message, the voice answers it in
    the hello; the consent sentence and "AI" survive word for word (guard)."""
    set_state(user, "hello")
    listen = ctx.voice is not None and len((text or "").split()) >= 2
    ctx.send(
        user,
        t("welcome_hi", "en"),
        verbatim=not listen,
        must_keep=(CONSENT_LINE["en"], "AI|IA") if listen else (),
    )


def invite(
    db: Session,
    ctx: EngineContext,
    phone_e164: str,
    first_name: str,
    referrer_name: str | None,
    org_id: str | None,
    now: datetime,
) -> User:
    """Door 1: a case manager adds the family. One opt-in text; nothing else until YES."""
    from app.engine.facts import remember
    from app.engine.users import find_user

    user = find_user(db, phone_e164) or create_user(db, phone_e164, now)
    user.first_name = first_name.strip()[:40] or None
    user.referrer_name = (referrer_name or "").strip()[:120] or None
    user.org_id = org_id or user.org_id
    set_state(user, "invited")
    if user.first_name:
        remember(ctx, user, "name", user.first_name, source=FactSource.referral, confirmed=True)
    org_name = user.org.name if user.org else "your shelter"
    ctx.send(
        user,
        t(
            "welcome_invited",
            "en",
            name=user.first_name or "there",
            org=org_name,
            referrer=user.referrer_name or "your case manager",
        ),
        verbatim=True,  # consent wording stays exact
    )
    ctx.flush()
    return user


# --- State machine --------------------------------------------------------------------


def handle(ctx: EngineContext, user: User, text: str) -> None:
    state = user.conversation_state
    n = normalize(text)
    word = n.split(" ", 1)[0] if n else ""

    if state in ("new",):
        start(ctx, user)
        return

    if state in ("hello", "invited"):
        if word in YES_WORDS:
            user.consent_at = ctx.now
            user.language = Language.es if word in SPANISH_YES else Language.en
            set_state(user, "menu")
            rest = n[len(word) :].strip()
            if rest and user.language is Language.en:
                # "yeah my snap" -> consent, then straight into what they asked for.
                from app.engine import freeform
                from app.sms.adapter import InboundMessage

                if freeform.handle_free_text(
                    ctx, user, InboundMessage(from_phone="", body=text[len(word) :].strip())
                ):
                    return
            ctx.send(user, t("menu_main", user.language.value))
            return
        # They said something that wasn't YES. Listen to it; the ask for YES stays verbatim.
        lang = user.language.value
        listen = ctx.voice is not None and len((text or "").split()) >= 2
        ctx.send(
            user,
            t("consent_retry", lang),
            verbatim=not listen,
            must_keep=(CONSENT_LINE[lang],) if listen else (),
        )
        return

    if state == "menu":
        _menu_pick(ctx, user, text)
        return

    if state == "q_program":
        _q_program(ctx, user, text)
        return

    if state == "q_youngest":
        _q_youngest(ctx, user, text)
        return

    if state == "q_kids_ages":
        _q_kids_ages(ctx, user, text)
        return

    if state == "q_name":
        _q_name(ctx, user, text)
        return

    if state == "renewal_date":
        _renewal_date(ctx, user, text)
        return

    start(ctx, user)


def _menu_pick(ctx: EngineContext, user: User, text: str) -> None:
    from app.engine import commands, freeform
    from app.sms.adapter import InboundMessage

    lang = user.language.value
    n = normalize(text)
    inbound = InboundMessage(from_phone="", body=text)
    if n == "1":
        begin_benefits(ctx, user)
        return
    if n == "2":
        clear_state_data(user, "active")
        commands.COMMANDS["LETTER"](ctx, user, inbound)
        return
    if n == "3":
        begin_kids(ctx, user)
        return
    if n == "4":
        clear_state_data(user, "active")
        from app.opportunities.explore import start_explore

        start_explore(ctx, user)
        return
    clear_state_data(user, "active")
    if freeform.handle_free_text(ctx, user, inbound):
        return
    set_state(user, "menu")
    ctx.send(user, t("menu_again", lang))


# --- Option 1: keep my food or health benefits -----------------------------------------


def begin_benefits(ctx: EngineContext, user: User) -> None:
    from app.engine.questions import ask

    if user.benefits:
        clear_state_data(user, "active")
        from app.engine import commands
        from app.sms.adapter import InboundMessage

        commands.COMMANDS["DATES"](ctx, user, InboundMessage(from_phone="", body=""))
        return
    ask(ctx, user, "program")


def _q_program(ctx: EngineContext, user: User, text: str) -> None:
    from app.engine.questions import SKIP_WORDS, resolve

    lang = user.language.value
    n = normalize(text)
    if n in SKIP_WORDS:
        resolve(ctx, user, "program", skipped=True)
        clear_state_data(user, "active")
        ctx.send(user, t("skipped_ok", lang))
        return
    picks = parse_number_list(text, set("12345"))
    program = PROGRAM_BY_NUMBER[picks[0]].value if picks else None
    if program is None:
        r = _extract(ctx, user, text)
        program = r.program if r else None
        if r is not None and r.renewal_date is not None and program:
            resolve(ctx, user, "program", skipped=False)
            _add_benefit(ctx, user, program, r.renewal_date)
            ctx.send(
                user,
                t(
                    "celebrate_date_set",
                    lang,
                    program=program_label(ctx, program, lang),
                    date=fmt_date(r.renewal_date, lang),
                ),
            )
            after_first_win(ctx, user)
            return
    if program is None:
        ctx.send(user, t("q_program", lang))
        return
    resolve(ctx, user, "program", skipped=False)
    _next_date_or_finish(ctx, user, [program])


def _next_date_or_finish(ctx: EngineContext, user: User, pending: list[str]) -> None:
    """Ask the renewal date for the next pending program, or finish the flow."""
    lang = user.language.value
    return_to = user.conversation_data.get("return_to")
    if pending:
        current, rest = pending[0], pending[1:]
        set_state(user, "renewal_date", current_program=current, pending_programs=rest)
        ctx.send(user, t("q_renewal_date", lang, program=program_label(ctx, current, lang)))
        return
    just_added = user.conversation_data.get("current_program")
    after_first_win(ctx, user, programs=[just_added] if return_to and just_added else None)


def _renewal_date(ctx: EngineContext, user: User, text: str) -> None:
    data = user.conversation_data
    lang = user.language.value
    n = normalize(text)
    program_key = data["current_program"]
    pending = list(data.get("pending_programs", []))
    label = program_label(ctx, program_key, lang)
    existing = None
    if data.get("replace_existing"):
        existing = next((b for b in user.benefits if b.program.value == program_key), None)
    if n in ("SKIP", "NO SE", "NO", "SALTAR", "NOT SURE", "IDK", "I DONT KNOW", "PASS"):
        if existing is None:
            _add_benefit(ctx, user, program_key, None)
        ctx.send(user, t("renewal_skipped", lang, program=label))
    else:
        d = parse_date(text, ctx.today)
        if d is None:
            r = _extract(ctx, user, text)
            d = r.renewal_date if r else None
        if d is None:
            ctx.send(user, t("bad_date", lang))
            return
        if existing is None:
            _add_benefit(ctx, user, program_key, d)
        else:
            existing.renewal_date = d
            ctx.db.flush()
            schedule_reminders(existing, ctx.now, ctx.rules)
        ctx.send(user, t("celebrate_date_set", lang, program=label, date=fmt_date(d, lang)))
    _next_date_or_finish(ctx, user, pending)


def after_first_win(ctx: EngineContext, user: User, programs: list[str] | None = None) -> None:
    """They just got something. Now, at most one just-in-time question, then a warm close."""
    from app.engine.questions import ask

    mid_conversation = programs is not None
    clear_state_data(user, "active")
    band_known = user.youngest_child_age_band is not None
    considered = [b for b in user.benefits if programs is None or b.program.value in programs]
    needs_band = any(
        work_requirement_status(b.program.value, None, ctx.today, ctx.rules).status
        is not WorkStatus.not_applicable
        for b in considered
    )
    if needs_band and not band_known and ask(ctx, user, "youngest", _programs=programs):
        return  # the answer handler sends the rule summary and the close
    if needs_band and band_known:
        send_work_rule_summary(ctx, user, programs=programs)
    if not mid_conversation:
        warm_close(ctx, user)


def warm_close(ctx: EngineContext, user: User) -> None:
    clear_state_data(user, "active")
    ctx.send(user, t("warm_close", user.language.value, navigator_name=ctx.settings.navigator_name))


def _q_youngest(ctx: EngineContext, user: User, text: str) -> None:
    from app.engine.questions import SKIP_WORDS, resolve

    lang = user.language.value
    n = normalize(text)
    if n in SKIP_WORDS:
        resolve(ctx, user, "youngest", skipped=True)
        ctx.send(user, t("skipped_ok", lang))
        warm_close(ctx, user)
        return
    band = AGE_BAND_BY_NUMBER.get(n)
    if band is None:
        r = _extract(ctx, user, text)
        if r is not None and r.youngest_child_band is not None:
            band = AgeBand(r.youngest_child_band)
        elif r is not None and r.kids_ages:
            from app.engine.freeform import band_from_ages

            band = band_from_ages(r.kids_ages)
    if band is None:
        ctx.send(user, t("ask_age_band_retry", lang))
        return
    resolve(ctx, user, "youngest", skipped=False)
    user.youngest_child_age_band = band
    return_to = user.conversation_data.get("return_to")
    came_from_active = bool(return_to)
    programs = user.conversation_data.get("programs")
    opp_id = user.conversation_data.get("opp_id")
    clear_state_data(user, "active")
    if return_to == "explore" and opp_id:
        from app.opportunities.explore import resume_after_youngest

        resume_after_youngest(ctx, user, opp_id)
        return
    if came_from_active:
        from app.engine.summary import BAND_LABEL

        ctx.send(user, t("child_age_updated", lang, band=BAND_LABEL[band.value]))
        send_work_rule_summary(ctx, user)
        return
    send_work_rule_summary(ctx, user, programs=programs)
    if programs is None:
        warm_close(ctx, user)


# --- Option 3: find something for my kids ----------------------------------------------


def begin_kids(ctx: EngineContext, user: User) -> None:
    from app.engine.questions import ask

    if user.youngest_child_age_band is not None or not ask(ctx, user, "kids_ages"):
        clear_state_data(user, "active")
        from app.opportunities.explore import explore_need

        explore_need(ctx, user, "kids_school")


def _q_kids_ages(ctx: EngineContext, user: User, text: str) -> None:
    from app.engine.facts import remember
    from app.engine.freeform import band_from_ages
    from app.engine.questions import SKIP_WORDS, resolve
    from app.opportunities.explore import explore_need

    lang = user.language.value
    n = normalize(text)
    clear_state_data(user, "active")
    if n in SKIP_WORDS:
        resolve(ctx, user, "kids_ages", skipped=True)
        ctx.send(user, t("skipped_ok", lang))
        explore_need(ctx, user, "kids_school")
        return
    ages_text = text.strip()
    r = _extract(ctx, user, text)
    if r is not None and r.kids_ages:
        ages_text = r.kids_ages
    band = band_from_ages(ages_text)
    if band is None:
        ctx.send(user, t("q_kids_ages", lang))
        set_state(user, "q_kids_ages")
        return
    resolve(ctx, user, "kids_ages", skipped=False)
    remember(ctx, user, "kids_ages", ages_text, confirmed=True)  # they typed it to us directly
    user.youngest_child_age_band = band
    explore_need(ctx, user, "kids_school")


# --- Name, just in time --------------------------------------------------------------------


def _q_name(ctx: EngineContext, user: User, text: str) -> None:
    from app.engine.facts import remember
    from app.engine.questions import SKIP_WORDS, resolve

    lang = user.language.value
    n = normalize(text)
    clear_state_data(user, "active")
    if n in SKIP_WORDS or not text.strip():
        resolve(ctx, user, "name", skipped=True)
        ctx.send(user, t("skipped_ok", lang))
        return
    name = text.strip().split()[0][:40]
    user.first_name = name.capitalize() if name.islower() or name.isupper() else name
    remember(ctx, user, "name", user.first_name, confirmed=True)
    resolve(ctx, user, "name", skipped=False)
    ctx.send(user, t("name_thanks", lang, name=user.first_name))


# --- Shared ----------------------------------------------------------------------------------


def _extract(ctx: EngineContext, user: User, text: str):
    """Free-text answer during onboarding, e.g. 'SNAP, due 11/15' or 'he just turned 15'."""
    if user.language.value != "en" or not (text or "").strip():
        return None
    from app.engine.intent import CONFIDENT, get_classifier
    from app.engine.summary import family_summary

    r = get_classifier(ctx).classify(text, family_summary(ctx, user), ctx.today)
    return r if r is not None and r.confidence >= CONFIDENT else None


def _add_benefit(ctx: EngineContext, user: User, program_key: str, renewal_date) -> Benefit:
    from app.models import Program

    benefit = Benefit(
        program=Program(program_key),
        renewal_date=renewal_date,
        status=BenefitStatus.active if renewal_date else BenefitStatus.unknown,
        source=BenefitSource.user,
        created_at=ctx.now,
    )
    user.benefits.append(benefit)
    ctx.db.flush()
    schedule_reminders(benefit, ctx.now, ctx.rules)
    return benefit


def send_work_rule_summary(
    ctx: EngineContext, user: User, programs: list[str] | None = None
) -> None:
    """One message per program with a work rule the family is on. Rules decide, copy explains."""
    lang = user.language.value
    band = user.youngest_child_age_band.value if user.youngest_child_age_band else None
    for benefit in user.benefits:
        if programs is not None and benefit.program.value not in programs:
            continue
        r = work_requirement_status(benefit.program.value, band, ctx.today, ctx.rules)
        label = program_label(ctx, benefit.program.value, lang)
        common = dict(
            program=label,
            hours=r.hours_per_month,
            disclaimer=ctx.disclaimer(lang),
            navigator_name=ctx.settings.navigator_name,
        )
        if r.status is WorkStatus.subject:
            ctx.send(user, t("work_rule_subject", lang, **common))
        elif r.status is WorkStatus.exempt:
            ctx.send(user, t("work_rule_exempt", lang, **common))
        elif r.status is WorkStatus.not_yet_in_effect:
            ctx.send(
                user,
                t("work_rule_not_yet", lang, date=fmt_date(r.effective_date, lang), **common),
            )
        elif r.status is WorkStatus.ask_navigator:
            from app.engine.commands import create_handoff
            from app.models import HandoffKind

            create_handoff(
                ctx,
                user,
                f"Work rule for {benefit.program.value}: {r.reason}",
                kind=HandoffKind.work_rule,
            )
            ctx.send(user, t("work_rule_navigator", lang, **common))
