"""Phone-shaped web UI that drives the real engine. Demo only; never exposed in prod."""

from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import CHICAGO, get_clock, to_chicago
from app.config import get_settings
from app.db import get_session
from app.decoder.client import FIXTURES_DIR
from app.models import Benefit, Handoff, HandoffStatus, HoursEntry, Opportunity, Reminder, User
from app.security import get_crypto, normalize_phone
from app.simulator import state as sim
from app.simulator.auth import STAFF

router = APIRouter(prefix="/sim", tags=["simulator"])
nav_router = APIRouter(tags=["navigator"])  # staff page at /nav; reuses the queue partial
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
templates.env.filters["chicago"] = lambda dt, fmt="%b %d %I:%M %p": to_chicago(dt).strftime(fmt)


def _refresh(response: Response) -> None:
    response.headers["HX-Trigger"] = "refresh"


def _render(request: Request, name: str, **ctx) -> HTMLResponse:
    return templates.TemplateResponse(request, name, ctx)


@router.get("", response_class=HTMLResponse, dependencies=STAFF)
def page(request: Request):
    return _render(
        request,
        "sim.html",
        parent_phone=sim.DEFAULT_PARENT_PHONE,
        fixtures=sim.fixture_names(),
        settings=get_settings(),
    )


# --- Parent phone ----------------------------------------------------------------


@router.get("/thread", response_class=HTMLResponse)
def thread(request: Request, phone: str = sim.DEFAULT_PARENT_PHONE):
    phone = normalize_phone(phone)
    events = sim.get_state().transcript.get(phone, [])
    return _render(request, "partials/thread.html", events=events, phone=phone)


@router.post("/send", response_class=HTMLResponse)
def send(request: Request, response: Response, phone: str = Form(...), body: str = Form("")):
    if body.strip():  # a blank Enter (e.g. typed during a slow reply) is not a message
        sim.send_text(phone, body)
    _refresh(response)
    return thread(request, phone)


@router.post("/photo", response_class=HTMLResponse)
async def photo(
    request: Request,
    response: Response,
    phone: str = Form(...),
    fixture: str = Form(""),
    upload: UploadFile | None = File(None),
):
    if upload is not None and upload.filename:
        url = sim.save_upload(upload.filename, await upload.read())
    elif fixture:
        url = sim.fixture_url(fixture)
    else:
        raise HTTPException(400, "pick a sample notice or upload a photo")
    sim.send_text(phone, "", [url])
    _refresh(response)
    return thread(request, phone)


# --- Site phone --------------------------------------------------------------------


@router.get("/site", response_class=HTMLResponse, dependencies=STAFF)
def site_panel(request: Request, db: Session = Depends(get_session)):
    phones = sim.site_phones(db)
    transcript = sim.get_state().transcript
    threads = [
        {"phone": p, "name": name, "events": transcript.get(p, [])}
        for p, name in phones.items()
        if transcript.get(p)
    ]
    return _render(request, "partials/site.html", threads=threads)


# --- Navigator queue -----------------------------------------------------------------


@router.get("/queue", response_class=HTMLResponse, dependencies=STAFF)
def queue(request: Request, db: Session = Depends(get_session)):
    handoffs = list(
        db.scalars(
            select(Handoff)
            .where(Handoff.status != HandoffStatus.closed)
            .order_by(Handoff.created_at)
        )
    )
    families = []
    crypto = get_crypto()
    for u in db.scalars(select(User).where(User.deleted_at.is_(None))):
        families.append(
            {
                "name": u.first_name or "(onboarding)",
                "phone": crypto.decrypt(u.phone_encrypted),
                "lang": u.language.value,
                "band": u.youngest_child_age_band.value if u.youngest_child_age_band else "?",
                "state": u.conversation_state,
                "benefits": [f"{b.program.value} {b.renewal_date or '?'}" for b in u.benefits],
                "goals": [g.kind.value for g in u.goals if g.closed_at is None],
                "nudges": len(u.nudges),
                "hours": sum(e.hours for e in u.hours_entries),
                "verified": sum(e.hours for e in u.hours_entries if e.verified_at),
                "pending_reminders": db.scalar(
                    select(Reminder.id)
                    .join(Benefit)
                    .where(Benefit.user_id == u.id, Reminder.sent_at.is_(None))
                    .limit(1)
                )
                is not None,
            }
        )
    opportunities = list(db.scalars(select(Opportunity).order_by(Opportunity.created_at)))
    return _render(
        request,
        "partials/queue.html",
        handoffs=handoffs,
        families=families,
        opportunities=opportunities,
    )


@router.post("/queue/{handoff_id}/reply", response_class=HTMLResponse, dependencies=STAFF)
def queue_reply(
    request: Request,
    response: Response,
    handoff_id: str,
    message: str = Form(...),
    db: Session = Depends(get_session),
):
    from app.dashboard.service import reply_to_family

    h = db.get(Handoff, handoff_id)
    if h is None:
        raise HTTPException(404)
    if message.strip():
        reply_to_family(sim.make_ctx(db), h, message)
        sim.get_state().collect_outbound(sim.adapter(), get_clock().now())
    _refresh(response)
    return queue(request, db)


