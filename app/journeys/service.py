"""Start it: the exact way into a program or listing, then check-ins until it's done.

Spotline is not a directory. When a family names something they want (SUN Bucks, SNAP, a camp),
they get what it is and the direct way to start, and we offer to keep track. Check-ins go out
after 3 days, then weekly, at most three. DONE closes it with a celebration. STUCK is the only
path that brings in a person. Rules decide what we may say; the voice says it warmly.
"""

import logging
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, time, timedelta

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine import commands
from app.engine.context import EngineContext
from app.engine.parsing import fmt_date, normalize
from app.engine.users import clear_state_data, set_state
from app.i18n import t
from app.models import HandoffKind, Journey, JourneyStatus, Opportunity, Program, User
from app.sms.adapter import InboundMessage

log = logging.getLogger(__name__)

FIRST_CHECK_DAYS = 3
NEXT_CHECK_DAYS = 7
MAX_CHECKS = 3
SEND_HOUR_LOCAL = 10
# Words that say nothing about which listing they mean.
FILLER = {
    "THE", "AND", "FOR", "WITH", "YOUR", "OUR", "THAT", "THIS", "THING", "ABOUT", "INTO",
    "PROGRAM", "PROGRAMS", "HELP", "FREE", "GET", "SIGN", "APPLY", "LIKE", "WANT", "NEED",
    "KIDS", "KID", "FAMILY", "CHICAGO",
}  # fmt: skip


@dataclass
class Target:
    title: str
    what: str  # one plain sentence, may be empty for a program
    how: str  # the exact way in
    program: str | None = None
    opportunity_id: str | None = None


# --- Finding the way in ----------------------------------------------------------------------


