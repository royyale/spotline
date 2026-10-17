"""Open questions. Step 1 placeholder: forward to the navigator. Step 3 answers from the rules."""

from app.engine import commands
from app.engine.context import EngineContext
from app.i18n import t
from app.models import User


def answer_question(ctx: EngineContext, user: User, question: str) -> None:
    commands.create_handoff(ctx, user, f"Question: {question[:300]}")
    ctx.send(
        user,
        t("question_forwarded", user.language.value, navigator_name=ctx.settings.navigator_name),
    )
