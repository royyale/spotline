"""Navigator actions shared by the simulator queue and the future dashboard."""

from app.engine.context import EngineContext
from app.i18n import t
from app.models import Handoff, HandoffStatus


def reply_to_family(ctx: EngineContext, handoff: Handoff, message: str) -> None:
    """Text the family on the navigator's behalf and close the handoff."""
    user = handoff.user
    body = t(
        "navigator_reply",
        user.language.value,
        navigator_name=ctx.settings.navigator_name,
        message=message.strip()[:600],
    )
    ctx.send(user, body, verbatim=True)  # the navigator's own words
    ctx.flush()
    handoff.status = HandoffStatus.closed
    handoff.resolved_at = ctx.now
    ctx.db.commit()
