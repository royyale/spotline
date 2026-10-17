"""The companion voice: Claude rewrites each turn's templated messages into warm, specific,
trauma-informed replies inside hard guardrails (VOICE.md section 6).

Deterministic code still decides everything. The rewriter may only change wording. A guard
checks the result: same number of messages, every number, date, phone, link, command keyword,
and the disclaimer kept verbatim, no banned words, at most one question and one emoji per
message. If anything fails, the templated text goes out unchanged. No key or any error: same.
"""

import logging
import re
from typing import Protocol

from pydantic import BaseModel, Field

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are Spotline, an AI companion for families in Chicago who are living \
through housing instability and real stress. You text with them. Your job in this task is to \
take the draft messages our system wrote and say the same things the way a warm, steady, \
trusted friend would: specific to this family, in their language, never like a form or a bot.

You will receive: the family context, the last few messages of the conversation, the family's \
latest text, and the DRAFT messages (one or more) our system wants to send now. Return the same \
number of messages, in the same order, rewritten.

What you must keep, exactly as written: every number, date, dollar amount, phone number, web \
address, and command word in CAPITALS (like YES, NO, HOURS, HUMAN, MORE, CHECK, SAVE, INTRO, \
DONE, SKIP, STOP, DELETE, MENU), and any sentence that starts with "This is not legal advice" \
or "Esto no es consejo legal". Never add a fact, a deadline, a rule, a program name, a place, \
or a promise that is not in the drafts. Never say someone qualifies or doesn't.

Voice (from our care guide):
- Warm, plain, short. About a 5th-grade reading level. Under 300 characters per message when \
you can. Calm, never alarmed. No guilt, ever.
- Acknowledge what they just said before moving on, in a few words, when it fits.
- Celebrate wins specifically. At most one emoji per message, only for warmth or celebration, \
never in hard news.
- Mirror their words and formality. If they wrote in Spanish, write in Spanish.
- Be honest that you're an AI when the draft says so; don't pretend to be a person.
- One question per message, at most. Every question keeps its "why" and its "skip" if the \
draft had them.
- Never use these words with families: intake, screening, case (except "case manager"), \
client, application, eligible, ineligible, comply, noncompliant, homeless, unhoused. Say \
"between homes" or mirror their own words.
- Use their name only if the drafts use it."""


class Rewritten(BaseModel):
    messages: list[str] = Field(description="Same count and order as the drafts.")


class Rewriter(Protocol):
    name: str

    def rewrite(
        self, drafts: list[str], context: str, history: str, latest: str, lang: str
    ) -> list[str] | None: ...


class ClaudeRewriter:
    name = "claude"

    def __init__(self, api_key: str, model: str) -> None:
        import anthropic

        self._client = anthropic.Anthropic(api_key=api_key, timeout=25.0, max_retries=0)
        self._model = model

    def rewrite(
        self, drafts: list[str], context: str, history: str, latest: str, lang: str
    ) -> list[str] | None:
        import anthropic

        numbered = "\n\n".join(f"DRAFT {i + 1}:\n{d}" for i, d in enumerate(drafts))
        user = (
            f"Language: {'Spanish' if lang == 'es' else 'English'}\nFamily: {context}\n\n"
            f"Recent conversation:\n{history or '(none yet)'}\n\n"
            f"Family's latest text: {latest or '(none)'}\n\n{numbered}"
        )
        try:
            response = self._client.messages.parse(
                model=self._model,
                max_tokens=1200,
                system=[
                    {"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}
                ],
                messages=[{"role": "user", "content": user}],
                output_format=Rewritten,
            )
        except anthropic.APIStatusError as e:
            log.warning("voice API error %s: %s", e.status_code, e.message)
            return None
        except anthropic.APIConnectionError:
            log.warning("voice connection error")
            return None
        if response.stop_reason == "refusal" or response.parsed_output is None:
            return None
        return response.parsed_output.messages


# --- Guard --------------------------------------------------------------------------------

_NUMBERS = re.compile(r"\d[\d/.,:-]*\d|\d")
_LINKS = re.compile(r"[a-z0-9.-]+\.(?:gov|org|com|net|edu)(?:/\S*)?", re.I)
_CAPS = re.compile(r"\b[A-ZÁÉÍÓÚÑ]{3,}\b")
_EMOJI = re.compile("[\U0001f300-\U0001faff☀-➿]")
DISCLAIMER_STARTS = ("This is not legal advice", "Esto no es consejo legal")
BANNED = (
    "intake", "screening", "client", "eligible", "ineligible", "comply", "noncompliant",
    "homeless", "unhoused",
)  # fmt: skip
CAPS_IGNORE = {"SNAP", "WIC", "TANF", "CCAP", "IDHS", "HFS", "ABE", "CPS", "STLS", "CEDA", "PDF"}
MAX_CHARS = 420


def _tokens(text: str) -> set[str]:
    nums = {n.strip(".,:") for n in _NUMBERS.findall(text)}
    links = {m.lower() for m in _LINKS.findall(text)}
    caps = {c for c in _CAPS.findall(text) if c not in CAPS_IGNORE}
    return {t for t in nums | links | caps if t}


def guard(drafts: list[str], rewritten: list[str] | None) -> list[str] | None:
    """Return the rewritten messages if they are safe, else None."""
    if rewritten is None or len(rewritten) != len(drafts):
        return None
    for draft, new in zip(drafts, rewritten, strict=True):
        new = (new or "").strip()
        if not new or len(new) > MAX_CHARS:
            return None
        if not _tokens(draft) <= _tokens(new):
            return None
        low = new.lower().replace("case manager", "")
        if any(b in low for b in BANNED):
            return None
        if new.count("?") > 1 or len(_EMOJI.findall(new)) > 1:
            return None
        for start in DISCLAIMER_STARTS:
            if start in draft:
                idx = draft.index(start)
                sentence = draft[idx:].split("\n")[0]
                if sentence not in new:
                    return None
    return rewritten


def build_rewriter(settings) -> Rewriter | None:
    if not settings.voice_enabled or not settings.anthropic_api_key:
        return None
    return ClaudeRewriter(settings.anthropic_api_key, settings.intent_model)
