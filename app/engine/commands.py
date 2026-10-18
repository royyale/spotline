"""Commands available once onboarding is done. Handlers for LETTER and HOURS are registered by
their own modules (decoder, hours) so this file stays about routing and simple replies."""

from collections.abc import Callable

from app.engine.context import EngineContext
from app.engine.parsing import PROGRAM_BY_NUMBER, fmt_date, normalize
from app.engine.users import set_state
from app.i18n import t
from app.models import Handoff, HandoffKind, HandoffStatus, User
from app.sms.adapter import InboundMessage

# command name -> handler(ctx, user, inbound). Extended by later steps.
Handler = Callable[[EngineContext, User, InboundMessage], None]
COMMANDS: dict[str, Handler] = {}
# conversation_state -> handler, for multi-step flows owned by other modules.
STATE_HANDLERS: dict[str, Handler] = {}

ALIASES = {
    "MENU": "MENU",
    "DATES": "DATES",
    "FECHAS": "DATES",
    "DATE": "DATES",
    "ADD": "ADD",
    "AGREGAR": "ADD",
    "LETTER": "LETTER",
    "CARTA": "LETTER",
    "PHOTO": "LETTER",
    "FOTO": "LETTER",
    "HOURS": "HOURS",
    "HORAS": "HOURS",
    "ENGLISH": "ENGLISH",
    "INGLES": "ENGLISH",
    "SPANISH": "SPANISH",
    "ESPANOL": "SPANISH",
    "HUMAN": "HUMAN",
    "PERSON": "HUMAN",
    "PERSONA": "HUMAN",
    "FORGET": "FORGET",
    "OLVIDAR": "FORGET",
    "OLVIDA": "FORGET",
    "DONE": "DONE",
    "LISTO": "DONE",
    "RENEWED": "DONE",
}
# Whole-message commands (normalized), checked before first-word aliases.
PHRASES = {
    "WHAT DO YOU KNOW": "KNOW",
    "WHAT DO YOU KNOW ABOUT ME": "KNOW",
    "WHAT DO YOU REMEMBER": "KNOW",
    "QUE SABES": "KNOW",
    "QUE SABES DE MI": "KNOW",
}


def register(name: str) -> Callable[[Handler], Handler]:
    def deco(fn: Handler) -> Handler:
        COMMANDS[name] = fn
        return fn

    return deco


def create_handoff(
    ctx: EngineContext,
    user: User,
    reason: str,
    document_id: str | None = None,
    kind: HandoffKind = HandoffKind.general,
    urgent: bool = False,
    opportunity_id: str | None = None,
):
    h = Handoff(
        user_id=user.id,
        reason=reason,
        status=HandoffStatus.open,
        document_id=document_id,
        kind=kind,
        urgent=urgent,
        opportunity_id=opportunity_id,
        created_at=ctx.now,
    )
    ctx.db.add(h)
    ctx.db.flush()
    return h


def program_label(ctx: EngineContext, key: str, lang: str) -> str:
    return getattr(ctx.rules.program(key).name, lang)


