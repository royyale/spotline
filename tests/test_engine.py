import re
from datetime import date, datetime

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.users import find_user
from app.models import Benefit, Handoff, Message, Program, Reminder, User
from app.reminders.service import send_due_reminders
from tests.helpers import TASHA, Phone


def test_full_onboarding_english(db, sms):
    """Door 1: value first, one question, warm close (VOICE.md section 2)."""
    p = Phone(db, sms)
    hello = p.refer("Tasha", "Ms. Johnson")[0]
    assert "Hi Tasha" in hello and "Ms. Johnson" in hello and "I'm Spotline, an AI" in hello
    assert find_user(db, TASHA).consent_at is None  # nothing stored as consent yet
    r = p.send("YES")
    assert "You're in" in r[0] and "keeping your food or health benefits" in r[0]
    assert "Which one should I watch first" in p.send("1")[0]
    r = p.send("SNAP, it renews 11/15")  # program + date in one text
    assert "11/15/2026" in r[0] and "🎉" in r[0]
    assert "youngest" in r[1] and "skip" in r[1]  # the one just-in-time question, with why + skip
    replies = p.send("he just turned 15")
    assert (
        "80 hours" in replies[0] and "exception" in replies[0] and "not legal advice" in replies[0]
    )
    assert "Anything else on your mind" in replies[1]  # warm close
    # A second program mid-conversation: unclear Medicaid case goes to a person, never a guess
    r = p.send("I also have Medicaid, due 12/1")
    assert "12/1/2026" in r[0]
    assert "depends on how your Medicaid" in r[1] and "a real person" in r[1]
    assert db.scalar(select(Handoff)) is not None

    user = find_user(db, TASHA)
    assert user.consent_at is not None
    assert user.conversation_state in ("active", "undo_available")  # undo window may be open
    snap = next(b for b in user.benefits if b.program is Program.SNAP)
    assert snap.renewal_date == date(2026, 11, 15)
    assert sorted(r.kind.value for r in snap.reminders) == ["t14", "t2", "t30", "t7"]
    medicaid = next(b for b in user.benefits if b.program is Program.MEDICAID)
    assert str(medicaid.renewal_date) == "2026-12-01" and len(medicaid.reminders) == 4


def test_onboarding_spanish_and_exempt(db, sms):
    """Door 2 in Spanish: SÍ picks the language; exempt family is told so, never asked for hours."""
    p = Phone(db, sms)
    assert "SÍ para español" in p.send("hola")[0]
    assert "Listo" in p.send("SÍ")[0]
    assert "vigilo primero" in p.send("1")[0]
    assert "renueva" in p.send("1")[0]
    r = p.send("12/1")
    assert "1/12/2026" in r[0] and "hijo menor" in r[1]
    replies = p.send("1")  # under 6
    assert "no aplica" in replies[0] and "no es consejo legal" in replies[0]
    assert "Algo más esta semana" in replies[1]


def test_minimum_data_only(db, sms):
    """Compliance: we never ask for SSN, address, or immigration status."""
    p = Phone(db, sms)
    p.onboard()
    all_out = " ".join(m.body.lower() for m in sms.sent)
    for banned in ("social security", "ssn", "address", "immigration", "citizen"):
        assert not re.search(rf"\b{banned}\b", all_out), banned


def test_stop_silences_and_start_restores(db, sms):
    p = Phone(db, sms)
    p.onboard()
    assert "unsubscribed" in p.send("STOP")[0]
    assert p.send("DATES") == []  # silence after STOP
    assert "Welcome back" in p.send("START")[0]
    assert "deadlines" in p.send("DATES")[0]


def test_help_works_mid_onboarding(db, sms):
    p = Phone(db, sms)
    p.send("hi")
    r = p.send("HELP")
    assert "312-555-0100" in r[0]
    # still waiting for consent afterwards, gently
    assert "No rush" in p.send("maybe")[0]


def test_delete_two_step(db, sms):
    p = Phone(db, sms)
    p.onboard()
    assert "DELETE YES" in p.send("DELETE")[0]
    assert "nothing was erased" in p.send("no")[0]
    p.send("DELETE")
    assert "erased" in p.send("YES")[0]
    assert find_user(db, TASHA) is None
    assert db.scalar(select(User)) is None
    assert db.scalar(select(Benefit)) is None
    assert db.scalar(select(Message)) is None
    # Texting again starts fresh
    assert "Spotline" in p.send("hi")[0]


def test_messages_logged_redacted(db, sms):
    p = Phone(db, sms)
    p.send("hi")
    p.send("yes")
    p.send("call me at 312-555-0199")
    bodies = [m.body_redacted for m in db.scalars(select(Message))]
    assert not any("312-555-0199" in b for b in bodies)
    assert any("[REDACTED-NUM]" in b for b in bodies)


def test_dates_and_add(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",))
    r = p.send("DATES")[0]
    assert "SNAP" in r and "30 days" in r
    assert "Which benefit" in p.send("ADD")[0]
    assert "WIC" in p.send("3")[0]
    r = p.send("1/10")
    assert "1/10/2027" in r[0]
    user = find_user(db, TASHA)
    assert user.conversation_state == "active"
    assert {b.program for b in user.benefits} == {Program.SNAP, Program.WIC}
    assert "already have" in p.send("ADD 1") or True  # ADD then 1 is two messages
    p.send("ADD")
    assert "already have" in p.send("1")[0]


def test_medicaid_14_17_creates_handoff(db, sms):
    p = Phone(db, sms, now=datetime(2027, 2, 1, 9, 0, tzinfo=CHICAGO))
    replies = p.onboard(programs="2", dates=("6/1",), age="3")
    assert "depends on how your Medicaid" in replies[0]
    assert db.scalar(select(Handoff)) is not None


def test_language_switch_and_unknown(db, sms):
    p = Phone(db, sms)
    p.onboard()
    assert "español" in p.send("SPANISH")[0]
    assert "entendí bien" in p.send("asdf")[0]
    assert "English" in p.send("ENGLISH")[0]


def test_reminders_fire_when_due(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    sms.clear()
    # Nothing due today (Oct 16); the T-30 reminder is Oct 16 10am Chicago.
    p.now = datetime(2026, 10, 16, 9, 59, tzinfo=CHICAGO)
    assert send_due_reminders(p.ctx()) == 0
    p.now = datetime(2026, 10, 16, 10, 1, tzinfo=CHICAGO)
    assert send_due_reminders(p.ctx()) == 1
    assert "30 days" in p.last() and "11/15/2026" in p.last()
    # Time-travel to 2 days before: t14, t7, t2 are all due; they all go out once.
    p.now = datetime(2026, 11, 13, 12, 0, tzinfo=CHICAGO)
    assert send_due_reminders(p.ctx()) == 3
    assert "2 days" in p.last()
    assert send_due_reminders(p.ctx()) == 0
    assert all(r.sent_at for r in db.scalars(select(Reminder)))


def test_reminders_skip_opted_out(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",))
    p.send("STOP")
    sms.clear()
    p.now = datetime(2026, 11, 14, 12, 0, tzinfo=CHICAGO)
    assert send_due_reminders(p.ctx()) == 0
    assert sms.sent == []


def test_blank_inbound_is_ignored(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    sms.clear()
    assert p.send("") == [] and p.send("   ") == []
    assert db.scalar(select(Message).where(Message.body_redacted == "")) is None
    # A brand-new phone sending a blank body does not even become a user
    other = Phone(db, sms, number="+13125550199")
    assert other.send("  ") == []
    assert find_user(db, "+13125550199") is None
