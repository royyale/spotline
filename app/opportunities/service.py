from app.engine import commands
from app.engine.context import EngineContext
from app.i18n import t
from app.models import User

GOAL_LABEL = {
    "job": "a job",
    "training": "job training",
    "kids_program": "a program for your kids",
    "housing": "housing",
}


def set_goal(ctx: EngineContext, user: User, goal: str | None) -> None:
    label = GOAL_LABEL.get(goal or "", "something new")
    commands.create_handoff(ctx, user, f"Goal: {goal or 'unspecified'}")
    ctx.send(
        user,
        t(
            "goal_noted",
            user.language.value,
            goal=label,
            navigator_name=ctx.settings.navigator_name,
        ),
    )
