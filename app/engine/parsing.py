"""Small, forgiving parsers for what people actually type."""

import re
import unicodedata
from datetime import date

from app.models import AgeBand, Program

PROGRAM_BY_NUMBER = {
    "1": Program.SNAP,
    "2": Program.MEDICAID,
    "3": Program.WIC,
    "4": Program.TANF,
    "5": Program.CCAP,
}
AGE_BAND_BY_NUMBER = {
    "1": AgeBand.under_6,
    "2": AgeBand.six_to_13,
    "3": AgeBand.fourteen_to_17,
    "4": AgeBand.eighteen_plus,
    "5": AgeBand.no_children,
}


def normalize(text: str | None) -> str:
    """Uppercase, strip accents and punctuation, collapse whitespace. 'Sí!' -> 'SI'."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^\w\s/]", " ", text)
    return " ".join(text.upper().split())


def first_word(text: str) -> str:
    n = normalize(text)
    return n.split(" ", 1)[0] if n else ""


def parse_number_list(text: str, allowed: set[str]) -> list[str] | None:
    """'1 2', '1,2', '12' -> ['1','2']. Returns None if anything isn't allowed."""
    if not re.fullmatch(r"[\d\s,.;/and&y]*", (text or "").strip().lower()) or not text:
        return None  # free text like "SNAP, due 11/15" is not a menu pick
    digits = re.findall(r"\d", text)
    if not digits:
        return None
    seen: list[str] = []
    for d in digits:
        if d not in allowed:
            return None
        if d not in seen:
            seen.append(d)
    return seen


_DATE = re.compile(r"^\s*(\d{1,2})\s*[/\-.]\s*(\d{1,2})(?:\s*[/\-.]\s*(\d{2}|\d{4}))?\s*$")


def parse_date(text: str, today: date, prefer_past: bool = False) -> date | None:
    """M/D, M/D/YY, M/D/YYYY.

    A month/day with no year is the next occurrence on or after today (deadlines), or with
    prefer_past the most recent occurrence on or before today (hours already worked).
    """
    m = _DATE.match(text or "")
    if not m:
        return None
    month, day, year = int(m.group(1)), int(m.group(2)), m.group(3)
    try:
        if year is None:
            candidate = date(today.year, month, day)
            if prefer_past and candidate > today:
                candidate = date(today.year - 1, month, day)
            elif not prefer_past and candidate < today:
                candidate = date(today.year + 1, month, day)
            return candidate
        y = int(year)
        if y < 100:
            y += 2000
        return date(y, month, day)
    except ValueError:
        return None


def fmt_date(d: date, lang: str) -> str:
    return f"{d.day}/{d.month}/{d.year}" if lang == "es" else f"{d.month}/{d.day}/{d.year}"
