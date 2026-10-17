import pytest

from app.security import get_crypto, normalize_phone, redact


def test_encrypt_roundtrip_and_stable_hash():
    c = get_crypto()
    token = c.encrypt("+13125550100")
    assert token != "+13125550100"
    assert c.decrypt(token) == "+13125550100"
    assert c.hash("+13125550100") == c.hash("+13125550100")
    assert c.hash("+13125550100") != c.hash("+13125550101")


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("3125550100", "+13125550100"),
        ("(312) 555-0100", "+13125550100"),
        ("1-312-555-0100", "+13125550100"),
        ("+13125550100", "+13125550100"),
        ("+52 55 1234 5678", "+525512345678"),
    ],
)
def test_normalize_phone(raw, expected):
    assert normalize_phone(raw) == expected


def test_normalize_phone_rejects_garbage():
    with pytest.raises(ValueError):
        normalize_phone("hello")


def test_redact_hides_identifiers():
    body = "call 312-555-0100, my ssn 123-45-6789, case #0012345678, mail me@x.org"
    out = redact(body)
    assert "312-555-0100" not in out
    assert "123-45-6789" not in out
    assert "0012345678" not in out
    assert "me@x.org" not in out
    assert "call" in out


def test_redact_keeps_short_numbers():
    assert redact("I worked 8 hours on 10/12") == "I worked 8 hours on 10/12"
