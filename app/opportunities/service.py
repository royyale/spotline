"""Layer 2, v1: goals a family states, opportunities partners post, and rule-driven nudges.

Rules decide who sees what (deterministic filter on kind, age band, language, deadline, and a
rate limit). Copy explains. No model is involved in matching.
"""

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.engine import commands
from app.engine.context import EngineContext
from app.engine.parsing import fmt_date, normalize
from app.engine.users import clear_state_data, set_state
from app.i18n import t
from app.models import Goal, Need, Nudge, NudgeResponse, Opportunity, OpportunityKind, User
from app.sms.adapter import InboundMessage

log = logging.getLogger(__name__)

GOAL_LABEL = {
    "job": "a job",
    "training": "job training",
    "kids_program": "a program for your kids",
    "housing": "housing",
    "other": "something new",
}
# intent goal slot -> need category
GOAL_TO_NEED = {
    "job": Need.work_training,
    "training": Need.work_training,
    "kids_program": Need.kids_school,
    "housing": Need.housing,
}
NUDGE_COOLDOWN = timedelta(days=7)  # at most one nudge per family per week


# --- Goals ---------------------------------------------------------------------------


def set_goal(ctx: EngineContext, user: User, goal: str | None) -> None:
    need = GOAL_TO_NEED.get(goal or "")
    lang = user.language.value
    if need is None:
        commands.create_handoff(ctx, user, "Goal: unspecified; needs a conversation")
        ctx.send(user, t("goal_noted", lang, goal=GOAL_LABEL["other"]))
        return
    add_goal(ctx, user, need, detail=goal)
    # Deliver what we already have, right now. "I'll text you later" is only for an empty match.
    if nudge_user(ctx, user) is None:
        ctx.send(user, t("goal_noted", lang, goal=GOAL_LABEL[goal]))


def add_goal(ctx: EngineContext, user: User, need: Need, detail: str | None = None) -> Goal:
    for g in user.goals:
        if g.kind is need and g.closed_at is None:
            if detail and not g.detail:
                g.detail = detail
            return g
    g = Goal(kind=need, detail=detail, created_at=ctx.now)
    user.goals.append(g)
    ctx.db.flush()
    return g


# --- Matching ------------------------------------------------------------------------


def eligible_opportunities(ctx: EngineContext, user: User) -> list[Opportunity]:
    open_goals = [g for g in user.goals if g.closed_at is None]
    needs = {g.kind for g in open_goals}
    details = {g.detail for g in open_goals if g.detail}
    if not needs:
        return []
    band = user.youngest_child_age_band.value if user.youngest_child_age_band else None
    already = {n.opportunity_id for n in user.nudges}
    stmt = (
        select(Opportunity)
        .where(Opportunity.active.is_(True), Opportunity.verified_at.is_not(None))
        .order_by(Opportunity.deadline.is_(None), Opportunity.deadline, Opportunity.created_at)
    )
    out = []
    for o in ctx.db.scalars(stmt):
        if o.need not in needs or o.id in already:
            continue
        if o.deadline and o.deadline < ctx.today:
            continue
        if o.age_bands and band not in o.age_bands:
            continue
        if o.languages and user.language.value not in o.languages:
            continue
        out.append(o)
    # What they literally asked for ("a job") ranks above the broader need ("work & training").
    out.sort(
        key=lambda o: (o.kind.value not in details, o.deadline is None, o.deadline or ctx.today)
    )
    return out


def _last_nudge_at(user: User) -> datetime | None:
    if not user.nudges:
        return None
    last = max(n.sent_at for n in user.nudges)
    return last if last.tzinfo else last.replace(tzinfo=UTC)


def nudge_user(
    ctx: EngineContext,
    user: User,
    candidates: list[Opportunity] | None = None,
    copy_key: str = "nudge",
) -> Nudge | None:
    """Send at most one matching opportunity, respecting the weekly cooldown."""
    if user.opted_out_at or user.consent_at is None:
        return None
    if user.conversation_state not in ("active", "undo_available"):
        return None  # mid-flow (a question is open); the scheduled run will catch up
    last = _last_nudge_at(user)
    if last is not None and ctx.now - last < NUDGE_COOLDOWN:
        return None
    matches = candidates if candidates is not None else eligible_opportunities(ctx, user)
    if not matches:
        return None
    o = matches[0]
    nudge = Nudge(opportunity=o, sent_at=ctx.now, created_at=ctx.now)
    user.nudges.append(nudge)
    ctx.db.flush()
    set_state(user, "nudge_wait", nudge_id=nudge.id)
    name = f"{user.first_name}, " if user.first_name else ""
    ctx.send(
        user,
        t(copy_key, user.language.value, name=name, title=o.title, description=o.description),
    )
    return nudge


