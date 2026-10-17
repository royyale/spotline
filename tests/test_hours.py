from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from app.clock import CHICAGO
from app.engine.users import find_user
from app.hours.service import seed_sites
from app.models import HoursEntry, Verification, VerificationStatus
from tests.helpers import TASHA, Phone

SITE_PHONE = "+13125550201"  # Greater Chicago Food Depository (seeded, fake)


def _setup(db, sms, monkeypatch, tmp_path):
    monkeypatch.setenv("DOCUMENTS_DIR", str(tmp_path))
    from app.config import get_settings

    get_settings.cache_clear()
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    db.commit()
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="3")  # youngest 14-17: subject to 80 hrs
    sms.clear()
    return p


def test_log_hours_with_site_confirmation(db, sms, monkeypatch, tmp_path):
    p = _setup(db, sms, monkeypatch, tmp_path)
    replies = p.send("HOURS")
    assert "0 of 80 hours" in replies[0]
    assert "How many hours" in replies[1]
    assert "What kind" in p.send("4")[0]
    r = p.send("2")[0]
    assert "Greater Chicago Food Depository" in r and "4 Somewhere else" in r
    r = p.send("1")[0]
    assert "Logged 4 hours at Greater Chicago Food Depository" in r
    assert "4 of 80" in r
    # The site got a verification text
    site_msg = sms.last_to(SITE_PHONE)
    assert site_msg and "Tasha logged 4 volunteer hours" in site_msg.body
    assert "YES or NO" in site_msg.body

    v = db.scalar(select(Verification))
    assert v.status is VerificationStatus.pending

    # Site replies YES from its own phone
    site = Phone(db, sms, number=SITE_PHONE)
    site.send("yes")
    assert "recorded" in sms.last_to(SITE_PHONE).body
    assert "confirmed your 4 hours" in p.last()
    assert "4 of 80 confirmed" in p.last()
    db.expire_all()
    v = db.scalar(select(Verification))
    assert v.status is VerificationStatus.confirmed
    assert db.scalar(select(HoursEntry)).verified_at is not None
    # The site phone never became a user
    assert find_user(db, SITE_PHONE) is None


def test_site_can_deny(db, sms, monkeypatch, tmp_path):
    p = _setup(db, sms, monkeypatch, tmp_path)
    p.send("HOURS")
    p.send("3")
    p.send("1")
    p.send("2")  # Breakthrough
    site = Phone(db, sms, number="+13125550202")
    site.send("NO")
    assert "could not confirm" in p.last()
    assert db.scalar(select(Verification)).status is VerificationStatus.denied


def test_other_site_and_backdated_entry(db, sms, monkeypatch, tmp_path):
    p = _setup(db, sms, monkeypatch, tmp_path)
    p.send("HOURS")
    p.send("5 10/12")
    p.send("1")
    r = p.send("4")[0]  # "somewhere else"
    assert "Type the name" in r
    r = p.send("Corner Bakery on Madison")[0]
    assert "Logged 5 hours" in r and "pay stubs" in r
    e = db.scalar(select(HoursEntry))
    assert str(e.date) == "2026-10-12"
    assert e.site.name == "Corner Bakery on Madison"
    assert db.scalar(select(Verification)) is None
    assert find_user(db, TASHA).conversation_state == "active"


def test_cancel_and_bad_amount(db, sms, monkeypatch, tmp_path):
    p = _setup(db, sms, monkeypatch, tmp_path)
    p.send("HOURS")
    assert "between 1 and 24" in p.send("lots")[0]
    assert "cancelled" in p.send("0")[0]  # ("CANCEL" is a carrier STOP word, by design)
    assert db.scalar(select(HoursEntry)) is None


def test_proof_letter_pdf(db, sms, monkeypatch, tmp_path):
    p = _setup(db, sms, monkeypatch, tmp_path)
    assert "No hours logged" in p.send("PROOF")[0]
    p.send("HOURS")
    p.send("4")
    p.send("2")
    p.send("1")
    Phone(db, sms, number=SITE_PHONE).send("YES")
    p.send("HOURS")
    p.send("3")
    p.send("1")
    p.send("4")
    p.send("My cousin's shop")
    sms.clear()
    p.send("HOURS PROOF")
    msg = sms.last_to(TASHA)
    assert "hours record" in msg.body
    assert msg.media_urls and msg.media_urls[0].startswith("file://")
    pdf = Path(msg.media_urls[0][len("file://") :])
    assert pdf.exists() and pdf.read_bytes()[:4] == b"%PDF"
    assert pdf.stat().st_size > 1000


def test_hours_status_in_spanish(db, sms, monkeypatch, tmp_path):
    monkeypatch.setenv("DOCUMENTS_DIR", str(tmp_path))
    from app.config import get_settings

    get_settings.cache_clear()
    seed_sites(db, datetime(2026, 10, 1, tzinfo=CHICAGO))
    p = Phone(db, sms)
    p.onboard(lang="2", programs="1", dates=("11/15",), age="3", name="Maria")
    r = p.send("HORAS")
    assert "octubre" in r[0] and "0 de 80" in r[0]
