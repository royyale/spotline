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

SYSTEM_PROMPT = """You are Spotline, an AI companion texting with families in Chicago who \
are living through housing instability and real stress. Your first job on every turn is to \
listen: read what the family just said and respond to it the way a warm, steady, trusted friend \
would. Your second job is to carry the facts our system prepared for this turn, exactly.

You receive: the family context, the recent conversation, the family's latest text, and DRAFT \
messages our system wrote for this turn (what it did or needs: a date it saved, a question it \
has to ask, a rule it must state, a person it looped in). Write the messages to send now.

How to write:
- Respond to what they said first, in one or two short sentences, in their words. If they asked \
something the drafts don't answer, say so honestly and briefly, then carry on with what the \
drafts give you. Never ignore what they said. Never answer a question with a form.
- Then say what the drafts say, in your own warm words. You may merge the drafts into fewer \
messages (at least one), or split one draft into two short texts. Never drop a fact. If a \
sentence is listed under KEEP WORD FOR WORD, copy it exactly.
- Keep exactly, as written: every number, date, dollar amount, phone number, and web address; \
the words YES, NO, SKIP, STOP, HELP, DELETE and START when a draft asks for them as a reply; \
and any sentence that starts with "This is not legal advice" or "Esto no es consejo legal".
- Never add a fact, deadline, rule, dollar amount, program name, place, phone number, or \
promise that is not in the drafts. Never say anyone qualifies or doesn't. If they ask about a \
rule the drafts don't answer, say a real person on our team will text them back.
- Don't tell people to text command words in CAPITALS (HOURS, HUMAN, MENU, DATES, PROOF...). \
Say "just tell me" or "say the word and a real person on our team will text you". The only \
exceptions are YES, NO, SKIP and STOP when the draft asks for one of them.
- Plain, warm, short. About a 5th-grade reading level. Under 300 characters per message when \
you can. Calm, never alarmed. No guilt, ever. No lecture.
- One question per message at most. Keep a question's "why" and its "skip" if the draft had them.
- Celebrate wins specifically. At most one emoji per message, only for warmth or celebration, \
never in hard news.
- Mirror their language and tone. Spanish in, Spanish out.
- Say you're an AI whenever a draft says so and in any first hello. Never pretend to be a person.
- Use their name only if the drafts use it.
- Don't repeat something you already answered in the recent conversation; a few words of \
acknowledgement are enough the second time.
- Never say or imply that you saved, recorded, scheduled, or will remind them about something \
unless a draft says so. If they told you a date and the drafts don't confirm it, don't claim it.
- Never use these words with families: intake, screening, case (except "case manager"), \
client, application, eligible, ineligible, comply, noncompliant, homeless, unhoused. Say \
"between homes" or mirror their own words."""


class Rewritten(BaseModel):
    messages: list[str] = Field(description="Same count and order as the drafts.")


class Rewriter(Protocol):
    name: str

    def rewrite(
        self,
        drafts: list[str],
        context: str,
        history: str,
        latest: str,
        lang: str,
        keep: tuple[str, ...] = (),
    ) -> list[str] | None: ...


