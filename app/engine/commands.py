"""Commands available once onboarding is done. Handlers for LETTER and HOURS are registered by
their own modules (decoder, hours) so this file stays about routing and simple replies."""

from collections.abc import Callable

from app.engine.context import EngineContext
from app.engine.parsing import PROGRAM_BY_NUMBER, fmt_date, normalize
from app.engine.users import set_state
from app.i18n import t
from app.models import Handoff, HandoffStatus, User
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
}


def register(name: str) -> Callable[[Handler], Handler]:
    def deco(fn: Handler) -> Handler:
        COMMANDS[name] = fn
        return fn

    return deco


def create_handoff(ctx: EngineContext, user: User, reason: str, document_id: str | None = None):
    h = Handoff(
        user_id=user.id,
        reason=reason,
        status=HandoffStatus.open,
        document_id=document_id,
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
