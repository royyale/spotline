"""Smoke test for the demo simulator through the real HTTP app."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def sim_client(monkeypatch, tmp_path):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("DOCUMENTS_DIR", str(tmp_path / "docs"))
    monkeypatch.setenv("SIMULATOR_ENABLED", "true")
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


def _say(client, body, phone="+13125550123"):
    r = client.post("/sim/send", data={"phone": phone, "body": body})
    assert r.status_code == 200
    return r.text


def test_simulator_demo_arc(sim_client):
    c = sim_client
    assert "Spotline" in c.get("/sim").text
    assert c.get("/sim/static/htmx.min.js").status_code == 200

    r = c.post(
        "/sim/refer",
        data={"phone": "+13125550123", "first_name": "Tasha", "referrer": "Ms. Johnson"},
    )
    assert r.status_code == 200 and "Hi Tasha" in r.text
    for msg in ["YES", "1", "SNAP, it renews 11/15", "he just turned 15"]:
        html = _say(c, msg)
    assert "80 hours" in html and "Anything else on your mind" in html

    # Photo of a termination notice -> navigator queue
    r = c.post("/sim/photo", data={"phone": "+13125550123", "fixture": "snap_termination"})
    assert "benefits are ending" in r.text
    assert "termination notice" in c.get("/sim/queue").text

    # Hours -> site phone panel -> YES
    for msg in ["HOURS", "4", "2", "1"]:
        _say(c, msg)
    site = c.get("/sim/site").text
    assert "Greater Chicago Food Depository" in site and "Reply YES" in site
    _say(c, "YES", phone="+13125550201")
    assert "confirmed your 4 hours" in c.get("/sim/thread", params={"phone": "+13125550123"}).text

    # Proof PDF is served through /sim/media
    html = _say(c, "PROOF")
    assert "hours record" in html
    start = html.rindex("/sim/media?path=")
    url = html[start : html.index('"', start)].replace("&amp;", "&")
    pdf = c.get(url)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"

    # Time travel fires reminders
    r = c.post("/sim/clock", data={"action": "set", "when": "2026-11-13"})
    assert "sent" in r.text and "reminder" in r.text
    assert "2 days" in c.get("/sim/thread", params={"phone": "+13125550123"}).text

    # Navigator replies from the queue; the family gets the text and the handoff closes
    queue_html = c.get("/sim/queue").text
    hid = queue_html.split("/sim/queue/")[1].split("/")[0]
    r = c.post(f"/sim/queue/{hid}/reply", data={"message": "Checked your case, all good."})
    assert r.status_code == 200
    assert (
        "From Bryson: Checked your case"
        in c.get("/sim/thread", params={"phone": "+13125550123"}).text
    )

    # Reset wipes everything
    c.post("/sim/reset")
    assert "Two doors" in c.get("/sim/thread", params={"phone": "+13125550123"}).text
    assert "No open handoffs" in c.get("/sim/queue").text


def test_blank_send_does_not_reach_engine(sim_client):
    c = sim_client
    c.post("/sim/refer", data={"phone": "+13125550123", "first_name": "Tasha", "referrer": "X"})
    before = c.get("/sim/thread", params={"phone": "+13125550123"}).text.count('class="bubble')
    r = c.post("/sim/send", data={"phone": "+13125550123", "body": "   "})
    assert r.status_code == 200
    after = c.get("/sim/thread", params={"phone": "+13125550123"}).text.count('class="bubble')
    assert after == before


def test_thread_markup_has_no_whitespace_padding(sim_client):
    c = sim_client
    c.post("/sim/refer", data={"phone": "+13125550123", "first_name": "Tasha", "referrer": "X"})
    html = c.get("/sim/thread", params={"phone": "+13125550123"}).text
    assert '">\n  \n  <div class="text">' not in html
    assert 'class="bubble out"><div class="text">Hi Tasha!' in html


def test_media_route_rejects_outside_paths(sim_client):
    assert sim_client.get("/sim/media", params={"path": "file:///etc/passwd"}).status_code == 404
    assert sim_client.get("/sim/media", params={"path": "http://x"}).status_code == 400


def test_navigator_page_is_the_queue_alone(sim_client):
    r = sim_client.get("/nav")
    assert r.status_code == 200
    assert "Queue" in r.text and 'hx-get="/sim/queue"' in r.text
    assert "chip" not in r.text  # no demo controls on the staff page


def test_design_system_assets_serve(sim_client):
    assert sim_client.get("/static/spotline.css").status_code == 200
    assert sim_client.get("/static/fonts/atkinson-next.woff2").status_code == 200
    assert sim_client.get("/static/fonts/fraunces-600.woff2").status_code == 200


def test_start_it_checkin_lands_in_the_simulator_thread(sim_client):
    """DEMO.md 'Start it': the way in, keep track, clock jump, check-in, DONE."""
    c = sim_client
    c.post("/sim/refer", data={"phone": "+13125550123", "first_name": "Tasha"})
    _say(c, "YES")
    html = _say(c, "I want to know more about SUN Bucks")
    assert "To start:" in html and "keep track" in html
    html = _say(c, "YES")
    assert "keeping track" in html
    r = c.post("/sim/clock", data={"action": "set", "when": "2026-10-25"})
    assert r.status_code == 200
    thread = c.get("/sim/thread", params={"phone": "+13125550123"}).text
    assert "did you get a chance to start" in thread.lower()
    html = _say(c, "DONE")
    assert "real win" in html
    c.post("/sim/clock", data={"action": "reset"})


def test_staff_password_gates_console_and_nav_but_not_the_chat(monkeypatch, tmp_path):
    """In a public deployment STAFF_PASSWORD protects the console, reset and /nav. The chat's own
    endpoints stay open because /try depends on them."""
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    monkeypatch.setenv("DOCUMENTS_DIR", str(tmp_path / "docs"))
    monkeypatch.setenv("SIMULATOR_ENABLED", "true")
    monkeypatch.setenv("STAFF_PASSWORD", "open-sesame")
    from app.config import get_settings
    from app.db import reset_engine
    from app.sms import get_sms_adapter

    get_settings.cache_clear()
    get_sms_adapter.cache_clear()
    reset_engine()
    from app.main import create_app

    client = TestClient(create_app())
    try:
        for path in ("/sim", "/nav", "/sim/queue", "/sim/stats"):
            assert client.get(path).status_code == 401, path
        assert client.post("/sim/reset").status_code == 401
        assert client.post("/sim/reset", auth=("staff", "wrong")).status_code == 401
        assert client.post("/sim/reset", auth=("staff", "open-sesame")).status_code == 200
        assert client.get("/nav", auth=("anyone", "open-sesame")).status_code == 200
        # The family's door and chat are open.
        assert client.get("/").status_code == 200
        r = client.post("/sim/send", data={"phone": "+13125550177", "body": "hi"})
        assert r.status_code == 200
        assert client.get("/sim/thread", params={"phone": "+13125550177"}).status_code == 200
    finally:
        get_settings.cache_clear()
        get_sms_adapter.cache_clear()
        reset_engine()
