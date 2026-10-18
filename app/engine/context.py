"""Everything a handler needs, passed explicitly so tests and the simulator can inject."""

import logging
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.orm import Session

from app.clock import CHICAGO
from app.config import Settings
from app.models import Direction, Message, User
from app.rules.loader import Rules
from app.security import get_crypto, redact
from app.sms.adapter import OutboundMessage, SmsAdapter

log = logging.getLogger(__name__)


@dataclass
class Pending:
    user: User
    body: str
    media_urls: list[str]
    verbatim: bool
    must_keep: tuple[str, ...] = ()  # substrings the rewrite must carry verbatim (consent line)


@dataclass
class EngineContext:
    db: Session
    sms: SmsAdapter
    now: datetime
    settings: Settings
    rules: Rules
    # Optional collaborators, wired in later steps (notice decoder, hours ledger).
    extras: dict = field(default_factory=dict)
    # Companion voice: when set, sends are buffered per turn and rewritten together (see flush).
    voice: object | None = None
    outbox: list[Pending] = field(default_factory=list)
    latest_inbound: str = ""

    @property
    def today(self):
        return self.now.astimezone(CHICAGO).date()

    def disclaimer(self, lang: str) -> str:
        tmpl = getattr(self.rules.general.disclaimer, lang, self.rules.general.disclaimer.en)
        return tmpl.format(
            navigator_name=self.settings.navigator_name,
            navigator_phone=self.settings.navigator_phone,
        )

    def send(
        self,
        user: User,
        body: str | list[str],
        media_urls: list[str] | None = None,
        verbatim: bool = False,
        must_keep: tuple[str, ...] | list[str] = (),
    ) -> None:
        """Queue (voice on) or send (voice off). verbatim=True protects legal/crisis wording;
        must_keep lets the voice speak while a sentence (consent wording) survives as written."""
        bodies = body if isinstance(body, list) else [body]
        for b in bodies:
            if self.voice is not None:
                self.outbox.append(Pending(user, b, media_urls or [], verbatim, tuple(must_keep)))
            else:
                self._deliver(user, b, media_urls or [])

    def _deliver(self, user: User, body: str, media_urls: list[str]) -> None:
        phone = get_crypto().decrypt(user.phone_encrypted)
        sid = self.sms.send(OutboundMessage(to=phone, body=body, media_urls=media_urls))
        self.db.add(
            Message(
                user_id=user.id,
                direction=Direction.outbound,
                body_redacted=redact(body),
                provider_sid=sid,
                created_at=self.now,
            )
        )

    def flush(self) -> None:
        """Send everything queued this turn, rewriting runs of non-verbatim messages per user."""
        if not self.outbox:
            return
        from app.engine.voice import guard

        pending, self.outbox = self.outbox, []
        i = 0
        while i < len(pending):
            item = pending[i]
            if item.verbatim or self.voice is None:
                self._deliver(item.user, item.body, item.media_urls)
                i += 1
                continue
            run = [item]
            j = i + 1
            while j < len(pending) and not pending[j].verbatim and pending[j].user is item.user:
                run.append(pending[j])
                j += 1
            drafts = [r.body for r in run]
            must_keep = tuple(piece for r in run for piece in r.must_keep)
            rewritten = None
            try:
                rewritten = guard(
                    drafts,
                    self.voice.rewrite(
                        drafts,
                        self._summary(item.user),
                        self._history(item.user),
                        self.latest_inbound,
                        item.user.language.value,
                        keep=must_keep,
                    ),
                    must_keep=must_keep,
                    # Numbers the family said or that sit on their profile are not inventions.
                    allow=self.latest_inbound + "\n" + self._summary(item.user),
                )
            except Exception:  # the voice must never break a turn
                log.exception("voice rewrite failed; sending drafts")
            if rewritten is None:
                for r in run:
                    self._deliver(r.user, r.body, r.media_urls)
            else:
                # The voice may merge drafts or split one in two; media rides with the first
                # message it can, and never gets lost.
                media = [list(r.media_urls) for r in run]
                while len(media) > len(rewritten):
                    media[-2].extend(media.pop())
                while len(media) < len(rewritten):
                    media.append([])
                for b, m in zip(rewritten, media, strict=True):
                    self._deliver(item.user, b, m)
            i = j

    def _summary(self, user: User) -> str:
        from app.engine.summary import family_summary

        try:
            return family_summary(self, user)
        except Exception:
            return ""

    def _history(self, user: User, limit: int = 8) -> str:
        from sqlalchemy import select

        rows = list(
            self.db.scalars(
                select(Message)
                .where(Message.user_id == user.id)
                .order_by(Message.created_at.desc())
                .limit(limit)
            )
        )
        lines = []
        for m in reversed(rows):
            who = "Family" if m.direction is Direction.inbound else "Spotline"
            if m.body_redacted:
                lines.append(f"{who}: {m.body_redacted[:300]}")
        return "\n".join(lines)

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
