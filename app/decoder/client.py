"""Decoder implementations.

- ClaudeNoticeDecoder: live vision call with structured output.
- FixtureNoticeDecoder: pre-recorded results keyed by image hash (tests, offline demo).
- FallbackNoticeDecoder: try live, fall back to fixtures. This is what the demo runs.
"""

import base64
import hashlib
import json
import logging
from pathlib import Path
from typing import Protocol

from app.decoder.schema import DecodedNotice

log = logging.getLogger(__name__)

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "notices"

SYSTEM_PROMPT = """You read photographed government benefit notices for a text-message service \
that helps families in Chicago keep their benefits. The family may be living in a shelter and \
may have a few seconds to read your reply on a phone.

Extract only what is printed on the notice. Rules:
- program: the benefit the notice is about. Use "unknown" if you cannot tell.
- notice_type: renewal (redetermination / recertification due), request_for_info (they must \
send documents or verification), approval, denial, termination (benefits ending or cancelled), \
appointment (interview or visit scheduled), or other.
- action_required: what the family must do, in {language_name}, at about a 5th-grade reading \
level, 1 to 2 short sentences, under 200 characters. Do not repeat the deadline here.
- deadline: only a date actually printed on the notice that the family must act by. Never \
guess or infer a date. If no date, use null.
- phone_to_call: a phone number printed on the notice for questions, or null.
- confidence: how sure you are about program and notice_type together, 0 to 1. Blurry, \
cropped, or partial notices must get lower confidence.
- language_of_notice: the language the notice is written in.
Never include a Social Security number, case number, or address in any field."""

LANGUAGE_NAMES = {"en": "plain English", "es": "plain Spanish"}


def image_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class NoticeDecoder(Protocol):
    name: str

    def decode(self, image: bytes, mime: str, lang: str) -> DecodedNotice | None:
        """Return a decoded notice, or None if this decoder can't handle it."""
        ...


class ClaudeNoticeDecoder:
    name = "claude"

    def __init__(self, api_key: str, model: str) -> None:
        import anthropic

        self._client = anthropic.Anthropic(api_key=api_key, timeout=60.0, max_retries=1)
        self._model = model

    def decode(self, image: bytes, mime: str, lang: str) -> DecodedNotice | None:
        import anthropic

        system = SYSTEM_PROMPT.format(language_name=LANGUAGE_NAMES.get(lang, "plain English"))
        try:
            response = self._client.messages.parse(
                model=self._model,
                max_tokens=2048,
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": mime,
                                    "data": base64.standard_b64encode(image).decode(),
                                },
                            },
                            {"type": "text", "text": "Read this notice and fill in the fields."},
                        ],
                    }
                ],
                output_format=DecodedNotice,
            )
        except anthropic.RateLimitError:
            log.warning("decoder rate limited")
            return None
        except anthropic.APIStatusError as e:
            log.warning("decoder API error %s: %s", e.status_code, e.message)
            return None
        except Exception as e:  # connection, timeout, or a reply we couldn't parse: fixtures
            log.warning("decoder failed: %s", type(e).__name__)
            return None
        if response.stop_reason == "refusal" or response.parsed_output is None:
            log.warning("decoder returned no parse (stop_reason=%s)", response.stop_reason)
            return None
        return response.parsed_output


class FixtureNoticeDecoder:
    """Pre-recorded results. tests/fixtures/notices/fixtures.json maps sha256 -> {lang: notice}."""

    name = "fixture"

    def __init__(self, fixtures_path: Path | None = None) -> None:
        path = fixtures_path or FIXTURES_DIR / "fixtures.json"
        self._fixtures: dict = json.loads(path.read_text()) if path.exists() else {}

    def decode(self, image: bytes, mime: str, lang: str) -> DecodedNotice | None:
        entry = self._fixtures.get(image_hash(image))
        if not entry:
            return None
        data = entry.get(lang) or entry.get("en")
        return DecodedNotice.model_validate(data) if data else None


class FallbackNoticeDecoder:
    name = "fallback"

    def __init__(self, decoders: list[NoticeDecoder]) -> None:
        self._decoders = decoders
        self.last_used: str | None = None

    def decode(self, image: bytes, mime: str, lang: str) -> DecodedNotice | None:
        for d in self._decoders:
            result = d.decode(image, mime, lang)
            if result is not None:
                self.last_used = d.name
                return result
        self.last_used = None
        return None


def build_decoder(settings) -> NoticeDecoder:
    chain: list[NoticeDecoder] = []
    if settings.anthropic_api_key:
        chain.append(ClaudeNoticeDecoder(settings.anthropic_api_key, settings.decoder_model))
    else:
        log.warning("ANTHROPIC_API_KEY not set; notice decoder will use fixtures only")
    chain.append(FixtureNoticeDecoder())
    return FallbackNoticeDecoder(chain)
