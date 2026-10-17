"""Onboarding state machine: language -> consent -> name -> programs -> dates -> youngest child."""

from app.engine.context import EngineContext
from app.engine.parsing import (
    AGE_BAND_BY_NUMBER,
    PROGRAM_BY_NUMBER,
    fmt_date,
    normalize,
    parse_date,
    parse_number_list,
)
from app.engine.users import clear_state_data, set_state
from app.i18n import t
from app.models import Benefit, BenefitSource, BenefitStatus, Language, User
from app.reminders.service import schedule_reminders
from app.rules import WorkStatus, work_requirement_status

YES_WORDS = {"YES", "Y", "SI", "S", "YEAH", "YEP", "OK", "CLARO"}


def program_label(ctx: EngineContext, program_key: str, lang: str) -> str:
    return getattr(ctx.rules.program(program_key).name, lang)


def start(ctx: EngineContext, user: User) -> None:
    set_state(user, "lang")
    ctx.send(user, t("welcome", "en"))


def handle(ctx: EngineContext, user: User, text: str) -> None:
    state = user.conversation_state
    lang = user.language.value
    n = normalize(text)

    if state in ("new", "lang"):
        if n in ("1", "ENGLISH", "INGLES"):
            user.language = Language.en
        elif n in ("2", "ESPANOL", "SPANISH"):
            user.language = Language.es
        else:
            if state == "new":
                start(ctx, user)
            else:
                ctx.send(user, t("welcome", "en"))
            return
        set_state(user, "consent")
        ctx.send(user, t("consent", user.language.value))
        return

    if state == "consent":
        if n in YES_WORDS:
            user.consent_at = ctx.now
            set_state(user, "name")
            ctx.send(user, t("ask_name", lang))
        else:
            ctx.send(user, t("consent_retry", lang))
        return

    if state == "name":
        name = (text or "").strip().split()[0][:40] if (text or "").strip() else ""
        if not name:
            ctx.send(user, t("ask_name", lang))
            return
        user.first_name = name.capitalize() if name.islower() or name.isupper() else name
        set_state(user, "programs")
        ctx.send(user, t("ask_programs", lang, name=user.first_name))
        return

    if state == "programs":
        picks = parse_number_list(text, set("012345"))
        if picks is None:
            r = _extract(ctx, user, text)
            if r is None or r.program is None:
                ctx.send(user, t("ask_programs_retry", lang))
                return
            if r.renewal_date is not None:
                _add_benefit(ctx, user, r.program, r.renewal_date)
                ctx.send(
                    user,
                    t(
                        "renewal_recorded",
                        lang,
                        program=program_label(ctx, r.program, lang),
                        date=fmt_date(r.renewal_date, lang),
                    ),
                )
                _next_date_or_finish(ctx, user, [])
                return
            _next_date_or_finish(ctx, user, [r.program])
            return
        pending = [PROGRAM_BY_NUMBER[p].value for p in picks if p != "0"]
        _next_date_or_finish(ctx, user, pending)
        return

    if state == "renewal_date":
        data = user.conversation_data
        program_key = data["current_program"]
        pending = list(data.get("pending_programs", []))
        label = program_label(ctx, program_key, lang)
        existing = None
        if data.get("replace_existing"):
            existing = next((b for b in user.benefits if b.program.value == program_key), None)
        if n in ("SKIP", "NO SE", "NO", "SALTAR", "NOT SURE", "IDK", "I DONT KNOW"):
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
        return

    if state == "age_band":
        band = AGE_BAND_BY_NUMBER.get(n)
        if band is None:
            r = _extract(ctx, user, text)
            if r is not None and r.youngest_child_band is not None:
                from app.models import AgeBand

                band = AgeBand(r.youngest_child_band)
        if band is None:
            ctx.send(user, t("ask_age_band_retry", lang))
            return
        user.youngest_child_age_band = band
        came_from_active = bool(user.conversation_data.get("return_to"))
        clear_state_data(user, "active")
        if came_from_active:
            from app.engine.summary import BAND_LABEL

            ctx.send(user, t("child_age_updated", lang, band=BAND_LABEL[band.value]))
        else:
            ctx.send(user, t("onboarding_done", lang, name=user.first_name))
        send_work_rule_summary(ctx, user)
        return

    # Unknown onboarding state: restart safely.
    start(ctx, user)


def _extract(ctx: EngineContext, user: User, text: str):
    """Free-text answer during onboarding, e.g. 'SNAP, due 11/15' or 'he just turned 15'."""
    if user.language.value != "en" or not (text or "").strip():
        return None
    from app.engine.intent import CONFIDENT, get_classifier
    from app.engine.summary import family_summary

    r = get_classifier(ctx).classify(text, family_summary(ctx, user), ctx.today)
    return r if r is not None and r.confidence >= CONFIDENT else None


def _next_date_or_finish(ctx: EngineContext, user: User, pending: list[str]) -> None:
    lang = user.language.value
    if pending:
        current, rest = pending[0], pending[1:]
        set_state(user, "renewal_date", current_program=current, pending_programs=rest)
        ctx.send(user, t("ask_renewal_date", lang, program=program_label(ctx, current, lang)))
    else:
        set_state(user, "age_band", current_program=None, pending_programs=[])
        ctx.send(user, t("ask_age_band", lang))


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


def send_work_rule_summary(ctx: EngineContext, user: User) -> None:
    """One message per program with a work rule the family is on. Rules decide, copy explains."""
    lang = user.language.value
    band = user.youngest_child_age_band.value if user.youngest_child_age_band else None
    for benefit in user.benefits:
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

            create_handoff(ctx, user, f"Work rule for {benefit.program.value}: {r.reason}")
            ctx.send(user, t("work_rule_navigator", lang, **common))
