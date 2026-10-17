from functools import lru_cache

from app.config import get_settings
from app.sms.adapter import InboundMessage, OutboundMessage, SmsAdapter
from app.sms.fake import FakeSmsAdapter

__all__ = ["InboundMessage", "OutboundMessage", "SmsAdapter", "FakeSmsAdapter", "get_sms_adapter"]


@lru_cache
def get_sms_adapter() -> SmsAdapter:
    s = get_settings()
    if s.sms_adapter == "twilio":
        from app.sms.twilio_adapter import TwilioSmsAdapter

        return TwilioSmsAdapter(s)
    return FakeSmsAdapter()
