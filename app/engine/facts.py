"""Profile facts the family has seen us remember (VOICE.md section 2, rules 8 and 9).

A fact is created unconfirmed when we reflect it back ("Got it, I'll remember your son is 9").
It becomes confirmed when the family's next text isn't a correction. WHAT DO YOU KNOW lists
everything in plain words; FORGET removes one thing; DELETE removes everything.
"""

from datetime import datetime

from app.engine.context import EngineContext
from app.engine.parsing import fmt_date
from app.models import Fact, FactSource, User

# fact_key -> (plain label, what it unlocks). Only these keys may be stored.
FACT_KEYS: dict[str, tuple[str, str]] = {
    "name": ("what to call you", "friendlier messages"),
    "kids_ages": ("your kids' ages", "programs that fit your kids"),
    "neighborhood": ("the part of Chicago you're in", "things close to you"),
    "work_schedule": ("when you usually work", "shifts and classes that fit your hours"),
    "school": ("where your kids go to school", "school rights and programs"),
}

BAND_PLAIN = {
    "under_6": "under 6",
    "6_13": "6 to 13",
    "14_17": "14 to 17",
    "18_plus": "18 or older",
    "none": "no kids at home",
}


def remember(
    ctx: EngineContext,
    user: User,
    fact_key: str,
    value: str,
    source: FactSource = FactSource.said,
    confirmed: bool = False,
) -> Fact:
    """Store or replace a fact. Unconfirmed until the family has seen it reflected back."""
    if fact_key not in FACT_KEYS:
        raise ValueError(f"unknown fact key {fact_key!r}")
    value = value.strip()[:300]
    for f in user.facts:
        if f.fact_key == fact_key:
            f.value = value
            f.source = source
            f.confirmed_at = ctx.now if confirmed else None
            return f
    f = Fact(
        fact_key=fact_key,
        value=value,
        source=source,
        unlocks=FACT_KEYS[fact_key][1],
        confirmed_at=ctx.now if confirmed else None,
        created_at=ctx.now,
    )
    user.facts.append(f)
    ctx.db.flush()
    return f


def confirm_pending(user: User, now: datetime) -> int:
    """Called when the family's next text isn't a correction."""
    n = 0
    for f in user.facts:
        if f.confirmed_at is None:
            f.confirmed_at = now
            n += 1
    return n


def forget_pending(user: User) -> int:
    """Called on NO inside the undo window: drop anything they haven't accepted."""
    pending = [f for f in user.facts if f.confirmed_at is None]
    for f in pending:
        user.facts.remove(f)
    return len(pending)


def get(user: User, fact_key: str) -> str | None:
    for f in user.facts:
        if f.fact_key == fact_key and f.confirmed_at is not None:
            return f.value
    return None


def known_items(ctx: EngineContext, user: User) -> list[tuple[str, str, str]]:
    """Everything we hold about the family, as (slot, plain label, plain value) in their words.

    Includes the structured columns, not just the facts table, because to the family it's all
    'what you know about me'.
    """
    lang = user.language.value
    items: list[tuple[str, str, str]] = []
    if user.first_name:
        items.append(("name", "your name", user.first_name))
    items.append(("language", "your language", "English" if lang == "en" else "español"))
    for b in user.benefits:
        label = getattr(ctx.rules.program(b.program.value).name, lang)
        due = fmt_date(b.renewal_date, lang) if b.renewal_date else "date unknown"
        items.append((f"benefit:{b.program.value}", label, f"renews {due}"))
    if user.youngest_child_age_band:
        items.append(
            (
                "youngest",
                "your youngest child's age",
                BAND_PLAIN[user.youngest_child_age_band.value],
            )
        )
    from app.journeys.service import open_journeys

    for j in open_journeys(user):
        items.append((f"journey:{j.id}", "something you started", j.title))
    for g in user.goals:
        if g.closed_at is None:
            items.append(
                (
                    f"goal:{g.kind.value}",
                    "something you're looking for",
                    g.kind.value.replace("_", " & "),
                )
            )
    for f in user.facts:
        if f.confirmed_at is not None and f.fact_key != "name":
            items.append((f"fact:{f.fact_key}", FACT_KEYS[f.fact_key][0], f.value))
    return items


def forget_slot(ctx: EngineContext, user: User, slot: str) -> bool:
    """Remove one known item by slot id. Returns True if something was removed."""
    if slot == "name":
        if not user.first_name:
            return False
        user.first_name = None
        return True
    if slot == "youngest":
        if user.youngest_child_age_band is None:
            return False
        user.youngest_child_age_band = None
        return True
    if slot.startswith("benefit:"):
        key = slot.split(":", 1)[1]
        for b in list(user.benefits):
            if b.program.value == key:
                user.benefits.remove(b)
                return True
        return False
    if slot.startswith("goal:"):
        key = slot.split(":", 1)[1]
        for g in user.goals:
            if g.kind.value == key and g.closed_at is None:
                g.closed_at = ctx.now
                return True
        return False
    if slot.startswith("fact:"):
        key = slot.split(":", 1)[1]
        for f in list(user.facts):
            if f.fact_key == key:
                user.facts.remove(f)
                return True
        return False
    return False