@router.post("/queue/{handoff_id}/{action}", response_class=HTMLResponse, dependencies=STAFF)
def queue_action(
    request: Request,
    response: Response,
    handoff_id: str,
    action: str,
    db: Session = Depends(get_session),
):
    h = db.get(Handoff, handoff_id)
    if h is None:
        raise HTTPException(404)
    if action in ("intro_yes", "intro_no"):
        from app.opportunities.explore import complete_intro

        complete_intro(sim.make_ctx(db), h, accepted=action == "intro_yes")
        sim.get_state().collect_outbound(sim.adapter(), get_clock().now())
    elif action == "claim":
        h.status = HandoffStatus.claimed
    elif action == "close":
        h.status = HandoffStatus.closed
        h.resolved_at = get_clock().now()
    db.commit()
    _refresh(response)
    return queue(request, db)


# --- Clock -------------------------------------------------------------------------------


@router.get("/clock", response_class=HTMLResponse, dependencies=STAFF)
def clock_panel(request: Request, db: Session = Depends(get_session), sent: int | None = None):
    now = get_clock().now().astimezone(CHICAGO)
    upcoming = list(
        db.scalars(
            select(Reminder).where(Reminder.sent_at.is_(None)).order_by(Reminder.send_at).limit(6)
        )
    )
    rows = [
        {
            "when": to_chicago(r.send_at).strftime("%a %b %d, %I:%M %p"),
            "kind": r.kind.value,
            "program": r.benefit.program.value,
            "name": r.benefit.user.first_name or "?",
        }
        for r in upcoming
    ]
    return _render(request, "partials/clock.html", now=now, upcoming=rows, sent=sent)


@router.post("/clock", response_class=HTMLResponse, dependencies=STAFF)
def clock_action(
    request: Request,
    response: Response,
    action: str = Form(...),
    when: str = Form(""),
    db: Session = Depends(get_session),
):
    clock = get_clock()
    if action == "set" and when:
        clock.set_now(datetime.fromisoformat(when).replace(hour=10, minute=5, tzinfo=CHICAGO))
    elif action == "day":
        clock.advance(days=1)
    elif action == "week":
        clock.advance(days=7)
    elif action == "reset":
        clock.reset()
    sent = sim.run_reminders()
    _refresh(response)
    return clock_panel(request, db, sent=sent)


# --- Reset and media -------------------------------------------------------------------


@router.post("/reset", response_class=HTMLResponse, dependencies=STAFF)
def reset(request: Request, response: Response):
    sim.reset()
    _refresh(response)
    return thread(request, sim.DEFAULT_PARENT_PHONE)


@router.get("/media")
def media(path: str):
    """Serve a file:// media URL the fake adapter produced (sample notices, uploads, PDFs)."""
    if not path.startswith("file://"):
        raise HTTPException(400)
    p = Path(path[len("file://") :]).resolve()
    allowed = [
        FIXTURES_DIR.resolve(),
        sim.UPLOADS_DIR.resolve(),
        Path(get_settings().documents_dir).resolve(),
    ]
    if not any(str(p).startswith(str(a)) for a in allowed) or not p.exists():
        raise HTTPException(404)
    return FileResponse(p)


@router.get("/stats", dependencies=STAFF)
def stats(db: Session = Depends(get_session)):
    """Tiny JSON for the poster: what the demo DB holds right now."""
    return {
        "families": db.scalar(select(User).where(User.deleted_at.is_(None))) is not None,
        "hours_entries": len(list(db.scalars(select(HoursEntry)))),
        "open_handoffs": len(
            list(db.scalars(select(Handoff).where(Handoff.status == HandoffStatus.open)))
        ),
    }


# --- Door 1: case manager adds a family ---------------------------------------------------


@router.post("/refer", response_class=HTMLResponse, dependencies=STAFF)
def refer(
    request: Request,
    response: Response,
    phone: str = Form(...),
    first_name: str = Form(""),
    referrer: str = Form(""),
    db: Session = Depends(get_session),
):
    from app.engine.onboarding import invite
    from app.models import Org

    phone_e164 = normalize_phone(phone)
    org = db.scalar(select(Org).order_by(Org.created_at))
    ctx = sim.make_ctx(db)
    invite(db, ctx, phone_e164, first_name, referrer, org.id if org else None, ctx.now)
    db.commit()
    sim.get_state().collect_outbound(sim.adapter(), get_clock().now())
    _refresh(response)
    return thread(request, phone_e164)


@nav_router.get("/nav", response_class=HTMLResponse, dependencies=STAFF)
def navigator(request: Request):
    """Quiet staff view: handoffs and families only. Same data as the console's queue card."""
    return _render(request, "nav.html", settings=get_settings())
