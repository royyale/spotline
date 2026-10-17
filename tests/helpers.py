"""Shared test helpers: a tiny harness that drives the engine like a phone would."""

from datetime import UTC, datetime

from app.clock import CHICAGO
from app.config import get_settings
from app.engine.context import EngineContext
from app.engine.router import handle_inbound
from app.rules import get_rules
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

    def onboard(self, lang="1", programs="1 2", dates=("11/15", "12/1"), age="3", name="Tasha"):
        self.send("hi")
        self.send(lang)
        self.send("YES")
        self.send(name)
        self.send(programs)
        for d in dates:
            self.send(d)
        return self.send(age)
