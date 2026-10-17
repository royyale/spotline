"""Prove the real SMS path works. Run after filling the Twilio values in .env.

  uv run python scripts/check_twilio.py +1YOURCELL

Sends one text from your Twilio number to the number given (on a trial account it must be a
verified number) and prints what to paste into the Twilio console as the inbound webhook.
"""

import sys

from app.config import get_settings
from app.sms.adapter import OutboundMessage


def main() -> int:
    s = get_settings()
    missing = [
        k
        for k, v in {
            "TWILIO_ACCOUNT_SID": s.twilio_account_sid,
            "TWILIO_AUTH_TOKEN": s.twilio_auth_token,
            "TWILIO_FROM_NUMBER": s.twilio_from_number,
        }.items()
        if not v
    ]
    if missing:
        print("missing in .env:", ", ".join(missing))
        return 1
    if s.sms_adapter != "twilio":
        print("set SMS_ADAPTER=twilio in .env (it is", s.sms_adapter + ")")
        return 1
    if len(sys.argv) < 2:
        print("usage: uv run python scripts/check_twilio.py +1YOURCELL")
        return 1
    from app.sms.twilio_adapter import TwilioSmsAdapter

    adapter = TwilioSmsAdapter(s)
    sid = adapter.send(
        OutboundMessage(
            to=sys.argv[1],
            body="Spotline test: if you can read this, the real SMS path works. Reply STOP to end.",
        )
    )
    print("sent, message sid:", sid)
    print()
    print("Next: expose the app (uv run uvicorn app.main:app --port 8000, then `ngrok http 8000`)")
    print("and in the Twilio console set the number's 'A message comes in' webhook to")
    print("  https://<your-ngrok-host>/sms/inbound   (HTTP POST)")
    print("Then text HI to", s.twilio_from_number, "from your phone.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
