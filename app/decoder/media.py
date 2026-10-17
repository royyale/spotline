"""Fetch an inbound image. Supports file:// (simulator, tests) and https (Twilio media)."""

from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.config import Settings

MIME_BY_EXT = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
MAX_BYTES = 10 * 1024 * 1024


def fetch_media(url: str, settings: Settings) -> tuple[bytes, str]:
    parsed = urlparse(url)
    if parsed.scheme == "file":
        path = Path(parsed.path)
        return path.read_bytes(), MIME_BY_EXT.get(path.suffix.lower(), "image/jpeg")
    auth = None
    if settings.twilio_account_sid and settings.twilio_auth_token:
        auth = (settings.twilio_account_sid, settings.twilio_auth_token)
    with httpx.Client(follow_redirects=True, timeout=30.0, auth=auth) as client:
        r = client.get(url)
        r.raise_for_status()
        if len(r.content) > MAX_BYTES:
            raise ValueError("image too large")
        mime = r.headers.get("content-type", "image/jpeg").split(";")[0].strip()
        return r.content, mime
