"""Everything a handler needs, passed explicitly so tests and the simulator can inject."""

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.orm import Session

from app.clock import CHICAGO
from app.config import Settings
from app.models import Direction, Message, User
from app.rules.loader import Rules
from app.security import get_crypto, redact
from app.sms.adapter import OutboundMessage, SmsAdapter


@dataclass
class EngineContext:
    db: Session
    sms: SmsAdapter
    now: datetime
    settings: Settings
    rules: Rules
    # Optional collaborators, wired in later steps (notice decoder, hours ledger).
    extras: dict = field(default_factory=dict)

    @property
    def today(self):
        return self.now.astimezone(CHICAGO).date()

    def disclaimer(self, lang: str) -> str:
        tmpl = getattr(self.rules.general.disclaimer, lang, self.rules.general.disclaimer.en)
        return tmpl.format(
            navigator_name=self.settings.navigator_name,
            navigator_phone=self.settings.navigator_phone,
        )

    def send(self, user: User, body: str | list[str], media_urls: list[str] | None = None) -> None:
        bodies = body if isinstance(body, list) else [body]
        phone = get_crypto().decrypt(user.phone_encrypted)
        for b in bodies:
            sid = self.sms.send(OutboundMessage(to=phone, body=b, media_urls=media_urls or []))
            self.db.add(
                Message(
                    user_id=user.id,
                    direction=Direction.outbound,
                    body_redacted=redact(b),
                    provider_sid=sid,
                    created_at=self.now,
                )
            )

    def log_inbound(self, user: User, body: str, media_ref: str | None, sid: str | None) -> None:
        self.db.add(
            Message(
                user_id=user.id,
                direction=Direction.inbound,
                body_redacted=redact(body),
                media_ref=media_ref,
                provider_sid=sid,
                created_at=self.now,
            )
        )
