from datetime import datetime

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.answers import FixtureAnswerer, rules_text_for
from app.hours.service import seed_sites
from app.models import Handoff
from tests.helpers import Phone


def _tasha(db, sms):
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    p = Phone(db, sms)
    p.onboard(programs="1 2", dates=("11/15", "12/1"), age="3")
    sms.clear()
    return p


def test_rules_text_scopes_to_program_or_family(db, sms):
    p = _tasha(db, sms)
    from app.engine.users import find_user
    from tests.helpers import TASHA

    user = find_user(db, TASHA)
    text = rules_text_for(p.ctx(), user, "SNAP")
    assert "SNAP:" in text and "Medicaid:" not in text and "WIC:" not in text
    assert "navigator" in text and "312-555-0100" in text
    text = rules_text_for(p.ctx(), user, None)
    assert "SNAP:" in text and "Medicaid:" in text and "WIC:" not in text


def test_answer_from_rules_gets_disclaimer(db, sms):
    p = _tasha(db, sms)
    r = p.send("do I still have to do the 80 hours if I'm pregnant")
    assert "pregnancy as an exemption" in r[0]
    assert "not legal advice" in r[0]
    assert len(r) == 1
    assert not any(h.reason.startswith("Question") for h in db.scalars(select(Handoff)))


def test_case_dependent_answer_also_forwards(db, sms):
    p = _tasha(db, sms)
    r = p.send("will my kids lose medicaid if I miss the date")
    assert "a month after the due date" in r[0]
    assert "double-check" in r[1]
    assert any("case check" in h.reason for h in db.scalars(select(Handoff)))


def test_not_in_rules_gets_a_companion_reply_and_a_person(db, sms):
    p = _tasha(db, sms)
    r = p.send("can I get a free bus pass")
    assert "rather not guess" in r[0] and len(r) == 1  # a real reply, no invented facts
    assert any(h.reason.startswith("Needs a person") for h in db.scalars(select(Handoff)))


def test_fixture_answerer_unknown_question_returns_none():
    assert FixtureAnswerer().answer("something else", "", "") is None