def find_listing(ctx: EngineContext, query: str) -> Opportunity | None:
    """Word overlap on titles, like WHAT IS: 'sun bucks' finds the Summer EBT listing."""
    words = {w for w in normalize(query).split() if len(w) > 2 and w not in FILLER}
    if not words:
        return None
    best, best_score = None, 0
    for o in ctx.db.scalars(select(Opportunity).where(Opportunity.active.is_(True))):
        score = len(words & (set(normalize(o.title).split()) - FILLER))
        if score > best_score:
            best, best_score = o, score
    return best if best is not None and best_score >= max(1, (len(words) + 1) // 2) else None


def resolve_target(
    ctx: EngineContext, user: User, program: str | None, query: str | None
) -> Target | None:
    lang = user.language.value
    if program and program in ctx.rules.programs:
        prog = ctx.rules.program(program)
        return Target(
            title=getattr(prog.name, lang),
            what="",
            how=t(
                "journey_program_how",
                lang,
                url=str(prog.help_url).rstrip("/"),
                phone=prog.help_phone,
            ),
            program=program,
        )
    if query:
        o = find_listing(ctx, query)
        if o is not None:
            return Target(
                title=o.title, what=o.description, how=o.how_to_apply, opportunity_id=o.id
            )
        # Their words might name a program we track ("food stamps" is handled by the classifier).
        q = normalize(query)
        for key, prog in ctx.rules.programs.items():
            if (
                normalize(key) in q.split()
                or normalize(getattr(prog.name, lang)).split(" (")[0] in q
            ):
                return resolve_target(ctx, user, key, None)
    return None


# --- Offer, start, check in ------------------------------------------------------------------


def start_from_intent(
    ctx: EngineContext, user: User, program: str | None, query: str | None
) -> None:
    lang = user.language.value
    target = resolve_target(ctx, user, program, query)
    if target is None:
        commands.create_handoff(
            ctx, user, f"Wants to start something we don't list yet: {(query or '')[:200]}"
        )
        ctx.send(user, t("journey_none_found", lang, navigator_name=ctx.settings.navigator_name))
        return
    offer_start(ctx, user, target)


def offer_start(ctx: EngineContext, user: User, target: Target) -> None:
    """The way in, then one question: want me to keep track?"""
    lang = user.language.value
    if target.what:
        ctx.send(
            user, t("journey_card", lang, title=target.title, what=target.what, how=target.how)
        )
    else:
        ctx.send(user, t("journey_card_program", lang, title=target.title, how=target.how))
    set_state(user, "journey_offer", target=asdict(target))
    ctx.send(user, t("journey_offer", lang))


def _journey_offer(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    n = normalize(inbound.body)
    target = Target(**user.conversation_data.get("target", {}))
    clear_state_data(user, "active")
    if n in ("YES", "Y", "YEAH", "YEP", "OK", "SURE", "SI", "START", "EMPEZAR", "1"):
        start_journey(ctx, user, target)
        return
    if n in ("NO", "N", "NOT NOW", "LATER", "NAH", "2"):
        ctx.send(user, t("journey_declined", user.language.value))
        return
    from app.engine.router import _dispatch

    _dispatch(ctx, user, inbound, is_new=False)


commands.STATE_HANDLERS["journey_offer"] = _journey_offer


def _at_send_hour(day_utc: datetime) -> datetime:
    local = day_utc.astimezone(CHICAGO).date()
    return datetime.combine(local, time(SEND_HOUR_LOCAL), tzinfo=CHICAGO).astimezone(UTC)


def start_journey(ctx: EngineContext, user: User, target: Target) -> Journey:
    lang = user.language.value
    for j in user.journeys:
        if j.status is JourneyStatus.started and j.title == target.title:
            ctx.send(user, t("journey_already", lang, title=j.title))
            return j
    j = Journey(
        title=target.title,
        program=Program(target.program) if target.program else None,
        opportunity_id=target.opportunity_id,
        how=target.how,
        status=JourneyStatus.started,
        started_at=ctx.now,
        next_check_at=_at_send_hour(ctx.now + timedelta(days=FIRST_CHECK_DAYS)),
        created_at=ctx.now,
    )
    user.journeys.append(j)
    ctx.db.flush()
    ctx.send(
        user,
        t(
            "journey_started",
            lang,
            title=j.title,
            date=fmt_date(j.next_check_at.astimezone(CHICAGO).date(), lang),
        ),
    )
    return j


def open_journeys(user: User) -> list[Journey]:
    return [j for j in user.journeys if j.status in (JourneyStatus.started, JourneyStatus.stuck)]


def due_checkins(db, now: datetime) -> list[Journey]:
    stmt = (
        select(Journey)
        .where(
            Journey.status == JourneyStatus.started,
            Journey.next_check_at.is_not(None),
            Journey.next_check_at <= now,
        )
        .order_by(Journey.next_check_at)
    )
    return list(db.scalars(stmt))


def send_due_checkins(ctx: EngineContext) -> int:
    """Check in on every started journey whose time has come. Returns how many went out."""
    from app.reminders.service import in_quiet_hours

    if in_quiet_hours(ctx.now):
        return 0
    sent = 0
    for j in due_checkins(ctx.db, ctx.now):
        user = j.user
        if (
            user.opted_out_at
            or user.deleted_at
            or user.conversation_state not in ("active", "undo_available")
        ):
            j.next_check_at = _at_send_hour(ctx.now + timedelta(days=1))  # try again tomorrow
            continue
        j.checks_sent += 1
        if j.checks_sent >= MAX_CHECKS:
            j.next_check_at = None
            j.status = JourneyStatus.quiet
        else:
            j.next_check_at = _at_send_hour(ctx.now + timedelta(days=NEXT_CHECK_DAYS))
        set_state(user, "journey_checkin", journey_id=j.id)
        ctx.send(user, t("journey_checkin", user.language.value, title=j.title))
        ctx.flush()
        sent += 1
    ctx.db.commit()
    return sent


def _journey_checkin(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    n = normalize(inbound.body)
    j = ctx.db.get(Journey, user.conversation_data.get("journey_id", ""))
    clear_state_data(user, "active")
    if j is None:
        from app.engine.router import _dispatch

        _dispatch(ctx, user, inbound, is_new=False)
        return
    if n in ("DONE", "LISTO", "YES", "Y", "SI", "GOT IT", "DID IT", "1"):
        mark_done(ctx, user, j)
        return
    if n in ("STUCK", "HELP ME", "ATASCADO", "ATASCADA", "2"):
        mark_stuck(ctx, user, j)
        return
    if n in ("NOT YET", "NO", "N", "LATER", "TODAVIA NO", "3"):
        if j.status is JourneyStatus.quiet:
            j.status = JourneyStatus.started
            j.next_check_at = _at_send_hour(ctx.now + timedelta(days=NEXT_CHECK_DAYS))
        ctx.send(user, t("journey_not_yet", user.language.value))
        return
    from app.engine.router import _dispatch

    _dispatch(ctx, user, inbound, is_new=False)


commands.STATE_HANDLERS["journey_checkin"] = _journey_checkin


def mark_done(ctx: EngineContext, user: User, j: Journey) -> None:
    j.status = JourneyStatus.done
    j.done_at = ctx.now
    j.next_check_at = None
    ctx.db.flush()
    ctx.send(user, t("journey_done", user.language.value, title=j.title))


def mark_stuck(ctx: EngineContext, user: User, j: Journey) -> None:
    """The one place a person comes in: they tried and something is in the way."""
    lang = user.language.value
    j.status = JourneyStatus.stuck
    j.next_check_at = None
    commands.create_handoff(ctx, user, f"Stuck starting {j.title}", kind=HandoffKind.general)
    ctx.send(
        user,
        t("journey_stuck", lang, how=j.how, navigator_name=ctx.settings.navigator_name),
    )


# --- Commands: START (on a card or the last thing offered), STUCK ---------------------------


@commands.register("START")
def start_cmd(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    lang = user.language.value
    rest = (inbound.body or "").strip().split(" ", 1)
    query = rest[1] if len(rest) > 1 else ""
    if query:
        start_from_intent(ctx, user, None, query)
        return
    # No words after START: the thing we most recently showed them, if any.
    last = user.conversation_data.get("last_opp_id") or user.conversation_data.get("opp_id")
    o = ctx.db.get(Opportunity, last) if last else None
    if o is not None:
        clear_state_data(user, "active")
        start_journey(
            ctx, user, Target(o.title, o.description, o.how_to_apply, opportunity_id=o.id)
        )
        return
    ctx.send(user, t("journey_start_what", lang))


@commands.register("STUCK")
def stuck_cmd(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    started = [j for j in user.journeys if j.status is JourneyStatus.started]
    if not started:
        commands.COMMANDS["HUMAN"](ctx, user, InboundMessage(from_phone="", body="HUMAN"))
        return
    started.sort(key=lambda j: j.started_at, reverse=True)
    mark_stuck(ctx, user, started[0])


commands.ALIASES.update(
    {"START": "START", "EMPEZAR": "START", "STUCK": "STUCK", "ATASCADO": "STUCK"}
)


def journey_lines(ctx: EngineContext, user: User, lang: str) -> list[str]:
    """For DATES and WHAT DO YOU KNOW: what they started and when we'll check in."""
    lines = []
    for j in sorted(user.journeys, key=lambda j: j.started_at, reverse=True):
        if j.status is JourneyStatus.done:
            continue
        nxt = fmt_date(j.next_check_at.astimezone(CHICAGO).date(), lang) if j.next_check_at else ""
        lines.append(
            t(
                "journey_line",
                lang,
                title=j.title,
                date=fmt_date(j.started_at.astimezone(CHICAGO).date(), lang),
                next=t("journey_line_next", lang, next=nxt) if nxt else "",
            )
        )
    return lines
