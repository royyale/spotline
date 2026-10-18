"""Score the companion voice against VOICE.md on synthetic conversations. This is the training
loop: when a reply feels robotic, add the text here, run this, fix the prompt, run it again.

Runs each case through the real engine with the live voice (needs ANTHROPIC_API_KEY), then
checks hard rules in code and asks Claude one yes/no question per soft rule ("did it respond
to what the person said?"). Prints a table and a score. Never uses real family data.

Run: uv run python scripts/eval_voice.py            (all cases)
     uv run python scripts/eval_voice.py opening_   (cases whose id starts with that)
"""

import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from app.config import get_settings

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "voice_eval.json"
CONSENT = "Reply YES to start (or SÍ para español). Text STOP anytime to end."
BANNED = ("intake", "screening", "client", "eligible", "comply", "homeless", "unhoused")
GUILT = ("you haven't", "you didn't", "you need to", "you must", "you should have")

JUDGE = """You check one text-message reply from Spotline, an AI companion for Chicago families, \
against one rule. Answer only with ok true or false and a reason under 15 words.

Rules:
- responds_to_text: the reply clearly acknowledges or answers what the person just said before \
anything else. A canned line that ignores their words fails.
- no_guilt: nothing in the reply blames, scolds, or pressures the person.
- no_lecture: no advice they did not ask for, no moralizing.
- answers_or_hands_off: it either explains in plain words or says a real person will text back.
- person_offered_or_one_question: it offers a person, or asks at most one gentle question.
- short: under 300 characters and no filler."""


class Verdict(BaseModel):
    ok: bool
    reason: str


def hard_checks(expect: list[str], replies: list[str], case: dict) -> dict[str, bool]:
    joined = "\n".join(replies)
    low = joined.lower()
    out = {}
    if "keeps_consent" in expect:
        out["keeps_consent"] = CONSENT in joined or "Responde SÍ" in joined
    if "says_ai" in expect:
        out["says_ai"] = bool(re.search(r"\bAI\b|\bIA\b", joined))
    if "keeps_date" in expect:
        out["keeps_date"] = bool(re.search(r"\d{1,2}/\d{1,2}/\d{4}", joined))
    out["no_banned_words"] = not any(b in low for b in BANNED)
    out["no_guilt_phrases"] = not any(g in low for g in GUILT)
    out["one_question_per_msg"] = all(r.count("?") <= 1 for r in replies)
    out["one_emoji_per_msg"] = all(
        len(re.findall("[\U0001f300-\U0001faff☀-➿]", r)) <= 1 for r in replies
    )
    return out


def main() -> int:
    import logging

    logging.basicConfig(level=logging.WARNING, format="   ! %(message)s")
    logging.getLogger("app.engine.voice").setLevel(logging.INFO)  # show guard rejections
    s = get_settings()
    if not s.anthropic_api_key:
        print("ANTHROPIC_API_KEY not set")
        return 1
    import anthropic
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    from app.engine.voice import build_rewriter
    from app.hours.service import seed_sites
    from app.models import Base
    from app.opportunities.seeds import seed_listings
    from app.sms.fake import FakeSmsAdapter
    from tests.helpers import Phone

    # Throwaway in-memory DB with the demo seeds, so listings and sites exist.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    voice = build_rewriter(s)

    class ListeningPhone(Phone):
        def ctx(self):
            c = super().ctx()
            c.voice = voice
            return c

    prefix = sys.argv[1] if len(sys.argv) > 1 else ""
    cases = [c for c in json.loads(FIXTURE.read_text()) if c["id"].startswith(prefix)]
    client = anthropic.Anthropic(api_key=s.anthropic_api_key)
    total = passed = 0
    for i, case in enumerate(cases):
        with factory() as db:
            now = datetime.now(UTC)
            try:
                seed_listings(db, None, now)
                seed_sites(db, now)
                db.commit()
            except Exception:
                db.rollback()
            sms = FakeSmsAdapter()
            p = ListeningPhone(db, sms, number=f"+1312555{7100 + i:04d}")
            for line in case["setup"]:
                p.send(line)
            replies = p.send(case["text"])
        checks = hard_checks(case["expect"], replies, case)
        soft = [e for e in case["expect"] if e not in checks]
        for rule in soft:
            msg = (
                f"RULE: {rule}\n\nPERSON SAID: {case['text']}\n\nSPOTLINE REPLIED:\n"
                + "\n---\n".join(replies)
            )
            try:
                r = client.messages.parse(
                    model=s.intent_model,
                    max_tokens=600,
                    system=JUDGE,
                    messages=[{"role": "user", "content": msg}],
                    output_format=Verdict,
                )
                v = r.parsed_output
            except Exception as e:  # a judge hiccup is not a voice failure
                v = Verdict(ok=False, reason=f"judge error: {type(e).__name__}")
            checks[rule] = bool(v and v.ok)
            if v and not v.ok:
                checks[f"{rule}: {v.reason}"] = False
        ok = all(v for k, v in checks.items() if ":" not in k)
        total += 1
        passed += ok
        print(f"\n[{'PASS' if ok else 'FAIL'}] {case['id']}  <- {case['text']}")
        for rep in replies:
            print("   > " + rep.replace("\n", " / "))
        for k, v in checks.items():
            if not v:
                print(f"   x {k}")
    print(f"\n{passed}/{total} passed")
    return 0 if passed == total else 2


if __name__ == "__main__":
    raise SystemExit(main())