@register("MENU")
def menu(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    ctx.send(user, t("menu", user.language.value))


@register("DATES")
def dates(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    lang = user.language.value
    if not user.benefits:
        ctx.send(user, t("dates_none", lang))
        return
    lines = []
    for b in sorted(user.benefits, key=lambda b: (b.renewal_date is None, b.renewal_date)):
        label = program_label(ctx, b.program.value, lang)
        if b.renewal_date:
            days = (b.renewal_date - ctx.today).days
            lines.append(
                t(
                    "dates_line_known",
                    lang,
                    program=label,
                    date=fmt_date(b.renewal_date, lang),
                    days=days,
                )
            )
        else:
            lines.append(t("dates_line_unknown", lang, program=label))
    from app.journeys.service import journey_lines

    lines += journey_lines(ctx, user, lang)
    ctx.send(user, t("dates_list", lang, lines="\n".join(lines)))


@register("ADD")
def add(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    set_state(user, "add_program")
    ctx.send(user, t("ask_add_program", user.language.value))


def handle_add_program(ctx: EngineContext, user: User, text: str) -> None:
    """State handler for the ADD flow; reuses onboarding's date question."""
    from app.engine.onboarding import _next_date_or_finish
    from app.engine.users import clear_state_data

    lang = user.language.value
    n = normalize(text)
    if n == "0":
        clear_state_data(user, "active")
        ctx.send(user, t("cancelled", lang))
        return
    prog = PROGRAM_BY_NUMBER.get(n)
    if prog is None:
        ctx.send(user, t("ask_add_program", lang))
        return
    if any(b.program is prog for b in user.benefits):
        clear_state_data(user, "active")
        ctx.send(
            user, t("already_have_program", lang, program=program_label(ctx, prog.value, lang))
        )
        return
    set_state(user, "renewal_date", return_to="active")
    _next_date_or_finish(ctx, user, [prog.value])


@register("ENGLISH")
def english(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    from app.models import Language

    user.language = Language.en
    ctx.send(user, t("language_switched", "en"))


@register("SPANISH")
def spanish(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    from app.models import Language

    user.language = Language.es
    ctx.send(user, t("language_switched", "es"))


@register("HUMAN")
def human(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    create_handoff(
        ctx, user, f"Asked for a person: {(inbound.body or '')[:200]}", kind=HandoffKind.person
    )
    ctx.send(
        user,
        t(
            "handoff_created",
            user.language.value,
            navigator_name=ctx.settings.navigator_name,
            navigator_phone=ctx.settings.navigator_phone,
        ),
    )


@register("KNOW")
def what_do_you_know(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    from app.engine.facts import known_items

    lang = user.language.value
    items = known_items(ctx, user)
    if not items:
        ctx.send(user, t("what_do_you_know_nothing", lang))
        return
    lines = "\n".join(f"- {label}: {value}" for _slot, label, value in items)
    ctx.send(user, t("what_do_you_know_intro", lang, lines=lines))


@register("FORGET")
def forget(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    from app.engine.facts import known_items

    lang = user.language.value
    items = known_items(ctx, user)
    if not items:
        ctx.send(user, t("what_do_you_know_nothing", lang))
        return
    set_state(user, "forget_pick", slots=[slot for slot, _l, _v in items])
    lines = "\n".join(f"{i + 1} {label}: {value}" for i, (_s, label, value) in enumerate(items))
    ctx.send(user, t("forget_prompt", lang, lines=lines))


def _forget_pick(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    from app.engine.facts import forget_slot, known_items
    from app.engine.users import clear_state_data

    lang = user.language.value
    slots = list(user.conversation_data.get("slots", []))
    n = normalize(inbound.body)
    clear_state_data(user, "active")
    if n == "0" or not n.isdigit() or not 1 <= int(n) <= len(slots):
        ctx.send(user, t("cancelled", lang))
        return
    slot = slots[int(n) - 1]
    label = next((lab for s_, lab, _v in known_items(ctx, user) if s_ == slot), slot)
    if forget_slot(ctx, user, slot):
        ctx.db.flush()
        ctx.send(user, t("forget_done", lang, label=label))
    else:
        ctx.send(user, t("cancelled", lang))


STATE_HANDLERS["forget_pick"] = _forget_pick


@register("DONE")
def renewal_done(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    """They finished a renewal. Celebrate, then ask the new date just in time."""
    from app.engine.parsing import fmt_date

    lang = user.language.value
    candidates = [b for b in user.benefits if b.renewal_date] or list(user.benefits)
    from app.journeys.service import mark_done, open_journeys

    started = open_journeys(user)
    if started and not [b for b in user.benefits if b.renewal_date]:
        mark_done(ctx, user, sorted(started, key=lambda j: j.started_at)[-1])
        return
    if not candidates:
        ctx.send(user, t("dates_none", lang))
        return
    if len(candidates) == 1:
        mark_renewed(ctx, user, candidates[0])
        return
    candidates.sort(key=lambda b: (b.renewal_date is None, b.renewal_date))
    set_state(user, "renewal_done_pick", benefit_ids=[b.id for b in candidates])
    lines = "\n".join(
        f"{i + 1} {program_label(ctx, b.program.value, lang)}"
        + (f" ({fmt_date(b.renewal_date, lang)})" if b.renewal_date else "")
        for i, b in enumerate(candidates)
    )
    ctx.send(user, t("renewal_done_which", lang, lines=lines))


def mark_renewed(ctx: EngineContext, user: User, benefit) -> None:
    from app.models import BenefitStatus

    lang = user.language.value
    benefit.status = BenefitStatus.active
    benefit.renewal_date = None
    for r in list(benefit.reminders):
        if r.sent_at is None:
            benefit.reminders.remove(r)
    ctx.db.flush()
    ctx.send(
        user,
        t("celebrate_renewal_done", lang, program=program_label(ctx, benefit.program.value, lang)),
    )
    # Reuse the renewal_date state: a date sets it, SKIP leaves it unknown, a photo decodes it.
    set_state(
        user,
        "renewal_date",
        return_to="active",
        current_program=benefit.program.value,
        pending_programs=[],
        replace_existing=True,
    )


def _renewal_done_pick(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    from app.engine.users import clear_state_data
    from app.models import Benefit

    ids = list(user.conversation_data.get("benefit_ids", []))
    n = normalize(inbound.body)
    clear_state_data(user, "active")
    if n.isdigit() and 1 <= int(n) <= len(ids):
        b = ctx.db.get(Benefit, ids[int(n) - 1])
        if b is not None:
            mark_renewed(ctx, user, b)
            return
    ctx.send(user, t("cancelled", user.language.value))


STATE_HANDLERS["renewal_done_pick"] = _renewal_done_pick
