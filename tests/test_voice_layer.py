"""The companion voice: guardrails on rewrites, outbox ordering, companion replies, listening."""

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
    # banned word, stacked questions, two emoji, more messages than drafts, too long
    assert guard([draft], [ok + " You're eligible."]) is None
    assert guard([draft], [ok + " Ok? Ready?"]) is None
    assert guard([draft], [ok + " 🎉"]) is None
    assert guard([draft], [ok, ok, ok]) is None  # one draft may become two texts, never three
    assert guard([draft], [ok + " x" * 300]) is None
    # an invented number or date is the one thing a friend may never do
    assert guard([draft], [ok + " Call 311 if stuck."]) is None
    assert guard([draft], [ok.replace("11/15/2026", "11/15/2026 (Nov 15)")]) == [
        ok.replace("11/15/2026", "11/15/2026 (Nov 15)")
    ]  # a number that is part of a kept date is fine
    # a number the family themselves just said may be echoed
    assert guard([draft], ["Your son being 8 matters here. " + ok], allow="he is 8") is not None
    assert guard([draft], ["Your son being 8 matters here. " + ok]) is None


def test_guard_lets_the_voice_merge_and_drop_command_words_but_not_reply_words():
    a = "Done: your SNAP renewal is 11/15/2026. Text DATES anytime to see your dates."
    b = (
        "Mind telling me how old your youngest is? It helps me see which rules fit. "
        "Say skip if you like."
    )
    merged = (
        "Got it, your SNAP renewal is 11/15/2026 and I'll remind you before it. 💛 "
        "Mind telling me how old your youngest is? It helps me see which rules fit, "
        "and it's fine to skip."
    )
    assert guard([a, b], [merged]) == [merged]  # two drafts, one message, no DATES, all facts
    assert guard([a, b], [merged] * 4) is None  # at most one extra text per turn
    assert guard([a], ["Got it, your SNAP renewal is 11/15/2026.", "I'll remind you before it."])
    consent = "Reply YES to start (or SÍ para español). Text STOP anytime to end."
    draft = "Hi! I'm Spotline, an AI helper. " + consent
    assert guard(
        [draft], ["Hey, I'm an AI and I reply right away. " + consent], must_keep=(consent, "AI")
    )
    assert (
        guard([draft], ["Hey! I reply right away. Reply YES to start."], must_keep=(consent,))
        is None
    )
    assert (
        guard([draft], ["Hey! Reply yes to start. " + consent.lower()]) is None
    )  # YES is a reply word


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

    def rewrite(self, drafts, context, history, latest, lang, keep=()):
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


class _Listener:
    """A fake voice that answers the family's text, then carries the drafts, merged."""

    name = "fake"

    def rewrite(self, drafts, context, history, latest, lang, keep=()):
        return [f"You asked '{latest}'. Yes, I'm quick. " + " ".join(drafts)]


def test_hello_and_consent_retry_listen_before_yes(db, sms):
    p = Phone(db, sms)
    base_ctx = p.ctx

    def ctx_with_voice():
        c = base_ctx()
        c.voice = _Listener()
        return c

    p.ctx = ctx_with_voice
    consent = "Reply YES to start (or SÍ para español). Text STOP anytime to end."
    r = p.send("Testing; how responsive are you")
    assert len(r) == 1 and r[0].startswith("You asked 'Testing; how responsive are you'")
    assert consent in r[0] and "AI" in r[0]  # the voice spoke; the consent line survived
    r = p.send("but do you actually read these")
    assert r[0].startswith("You asked") and consent in r[0]
    r = p.send("hi")  # one word: no listening needed, the template goes as is
    assert r[0].startswith("No rush")
    r = p.send("YES")
    assert "What would help most" in r[0]


class _Splitter:
    """A fake voice that answers in two texts for one draft, as the live model sometimes does."""

    name = "fake"

    def rewrite(self, drafts, context, history, latest, lang, keep=()):
        return ["I hear you.", " ".join(drafts)]


def test_outbox_survives_a_split_and_keeps_media(db, sms):
    p = Phone(db, sms)
    base_ctx = p.ctx

    def ctx_with_voice():
        c = base_ctx()
        c.voice = _Splitter()
        return c

    p.ctx = ctx_with_voice
    r = p.send("is there help with my light bill")
    assert len(r) == 2 and r[0] == "I hear you." and "Reply YES to start" in r[1]
    # media on the only draft lands on the first message and is not dropped
    ctx = ctx_with_voice()
    from app.engine.users import find_user

    user = find_user(db, p.number)
    ctx.send(user, "Here is your record.", media_urls=["file:///tmp/x.pdf"])
    before = len(sms.sent)
    ctx.flush()
    sent = sms.sent[before:]
    assert (
        len(sent) == 2 and sent[0].media_urls == ["file:///tmp/x.pdf"] and sent[1].media_urls == []
    )


def test_claude_callers_fall_back_when_a_reply_cannot_be_parsed(monkeypatch):
    """A truncated or malformed model reply must never reach a family as an engine error."""
    from app.engine.answers import ClaudeAnswerer, ClaudeCompanion
    from app.engine.intent import ClaudeIntentClassifier
    from app.engine.voice import ClaudeRewriter

    class Boom:
        def parse(self, **kw):
            raise ValueError("Invalid JSON: EOF while parsing a string")

    class Client:
        messages = Boom()

    for cls, call in (
        (ClaudeRewriter, lambda c: c.rewrite(["hi"], "", "", "x", "en")),
        (ClaudeCompanion, lambda c: c.reply("q", "", "", "")),
        (ClaudeAnswerer, lambda c: c.answer("q", "", "")),
        (ClaudeIntentClassifier, lambda c: c.classify("x", "", datetime(2026, 10, 16).date())),
    ):
        obj = cls.__new__(cls)
        obj._client = Client()
        obj._model = "test"
        assert call(obj) is None
