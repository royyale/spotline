from app.sms.adapter import OutboundMessage


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_fake_sms_records(sms):
    sid = sms.send(OutboundMessage(to="+13125550100", body="hi"))
    assert sid.startswith("FAKE")
    assert sms.last_to("+13125550100").body == "hi"
