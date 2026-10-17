"""Hours ledger and site verification by text.

Flow for the family: HOURS -> status -> how many -> what kind -> where -> (site gets a text).
Flow for the site contact: "YES" / "NO" on the pending request from their phone.
"""

import logging
import re
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import select

from app.config import get_settings
from app.engine import commands
from app.engine.context import EngineContext
from app.engine.parsing import fmt_date, normalize, parse_date
from app.engine.users import clear_state_data, set_state
from app.i18n import t
from app.models import (
    Activity,
    HoursEntry,
    Site,
    User,
    Verification,
    VerificationStatus,
)
from app.rules import WorkStatus, hours_progress, work_requirement_status
from app.security import get_crypto
from app.sms.adapter import InboundMessage, OutboundMessage

log = logging.getLogger(__name__)

ACTIVITY_BY_NUMBER = {"1": Activity.work, "2": Activity.volunteer, "3": Activity.training}
MAX_SITES_LISTED = 3


# --- Totals --------------------------------------------------------------------


def month_entries(user: User, today: date) -> list[HoursEntry]:
    return [
        e for e in user.hours_entries if e.date.year == today.year and e.date.month == today.month
    ]


def required_hours(ctx: EngineContext, user: User) -> int:
    """Highest monthly requirement among programs the family is subject to. 80 if none yet."""
    band = user.youngest_child_age_band.value if user.youngest_child_age_band else None
    hours = []
    for b in user.benefits:
        r = work_requirement_status(b.program.value, band, ctx.today, ctx.rules)
        if r.status in (WorkStatus.subject, WorkStatus.not_yet_in_effect, WorkStatus.ask_navigator):
            hours.append(r.hours_per_month or 0)
    return max(hours) if hours else hours_progress("SNAP", 0, 0, ctx.rules).required


def progress(ctx: EngineContext, user: User):
    entries = month_entries(user, ctx.today)
    logged = sum(e.hours for e in entries)
    verified = sum(e.hours for e in entries if e.verified_at)
    required = required_hours(ctx, user)
    return required, logged, verified


def status_text(ctx: EngineContext, user: User) -> str:
    required, logged, verified = progress(ctx, user)
    return t(
        "hours_status",
        user.language.value,
        logged=f"{logged:g}",
        required=required,
        verified=f"{verified:g}",
        month=ctx.today.strftime("%B") if user.language.value == "en" else _month_es(ctx.today),
    )


def _month_es(d: date) -> str:
    return [
        "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
        "septiembre", "octubre", "noviembre", "diciembre",
    ][d.month - 1]  # fmt: skip


# --- Family flow -----------------------------------------------------------------


