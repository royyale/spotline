"""Landing page and companion through the real HTTP app."""

import html

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import Signup


@pytest.fixture
def web(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("DOCUMENTS_DIR", str(tmp_path / "docs"))
    from app.config import get_settings
    from app.db import reset_engine
    from app.sms import get_sms_adapter

    get_settings.cache_clear()
    get_sms_adapter.cache_clear()
    reset_engine()
    from app.main import create_app

    client = TestClient(create_app())
    client.post("/sim/reset")
    yield client
    get_settings.cache_clear()
    get_sms_adapter.cache_clear()
    reset_engine()


def test_landing_is_one_screen_in_both_languages(web):
    r = web.get("/")
    assert r.status_code == 200
    assert "Benefits assume a mailbox." in r.text
    assert 'name="phone"' in r.text and ">Start<" in r.text
    assert "Texting starts when Spotline launches" in r.text  # no promise we can't keep yet
    assert "STOP" in r.text  # consent line
    es = web.get("/?lang=es").text
    assert "Los beneficios suponen un buzón." in es and ">Empezar<" in es


def test_landing_shows_the_five_sample_letters_with_real_replies(web):
    """The hero's live thing: each sample notice and, word for word, what the engine texts
    back, from the fixture results (no network). Termination and blurry letters hand off."""
    page = html.unescape(web.get("/").text)
    for name in (
        "snap_renewal",
        "medicaid_renewal",
        "snap_request_for_info",
        "snap_termination",
        "blurry_partial",
    ):
        assert f'id="pick-{name}"' in page and f"/static/img/{name}.png" in page
    assert "This is a SNAP (food benefits) renewal notice." in page
    assert "Deadline: 11/15/2026." in page
    assert "This is not legal advice." in page
    assert page.count("I'm an AI, so for this one I'm bringing in Bryson") == 2
    # The archival pictures are credited and the numbers carry their source.
    assert "Art Institute of Chicago, CC0" in page
    assert "Chicago Coalition to End Homelessness" in page
    es = html.unescape(web.get("/?lang=es").text)
    assert "Esta es una carta de renovación de SNAP (beneficios de comida)." in es
    assert "Fecha límite: 15/11/2026." in es


def test_number_with_consent_opens_companion_and_spotline_texts_first(web):
    from app.db import session_factory

    r = web.post("/start", data={"phone": "312 555 0188", "lang": "en"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/try"
    assert "spot_phone" in r.cookies
    with session_factory()() as db:
        s = db.scalar(select(Signup))
        assert s is not None and s.consent_at is not None and s.source == "web"
    page = web.get("/try")
    assert page.status_code == 200 and "You're texting Spotline" in html.unescape(page.text)
    thread = html.unescape(web.get("/sim/thread", params={"phone": "+13125550188"}).text)
    assert "I'm Spotline, an AI helper" in thread  # the hello is already waiting
    assert '<div class="text">hi</div>' not in thread  # no fake 'hi' from the family
    # And the conversation works from here
    r = web.post("/sim/send", data={"phone": "+13125550188", "body": "YES"})
    assert "What would help most right now" in r.text


def test_try_without_a_number(web):
    r = web.post("/start", data={"lang": "en"}, follow_redirects=False)
    assert r.status_code == 303
    from app.db import session_factory

    with session_factory()() as db:
        assert db.scalar(select(Signup)) is None  # nothing stored
    assert web.get("/try").status_code == 200


def test_bad_number_shows_error(web):
    r = web.post("/start", data={"phone": "hello", "lang": "en"}, follow_redirects=False)
    assert r.headers["location"].startswith("/?error=phone")
    assert "didn't look right" in html.unescape(web.get("/?error=phone").text)


def test_companion_without_cookie_redirects_home(web):
    web.cookies.clear()
    r = web.get("/try", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/"


def test_tampered_cookie_is_ignored(web):
    web.cookies.set("spot_phone", "+13125550123.deadbeef")
    r = web.get("/try", follow_redirects=False)
    assert r.status_code == 303


def test_landing_shows_the_number_and_qr_when_configured(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("TWILIO_FROM_NUMBER", "+18885550123")
    from app.config import get_settings
    from app.db import reset_engine
    from app.sms import get_sms_adapter

    get_settings.cache_clear()
    get_sms_adapter.cache_clear()
    reset_engine()
    from app.main import create_app

    c = TestClient(create_app())
    page = c.get("/").text
    assert "Text HI to (888) 555-0123" in page
    assert (
        'href="sms:+18885550123?&amp;body=hi"' in page or 'href="sms:+18885550123?&body=hi"' in page
    )
    assert "/qr.png" in page and "No phone handy" in page
    qr = c.get("/qr.png")
    assert qr.status_code == 200 and qr.content[:4] == b"\x89PNG"
    get_settings.cache_clear()
    get_sms_adapter.cache_clear()
    reset_engine()


def test_qr_404_without_a_number(web):
    assert web.get("/qr.png").status_code == 404


def test_companion_keeps_person_know_and_stop_in_reach(web):
    """From the chat, a family can reach a person, see what we know, and stop, without typing."""
    web.post("/start", data={"lang": "en"}, follow_redirects=False)
    page = html.unescape(web.get("/try").text)
    assert "Get a person" in page and '"body": "HUMAN"' in page
    assert "What do you know about me?" in page and '"body": "WHAT DO YOU KNOW"' in page
    assert "Stop texts" in page and '"body": "STOP"' in page

    web.post("/start", data={"lang": "es"}, follow_redirects=False)
    page = html.unescape(web.get("/try?lang=es").text)
    assert "Hablar con una persona" in page and '"body": "PERSONA"' in page
    assert '"body": "QUE SABES DE MI"' in page
