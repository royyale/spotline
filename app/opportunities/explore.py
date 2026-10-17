"""Explore: browse by need. Part 2 ships the needs menu and goal capture; Part 3 adds cards,
MORE / SAVE, fit checks, WHAT IS, and Spotted-for-you."""

from app.engine import commands
from app.engine.context import EngineContext
from app.engine.parsing import normalize
from app.engine.users import clear_state_data, set_state
from app.i18n import t
from app.models import Need, User
from app.sms.adapter import InboundMessage

NEED_ORDER = [
    Need.food,
    Need.health,
    Need.kids_school,
    Need.bills_money,
    Need.housing,
    Need.work_training,
    Need.phone_internet,
    Need.legal,
]
NEED_LABEL = {
    "food": {"en": "Food", "es": "Comida"},
    "health": {"en": "Health", "es": "Salud"},
    "kids_school": {"en": "Kids & school", "es": "Niños y escuela"},
    "bills_money": {"en": "Bills & money", "es": "Cuentas y dinero"},
    "housing": {"en": "Housing", "es": "Vivienda"},
    "work_training": {"en": "Work & training", "es": "Trabajo y capacitación"},
    "phone_internet": {"en": "Phone & internet", "es": "Teléfono e internet"},
    "legal": {"en": "Legal help", "es": "Ayuda legal"},
}


def needs_menu(lang: str) -> str:
    return "\n".join(f"{i + 1} {NEED_LABEL[n.value][lang]}" for i, n in enumerate(NEED_ORDER))


def start_explore(ctx: EngineContext, user: User) -> None:
    set_state(user, "explore_need")
    ctx.send(user, t("explore_menu", user.language.value, needs=needs_menu(user.language.value)))


def _explore_need(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    n = normalize(inbound.body)
    clear_state_data(user, "active")
    if n.isdigit() and 1 <= int(n) <= len(NEED_ORDER):
        explore_need(ctx, user, NEED_ORDER[int(n) - 1].value)
        return
    from app.engine.router import _dispatch

    _dispatch(ctx, user, inbound, is_new=False)


commands.STATE_HANDLERS["explore_need"] = _explore_need


def explore_need(ctx: EngineContext, user: User, need: str) -> None:
    """Record the need as a goal and show what we have (Part 3 replaces this with cards)."""
    from app.opportunities.service import add_goal, eligible_opportunities, nudge_user

    lang = user.language.value
    add_goal(ctx, user, Need(need))
    clear_state_data(user, "active")
    if not eligible_opportunities(ctx, user):
        ctx.send(user, t("explore_nothing_yet", lang, need=NEED_LABEL[need][lang].lower()))
        return
    nudge_user(ctx, user)


@commands.register("EXPLORE")
def explore_cmd(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    start_explore(ctx, user)


commands.ALIASES.update({"EXPLORE": "EXPLORE", "EXPLORAR": "EXPLORE", "BROWSE": "EXPLORE"})