def run_nudges(ctx: EngineContext) -> int:
    """Daily job: one nudge per eligible family. Returns how many went out."""
    from app.reminders.service import in_quiet_hours

    if in_quiet_hours(ctx.now):
        return 0
    from app.opportunities.explore import spotted_candidates

    sent = 0
    for user in ctx.db.scalars(select(User).where(User.deleted_at.is_(None))):
        if (
            nudge_user(ctx, user) is not None
            or ctx.settings.spotted_enabled
            and nudge_user(ctx, user, candidates=spotted_candidates(ctx, user), copy_key="spotted")
        ):
            sent += 1
    ctx.flush()
    ctx.db.commit()
    return sent


# --- Replies -------------------------------------------------------------------------


def _nudge_wait(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    from app.engine.router import _dispatch

    nudge = ctx.db.get(Nudge, user.conversation_data.get("nudge_id", ""))
    clear_state_data(user, "active")
    n = normalize(inbound.body)
    lang = user.language.value
    if nudge is None:
        _dispatch(ctx, user, inbound, is_new=False)
        return
    if n in ("YES", "Y", "SI", "1", "YEAH", "OK", "DETAILS"):
        nudge.response = NudgeResponse.yes
        nudge.responded_at = ctx.now
        o = nudge.opportunity
        deadline = t("nudge_deadline", lang, date=fmt_date(o.deadline, lang)) if o.deadline else ""
        ctx.send(
            user,
            t(
                "nudge_details",
                lang,
                title=o.title,
                how=o.how_to_apply,
                deadline=deadline,
                navigator_name=ctx.settings.navigator_name,
                navigator_phone=ctx.settings.navigator_phone,
            ),
        )
        commands.create_handoff(ctx, user, f"Interested in: {o.title}")
        return
    if n in ("NO", "N", "SKIP", "2"):
        nudge.response = NudgeResponse.no
        nudge.responded_at = ctx.now
        ctx.send(user, t("nudge_skip", lang))
        return
    _dispatch(ctx, user, inbound, is_new=False)


commands.STATE_HANDLERS["nudge_wait"] = _nudge_wait


# --- Demo seed -----------------------------------------------------------------------


def seed_opportunities(db, org_id: str | None, now: datetime) -> list[Opportunity]:
    """Three fake postings from the demo shelter. Verified so matching can run on stage."""
    from datetime import date

    specs = [
        dict(
            title="After-school tutoring at the shelter",
            description="Free homework help Mon-Thu, 4 to 6pm, for kids in grades K-8.",
            kind=OpportunityKind.kids_program,
            need=Need.kids_school,
            age_bands=["under_6", "6_13"],
            how_to_apply="Tell the front desk you want tutoring; no forms.",
            deadline=None,
        ),
        dict(
            title="Forklift certification, 2 weeks, free",
            description="Free class near Austin; most students get job offers at the end.",
            kind=OpportunityKind.training,
            need=Need.work_training,
            age_bands=[],
            how_to_apply="Call 312-555-0300 or ask Bryson to sign you up.",
            deadline=date(2026, 11, 20),
        ),
        dict(
            title="Part-time warehouse shifts, West Side",
            description="Flexible 4-hour shifts, paid weekly, counts toward SNAP work hours.",
            kind=OpportunityKind.job,
            need=Need.work_training,
            age_bands=[],
            how_to_apply="Text Bryson your availability; the employer hires through the shelter.",
            deadline=None,
        ),
    ]
    out = []
    for spec in specs:
        o = Opportunity(
            org_id=org_id,
            languages=[],
            source_url="https://example.org/demo-posting",
            verified_at=now,
            active=True,
            created_at=now,
            **spec,
        )
        db.add(o)
        out.append(o)
    db.flush()
    return out
