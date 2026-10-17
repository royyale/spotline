"""Twilio adapter. Kept behind the SmsAdapter interface; unused until the number is registered."""

from twilio.request_validator import RequestValidator
from twilio.rest import Client

from app.config import Settings
from app.sms.adapter import OutboundMessage


class TwilioSmsAdapter:
    name = "twilio"

    def __init__(self, settings: Settings) -> None:
        if not (settings.twilio_account_sid and settings.twilio_auth_token):
            raise RuntimeError("Twilio credentials missing")
        self._client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        self._from = settings.twilio_from_number
        self._validator = RequestValidator(settings.twilio_auth_token)

    def send(self, message: OutboundMessage) -> str:
        kwargs = {"to": message.to, "from_": self._from, "body": message.body}
        if message.media_urls:
            kwargs["media_url"] = message.media_urls
        return self._client.messages.create(**kwargs).sid

    def validate_signature(self, url: str, params: dict, signature: str) -> bool:
        return self._validator.validate(url, params, signature)
