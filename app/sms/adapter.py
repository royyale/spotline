"""SMS adapter interface. The engine never talks to Twilio directly."""

from typing import Protocol

from pydantic import BaseModel, Field


class OutboundMessage(BaseModel):
    to: str  # E.164
    body: str
    media_urls: list[str] = Field(default_factory=list)


class InboundMessage(BaseModel):
    from_phone: str  # E.164
    body: str = ""
    media_urls: list[str] = Field(default_factory=list)
    provider_sid: str | None = None


class SmsAdapter(Protocol):
    name: str

    def send(self, message: OutboundMessage) -> str:
        """Send and return the provider message id."""
        ...
