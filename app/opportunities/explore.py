"""Explore: browse by need, "Did you know?" cards, fit checks, WHAT IS, Spotted for you, intros.

Rules decide fit and who gets nudged; copy explains; Claude only maps free text to a need.
"""

from datetime import timedelta

from sqlalchemy import select

from app.engine import commands
from app.engine.context import EngineContext
from app.engine.parsing import fmt_date, normalize
from app.engine.users import clear_state_data, set_state
from app.i18n import t
from app.models import (
    Handoff,
    HandoffKind,
    HandoffStatus,
    Need,
    Nudge,
    NudgeResponse,
    Opportunity,
    User,
)
from app.rules.fit import check_fit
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
PAGE = 3  # max options at once
INTRO_COOLDOWN = timedelta(days=30)


def needs_menu(lang: str) -> str:
    return "\n".join(f"{i + 1} {NEED_LABEL[n.value][lang]}" for i, n in enumerate(NEED_ORDER))


# --- Browse ------------------------------------------------------------------------------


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


def listings_for(ctx: EngineContext, need: str) -> list[Opportunity]:
    stmt = (
        select(Opportunity)
        .where(
            Opportunity.active.is_(True),
            Opportunity.verified_at.is_not(None),
            Opportunity.need == Need(need),
        )
        .order_by(Opportunity.created_at)
    )
    today = ctx.today
    return [o for o in ctx.db.scalars(stmt) if not o.deadline or o.deadline >= today]


def explore_need(ctx: EngineContext, user: User, need: str, offset: int = 0) -> None:
    """Record the need as a goal and show up to three options."""
    from app.opportunities.service import add_goal

    lang = user.language.value
    add_goal(ctx, user, Need(need))
    items = listings_for(ctx, need)
    page = items[offset : offset + PAGE]
    if not page:
        clear_state_data(user, "active")
        key = "explore_more_none" if offset else "explore_nothing_yet"
        ctx.send(user, t(key, lang, need=NEED_LABEL[need][lang].lower()))
        return
    set_state(user, "explore_pick", need=need, offset=offset, ids=[o.id for o in page])
    lines = "\n".join(f"{i + 1} {o.title}" for i, o in enumerate(page))
    more = t("explore_more_hint", lang) if len(items) > offset + PAGE else ""
    ctx.send(user, t("explore_options", lang, need=NEED_LABEL[need][lang], lines=lines, more=more))


