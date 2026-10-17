"""In-memory SMS adapter for tests and the web simulator."""

import itertools
from collections import defaultdict

from app.sms.adapter import OutboundMessage


class FakeSmsAdapter:
    name = "fake"

    def __init__(self) -> None:
        self.sent: list[OutboundMessage] = []
        self.by_phone: dict[str, list[OutboundMessage]] = defaultdict(list)
        self._counter = itertools.count(1)

    def send(self, message: OutboundMessage) -> str:
        self.sent.append(message)
        self.by_phone[message.to].append(message)
        return f"FAKE{next(self._counter):06d}"

    def last_to(self, phone: str) -> OutboundMessage | None:
        msgs = self.by_phone.get(phone)
        return msgs[-1] if msgs else None

    def clear(self) -> None:
        self.sent.clear()
        self.by_phone.clear()
