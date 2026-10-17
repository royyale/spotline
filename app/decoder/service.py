"""LETTER flow: store the image, decode it, reply in plain language, hand off when rules say so.

Rules decide: which help line to show, whether to hand off, whether a renewal date changes.
AI explains: the one-sentence 'what to do'.
"""

import logging

from app.decoder.client import NoticeDecoder, build_decoder
from app.decoder.media import fetch_media
from app.decoder.schema import DecodedNotice
from app.decoder.storage import store_image
from app.engine import commands
from app.engine.context import EngineContext
from app.engine.parsing import fmt_date
from app.engine.users import clear_state_data, set_state
from app.i18n import t
from app.models import Benefit, BenefitSource, BenefitStatus, Document, Program, User
from app.reminders.service import schedule_reminders
from app.sms.adapter import InboundMessage

log = logging.getLogger(__name__)

NOTICE_TYPE_KEY = {
    "renewal": "notice_type_renewal",
    "request_for_info": "notice_type_request_for_info",
    "approval": "notice_type_approval",
    "denial": "notice_type_denial",
    "termination": "notice_type_termination",
    "appointment": "notice_type_appointment",
    "other": "notice_type_other",
}


def get_decoder(ctx: EngineContext) -> NoticeDecoder:
    dec = ctx.extras.get("decoder")
    if dec is None:
        dec = build_decoder(ctx.settings)
        ctx.extras["decoder"] = dec
    return dec


@commands.register("LETTER")
def letter(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    lang = user.language.value
    if not inbound.media_urls:
        set_state(user, "letter_wait")
        ctx.send(user, t("letter_prompt", lang))
        return
    handle_photo(ctx, user, inbound)


def _letter_wait(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    if inbound.media_urls:
        clear_state_data(user, "active")
        handle_photo(ctx, user, inbound)
        return
    clear_state_data(user, "active")
    # They typed something instead; route it like a normal command.
    from app.engine.router import _dispatch

    _dispatch(ctx, user, inbound, is_new=False)


commands.STATE_HANDLERS["letter_wait"] = _letter_wait


def handle_photo(ctx: EngineContext, user: User, inbound: InboundMessage) -> Document | None:
    lang = user.language.value
    try:
        data, mime = fetch_media(inbound.media_urls[0], ctx.settings)
    except Exception:
        log.exception("could not fetch media")
        ctx.send(user, t("letter_unreadable", lang))
        return None
    doc = store_image(user.id, data, mime, ctx.now)
    user.documents.append(doc)
    ctx.db.flush()

    decoded = get_decoder(ctx).decode(data, mime, lang)
    if decoded is None:
        doc.doc_type = "undecoded"
        h = commands.create_handoff(ctx, user, "Notice could not be decoded", document_id=doc.id)
        ctx.send(user, t("letter_unreadable", lang))
        ctx.send(user, _handoff_copy(ctx, lang))
        log.info("handoff %s: undecoded notice", h.id)
        return doc

    doc.doc_type = decoded.notice_type
    doc.confidence = decoded.confidence
    doc.extracted_json = decoded.model_dump(mode="json")
    ctx.send(user, _reply_for(ctx, user, decoded))
    if decoded.notice_type == "approval" and not decoded.needs_handoff:
        ctx.send(user, t("celebrate_approval", lang))

    if decoded.needs_handoff:
        reason = (
            f"{decoded.notice_type} notice"
            if decoded.notice_type in ("denial", "termination")
            else f"low confidence ({decoded.confidence:.2f}) reading a {decoded.notice_type} notice"
        )
        commands.create_handoff(ctx, user, reason, document_id=doc.id)
        ctx.send(user, _handoff_copy(ctx, lang))
    elif (
        decoded.notice_type == "renewal"
        and decoded.deadline
        and decoded.program in Program._value2member_map_
    ):
        _apply_renewal_date(ctx, user, decoded)
    return doc


def _handoff_copy(ctx: EngineContext, lang: str) -> str:
    return t(
        "handoff_created",
        lang,
        navigator_name=ctx.settings.navigator_name,
        navigator_phone=ctx.settings.navigator_phone,
    )


def _reply_for(ctx: EngineContext, user: User, d: DecodedNotice) -> str:
    lang = user.language.value
    if d.program in Program._value2member_map_:
        prog = ctx.rules.program(d.program)
        program_label = getattr(prog.name, lang)
        phone = d.phone_to_call or prog.help_phone
    else:
        program_label = t("program_unknown", lang)
        phone = d.phone_to_call or ctx.rules.general.abe_phone
    kind = t(NOTICE_TYPE_KEY[d.notice_type], lang)
    deadline = (
        t("letter_deadline", lang, date=fmt_date(d.deadline, lang))
        if d.deadline
        else t("letter_no_deadline", lang)
    )
    return t(
        "letter_result",
        lang,
        program=program_label,
        kind=kind,
        action=d.action_required.strip(),
        deadline=deadline,
        phone=phone,
        disclaimer=ctx.disclaimer(lang),
    )


def _apply_renewal_date(ctx: EngineContext, user: User, d: DecodedNotice) -> None:
    lang = user.language.value
    program = Program(d.program)
    benefit = next((b for b in user.benefits if b.program is program), None)
    if benefit is None:
        benefit = Benefit(program=program, created_at=ctx.now)
        user.benefits.append(benefit)
    if benefit.renewal_date == d.deadline:
        return
    benefit.renewal_date = d.deadline
    benefit.status = BenefitStatus.renewing
    benefit.source = BenefitSource.letter
    ctx.db.flush()
    schedule_reminders(benefit, ctx.now, ctx.rules)
    ctx.send(
        user,
        t(
            "letter_date_saved",
            lang,
            program=getattr(ctx.rules.program(d.program).name, lang),
            date=fmt_date(d.deadline, lang),
        ),
    )
