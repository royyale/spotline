"""Free-text understanding, driven by the fixture classifier (no API calls)."""

from datetime import datetime

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.intent import FixtureIntentClassifier
from app.engine.users import find_user
from app.hours.service import seed_sites
from app.models import AgeBand, Handoff, HoursEntry, Program, Verification
from tests.helpers import TASHA, Phone


def _tasha(db, sms):
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="3")
    sms.clear()
    return p


def test_fixture_classifier_loads_eval_set():
    c = FixtureIntentClassifier()
    r = c.classify("I got a letter about my food stamps and I don't get it", "", None)
    assert r.intent == "decode_letter" and r.program == "SNAP"
    assert c.classify("something not in the set", "", None) is None


def test_letter_intent(db, sms):
    p = _tasha(db, sms)
    assert "photo" in p.send("I got a letter about my food stamps and I don't get it")[0]


def test_hours_fast_path_skips_answered_questions(db, sms):
    p = _tasha(db, sms)
    r = p.send("I volunteered 4 hours at the food depository today")
    assert "Logged 4 hours at Greater Chicago Food Depository" in r[0]
    assert db.scalar(select(Verification)) is not None  # site got a confirmation text
    assert sms.last_to("+13125550201") is not None


def test_hours_partial_asks_only_missing(db, sms):
    p = _tasha(db, sms)
    r = p.send("I did 3 hours")
    assert "What kind" in r[0]
    r = p.send("1")
    assert "Where?" in r[0]
    p.send("4")
    p.send("Corner store")
    e = db.scalar(select(HoursEntry))
    assert e.hours == 3 and e.activity.value == "work"


def test_backdated_hours_new_site(db, sms):
    p = _tasha(db, sms)
    r = p.send("worked 6 hrs yesterday at my cousin's shop")
    assert "Logged 6 hours" in r[0] and "pay stubs" in r[0]
    e = db.scalar(select(HoursEntry))
    assert str(e.date) == "2026-10-15" and e.site.name == "my cousin's shop"


def test_dates_and_status(db, sms):
    p = _tasha(db, sms)
    assert "11/15/2026" in p.send("when is my snap due")[0]
    assert "of 80 hours" in p.send("how many hours do I have so far")[0]


def test_add_program_with_date_and_without(db, sms):
    p = _tasha(db, sms)
    r = p.send("I also have WIC, it renews 1/10")
    assert "WIC" in r[0] and "1/10/2027" in r[0]
    r = p.send("I get cash assistance too")
    assert "TANF" in r[0] and "renews" in r[0]
    p.send("12/5")
    user = find_user(db, TASHA)
    assert {b.program for b in user.benefits} == {Program.SNAP, Program.WIC, Program.TANF}
    assert user.conversation_state == "active"
    # Date for a program we already track updates it
    r = p.send("my medicaid renewal is december 1st")
    assert "Medicaid" in r[0] and "12/1/2026" in r[0]


def test_child_age_update_resends_rules(db, sms):
    p = _tasha(db, sms)
    r = p.send("I have a baby now")
    assert "under 6" in r[0]
    assert "does not apply" in r[1]  # now exempt
    assert find_user(db, TASHA).youngest_child_age_band is AgeBand.under_6


def test_question_and_person_create_handoffs(db, sms):
    p = _tasha(db, sms)
    r = p.send("can I get a free bus pass")  # not in the rules -> forwarded
    assert "Bryson" in r[0]
    r = p.send("can I talk to a real person")
    assert "Bryson" in r[0]
    reasons = [h.reason for h in db.scalars(select(Handoff))]
    assert any(r.startswith(("Question:", "Needs a person")) for r in reasons)
    assert any(r.startswith("Asked for a person") for r in reasons)


def test_low_confidence_offers_one_guess(db, sms):
    p = _tasha(db, sms)
    r = p.send("the kids live with their dad now")  # confidence 0.55
    assert "Sounds like you might want to update your child's age" in r[0]
    r = p.send("1")
    assert "no children at home" in r[0]
    assert find_user(db, TASHA).youngest_child_age_band is AgeBand.no_children


def test_guess_declined_falls_through(db, sms):
    p = _tasha(db, sms)
    p.send("my hours")  # confidence 0.45 -> guess
    r = p.send("when is my snap due")  # not a yes: treated as a fresh message
    assert "11/15/2026" in r[0]
    assert find_user(db, TASHA).conversation_state == "active"


def test_unknown_and_greeting(db, sms):
    p = _tasha(db, sms)
    assert "didn't quite catch" in p.send("asdfgh")[0]
    assert "Hi Tasha" in p.send("thanks so much")[0]


def test_spanish_users_stay_on_keywords(db, sms):
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    p = Phone(db, sms)
    p.onboard(lang="2", programs="1", dates=("11/15",), age="3", name="Maria")
    r = p.send("when is my snap due")
    assert "entendí bien" in r[0]
