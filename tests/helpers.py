"""Shared test helpers: a tiny harness that drives the engine like a phone would."""

from datetime import UTC, datetime

from app.clock import CHICAGO
from app.config import get_settings
from app.engine.context import EngineContext
from app.engine.router import handle_inbound
from app.rules import get_rules
from app.security import normalize_phone
from app.sms.adapter import InboundMessage
from app.sms.fake import FakeSmsAdapter

TASHA = "+13125550123"


class Phone:
    def __init__(self, db, sms: FakeSmsAdapter, number: str = TASHA, now: datetime | None = None):
        self.db = db
        self.sms = sms
        self.number = number
        self.now = now or datetime(2026, 10, 16, 9, 0, tzinfo=CHICAGO)

    def ctx(self) -> EngineContext:
        return EngineContext(
            db=self.db,
            sms=self.sms,
            now=self.now.astimezone(UTC),
            settings=get_settings(),
            rules=get_rules(),
        )

    def send(self, body: str = "", media: list[str] | None = None) -> list[str]:
        """Send a text; return the bodies of every reply it produced."""
        before = len(self.sms.sent)
        handle_inbound(
            self.ctx(), InboundMessage(from_phone=self.number, body=body, media_urls=media or [])
        )
        return [m.body for m in self.sms.sent[before:] if m.to == self.number]

    def last(self) -> str:
        m = self.sms.last_to(self.number)
        return m.body if m else ""

    def refer(self, name: str = "Tasha", referrer: str = "Ms. Johnson") -> list[str]:
        """Door 1: a case manager adds the family. Returns the hello text(s)."""
        from app.engine.onboarding import invite

        before = len(self.sms.sent)
        ctx = self.ctx()
        invite(self.db, ctx, normalize_phone(self.number), name, referrer, None, ctx.now)
        self.db.commit()
        return [m.body for m in self.sms.sent[before:] if m.to == self.number]

    def onboard(self, lang="1", programs="1 2", dates=("11/15", "12/1"), age="3", name="Tasha"):
        """Door 1 when a name is given, Door 2 otherwise; then option 1 for each program.

        Mirrors the old helper's signature so existing tests keep reading naturally.
        """
        if name:
            self.refer(name)
        else:
            self.send("hi")
        self.send("YES" if lang == "1" else "SÍ")
        picks = programs.split()
        dates = list(dates)
        replies: list[str] = []
        for i, pick in enumerate(picks):
            if pick == "0":
                continue
            if i == 0:
                self.send("1")  # menu: keep my benefits
            else:
                self.send("ADD")
            self.send(pick)
            replies = self.send(dates[i] if i < len(dates) else "SKIP")
            if any("youngest" in r or "hijo menor" in r for r in replies):
                replies = self.send(age)
        return replies
