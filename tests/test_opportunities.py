from datetime import datetime

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.users import find_user
from app.hours.service import seed_sites
from app.models import Goal, Handoff, Need, Nudge, NudgeResponse, Org, OrgType
from app.opportunities.service import run_nudges, seed_opportunities
from tests.helpers import TASHA, Phone


def _setup(db, sms, age="3"):
    now = datetime(2026, 10, 1, tzinfo=CHICAGO)
    org = Org(name="Demo Shelter", type=OrgType.shelter, created_at=now)
    db.add(org)
    db.flush()
    seed_sites(db, now)
    seed_opportunities(db, org.id, now)
    db.commit()
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age=age)
    sms.clear()
    return p


def test_goal_triggers_matching_nudge_and_yes_gets_details(db, sms):
    p = _setup(db, sms)
    r = p.send("I'm looking for work")
    # A match goes out right away, with no "I'll text you later" in front of it.
    assert len(r) == 1 and "warehouse" in r[0] and "Reply YES" in r[0]  # job kind, not training
    r = p.send("YES")
    assert "Text Bryson your availability" in r[0]
    assert any(h.reason.startswith("Interested in") for h in db.scalars(select(Handoff)))
    n = db.scalar(select(Nudge))
    assert n.response is NudgeResponse.yes
    assert find_user(db, TASHA).conversation_state == "active"


def test_kids_program_filtered_by_age_band(db, sms):
    p = _setup(db, sms, age="3")  # youngest 14-17: tutoring is K-8 only
    r = p.send("is there an after school program for my 9 year old")
    assert len(r) == 1  # goal noted, nothing matched
    assert db.scalar(select(Goal)).kind is Need.kids_school
    p2 = Phone(db, sms, number="+13125550124")
    p2.onboard(programs="1", dates=("11/15",), age="2")  # youngest 6-13
    sms.clear()
    r = p2.send("is there an after school program for my 9 year old")
    assert len(r) == 1 and "tutoring" in r[0]


def test_no_skips_and_cooldown_blocks_second_nudge(db, sms):
    p = _setup(db, sms)
    p.send("I'm looking for work")
    assert "skipped" in p.send("no")[0]
    # A second goal matches training, but the weekly cooldown holds it back
    p.send("asdfgh")  # any text; stays active
    sms.clear()
    user = find_user(db, TASHA)
    user.goals.append(Goal(kind=Need.work_training, created_at=p.now))
    db.commit()
    assert run_nudges(p.ctx()) == 0
    p.now = p.now.replace(day=24)  # 8 days later
    assert run_nudges(p.ctx()) == 1
    assert "Forklift" in p.last()


def test_other_text_during_nudge_is_handled_normally(db, sms):
    p = _setup(db, sms)
    p.send("I'm looking for work")
    r = p.send("when is my snap due")
    assert "11/15/2026" in r[0]
    assert db.scalar(select(Nudge)).response is NudgeResponse.none


def test_nudges_skip_opted_out_and_onboarding_users(db, sms):
    p = _setup(db, sms)
    p.send("I'm looking for work")
    p.send("no")
    p.send("STOP")
    sms.clear()
    user = find_user(db, TASHA)
    user.goals.append(Goal(kind=Need.work_training, created_at=p.now))
    db.commit()
    p.now = p.now.replace(day=30)
    assert run_nudges(p.ctx()) == 0
    assert sms.sent == []
