"""Twilio inbound webhook. Signature-validated when the Twilio adapter is active."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.clock import get_clock
from app.config import get_settings
from app.db import get_session
from app.engine.context import EngineContext
from app.engine.router import handle_inbound
from app.rules import get_rules
from app.sms import get_sms_adapter
from app.sms.adapter import InboundMessage

log = logging.getLogger(__name__)
router = APIRouter(prefix="/sms", tags=["sms"])

EMPTY_TWIML = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'


@router.post("/inbound")
async def inbound(request: Request, db: Session = Depends(get_session)) -> Response:
    form = await request.form()
    params = {k: str(v) for k, v in form.items()}
    adapter = get_sms_adapter()
    if getattr(adapter, "name", "") == "twilio":
        signature = request.headers.get("X-Twilio-Signature", "")
        # Behind a proxy (Fly/Render) the public URL is what Twilio signed.
        url = str(request.url)
        if request.headers.get("x-forwarded-proto") == "https":
            url = url.replace("http://", "https://", 1)
        if not adapter.validate_signature(url, params, signature):
            log.warning("rejected inbound SMS with bad Twilio signature")
            raise HTTPException(status_code=403, detail="bad signature")

    media = [params[f"MediaUrl{i}"] for i in range(int(params.get("NumMedia", "0") or 0))]
    msg = InboundMessage(
        from_phone=params.get("From", ""),
        body=params.get("Body", ""),
        media_urls=media,
        provider_sid=params.get("MessageSid"),
    )
    if not msg.from_phone:
        raise HTTPException(status_code=400, detail="missing From")
    from app.engine.voice import build_rewriter

    ctx = EngineContext(
        db=db,
        sms=adapter,
        now=get_clock().now(),
        settings=get_settings(),
        rules=get_rules(),
        voice=build_rewriter(get_settings()),
    )
    handle_inbound(ctx, msg)
    return Response(content=EMPTY_TWIML, media_type="application/xml")
