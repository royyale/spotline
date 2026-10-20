"""VOICE.md checks: banned words, one question per message, crisis first, facts, quiet hours."""

import re
from datetime import datetime

import pytest
from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.crisis import detect
from app.engine.users import find_user
from app.hours.service import seed_sites
from app.i18n import COPY
from app.models import AgeBand, Handoff, HandoffKind, Program
from app.reminders.service import send_due_reminders
from tests.helpers import TASHA, Phone

# VOICE.md section 2: words we never use with families. Whitelisted phrases are proper nouns
# or job titles that contain a banned word.
BANNED = [
    "intake",
    "screening",
    "client",
    "eligible",
    "ineligible",
    "comply",
    "noncompliant",
    "homeless",
    "unhoused",
]
WHITELIST = [
    "manage my case",
    "case manager",
    "caseworker",
    "chicago coalition to end homelessness",
]
# "case" and "application" are checked as whole words after whitelisting.
BANNED_WORDS = ["case", "application"]


def _family_facing():
    for key, entry in COPY.items():
        for lang in ("en", "es"):
            v = entry[lang]
            yield key, lang, v if isinstance(v, str) else " ".join(v)


def test_no_banned_words_in_family_copy():
    bad = []
    for key, lang, text in _family_facing():
        low = text.lower()
        for w in WHITELIST:
            low = low.replace(w, " ")
        for b in BANNED:
            if b in low:
                bad.append((key, lang, b))
        for b in BANNED_WORDS:
            if re.search(rf"\b{b}\b", low):
                bad.append((key, lang, b))
    assert not bad, bad


def test_at_most_one_question_per_message():
    stacked = [
        (k, lang)
        for k, lang, text in _family_facing()
        if text.count("?") > 1 and not k.startswith("crisis")
    ]
    assert not stacked, stacked


def test_no_guilt_phrases():
    for key, _lang, text in _family_facing():
        assert "haven't responded" not in text.lower(), key
        assert "failed to" not in text.lower(), key


@pytest.mark.parametrize(
    "text,category",
    [
        ("I want to kill myself", "self_harm"),
        ("no quiero vivir", "self_harm"),
        ("my boyfriend hits me and I'm scared", "domestic_violence"),
        ("mi ex me pega", "domestic_violence"),
        ("someone is hurting my kid", "child_at_risk"),
        ("my son is not safe at his dad's", "child_at_risk"),
        ("we are in danger right now", "danger"),
        ("my daughter can't breathe", "medical"),
    ],
)
def test_crisis_detection(text, category):
    assert detect(text).category == category


@pytest.mark.parametrize(
    "text", ["my snap renewal is 11/15", "I'm so tired of these letters", "hit the gym 4 hours"]
)
def test_crisis_detection_ignores_ordinary_texts(text):
    assert detect(text) is None


def test_crisis_runs_before_everything_even_after_stop(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="3")
    p.send("STOP")
    sms.clear()
    r = p.send("he hits me and I don't know what to do")
    assert "1-800-799-7233" in r[0] and "I'm an AI" in r[0]
    h = db.scalar(select(Handoff).where(Handoff.kind == HandoffKind.crisis))
    assert h is not None and h.urgent
    # Flow state untouched; still opted out for everything else
    assert find_user(db, TASHA).opted_out_at is not None


def test_crisis_mid_onboarding(db, sms):
    p = Phone(db, sms)
    p.send("hi")
    r = p.send("I want to kill myself")
    assert "988" in r[0]
    assert find_user(db, TASHA).conversation_state == "hello"  # we did not advance the flow


def test_what_do_you_know_and_forget(db, sms):
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    p = Phone(db, sms)
    p.onboard(programs="1 2", dates=("11/15", "SKIP"), age="3")
    r = p.send("what do you know about me")
    assert "your name: Tasha" in r[0] and "SNAP" in r[0] and "14 to 17" in r[0]
    r = p.send("FORGET")
    assert "1 your name" in r[0]
    r = p.send("1")
    assert "no longer have your name" in r[0]
    assert find_user(db, TASHA).first_name is None
    r = p.send("WHAT DO YOU KNOW")
    assert "your name" not in r[0]


def test_reflect_and_confirm_kids_ages(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="5")  # said no kids at home
    sms.clear()
    r = p.send("my kids are 9 and 15")  # fixture: greeting + kids_ages slot
    assert "I'll remember your kids' ages: 9 and 15" in r[0]
    user = find_user(db, TASHA)
    assert user.youngest_child_age_band is AgeBand.six_to_13
    kids = next(f for f in user.facts if f.fact_key == "kids_ages")
    assert kids.confirmed_at is None  # not theirs until they've seen it
    p.send("thanks so much")  # anything but NO confirms
    db.expire_all()
    kids = next(f for f in find_user(db, TASHA).facts if f.fact_key == "kids_ages")
    assert kids.confirmed_at is not None


def test_reflect_no_drops_the_fact(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="3")
    p.send("my kids are 9 and 15")
    p.send("no")
    assert not any(f.fact_key == "kids_ages" for f in find_user(db, TASHA).facts)


def test_human_command_creates_person_handoff(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    r = p.send("HUMAN")
    assert "a real person" in r[0]
    assert db.scalar(select(Handoff).where(Handoff.kind == HandoffKind.person)) is not None


def test_done_celebrates_and_asks_new_date(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    r = p.send("DONE")
    assert "renewed" in r[0] and "🎉" in r[0]
    r = p.send("5/15")
    assert "5/15/2027" in r[0]
    snap = next(b for b in find_user(db, TASHA).benefits if b.program is Program.SNAP)
    assert str(snap.renewal_date) == "2027-05-15"
    assert len(snap.reminders) == 4
    assert find_user(db, TASHA).conversation_state == "active"


def test_quiet_hours_hold_reminders(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    sms.clear()
    p.now = datetime(2026, 11, 13, 23, 30, tzinfo=CHICAGO)  # 11:30pm: hold
    assert send_due_reminders(p.ctx()) == 0
    p.now = datetime(2026, 11, 14, 8, 5, tzinfo=CHICAGO)
    assert send_due_reminders(p.ctx()) > 0


def test_kids_ages_with_update_intent_does_not_reask(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="3")
    sms.clear()
    r = p.send("my kids are 9 and 15 now")  # fixture: update_child_age + kids_ages
    assert "I'll remember your kids' ages" in r[0]
    assert "does not apply" in r[1]  # youngest is 9 now: exempt, said once, no question asked
    assert not any("youngest" in x and "skip" in x for x in r)
    assert find_user(db, TASHA).youngest_child_age_band is AgeBand.six_to_13
