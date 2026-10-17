import re

from app.i18n import COPY

PLACEHOLDER = re.compile(r"{(\w+)}")


def test_every_key_has_en_and_es():
    for key, entry in COPY.items():
        assert set(entry) == {"en", "es"}, key
        assert entry["en"].strip() and entry["es"].strip(), key


def test_messages_fit_two_sms_segments():
    for key, entry in COPY.items():
        for lang, value in entry.items():
            parts = value if isinstance(value, list) else [value]
            for p in parts:
                assert len(p) <= 320, f"{key}/{lang} is {len(p)} chars"


def test_placeholders_match_across_languages():
    for key, entry in COPY.items():
        en = entry["en"] if isinstance(entry["en"], str) else " ".join(entry["en"])
        es = entry["es"] if isinstance(entry["es"], str) else " ".join(entry["es"])
        assert set(PLACEHOLDER.findall(en)) == set(PLACEHOLDER.findall(es)), key
