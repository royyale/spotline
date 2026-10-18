"""Simulator-only state: a full-text transcript per phone (the DB only keeps redacted bodies),
plus the glue that runs the engine against the fake SMS adapter and the shared clock."""

import logging
import shutil
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from app.clock import get_clock
from app.config import get_settings
from app.db import session_factory
from app.decoder.client import FIXTURES_DIR
from app.engine.context import EngineContext
from app.engine.router import handle_inbound
from app.hours.service import seed_sites
from app.models import Base, Navigator, Org, OrgType, Site
from app.opportunities.seeds import seed_listings
from app.opportunities.service import run_nudges, seed_opportunities
from app.reminders.service import send_due_reminders
from app.rules import get_rules
from app.security import get_crypto, normalize_phone
from app.sms import get_sms_adapter
from app.sms.adapter import InboundMessage
from app.sms.fake import FakeSmsAdapter

log = logging.getLogger(__name__)

DEFAULT_PARENT_PHONE = "+13125550123"
UPLOADS_DIR = Path("data/sim_media")


@dataclass
class Event:
    phone: str
    direction: str  # "in" | "out"
    body: str
    media: str | None
    at: datetime


@dataclass
class SimState:
    transcript: dict[str, list[Event]] = field(default_factory=dict)
    _seen_sent: int = 0

    def add(self, ev: Event) -> None:
        self.transcript.setdefault(ev.phone, []).append(ev)

    def collect_outbound(self, adapter: FakeSmsAdapter, now: datetime) -> None:
        for msg in adapter.sent[self._seen_sent :]:
            media = msg.media_urls[0] if msg.media_urls else None
            self.add(Event(msg.to, "out", msg.body, media, now))
        self._seen_sent = len(adapter.sent)

    def clear(self) -> None:
        self.transcript.clear()
        self._seen_sent = 0


_state = SimState()


def get_state() -> SimState:
    return _state


def adapter() -> FakeSmsAdapter:
    a = get_sms_adapter()
    if not isinstance(a, FakeSmsAdapter):
        raise RuntimeError("simulator requires SMS_ADAPTER=fake")
    return a


def make_ctx(db) -> EngineContext:
    from app.engine.voice import build_rewriter

    return EngineContext(
        db=db,
        sms=adapter(),
        now=get_clock().now(),
        settings=get_settings(),
        rules=get_rules(),
        voice=build_rewriter(get_settings()),
    )


def send_text(phone: str, body: str, media_urls: list[str] | None = None) -> None:
    phone = normalize_phone(phone)
    state = get_state()
    now = get_clock().now()
    state.add(Event(phone, "in", body, media_urls[0] if media_urls else None, now))
    with session_factory()() as db:
        ctx = make_ctx(db)
        try:
            handle_inbound(
                ctx, InboundMessage(from_phone=phone, body=body, media_urls=media_urls or [])
            )
        except Exception as e:  # keep the demo alive; show the error in the thread
            log.exception("engine error")
            state.add(Event(phone, "out", f"[engine error: {e}]", None, now))
    state.collect_outbound(adapter(), now)


def run_reminders() -> int:
    with session_factory()() as db:
        from app.journeys.service import send_due_checkins

        # Order matters: deadlines, then something they started, then something new.
        n = send_due_reminders(make_ctx(db))
        n += send_due_checkins(make_ctx(db))
        n += run_nudges(make_ctx(db))
    get_state().collect_outbound(adapter(), get_clock().now())
    return n


def save_upload(filename: str, data: bytes) -> str:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    ext = Path(filename).suffix.lower() or ".jpg"
    path = UPLOADS_DIR / f"{uuid.uuid4().hex}{ext}"
    path.write_bytes(data)
    return f"file://{path.resolve()}"


def fixture_url(name: str) -> str:
    path = FIXTURES_DIR / f"{name}.png"
    if not path.exists():
        raise FileNotFoundError(name)
    return f"file://{path.resolve()}"


def fixture_names() -> list[str]:
    return sorted(p.stem for p in FIXTURES_DIR.glob("*.png"))


def site_phones(db) -> dict[str, str]:
    """phone -> site name for every seeded site with a contact number."""
    crypto = get_crypto()
    out = {}
    for s in db.scalars(select(Site).where(Site.contact_phone_encrypted.is_not(None))):
        out[crypto.decrypt(s.contact_phone_encrypted)] = s.name
    return out


def reset() -> None:
    """Wipe every table, reseed demo orgs/sites, clear transcript, reset clock."""
    from app.db import get_engine

    engine = get_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    now = get_clock().now()
    with session_factory()() as db:
        org = Org(name="Demo Family Shelter (West Side)", type=OrgType.shelter, created_at=now)
        db.add(org)
        db.flush()
        db.add(
            Navigator(
                org_id=org.id,
                name=get_settings().navigator_name,
                role="founder / navigator",
                created_at=now,
            )
        )
        seed_sites(db, now)
        seed_opportunities(db, org.id, now)
        seed_listings(db, org.id, now)
        db.commit()
    adapter().clear()
    get_state().clear()
    get_clock().reset()
    if UPLOADS_DIR.exists():
        shutil.rmtree(UPLOADS_DIR, ignore_errors=True)
    for pdf in Path(get_settings().documents_dir).glob("*"):
        if pdf.name != ".gitkeep":
            pdf.unlink(missing_ok=True)


def find_user_phone(db, phone_e164: str):
    from app.engine.users import find_user

    return find_user(db, phone_e164)


def start_conversation(phone_e164: str, lang: str = "en") -> None:
    """Spotline texts first (web door): no fake 'hi' from the family in the transcript."""
    from app.engine import onboarding
    from app.engine.users import create_user, find_user

    now = get_clock().now()
    with session_factory()() as db:
        ctx = make_ctx(db)
        user = find_user(db, phone_e164) or create_user(db, phone_e164, now)
        if user.conversation_state in ("new", "hello"):
            onboarding.start(ctx, user)
        ctx.flush()
        db.commit()
    get_state().collect_outbound(adapter(), now)
