"""The companion voice: guardrails on rewrites, outbox ordering, companion replies."""

from datetime import datetime

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.voice import guard
from app.hours.service import seed_sites
from app.models import Handoff, Org, OrgType
from app.opportunities.seeds import seed_listings
from tests.helpers import Phone

DISC = "This is not legal advice. Text HELP or call Bryson at 312-555-0100."


def test_guard_keeps_facts_and_rejects_drift():
    draft = (
        f"Done: your SNAP renewal is 11/15/2026. I'll text you 30, 14, 7 and 2 days before. {DISC}"
    )
    ok = (
        "Got it, I've got your SNAP renewal down for 11/15/2026 and I'll check in 30, 14, 7 "
        f"and 2 days before. 🎉 {DISC}"
    )
    assert guard([draft], [ok]) == [ok]
    # dropped a number
    assert guard([draft], [f"Got it, SNAP is 11/15/2026. I'll text you before. {DISC}"]) is None
    # changed a date
    assert guard([draft], [ok.replace("11/15/2026", "11/16/2026")]) is None
    # lost the disclaimer
    assert guard([draft], [ok.replace(DISC, "Not legal advice.")]) is None
    # banned word, stacked questions, two emoji, wrong count, too long
    assert guard([draft], [ok + " You're eligible."]) is None
    assert guard([draft], [ok + " Ok? Ready?"]) is None
    assert guard([draft], [ok + " 🎉"]) is None
    assert guard([draft, draft], [ok]) is None
    assert guard([draft], [ok + " x" * 300]) is None


def test_guard_keeps_command_words_and_links():
    draft = "Reply YES for how to start, or NO to skip. More at abe.illinois.gov."
    assert guard(
        [draft], ["Want it? Reply YES for how to start, or NO to skip. More at abe.illinois.gov."]
    )
    assert guard([draft], ["Want it? Reply yes to start. More at abe.illinois.gov."]) is None
    assert guard([draft], ["Reply YES for how to start, or NO to skip."]) is None


class _Voice:
    """A fake rewriter that prefixes a word, to prove the outbox path and ordering."""

    name = "fake"
    calls: list[list[str]] = []

    def rewrite(self, drafts, context, history, latest, lang):
        self.calls.append(list(drafts))
        return ["Sure. " + d for d in drafts]


def test_outbox_rewrites_runs_in_order_and_leaves_verbatim_alone(db, sms):
    p = Phone(db, sms)
    voice = _Voice()
    _Voice.calls = []
    base_ctx = p.ctx

    def ctx_with_voice():
        c = base_ctx()
        c.voice = voice
        return c

    p.ctx = ctx_with_voice
    hello = p.refer("Tasha")[0]
    assert hello.startswith("Hi Tasha!")  # consent wording is verbatim: not rewritten
    r = p.send("YES")
    assert r[0].startswith("Sure. You're in")
    p.send("1")
    r = p.send("SNAP, it renews 11/15")
    assert r[0].startswith("Sure. Done") and "11/15/2026" in r[0]
    assert r[1].startswith("Sure. Mind telling me")
    assert _Voice.calls[-1] == [x[6:] for x in r]  # both messages rewritten as one batch, in order
    r = p.send("STOP")
    assert r[0].startswith("You're unsubscribed")  # carrier keyword stays verbatim


def test_companion_answers_real_questions_and_loops_in_a_person(db, sms):
    now = datetime(2026, 10, 1, tzinfo=CHICAGO)
    org = Org(name="Demo Shelter", type=OrgType.shelter, created_at=now)
    db.add(org)
    db.flush()
    seed_sites(db, now)
    seed_listings(db, org.id, now)
    db.commit()
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    sms.clear()
    r = p.send("I'm so stressed about all of this")
    assert "not doing it alone" in r[0]
    assert not any(h.reason.startswith("Needs a person") for h in db.scalars(select(Handoff)))
    r = p.send("my landlord says I have 3 days to leave what do I do")
    assert "Eviction Help Illinois" in r[0] and "I'm an AI" in r[0]
    assert any(h.reason.startswith("Needs a person") for h in db.scalars(select(Handoff)))
    r = p.send("can I get a free bus pass")
    assert "rather not guess" in r[0]
