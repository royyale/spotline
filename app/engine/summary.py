"""Deterministic family summary for prompts. Never includes the phone number or anything outside
the fixed profile. Built from the DB on every call so there is no stored LLM text to drift."""

from app.engine.context import EngineContext
from app.engine.parsing import fmt_date
from app.models import User

BAND_LABEL = {
    "under_6": "under 6",
    "6_13": "6 to 13",
    "14_17": "14 to 17",
    "18_plus": "18 or older",
    "none": "no children at home",
}


def family_summary(ctx: EngineContext, user: User) -> str:
    from app.hours.service import progress

    parts = [f"First name: {user.first_name or 'unknown'}.", f"Language: {user.language.value}."]
    if user.benefits:
        items = []
        for b in user.benefits:
            due = fmt_date(b.renewal_date, "en") if b.renewal_date else "date unknown"
            items.append(f"{b.program.value} (renewal {due})")
        parts.append("Programs: " + ", ".join(items) + ".")
    else:
        parts.append("Programs: none recorded.")
    band = user.youngest_child_age_band.value if user.youngest_child_age_band else None
    parts.append(f"Youngest child: {BAND_LABEL.get(band, 'unknown')}.")
    from app.journeys.service import open_journeys

    started = open_journeys(user)
    if started:
        parts.append("Started (we check in): " + ", ".join(j.title for j in started) + ".")
    required, logged, verified = progress(ctx, user)
    parts.append(f"Hours this month: {logged:g} logged, {verified:g} confirmed, {required} needed.")
    return " ".join(parts)
