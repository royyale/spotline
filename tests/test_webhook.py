from datetime import datetime, timedelta

from sqlalchemy import select

from app.models import Document


def test_inbound_webhook_runs_engine(client, monkeypatch):
    from app.db import reset_engine

    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    from app.config import get_settings
    from app.db import get_engine
    from app.models import Base

    get_settings.cache_clear()
    reset_engine()
    Base.metadata.create_all(get_engine())

    from app.sms import get_sms_adapter

    adapter = get_sms_adapter()
    adapter.clear()
    r = client.post(
        "/sms/inbound",
        data={"From": "+13125550177", "Body": "hi", "NumMedia": "0", "MessageSid": "SM1"},
    )
    assert r.status_code == 200
    assert "<Response>" in r.text
    assert "Spotline" in adapter.last_to("+13125550177").body


def test_inbound_requires_from(client):
    r = client.post("/sms/inbound", data={"Body": "hi"})
    assert r.status_code == 400


def test_expire_documents(db, tmp_path, monkeypatch):
    from app.decoder.storage import expire_documents, store_image
    from app.models import User
    from app.security import get_crypto

    monkeypatch.setenv("DOCUMENTS_DIR", str(tmp_path))
    from app.config import get_settings

    get_settings.cache_clear()
    now = datetime(2026, 10, 16, 12, 0)
    c = get_crypto()
    user = User(phone_encrypted=c.encrypt("+13125550101"), phone_hash=c.hash("+13125550101"))
    db.add(user)
    db.flush()
    doc = store_image(user.id, b"fake", "image/jpeg", now)
    db.add(doc)
    kept = store_image(user.id, b"keep", "image/jpeg", now)
    kept.saved = True
    db.add(kept)
    db.commit()
    assert expire_documents(db, now + timedelta(days=10)) == 0
    assert expire_documents(db, now + timedelta(days=31)) == 1
    db.commit()
    docs = list(db.scalars(select(Document)))
    assert sorted(bool(d.storage_path) for d in docs) == [False, True]
    assert len(list(tmp_path.iterdir())) == 1
    get_settings.cache_clear()
