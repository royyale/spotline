"""Start it: the way in, then check-ins until it's done. A person only on STUCK."""

from datetime import datetime, timedelta

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.users import find_user
from app.hours.service import seed_sites
from app.journeys.service import send_due_checkins
from app.models import Handoff, Journey, JourneyStatus, Org, OrgType
from app.opportunities.seeds import seed_listings
from app.opportunities.service import seed_opportunities
from tests.helpers import TASHA, Phone


def _setup(db, sms, age="2"):
    now = datetime(2026, 10, 1, tzinfo=CHICAGO)
    org = Org(name="Demo Shelter", type=OrgType.shelter, created_at=now)
    db.add(org)
    db.flush()
    seed_sites(db, now)
    seed_opportunities(db, org.id, now)
    seed_listings(db, org.id, now)
    db.commit()
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age=age)
    sms.clear()
    return p


def test_naming_a_listing_gives_the_way_in_and_offers_to_keep_track(db, sms):
    p = _setup(db, sms)
    r = p.send("I want to know more about SUN Bucks")
    assert "SUN Bucks" in r[0] and "To start:" in r[0] and "1-800-843-6154" in r[0]
    assert "keep track" in r[1]
    r = p.send("YES")
    assert "keeping track" in r[0] and "10/19/2026" in r[0]  # three days later
    j = db.scalar(select(Journey))
    assert j.status is JourneyStatus.started and j.opportunity_id is not None
    assert not list(db.scalars(select(Handoff)))  # no person involved

    # It shows up in what we know and in their dates
    assert "SUN Bucks" in p.send("WHAT DO YOU KNOW")[0]
    assert "I'll check in 10/19/2026" in p.send("DATES")[0]


def test_program_signup_points_at_abe(db, sms):
    p = _setup(db, sms)
    r = p.send("I want to sign up for SNAP")
    assert "abe.illinois.gov" in r[0] and "1-800-843-6154" in r[0]
    assert "keep track" in r[1]
    assert "No problem" in p.send("no")[0]
    assert db.scalar(select(Journey)) is None


def test_checkin_then_done_celebrates_and_stops(db, sms):
    p = _setup(db, sms)
    p.send("how do I apply for liheap")
    p.send("YES")
    sms.clear()
    # Nothing due yet; three days later at 10am it checks in
    assert send_due_checkins(p.ctx()) == 0
    p.now = p.now + timedelta(days=3, hours=2)
    assert send_due_checkins(p.ctx()) == 1
    assert "did you get a chance to start" in p.last().lower()
    r = p.send("done")
    assert "real win" in r[0]
    j = db.scalar(select(Journey))
    assert j.status is JourneyStatus.done and j.next_check_at is None
    assert send_due_checkins(p.ctx()) == 0


def test_stuck_is_the_only_path_to_a_person(db, sms):
    p = _setup(db, sms)
    p.send("I want to know more about SUN Bucks")
    p.send("YES")
    p.now = p.now + timedelta(days=3, hours=2)
    send_due_checkins(p.ctx())
    r = p.send("stuck")
    assert "way in again" in r[0] and "Bryson" in r[0]
    h = db.scalar(select(Handoff))
    assert h is not None and h.reason.startswith("Stuck starting")
    assert db.scalar(select(Journey)).status is JourneyStatus.stuck


def test_not_yet_waits_a_week_and_goes_quiet_after_three(db, sms):
    p = _setup(db, sms)
    p.send("I want to know more about SUN Bucks")
    p.send("YES")
    for day in (3, 10, 17):
        p.now = datetime(2026, 10, 16, 9, 0, tzinfo=CHICAGO) + timedelta(days=day, hours=2)
        assert send_due_checkins(p.ctx()) == 1
        p.send("not yet")
    j = db.scalar(select(Journey))
    assert j.status is JourneyStatus.started and j.next_check_at is not None  # NOT YET revives it
    p.now = p.now + timedelta(days=8)
    assert send_due_checkins(p.ctx()) == 1
    p.now = p.now + timedelta(days=8)
    assert send_due_checkins(p.ctx()) == 0  # quiet after the third unanswered check-in


def test_start_on_a_card_and_unknown_thing_goes_to_a_person(db, sms):
    p = _setup(db, sms)
    p.send("is there help with my light bill")
    r = p.send("1")  # the first card
    assert "Reply START" in r[-1]
    r = p.send("START")
    assert "keeping track" in r[0]
    j = db.scalar(select(Journey))
    assert j.opportunity_id is not None and j.title in r[0]  # the card they were looking at
    r = p.send("I want to sign up for the moon program")
    assert "don't have that one" in r[0]
    assert any(h.reason.startswith("Wants to start") for h in db.scalars(select(Handoff)))
    assert find_user(db, TASHA).conversation_state == "active"
