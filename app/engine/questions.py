"""Question planner: one just-in-time question at a time, with a why and a skip (VOICE.md 2).

Budget: at most 2 new profile questions per family per day, never 2 in a row without giving
something back first, and a skipped question is not re-asked for 30 days.
"""

from datetime import timedelta

from app.engine.context import EngineContext
from app.engine.users import set_state
from app.i18n import t
from app.models import QuestionLog, User

DAILY_BUDGET = 2
SKIP_COOLDOWN = timedelta(days=30)

# fact_key -> copy key. Each copy string states the why and allows skip.
QUESTION_COPY = {
    "name": "q_name",
    "kids_ages": "q_kids_ages",
    "youngest": "q_youngest",
    "program": "q_program",
    "renewal_date": "q_renewal_date",
    "neighborhood": "q_neighborhood",
}
# Questions that don't count against the daily profile budget because the family just asked
# for the thing they unlock (e.g. "watch my SNAP" -> "what month does it renew?").
TASK_QUESTIONS = {"program", "renewal_date"}


def _asked_today(ctx: EngineContext, user: User) -> int:
    start = ctx.now - timedelta(hours=24)
    return sum(
        1 for q in user.questions if q.fact_key not in TASK_QUESTIONS and q.asked_at >= start
    )


def _skipped_recently(ctx: EngineContext, user: User, fact_key: str) -> bool:
    for q in user.questions:
        if q.fact_key == fact_key and q.skipped_at and ctx.now - q.skipped_at < SKIP_COOLDOWN:
            return True
    return False


def can_ask(ctx: EngineContext, user: User, fact_key: str) -> bool:
    if fact_key in TASK_QUESTIONS:
        return True
    if _skipped_recently(ctx, user, fact_key):
        return False
    if _asked_today(ctx, user) >= DAILY_BUDGET:
        return False
    # Never two profile questions in a row: the last question must have been answered or
    # something must have gone out since. We approximate "gave something back" by requiring
    # the previous profile question to be resolved (answered or skipped).
    open_questions = [q for q in user.questions if q.answered_at is None and q.skipped_at is None]
    return not open_questions


def ask(ctx: EngineContext, user: User, fact_key: str, **kwargs) -> bool:
    """Send the question and enter its state. Returns False if the budget says no.

    kwargs starting with an underscore go into the state data (e.g. _return_to); the rest are
    copy variables.
    """
    if not can_ask(ctx, user, fact_key):
        return False
    user.questions.append(QuestionLog(fact_key=fact_key, asked_at=ctx.now, created_at=ctx.now))
    state_data = {k.lstrip("_"): v for k, v in kwargs.items() if k.startswith("_")}
    copy_vars = {k: v for k, v in kwargs.items() if not k.startswith("_")}
    set_state(user, f"q_{fact_key}", **state_data)
    ctx.send(user, t(QUESTION_COPY[fact_key], user.language.value, **copy_vars))
    return True


def resolve(ctx: EngineContext, user: User, fact_key: str, skipped: bool) -> None:
    for q in reversed(user.questions):
        if q.fact_key == fact_key and q.answered_at is None and q.skipped_at is None:
            if skipped:
                q.skipped_at = ctx.now
            else:
                q.answered_at = ctx.now
            return


SKIP_WORDS = {"SKIP", "PASS", "NO", "NOT NOW", "LATER", "SALTAR", "AHORA NO", "DESPUES", "NA"}