@commands.register("HOURS")
def hours(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    lang = user.language.value
    words = normalize(inbound.body).split()
    if len(words) > 1 and words[1] in ("PROOF", "PRUEBA", "LETTER", "CARTA"):
        send_proof(ctx, user)
        return
    ctx.send(user, status_text(ctx, user))
    set_state(user, "hours_amount")
    ctx.send(user, t("hours_ask_amount", lang))


@commands.register("PROOF")
def proof(ctx: EngineContext, user: User, _: InboundMessage) -> None:
    send_proof(ctx, user)


commands.ALIASES.update({"PROOF": "PROOF", "PRUEBA": "PROOF"})

_AMOUNT = re.compile(r"^(\d+(?:[.,]\d+)?)\s*(?:H|HR|HRS|HOURS|HORAS)?\s*(.*)$")


def _hours_amount(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    lang = user.language.value
    n = normalize(inbound.body)
    if n in ("0", "NO", "NONE", "CANCEL", "CANCELAR", "MENU"):
        clear_state_data(user, "active")
        ctx.send(user, t("cancelled", lang))
        return
    if n in ("PROOF", "PRUEBA"):
        clear_state_data(user, "active")
        send_proof(ctx, user)
        return
    m = _AMOUNT.match(n)
    if not m:
        ctx.send(user, t("hours_bad_amount", lang))
        return
    amount = float(m.group(1).replace(",", "."))
    if not 0 < amount <= 24:
        ctx.send(user, t("hours_bad_amount", lang))
        return
    when = parse_date(m.group(2), ctx.today, prefer_past=True) if m.group(2) else None
    if when and when > ctx.today:
        when = None
    set_state(user, "hours_activity", hours=amount, date=(when or ctx.today).isoformat())
    ctx.send(user, t("hours_ask_activity", lang))


def _hours_activity(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    lang = user.language.value
    act = ACTIVITY_BY_NUMBER.get(normalize(inbound.body))
    if act is None:
        ctx.send(user, t("hours_ask_activity", lang))
        return
    sites = list_sites(ctx)
    set_state(user, "hours_site", activity=act.value, site_ids=[s.id for s in sites])
    lines = "\n".join(f"{i + 1} {s.name}" for i, s in enumerate(sites))
    ctx.send(user, t("hours_ask_site", lang, sites=lines, other=len(sites) + 1))


def _hours_site(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    lang = user.language.value
    data = user.conversation_data
    n = normalize(inbound.body)
    site_ids = data.get("site_ids", [])
    site: Site | None = None
    if n.isdigit() and 1 <= int(n) <= len(site_ids):
        site = ctx.db.get(Site, site_ids[int(n) - 1])
    elif n.isdigit() and int(n) == len(site_ids) + 1:
        set_state(user, "hours_site_name")
        ctx.send(user, t("hours_ask_site_name", lang))
        return
    elif not n.isdigit() and inbound.body.strip():
        site = get_or_create_site(ctx, inbound.body.strip())
    else:
        sites = list_sites(ctx)
        lines = "\n".join(f"{i + 1} {s.name}" for i, s in enumerate(sites))
        ctx.send(user, t("hours_ask_site", lang, sites=lines, other=len(sites) + 1))
        return
    _finish_entry(ctx, user, site)


def _hours_site_name(ctx: EngineContext, user: User, inbound: InboundMessage) -> None:
    name = inbound.body.strip()
    if not name:
        ctx.send(user, t("hours_ask_site_name", user.language.value))
        return
    _finish_entry(ctx, user, get_or_create_site(ctx, name))


def _finish_entry(
    ctx: EngineContext, user: User, site: Site | None, from_free_text: bool = False
) -> None:
    from app.engine.undo import offer_undo

    lang = user.language.value
    data = user.conversation_data
    entry = HoursEntry(
        date=date.fromisoformat(data["date"]),
        hours=float(data["hours"]),
        activity=Activity(data["activity"]),
        created_at=ctx.now,
    )
    user.hours_entries.append(entry)  # joins the session via cascade before we link the site
    entry.site = site
    clear_state_data(user, "active")
    ctx.db.flush()
    required, logged, verified = progress(ctx, user)
    common = dict(
        hours=f"{entry.hours:g}",
        site=site.name if site else "",
        logged=f"{logged:g}",
        required=required,
    )
    if site and site.accepts_verification and site.contact_phone_encrypted:
        request_verification(ctx, user, entry, site)
        body = t("hours_logged_pending", lang, **common)
    else:
        body = t("hours_logged_no_site", lang, **common)
    if from_free_text:
        body += offer_undo(ctx, user, "hours_logged", entry_id=entry.id)
    ctx.send(user, body)


commands.STATE_HANDLERS.update(
    {
        "hours_amount": _hours_amount,
        "hours_activity": _hours_activity,
        "hours_site": _hours_site,
        "hours_site_name": _hours_site_name,
    }
)


def start_logging(
    ctx: EngineContext,
    user: User,
    hours: float | None,
    when: date | None,
    activity: str | None,
    site_name: str | None,
) -> None:
    """Enter the HOURS flow with whatever the person already said, asking only what's missing."""
    lang = user.language.value
    if hours is None or not 0 < hours <= 24:
        ctx.send(user, status_text(ctx, user))
        set_state(user, "hours_amount")
        ctx.send(user, t("hours_ask_amount", lang))
        return
    if when is None or when > ctx.today:
        when = ctx.today
    set_state(user, "hours_activity", hours=hours, date=when.isoformat())
    if activity not in ("work", "volunteer", "training"):
        ctx.send(user, t("hours_ask_activity", lang))
        return
    sites = list_sites(ctx)
    set_state(user, "hours_site", activity=activity, site_ids=[s.id for s in sites])
    if site_name:
        site = match_site(sites, site_name) or get_or_create_site(ctx, site_name)
        _finish_entry(ctx, user, site, from_free_text=True)
        return
    lines = "\n".join(f"{i + 1} {s.name}" for i, s in enumerate(sites))
    ctx.send(user, t("hours_ask_site", lang, sites=lines, other=len(sites) + 1))


def match_site(sites: list[Site], name: str) -> Site | None:
    """'the food depository' -> Greater Chicago Food Depository. Every long word must appear."""
    words = [w for w in normalize(name).split() if len(w) > 3 and w not in ("THE", "SHELTER")]
    if not words:
        return None
    for s in sites:
        hay = normalize(s.name)
        if all(w in hay for w in words):
            return s
    return None


# --- Sites and verification ------------------------------------------------------


def list_sites(ctx: EngineContext) -> list[Site]:
    stmt = select(Site).where(Site.accepts_verification.is_(True)).order_by(Site.created_at)
    return list(ctx.db.scalars(stmt))[:MAX_SITES_LISTED]


def get_or_create_site(ctx: EngineContext, name: str) -> Site:
    name = name[:200]
    existing = ctx.db.scalar(select(Site).where(Site.name.ilike(name)))
    if existing:
        return existing
    site = Site(name=name, accepts_verification=False, created_at=ctx.now)
    ctx.db.add(site)
    ctx.db.flush()
    return site


def request_verification(ctx: EngineContext, user: User, entry: HoursEntry, site: Site) -> None:
    crypto = get_crypto()
    phone = crypto.decrypt(site.contact_phone_encrypted)
    v = Verification(
        hours_entry=entry,
        site_contact_phone_hash=site.contact_phone_hash,
        status=VerificationStatus.pending,
        created_at=ctx.now,
    )
    ctx.db.add(v)
    ctx.db.flush()
    body = t(
        "site_verify_request",
        "en",
        name=user.first_name or "a Spotline member",
        hours=f"{entry.hours:g}",
        activity=entry.activity.value,
        site=site.name,
        date=fmt_date(entry.date, "en"),
    )
    ctx.sms.send(OutboundMessage(to=phone, body=body))


def handle_site_reply(ctx: EngineContext, inbound: InboundMessage, phone_e164: str) -> bool:
    """If this phone has a pending verification, resolve it. Returns True if handled."""
    h = get_crypto().hash(phone_e164)
    stmt = (
        select(Verification)
        .where(
            Verification.site_contact_phone_hash == h,
            Verification.status == VerificationStatus.pending,
        )
        .order_by(Verification.created_at)
    )
    v = ctx.db.scalars(stmt).first()
    if v is None:
        return False
    n = normalize(inbound.body)
    if n in ("YES", "Y", "SI", "CONFIRM", "OK"):
        v.status = VerificationStatus.confirmed
        v.resolved_at = ctx.now
        v.hours_entry.verified_at = ctx.now
        ctx.sms.send(OutboundMessage(to=phone_e164, body=t("site_verify_thanks", "en")))
        user = v.hours_entry.user
        required, logged, verified = progress(ctx, user)
        ctx.send(
            user,
            t(
                "hours_confirmed",
                user.language.value,
                hours=f"{v.hours_entry.hours:g}",
                site=v.hours_entry.site.name if v.hours_entry.site else "",
                verified=f"{verified:g}",
                required=required,
            ),
        )
        if required and verified >= required and verified - v.hours_entry.hours < required:
            ctx.send(user, t("celebrate_hours_goal", user.language.value, required=required))
    elif n in ("NO", "N", "DENY"):
        v.status = VerificationStatus.denied
        v.resolved_at = ctx.now
        ctx.sms.send(OutboundMessage(to=phone_e164, body=t("site_verify_thanks", "en")))
        user = v.hours_entry.user
        ctx.send(
            user,
            t(
                "hours_denied",
                user.language.value,
                hours=f"{v.hours_entry.hours:g}",
                site=v.hours_entry.site.name if v.hours_entry.site else "",
                navigator_name=ctx.settings.navigator_name,
            ),
        )
    else:
        ctx.sms.send(OutboundMessage(to=phone_e164, body=t("site_verify_retry", "en")))
    ctx.db.commit()
    return True


# --- Proof letter ------------------------------------------------------------------


def send_proof(ctx: EngineContext, user: User) -> None:
    from app.hours.letter import build_hours_letter

    lang = user.language.value
    entries = month_entries(user, ctx.today)
    if not entries:
        ctx.send(user, t("hours_proof_none", lang))
        return
    out_dir = Path(get_settings().documents_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"hours-{user.id}-{ctx.today:%Y-%m}.pdf"
    build_hours_letter(
        path,
        user.first_name or "",
        ctx.today.replace(day=1),
        entries,
        f"{ctx.settings.navigator_name} {ctx.settings.navigator_phone}",
    )
    ctx.send(user, t("hours_proof_ready", lang), media_urls=[f"file://{path.resolve()}"])


def seed_sites(db, now: datetime) -> list[Site]:
    """Demo sites with fake contact numbers. Used by the simulator reset."""
    crypto = get_crypto()
    specs = [
        ("Greater Chicago Food Depository", "4100 W Ann Lurie Pl, Chicago", "+13125550201"),
        ("Breakthrough Urban Ministries", "402 N St Louis Ave, Chicago", "+13125550202"),
        ("Shelter front desk (volunteer shifts)", "", "+13125550203"),
    ]
    sites = []
    for name, address, phone in specs:
        site = Site(
            name=name,
            address=address or None,
            contact_phone_encrypted=crypto.encrypt(phone),
            contact_phone_hash=crypto.hash(phone),
            accepts_verification=True,
            created_at=now,
        )
        db.add(site)
        sites.append(site)
    db.flush()
    return sites
