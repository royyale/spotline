from pathlib import Path

import pytest
from sqlalchemy import select

from app.decoder.client import FallbackNoticeDecoder, FixtureNoticeDecoder, image_hash
from app.decoder.schema import DecodedNotice
from app.engine.users import find_user
from app.models import Document, Handoff, Program, Reminder
from tests.helpers import TASHA, Phone

NOTICES = Path(__file__).parent / "fixtures" / "notices"


def url(name: str) -> str:
    return f"file://{NOTICES / name}"


def test_fixture_decoder_knows_every_sample():
    dec = FixtureNoticeDecoder()
    for png in NOTICES.glob("*.png"):
        out = dec.decode(png.read_bytes(), "image/png", "en")
        assert isinstance(out, DecodedNotice), png.name
        assert (
            dec.decode(png.read_bytes(), "image/png", "es").action_required != out.action_required
        )


def test_fixture_decoder_returns_none_for_unknown_image():
    assert FixtureNoticeDecoder().decode(b"not a known image", "image/png", "en") is None


class _Failing:
    name = "failing"

    def decode(self, *_):
        return None


def test_fallback_chain_uses_fixture_when_live_fails():
    dec = FallbackNoticeDecoder([_Failing(), FixtureNoticeDecoder()])
    data = (NOTICES / "snap_renewal.png").read_bytes()
    assert dec.decode(data, "image/png", "en").program == "SNAP"
    assert dec.last_used == "fixture"


def test_schema_handoff_rules():
    base = dict(program="SNAP", notice_type="renewal", action_required="x", confidence=0.9)
    assert not DecodedNotice(**base).needs_handoff
    assert DecodedNotice(**{**base, "confidence": 0.69}).needs_handoff
    assert DecodedNotice(**{**base, "notice_type": "denial"}).needs_handoff
    assert DecodedNotice(**{**base, "notice_type": "termination"}).needs_handoff
    with pytest.raises(ValueError):
        DecodedNotice(**{**base, "confidence": 1.5})


def test_letter_renewal_updates_date_and_reminders(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("SKIP",), age="2")
    sms.clear()
    replies = p.send("", media=[url("snap_renewal.png")])
    assert "SNAP" in replies[0] and "renewal notice" in replies[0]
    assert "Deadline: 11/15/2026" in replies[0]
    assert "1-800-843-6154" in replies[0]
    assert "not legal advice" in replies[0]
    assert "saved 11/15/2026" in replies[1]
    user = find_user(db, TASHA)
    snap = next(b for b in user.benefits if b.program is Program.SNAP)
    assert str(snap.renewal_date) == "2026-11-15"
    assert snap.source.value == "letter"
    assert len(snap.reminders) == 4
    doc = db.scalar(select(Document))
    assert doc.doc_type == "renewal" and doc.confidence >= 0.9
    assert doc.extracted_json["program"] == "SNAP"
    assert db.scalar(select(Handoff)) is None


def test_letter_adds_program_family_did_not_list(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    p.send("", media=[url("medicaid_renewal.png")])
    user = find_user(db, TASHA)
    assert {b.program for b in user.benefits} == {Program.SNAP, Program.MEDICAID}


def test_termination_creates_handoff(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    sms.clear()
    replies = p.send("LETTER")
    assert "photo" in replies[0]
    replies = p.send("", media=[url("snap_termination.png")])
    assert "benefits are ending" in replies[0]
    assert "Bryson" in replies[1]  # handoff copy
    h = db.scalar(select(Handoff))
    assert h is not None and "termination" in h.reason
    assert h.document_id is not None
    # renewal date untouched by a termination notice
    user = find_user(db, TASHA)
    assert str(user.benefits[0].renewal_date) == "2026-11-15"
    assert user.conversation_state == "active"


def test_low_confidence_creates_handoff_in_spanish(db, sms):
    p = Phone(db, sms)
    p.onboard(lang="2", programs="1", dates=("11/15",), age="2", name="Maria")
    sms.clear()
    replies = p.send("", media=[url("blurry_partial.png")])
    assert "Solo puedo ver parte" in replies[0]
    assert "No tiene fecha límite" in replies[0]
    h = db.scalar(select(Handoff))
    assert "low confidence" in h.reason


def test_request_for_info_does_not_change_renewal(db, sms):
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    before = db.scalars(select(Reminder)).all()
    replies = p.send("", media=[url("snap_request_for_info.png")])
    assert "request for documents" in replies[0] and "10/30/2026" in replies[0]
    assert len(replies) == 1
    assert len(db.scalars(select(Reminder)).all()) == len(before)


def test_unknown_image_goes_to_navigator(db, sms, tmp_path):
    bogus = tmp_path / "x.png"
    bogus.write_bytes(b"\x89PNG not really")
    p = Phone(db, sms)
    p.onboard(programs="1", dates=("11/15",), age="2")
    sms.clear()
    replies = p.send("", media=[f"file://{bogus}"])
    assert "couldn't read" in replies[0]
    assert db.scalar(select(Handoff)).reason.startswith("Notice could not be decoded")


def test_image_hash_stable():
    data = (NOTICES / "snap_renewal.png").read_bytes()
    assert image_hash(data) == image_hash(bytes(data))