def _explore_pick(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    data = dict(user.conversation_data)
    n = normalize(inbound.body)
    ids = list(data.get("ids", []))
    if n in ("MORE", "MAS", "NEXT"):
        explore_need(ctx, user, data["need"], offset=int(data.get("offset", 0)) + PAGE)
        return
    if n.isdigit() and 1 <= int(n) <= len(ids):
        show_card(ctx, user, ids[int(n) - 1], need=data.get("need"), offset=data.get("offset", 0))
        return
    clear_state_data(user, "active")
    from app.engine.router import _dispatch

    _dispatch(ctx, user, inbound, is_new=False)


# --- Cards ------------------------------------------------------------------------------


def card_text(ctx: EngineContext, o: Opportunity, lang: str) -> str:
    deadline = t("nudge_deadline", lang, date=fmt_date(o.deadline, lang)) if o.deadline else ""
    return t(
        "explore_card",
        lang,
        title=o.title,
        what=o.description,
        who=o.who_for or "",
        cost=o.cost or "",
        how=o.how_to_apply,
        deadline=deadline,
    )


def show_card(
    ctx: EngineContext, user: User, opp_id: str, need: str | None = None, offset: int = 0
) -> None:
    o = ctx.db.get(Opportunity, opp_id)
    lang = user.language.value
    if o is None:
        clear_state_data(user, "active")
        ctx.send(user, t("unknown", lang))
        return
    set_state(user, "explore_card", opp_id=o.id, need=need or o.need.value, offset=offset)
    ctx.send(user, card_text(ctx, o, lang))
    ctx.send(user, t("explore_card_actions", lang))


def _explore_card(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    data = dict(user.conversation_data)
    n = normalize(inbound.body)
    o = ctx.db.get(Opportunity, data.get("opp_id", ""))
    lang = user.language.value
    if o is None:
        clear_state_data(user, "active")
        from app.engine.router import _dispatch

        _dispatch(ctx, user, inbound, is_new=False)
        return
    if n in ("START", "EMPEZAR", "GO", "BEGIN"):
        from app.journeys.service import Target, start_journey

        clear_state_data(user, "active")
        start_journey(
            ctx, user, Target(o.title, o.description, o.how_to_apply, opportunity_id=o.id)
        )
        return
    if n in ("CHECK", "YES", "Y", "SI", "FIT", "REVISAR", "1"):
        fit_check(ctx, user, o)
        return
    if n in ("SAVE", "GUARDAR", "KEEP", "2"):
        save_listing(ctx, user, o)
        clear_state_data(user, "active")
        ctx.send(user, t("saved_ok", lang, title=o.title))
        return
    if n in ("MORE", "MAS", "NEXT", "3"):
        explore_need(ctx, user, data["need"], offset=int(data.get("offset", 0)))
        return
    if n in ("INTRO", "CONNECT", "CONECTAR"):
        request_intro(ctx, user, o)
        return
    clear_state_data(user, "active")
    from app.engine.router import _dispatch

    _dispatch(ctx, user, inbound, is_new=False)


def fit_check(ctx: EngineContext, user: User, o: Opportunity) -> None:
    """Rules decide. 'Might fit', never 'you qualify'."""
    lang = user.language.value
    result = check_fit(o.fit, user)
    if result.status == "unknown" and result.missing == "youngest":
        from app.engine.questions import ask

        if ask(ctx, user, "youngest", _return_to="explore", _opp_id=o.id):
            return
        result = check_fit({k: v for k, v in (o.fit or {}).items() if k != "age_bands"}, user)
    clear_state_data(user, "active")
    if result.status == "fits":
        set_state(user, "explore_intro", opp_id=o.id)
        ctx.send(user, t("fit_yes", lang, title=o.title, how=o.how_to_apply))
        return
    if result.status == "no_fit":
        ctx.send(user, t("fit_no", lang, title=o.title, reason=result.reason))
        return
    ctx.send(
        user, t("fit_unknown", lang, title=o.title, navigator_name=ctx.settings.navigator_name)
    )


def resume_after_youngest(ctx: EngineContext, user: User, opp_id: str) -> None:
    """Called by the youngest-age question handler when it was asked for a fit check."""
    o = ctx.db.get(Opportunity, opp_id)
    if o is not None:
        fit_check(ctx, user, o)


def _explore_intro(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    n = normalize(inbound.body)
    o = ctx.db.get(Opportunity, user.conversation_data.get("opp_id", ""))
    clear_state_data(user, "active")
    if o is not None and n in ("INTRO", "YES", "Y", "SI", "CONNECT", "1"):
        request_intro(ctx, user, o)
        return
    if n in ("NO", "N", "NOT NOW", "AHORA NO", "2"):
        ctx.send(user, t("intro_declined", user.language.value))
        return
    from app.engine.router import _dispatch

    _dispatch(ctx, user, inbound, is_new=False)


commands.STATE_HANDLERS.update(
    {
        "explore_need": _explore_need,
        "explore_pick": _explore_pick,
        "explore_card": _explore_card,
        "explore_intro": _explore_intro,
    }
)


# --- Save ---------------------------------------------------------------------------------


def save_listing(ctx: EngineContext, user: User, o: Opportunity) -> None:
    for n in user.nudges:
        if n.opportunity_id == o.id:
            n.response = NudgeResponse.saved
            n.responded_at = ctx.now
            return
    user.nudges.append(
        Nudge(
            opportunity=o,
            sent_at=ctx.now,
            response=NudgeResponse.saved,
            responded_at=ctx.now,
            created_at=ctx.now,
        )
    )
    ctx.db.flush()


@commands.register("SAVED")
def saved(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    lang = user.language.value
    items = [n.opportunity for n in user.nudges if n.response is NudgeResponse.saved]
    if not items:
        ctx.send(user, t("saved_none", lang))
        return
    set_state(user, "explore_pick", need=None, offset=0, ids=[o.id for o in items[:PAGE]])
    lines = "\n".join(f"{i + 1} {o.title}" for i, o in enumerate(items[:PAGE]))
    ctx.send(user, t("saved_list", lang, lines=lines))


# --- WHAT IS ----------------------------------------------------------------------------------


def try_what_is(ctx: EngineContext, user: User, text: str) -> bool:
    """'what is liheap' / 'what is snap' / 'what is redetermination'. Returns True if answered."""
    lang = user.language.value
    q = normalize(text)
    for prefix in ("WHAT IS ", "WHATS ", "WHAT S ", "QUE ES ", "QUE SON "):
        if q.startswith(prefix):
            q = q[len(prefix) :]
            break
    q = q.strip(" ?")
    if not q:
        return False
    # 1. A program we track
    for key, prog in ctx.rules.programs.items():
        aliases = {normalize(key), normalize(getattr(prog.name, lang).split(" (")[0])}
        if q in aliases or any(q == a for a in aliases):
            ctx.send(
                user,
                t(
                    "what_is_program",
                    lang,
                    program=getattr(prog.name, lang),
                    how=prog.renewal.how,
                    phone=prog.help_phone,
                    disclaimer=ctx.disclaimer(lang),
                ),
            )
            return True
    # 2. A listing (word overlap on the title)
    words = {w for w in q.split() if len(w) > 2}
    best, best_score = None, 0
    for o in ctx.db.scalars(select(Opportunity).where(Opportunity.active.is_(True))):
        title_words = set(normalize(o.title).split())
        score = len(words & title_words)
        if score > best_score:
            best, best_score = o, score
    if best is not None and best_score >= max(1, len(words) // 2):
        show_card(ctx, user, best.id)
        return True
    # 3. A glossary term
    raw = ctx.rules.glossary.model_dump() if ctx.rules.glossary else {}
    for key, definition in raw.items():
        if key in (
            "source_url",
            "secondary_source_url",
            "last_verified",
            "verification",
            "verify_note",
        ):
            continue
        if normalize(key.replace("_", " ")) == q:
            ctx.send(
                user, t("what_is_term", lang, term=key.replace("_", " "), definition=definition)
            )
            return True
    return False


@commands.register("WHATIS")
def what_is_cmd(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    if try_what_is(ctx, user, inbound.body or ""):
        return
    from app.engine.answers import answer_question

    answer_question(ctx, user, inbound.body or "")


commands.ALIASES.update({"WHAT": "WHATIS", "WHATS": "WHATIS", "QUE": "WHATIS"})
commands.ALIASES.update({"SAVED": "SAVED", "GUARDADOS": "SAVED", "LIST": "SAVED"})
commands.ALIASES.update({"EXPLORE": "EXPLORE", "EXPLORAR": "EXPLORE", "BROWSE": "EXPLORE"})


@commands.register("EXPLORE")
def explore_cmd(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    start_explore(ctx, user)


# --- Spotted for you (seasonal + profile) -----------------------------------------------------


def spotted_candidates(ctx: EngineContext, user: User) -> list[Opportunity]:
    """Listings in season this month that fit (or might fit) and were never shown."""
    month = ctx.today.month
    already = {n.opportunity_id for n in user.nudges}
    out = []
    stmt = select(Opportunity).where(
        Opportunity.active.is_(True), Opportunity.verified_at.is_not(None)
    )
    for o in ctx.db.scalars(stmt):
        if o.id in already or month not in (o.season_months or []):
            continue
        if o.deadline and o.deadline < ctx.today:
            continue
        if o.languages and user.language.value not in o.languages:
            continue
        if check_fit(o.fit, user).status == "no_fit":
            continue
        out.append(o)
    out.sort(key=lambda o: (o.deadline is None, o.deadline or ctx.today))
    return out


# --- Double opt-in intros --------------------------------------------------------------------


def request_intro(ctx: EngineContext, user: User, o: Opportunity) -> None:
    """Family said yes. Now the program side must say yes before anyone is connected."""
    lang = user.language.value
    clear_state_data(user, "active")
    recent = ctx.db.scalar(
        select(Handoff).where(
            Handoff.user_id == user.id,
            Handoff.kind == HandoffKind.intro,
            Handoff.opportunity_id == o.id,
            Handoff.created_at >= ctx.now - INTRO_COOLDOWN,
        )
    )
    if recent is not None:
        ctx.send(user, t("intro_recent", lang, title=o.title))
        return
    commands.create_handoff(
        ctx, user, f"Intro requested: {o.title}", kind=HandoffKind.intro, opportunity_id=o.id
    )
    ctx.send(
        user, t("intro_requested", lang, title=o.title, navigator_name=ctx.settings.navigator_name)
    )


def complete_intro(ctx: EngineContext, handoff: Handoff, accepted: bool) -> None:
    """The program side answered (simulator button; dashboard later)."""
    user = handoff.user
    o = handoff.opportunity
    lang = user.language.value
    handoff.status = HandoffStatus.closed
    handoff.resolved_at = ctx.now
    if accepted and o is not None:
        ctx.send(user, t("intro_connected", lang, title=o.title, how=o.how_to_apply))
    else:
        ctx.send(user, t("intro_not_now", lang, title=o.title if o else ""))
    ctx.flush()
    ctx.db.commit()