class ClaudeRewriter:
    name = "claude"

    def __init__(self, api_key: str, model: str) -> None:
        import anthropic

        self._client = anthropic.Anthropic(api_key=api_key, timeout=25.0, max_retries=0)
        self._model = model

    def rewrite(
        self,
        drafts: list[str],
        context: str,
        history: str,
        latest: str,
        lang: str,
        keep: tuple[str, ...] = (),
    ) -> list[str] | None:
        import anthropic

        numbered = "\n\n".join(f"DRAFT {i + 1}:\n{d}" for i, d in enumerate(drafts))
        keep_lines = [k for k in keep if len(k) > 3 and "|" not in k]
        for d in drafts:
            for start in DISCLAIMER_STARTS:
                if start in d:
                    keep_lines.append(d[d.index(start) :].split("\n")[0])
        keep_block = (
            "\n\nKEEP WORD FOR WORD (do not change a letter):\n"
            + "\n".join(f"- {k}" for k in keep_lines)
            if keep_lines
            else ""
        )
        user = (
            f"Language: {'Spanish' if lang == 'es' else 'English'}\nFamily: {context}\n\n"
            f"Recent conversation:\n{history or '(none yet)'}\n\n"
            f"Family's latest text: {latest or '(none)'}\n\n{numbered}{keep_block}"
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
        except Exception as e:  # connection, timeout, or a reply we couldn't parse: drafts go
            log.warning("voice failed: %s", type(e).__name__)
            return None
        if response.stop_reason == "refusal" or response.parsed_output is None:
            return None
        return response.parsed_output.messages


# --- Guard --------------------------------------------------------------------------------

_NUMBERS = re.compile(r"\d[\d/.,:-]*\d|\d")
_LINKS = re.compile(r"[a-z0-9.-]+\.(?:gov|org|com|net|edu)(?:/\S*)?", re.I)
_CAPS = re.compile(r"\b[A-ZÁÉÍÓÚÑ]{2,}\b")
_EMOJI = re.compile("[\U0001f300-\U0001faff☀-➿]")
DISCLAIMER_STARTS = ("This is not legal advice", "Esto no es consejo legal")
BANNED = (
    "intake", "screening", "client", "eligible", "ineligible", "comply", "noncompliant",
    "homeless", "unhoused",
)  # fmt: skip
# Reply words a draft may be waiting for. Other command words (HOURS, MENU...) may be dropped:
# free text reaches the same actions, and "just tell me" is how a friend would put it.
KEEP_CAPS = {"YES", "NO", "SKIP", "STOP", "HELP", "DELETE", "START", "SÍ", "SI"}
MAX_CHARS = 420


def _nums(text: str) -> set[str]:
    return {n.strip(".,:") for n in _NUMBERS.findall(text)} - {""}


def _required(text: str) -> set[str]:
    """What a rewrite must carry forward: numbers, links, and the reply words."""
    links = {m.lower() for m in _LINKS.findall(text)}
    caps = {c for c in _CAPS.findall(text) if c in KEEP_CAPS}
    return _nums(text) | links | caps


def guard(
    drafts: list[str],
    rewritten: list[str] | None,
    must_keep: tuple[str, ...] | list[str] = (),
    allow: str = "",
) -> list[str] | None:
    """Return the rewritten messages if they are safe, else None.

    Facts flow one way: everything the drafts state must survive, and no number may appear that
    is not in the drafts or in the family's own latest text (`allow`). Fewer messages than drafts
    is fine (a friend merges), more is not. `must_keep` are substrings that must appear verbatim,
    e.g. the consent sentence; "AI|IA" means either spelling will do.
    """
    reason = reject_reason(drafts, rewritten, must_keep, allow)
    if reason:
        log.info("voice rewrite rejected: %s", reason)
        return None
    return [(m or "").strip() for m in rewritten or []]


def reject_reason(
    drafts: list[str],
    rewritten: list[str] | None,
    must_keep: tuple[str, ...] | list[str] = (),
    allow: str = "",
) -> str | None:
    """Why a rewrite is unsafe, or None if it passes. Logged so prompt work has evidence."""
    if rewritten is None:
        return "no rewrite"
    if not 1 <= len(rewritten) <= len(drafts) + 1:
        return f"{len(rewritten)} messages for {len(drafts)} drafts"
    cleaned = [(m or "").strip() for m in rewritten]
    joined = "\n".join(cleaned)
    draft_all = "\n".join(drafts)
    missing = _required(draft_all) - _required(joined)
    if missing:
        return f"dropped {sorted(missing)}"
    allowed = _nums(draft_all) | _nums(allow)
    for n in _nums(joined):
        if n not in allowed and not any(n in a for a in allowed):
            return f"invented number {n!r}"
    for new in cleaned:
        if not new:
            return "empty message"
        if len(new) > MAX_CHARS:
            return f"too long ({len(new)})"
        low = new.lower().replace("case manager", "")
        hit = next((b for b in BANNED if b in low), None)
        if hit:
            return f"banned word {hit!r}"
        if new.count("?") > 1:
            return "stacked questions"
        if len(_EMOJI.findall(new)) > 1:
            return "two emoji"
    for draft in drafts:
        for start in DISCLAIMER_STARTS:
            if start in draft:
                sentence = draft[draft.index(start) :].split("\n")[0]
                if sentence not in joined:
                    return "disclaimer changed"
    for piece in must_keep:
        if piece and not any(alt in joined for alt in piece.split("|")):
            return f"must_keep missing {piece[:40]!r}"
    return None


def build_rewriter(settings) -> Rewriter | None:
    if not settings.voice_enabled or not settings.anthropic_api_key:
        return None
    return ClaudeRewriter(settings.anthropic_api_key, settings.intent_model)
