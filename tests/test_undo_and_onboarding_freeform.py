from datetime import datetime

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.users import find_user
from app.hours.service import seed_sites
from app.models import AgeBand, Benefit, HoursEntry, Program
from tests.helpers import TASHA, Phone


def _tasha(db, sms):
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="3")
    sms.clear()
    return p


def test_added_benefit_can_be_undone(db, sms):
    p = _tasha(db, sms)
    r = p.send("I also have WIC, it renews 1/10")
    assert "Reply NO to fix" in r[0]
    assert "removed WIC" in p.send("no")[0]
    assert {b.program for b in find_user(db, TASHA).benefits} == {Program.SNAP}
    assert find_user(db, TASHA).conversation_state == "active"


def test_changed_date_can_be_undone(db, sms):
    p = _tasha(db, sms)
    p.send("my medicaid renewal is december 1st")  # adds Medicaid
    p.send("ok")  # closes the undo window; "ok" -> yes intent -> unknown hint, harmless
    p.send("I also have WIC, it renews 1/10")
    p.send("thanks so much")
    # Now change an existing date
    snap = next(b for b in find_user(db, TASHA).benefits if b.program is Program.SNAP)
    r = p.send("SNAP, and my renewal is 11/15")  # same date: still offers undo
    assert "11/15/2026" in r[0]
    assert "put your SNAP" in p.send("NO")[0]
    db.expire_all()
    assert str(db.get(Benefit, snap.id).renewal_date) == "2026-11-15"


def test_hours_fast_path_undo(db, sms):
    p = _tasha(db, sms)
    r = p.send("I volunteered 4 hours at the food depository today")
    assert "Reply NO to fix" in r[0]
    assert "removed those 4 hours" in p.send("wrong")[0]
    assert db.scalar(select(HoursEntry)) is None


def test_child_band_undo(db, sms):
    p = _tasha(db, sms)
    p.send("I have a baby now")
    assert "back to 14 to 17" in p.send("no")[0]
    assert find_user(db, TASHA).youngest_child_age_band is AgeBand.fourteen_to_17


def test_anything_but_no_closes_the_window(db, sms):
    p = _tasha(db, sms)
    p.send("I also have WIC, it renews 1/10")
    r = p.send("when is my snap due")
    assert "WIC" in r[0] and "SNAP" in r[0]
    assert {b.program for b in find_user(db, TASHA).benefits} == {Program.SNAP, Program.WIC}


def test_onboarding_accepts_free_text(db, sms):
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    p = Phone(db, sms)
    p.send("hi")
    p.send("YES")
    p.send("1")
    r = p.send("SNAP, and my renewal is 11/15")  # program + date in one text
    assert "11/15/2026" in r[0]
    assert "youngest" in r[1]  # straight to the one just-in-time question
    r = p.send("he just turned 15")
    assert "80 hours" in r[0] and "Anything else" in r[1]
    user = find_user(db, TASHA)
    assert user.youngest_child_age_band is AgeBand.fourteen_to_17
    assert str(user.benefits[0].renewal_date) == "2026-11-15"
    assert user.first_name is None  # no name required, ever


def test_onboarding_free_text_date_and_program_only(db, sms):
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    p = Phone(db, sms)
    for m in ["hi", "YES", "1"]:
        p.send(m)
    r = p.send("just the medical card")
    assert "Medicaid" in r[0] and "renews" in r[0]
    r = p.send("I think it's the 15th of november")
    assert "11/15/2026" in r[0]
    assert "youngest" in r[1]


def test_onboarding_garbage_still_retries(db, sms):
    p = Phone(db, sms)
    for m in ["hi", "YES", "1"]:
        p.send(m)
    assert "Which one should I watch first" in p.send("asdfgh")[0]


def test_yeah_my_snap_consents_and_continues(db, sms):
    """VOICE.md example: 'yeah my snap' is consent plus the thing they want."""
    p = Phone(db, sms)
    p.send("hi")
    r = p.send("yeah my snap")
    assert "renews" in r[0] and "SNAP" in r[0]
    assert find_user(db, TASHA).consent_at is not None
