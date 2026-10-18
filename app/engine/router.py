"""Entry point for every inbound text. Order: keywords the carrier rules require, then state."""

import logging

from app.decoder import service as _decoder_service  # noqa: F401  (registers LETTER)
from app.engine import commands, crisis, freeform, onboarding
from app.engine import undo as _undo  # noqa: F401  (registers undo_available)
from app.engine.context import EngineContext
from app.engine.parsing import first_word, normalize
from app.engine.users import clear_state_data, create_user, find_user, set_state
from app.hours import service as hours_service  # registers HOURS / PROOF
from app.i18n import t
from app.journeys import service as _journeys  # noqa: F401  (registers START / STUCK)
from app.models import User
from app.opportunities import service as _opps  # noqa: F401  (registers nudge_wait)
from app.security import normalize_phone
from app.sms.adapter import InboundMessage

log = logging.getLogger(__name__)

STOP_WORDS = {"STOP", "STOPALL", "UNSUBSCRIBE", "CANCEL", "END", "QUIT", "PARAR", "BAJA"}
START_WORDS = {"START", "UNSTOP", "EMPEZAR", "INICIAR"}
HELP_WORDS = {"HELP", "INFO", "AYUDA"}
DELETE_WORDS = {"DELETE", "BORRAR"}


def handle_inbound(ctx: EngineContext, inbound: InboundMessage) -> User | None:
    if not (inbound.body or "").strip() and not inbound.media_urls:
        return None  # carriers (and jittery thumbs) send empty bodies; they are not messages
    phone = normalize_phone(inbound.from_phone)
    # A volunteer site answering a verification request is not a family; handle it first.
    if find_user(ctx.db, phone) is None and hours_service.handle_site_reply(ctx, inbound, phone):
        ctx.flush()
        return None
    user = find_user(ctx.db, phone)
    is_new = user is None
    if user is None:
        user = create_user(ctx.db, phone, ctx.now)
    ctx.latest_inbound = inbound.body or ""
    ctx.log_inbound(
        user,
        inbound.body,
        inbound.media_urls[0] if inbound.media_urls else None,
        inbound.provider_sid,
    )
    try:
        _dispatch(ctx, user, inbound, is_new)
        ctx.flush()
        ctx.db.commit()
    except Exception:
        ctx.outbox.clear()
        ctx.db.rollback()
        log.exception("engine failure for user %s", user.id)
        raise
    return user


def _dispatch(ctx: EngineContext, user: User, inbound: InboundMessage, is_new: bool) -> None:
    text = inbound.body or ""
    word = first_word(text)
    n = normalize(text)
    lang = user.language.value

    # 0. Safety before everything else (VOICE.md section 5). Even after STOP: a crisis reply is
    # a response to the person, not marketing, and a human follows up.
    signal = crisis.detect(text)
    if signal is not None:
        _crisis(ctx, user, signal.category, text)
        return

    # 1. Carrier-required keywords always win.
    if word in STOP_WORDS:
        user.opted_out_at = ctx.now
        ctx.send(user, t("stop_ack", lang), verbatim=True)
        return
    if user.opted_out_at is not None:
        if word in START_WORDS or n in ("YES", "SI"):
            user.opted_out_at = None
            if user.consent_at is None:
                onboarding.start(ctx, user)
            else:
                ctx.send(user, t("start_ack", lang), verbatim=True)
        # Otherwise: silence. Carriers forbid replying after STOP.
        return
    if word in HELP_WORDS:
        ctx.send(
            user,
            t(
                "help",
                lang,
                navigator_name=ctx.settings.navigator_name,
                navigator_phone=ctx.settings.navigator_phone,
            ),
            verbatim=True,
        )
        return
    if word in DELETE_WORDS:
        if n in ("DELETE YES", "BORRAR SI"):
            _erase(ctx, user)
            return
        set_state(user, "delete_confirm")
        ctx.send(user, t("delete_confirm", lang), verbatim=True)
        return
    if user.conversation_state == "delete_confirm":
        if n in ("YES", "SI", "DELETE YES", "BORRAR SI"):
            _erase(ctx, user)
        else:
            clear_state_data(user, "active" if user.consent_at else "new")
            ctx.send(user, t("delete_cancel", lang))
        return

    # 2. Brand-new phone: greet, regardless of what they sent.
    if is_new or user.conversation_state == "new":
        onboarding.start(ctx, user, text)
        return

    # 3. Onboarding and just-in-time question states.
    state = user.conversation_state
    if state in onboarding.ONBOARDING_STATES or state == "renewal_date":
        onboarding.handle(ctx, user, text)
        return
    if state == "add_program":
        commands.handle_add_program(ctx, user, text)
        return

    # 4. Stateful flows registered by other modules (hours, letter).
    flow = commands.STATE_HANDLERS.get(state)
    if flow is not None:
        flow(ctx, user, inbound)
        return

    # 5. Active: commands. A photo with no command is a LETTER.
    if inbound.media_urls and "LETTER" in commands.COMMANDS:
        commands.COMMANDS["LETTER"](ctx, user, inbound)
        return
    cmd = commands.PHRASES.get(n) or commands.ALIASES.get(word)
    handler = commands.COMMANDS.get(cmd) if cmd else None
    if handler is not None:
        handler(ctx, user, inbound)
        return
    # 6. Free text: Claude picks the action (English only); otherwise the menu hint.
    if freeform.handle_free_text(ctx, user, inbound):
        return
    if len(text.split()) >= 2:  # open conversation: a real reply, with a person looped in if needed
        from app.engine.answers import companion_reply

        if companion_reply(ctx, user, text):
            return
    ctx.send(user, t("unknown", lang))


def _crisis(ctx: EngineContext, user: User, category: str, text: str) -> None:
    from app.models import HandoffKind

    lang = user.language.value
    ctx.send(
        user,
        t(crisis.COPY_KEY[category], lang, navigator_name=ctx.settings.navigator_name),
        verbatim=True,
    )
    h = commands.create_handoff(
        ctx, user, f"CRISIS ({category}): {text[:200]}", kind=HandoffKind.crisis, urgent=True
    )
    log.warning("urgent handoff %s created (%s)", h.id, category)


def _erase(ctx: EngineContext, user: User) -> None:
    """DELETE: wipe everything. We send the goodbye first because the row is about to go."""
    lang = user.language.value
    ctx.send(user, t("delete_done", lang), verbatim=True)
    ctx.flush()
    ctx.db.flush()
    ctx.db.delete(user)
