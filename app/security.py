"""Phone encryption, lookup hashing, normalization, and log redaction.

Rules (CLAUDE.md #3, #4): never store SSNs or addresses; encrypt phone numbers at rest;
store an HMAC hash for lookup; log message bodies redacted.
"""

import base64
import hashlib
import hmac
import logging
import re
from functools import lru_cache

from cryptography.fernet import Fernet

from app.config import get_settings

log = logging.getLogger(__name__)


class PhoneCrypto:
    def __init__(self, key: str, pepper: str) -> None:
        self._fernet = Fernet(key.encode() if isinstance(key, str) else key)
        self._pepper = pepper.encode()

    def encrypt(self, phone_e164: str) -> str:
        return self._fernet.encrypt(phone_e164.encode()).decode()

    def decrypt(self, token: str) -> str:
        return self._fernet.decrypt(token.encode()).decode()

    def hash(self, phone_e164: str) -> str:
        return hmac.new(self._pepper, phone_e164.encode(), hashlib.sha256).hexdigest()


@lru_cache
def get_crypto() -> PhoneCrypto:
    s = get_settings()
    key = s.phone_encryption_key
    if not key:
        if s.app_env == "prod":
            raise RuntimeError("PHONE_ENCRYPTION_KEY is required in prod")
        # Dev/test only: derive a stable key from the pepper so local DBs survive restarts.
        log.warning("PHONE_ENCRYPTION_KEY not set; deriving a dev-only key from the pepper")
        digest = hashlib.sha256(f"spotline-dev-key:{s.phone_hash_pepper}".encode()).digest()
        key = base64.urlsafe_b64encode(digest).decode()
    return PhoneCrypto(key, s.phone_hash_pepper)


_NON_DIGIT = re.compile(r"\D")


def normalize_phone(raw: str, default_country: str = "1") -> str:
    """Return E.164 for US-style input. Raises ValueError if it can't be made sense of."""
    digits = _NON_DIGIT.sub("", raw or "")
    if raw.strip().startswith("+") and 8 <= len(digits) <= 15:
        return "+" + digits
    if len(digits) == 10:
        return f"+{default_country}{digits}"
    if len(digits) == 11 and digits.startswith(default_country):
        return "+" + digits
    raise ValueError("phone number not recognized")


# Redaction: long digit runs (phones, case numbers), SSN-shaped strings, emails.
_SSN = re.compile(r"\b\d{3}[- ]?\d{2}[- ]?\d{4}\b")
_LONG_DIGITS = re.compile(r"(?:\+?\d[\d\-\s().]{6,}\d)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def redact(body: str | None) -> str:
    if not body:
        return ""
    out = _SSN.sub("[REDACTED-ID]", body)
    out = _LONG_DIGITS.sub("[REDACTED-NUM]", out)
    out = _EMAIL.sub("[REDACTED-EMAIL]", out)
    return out
