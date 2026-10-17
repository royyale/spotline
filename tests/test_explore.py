from datetime import datetime

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.users import find_user
from app.hours.service import seed_sites
from app.models import Handoff, HandoffKind, HandoffStatus, Nudge, NudgeResponse, Org, OrgType
from app.opportunities.explore import complete_intro
from app.opportunities.seeds import LISTINGS, seed_listings
from app.opportunities.service import run_nudges, seed_opportunities
from tests.helpers import TASHA, Phone


def _setup(db, sms, age="2", programs="1"):
    now = datetime(2026, 10, 1, tzinfo=CHICAGO)
    org = Org(name="Demo Shelter", type=OrgType.shelter, created_at=now)
    db.add(org)
    db.flush()
    seed_sites(db, now)
    seed_opportunities(db, org.id, now)
    seed_listings(db, org.id, now)
    db.commit()
    p = Phone(db, sms)
    p.onboard(programs=programs, dates=("11/15",), age=age)
    sms.clear()
    return p


def test_every_listing_is_sourced_and_clean():
    banned = ("homeless", "eligible", "qualify", "client", "intake", "screening")
    for spec in LISTINGS:
        assert spec["source_url"].startswith("https://"), spec["title"]
        fields = ("title", "description", "who_for", "how_to_apply")
        text = " ".join(str(spec[k]) for k in fields).lower()
        assert not any(b in text for b in banned), spec["title"]
    assert len(LISTINGS) >= 10


def test_browse_card_check_fit_and_intro(db, sms):
    p = _setup(db, sms, age="2")  # youngest 6-13
    r = p.send("EXPLORE")
    assert "1 Food" in r[0] and "8 Legal help" in r[0]
    r = p.send("3")  # Kids & school
    assert "Kids & school" in r[0] and "1 " in r[0] and "MORE" in r[0]
    r = p.send("1")  # first listing: school rights
    assert "Did you know?" in r[0] and "Who it's for" in r[0] and "How to start" in r[0]
    assert "CHECK" in r[1]
    r = p.send("CHECK")
    assert "might fit you" in r[0] and "INTRO" in r[0]
    r = p.send("INTRO")
    assert "Asked" in r[0]
    h = db.scalar(select(Handoff).where(Handoff.kind == HandoffKind.intro))
    assert h is not None and h.opportunity_id is not None
    # Program side says yes -> family is connected
    complete_intro(p.ctx(), h, accepted=True)
    assert "said yes" in p.last()
    db.expire_all()
    assert db.get(Handoff, h.id).status is HandoffStatus.closed


def test_fit_no_and_more_and_save(db, sms):
    p = _setup(db, sms, age="3")  # youngest 14-17: preschool doesn't fit
    p.send("EXPLORE")
    p.send("3")
    r = p.send("MORE")
    assert "4 " not in r[0]  # pages of three
    # find the preschool listing by paging until it appears
    ids_text = r[0]
    if "preschool" not in ids_text:
        r = p.send("MORE")
    idx = [line for line in r[0].split("\n") if "preschool" in line][0][0]
    r = p.send(idx)
    r = p.send("CHECK")
    assert "doesn't fit right now" in r[0] and "under 6" in r[0]
    p.send("EXPLORE")
    p.send("6")  # work & training
    r = p.send("1")
    r = p.send("SAVE")
    assert "Saved:" in r[0]
    r = p.send("SAVED")
    assert "Your saved list" in r[0]
    assert db.scalar(select(Nudge).where(Nudge.response == NudgeResponse.saved)) is not None


def test_fit_check_asks_youngest_just_in_time(db, sms):
    now = datetime(2026, 10, 1, tzinfo=CHICAGO)
    org = Org(name="Demo Shelter", type=OrgType.shelter, created_at=now)
    db.add(org)
    db.flush()
    seed_listings(db, org.id, now)
    db.commit()
    p = Phone(db, sms)
    p.send("hi")
    p.send("YES")
    p.send("4")  # explore, no band known
    p.send("3")
    p.send("1")
    r = p.send("CHECK")
    assert "youngest" in r[0] and "skip" in r[0]  # the one just-in-time question, with why
    r = p.send("they're 9 and 12")
    assert "might fit you" in r[0]


def test_free_text_maps_to_need_and_what_is(db, sms):
    p = _setup(db, sms)
    r = p.send("is there help with my light bill")
    assert "Bills & money" in r[0] and "LIHEAP" in r[0]
    r = p.send("what is liheap")
    assert "Did you know?" in r[0] and "LIHEAP" in r[0]
    r = p.send("WHAT IS SNAP")
    assert "SNAP (food benefits):" in r[0] and "not legal advice" in r[0]
    r = p.send("what is redetermination")
    assert "renewal check" in r[0]


def test_spotted_for_you_is_seasonal(db, sms):
    p = _setup(db, sms, age="2")
    p.send("no")  # nothing pending; just to be in active
    sms.clear()
    p.now = datetime(2026, 2, 10, 12, 0, tzinfo=CHICAGO)  # tax season
    assert run_nudges(p.ctx()) == 1
    assert "spotted for you" in p.last()
    assert "tax" in p.last().lower() or "LIHEAP" in p.last()  # both are in season in February
    r = p.send("YES")
    assert "Bryson can help you apply" in r[0]


def test_intro_not_reasked_within_30_days(db, sms):
    p = _setup(db, sms, age="2")
    p.send("EXPLORE")
    p.send("3")
    p.send("1")
    p.send("CHECK")
    p.send("INTRO")
    p.send("EXPLORE")
    p.send("3")
    p.send("1")
    p.send("CHECK")
    r = p.send("INTRO")
    assert "already asked" in r[0]
    assert len(list(db.scalars(select(Handoff).where(Handoff.kind == HandoffKind.intro)))) == 1
    assert find_user(db, TASHA).conversation_state == "active"
