"""Family-facing web: one landing page and a full-screen companion. Nothing else.

The product is SMS. This is the single door: say what Spotline is, take a phone number with
consent, and start the conversation. Before the Twilio line is live the conversation runs in
the browser against the real engine; the number is kept so we can text them on launch day.
"""

import hashlib
import hmac
import random
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import get_clock
from app.config import get_settings
from app.db import get_session
from app.i18n import t
from app.models import Language, Signup
from app.security import get_crypto, normalize_phone
from app.simulator import state as sim

NOTICES_DIR = Path(__file__).resolve().parent.parent.parent / "tests" / "fixtures" / "notices"
LETTER_ORDER = [
    "snap_renewal",
    "medicaid_renewal",
    "snap_request_for_info",
    "snap_termination",
    "blurry_partial",
]

router = APIRouter(tags=["web"])
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
COOKIE = "spot_phone"


def _sign(phone: str) -> str:
    mac = hmac.new(get_settings().phone_hash_pepper.encode(), phone.encode(), hashlib.sha256)
    return f"{phone}.{mac.hexdigest()[:24]}"


def _unsign(value: str | None) -> str | None:
    if not value or "." not in value:
        return None
    phone, _sig = value.rsplit(".", 1)
    return phone if hmac.compare_digest(_sign(phone), value) else None


def _lang(request: Request) -> str:
    return "es" if request.query_params.get("lang") == "es" else "en"


def _copy(lang: str) -> dict:
    keys = [k for k in __import__("app.i18n.copy", fromlist=["COPY"]).COPY if k.startswith("web_")]
    return {k[4:]: t(k, lang) for k in keys}


def sample_letters(lang: str) -> list[dict]:
    """The five sample notices and, for each, the texts Spotline sends back: the same template the
    engine uses (decoder.service._reply_for) over the pre-recorded fixture result, so the landing
    page shows the reply word for word and needs no network. Never raises: the demo page must
    render even if a fixture is missing."""
    from types import SimpleNamespace

    from app.decoder.client import FixtureNoticeDecoder
    from app.decoder.service import _handoff_copy, _reply_for
    from app.engine.context import EngineContext
    from app.rules.loader import get_rules

    settings = get_settings()
    try:
        decoder = FixtureNoticeDecoder()
        ctx = EngineContext(
            db=None,
            sms=None,
            now=get_clock().now(),
            settings=settings,
            rules=get_rules(),
            voice=None,
        )
    except Exception:  # pragma: no cover - fixtures missing in an odd deployment
        return []
    user = SimpleNamespace(language=Language(lang))
    out = []
    for name in LETTER_ORDER:
        path = NOTICES_DIR / f"{name}.png"
        if not path.exists():
            continue
        try:
            decoded = decoder.decode(path.read_bytes(), "image/png", lang)
        except Exception:
            decoded = None
        if decoded is None:
            replies = [t("letter_unreadable", lang), _handoff_copy(ctx, lang)]
        else:
            replies = [_reply_for(ctx, user, decoded)]
            if decoded.needs_handoff:
                replies.append(_handoff_copy(ctx, lang))
        label = t(f"web_letter_{name}", lang)
        out.append(
            {
                "name": name,
                "label": label,
                "src": f"/static/img/{name}.png",
                "alt": t("landing_letter_alt", lang, label=label.lower()),
                "replies": replies,
            }
        )
    return out


@router.get("/", response_class=HTMLResponse)
def landing(request: Request, error: str = ""):
    lang = _lang(request)
    number = get_settings().twilio_from_number
    return templates.TemplateResponse(
        request,
        "landing.html",
        {
            "c": _copy(lang),
            "lang": lang,
            "error": error,
            "number": pretty_number(number),
            "sms_href": f"sms:{number}?&body={'hola' if lang == 'es' else 'hi'}" if number else "",
            "letters": sample_letters(lang),
        },
    )


def _anonymous_phone(db: Session) -> str:
    """A throwaway number in a reserved fake range, unique in this DB."""
    for _ in range(50):
        candidate = f"+1312555{random.randint(7000, 9999)}"
        if sim.find_user_phone(db, candidate) is None:
            return candidate
    raise RuntimeError("could not allocate an anonymous number")


@router.post("/start")
def start(
    request: Request,
    phone: str = Form(""),
    lang: str = Form("en"),
    db: Session = Depends(get_session),
):
    lang = "es" if lang == "es" else "en"
    phone = phone.strip()
    if phone:
        try:
            phone_e164 = normalize_phone(phone)
        except ValueError:
            url = f"/?error=phone{'&lang=es' if lang == 'es' else ''}"
            return RedirectResponse(url, status_code=303)
        crypto = get_crypto()
        now = get_clock().now()
        existing = db.scalar(select(Signup).where(Signup.phone_hash == crypto.hash(phone_e164)))
        if existing is None:
            db.add(
                Signup(
                    phone_encrypted=crypto.encrypt(phone_e164),
                    phone_hash=crypto.hash(phone_e164),
                    consent_at=now,
                    language=Language(lang),
                    created_at=now,
                )
            )
            db.commit()
    else:
        phone_e164 = _anonymous_phone(db)
    # Spotline texts first, like Door 2 after "hi", so the family never has to open with a word.
    if not sim.get_state().transcript.get(phone_e164):
        sim.start_conversation(phone_e164, lang)
    resp = RedirectResponse(f"/try{'?lang=es' if lang == 'es' else ''}", status_code=303)
    resp.set_cookie(
        COOKIE, _sign(phone_e164), httponly=True, samesite="lax", max_age=60 * 60 * 24 * 30
    )
    return resp


@router.get("/try", response_class=HTMLResponse)
def companion(request: Request):
    phone = _unsign(request.cookies.get(COOKIE))
    lang = _lang(request)
    if phone is None:
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse(
        request,
        "try.html",
        {"c": _copy(lang), "lang": lang, "phone": phone, "fixtures": sim.fixture_names()},
    )


@router.post("/leave")
def leave():
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie(COOKIE)
    return resp


@router.get("/healthz-web")
def healthz_web(response: Response):
    return {"ok": True}


@router.get("/qr.png")
def qr_png(lang: str = "en"):
    """QR that opens Messages with 'hi' typed, for the configured Twilio number."""
    from io import BytesIO

    from fastapi import HTTPException
    from fastapi.responses import Response as RawResponse

    from scripts.make_qr import sms_link

    number = get_settings().twilio_from_number
    if not number:
        raise HTTPException(404, "no number configured yet")
    import qrcode

    qr = qrcode.QRCode(box_size=10, border=2)
    qr.add_data(sms_link(number, "hola" if lang == "es" else "hi"))
    qr.make(fit=True)
    buf = BytesIO()
    qr.make_image(fill_color="#1B1A17", back_color="#FBF7F0").save(buf, format="PNG")
    return RawResponse(buf.getvalue(), media_type="image/png")


def pretty_number(e164: str | None) -> str | None:
    if not e164 or len(e164) != 12:
        return e164
    return f"({e164[2:5]}) {e164[5:8]}-{e164[8:]}"
