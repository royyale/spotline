from datetime import datetime

from sqlalchemy import select

from app.clock import CHICAGO
from app.dashboard.service import reply_to_family
from app.hours.service import seed_sites
from app.models import Handoff, HandoffStatus
from tests.helpers import Phone


def test_navigator_reply_texts_family_and_closes(db, sms):
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    p = Phone(db, sms)
    p.onboard(programs="2", dates=("12/1",), age="3")  # Medicaid + 14-17 -> navigator handoff
    h = db.scalar(select(Handoff).where(Handoff.status == HandoffStatus.open))
    assert h is not None
    sms.clear()
    reply_to_family(
        p.ctx(), h, "I checked: you're in the family Medicaid group, so no hours needed."
    )
    assert p.last().startswith("From Bryson: I checked")
    db.expire_all()
    assert db.get(Handoff, h.id).status is HandoffStatus.closed
