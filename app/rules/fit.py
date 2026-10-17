"""Does a listing fit this family? Deterministic, from the listing's `fit` rules and the profile.

Never says "you qualify". Returns fits / no_fit (with a plain reason) / unknown (what we'd need
to ask). The copy layer turns that into "might fit" / "doesn't fit right now" / one question.
"""

from dataclasses import dataclass
from typing import Literal

from app.models import User

Status = Literal["fits", "no_fit", "unknown"]

BAND_PLAIN = {
    "under_6": "under 6",
    "6_13": "6 to 13",
    "14_17": "14 to 17",
    "18_plus": "18 or older",
    "none": "no kids at home",
}


@dataclass(frozen=True)
class FitResult:
    status: Status
    reason: str = ""  # plain words, for the family
    missing: str | None = None  # fact key we'd need: "youngest" | "kids_ages" | ...


def check_fit(fit: dict | None, user: User) -> FitResult:
    fit = fit or {}
    bands = fit.get("age_bands") or []
    programs_any = fit.get("programs_any") or []
    facts_needed = fit.get("facts") or []

    if bands:
        band = user.youngest_child_age_band.value if user.youngest_child_age_band else None
        if band is None:
            return FitResult("unknown", missing="youngest")
        if band not in bands:
            wanted = ", ".join(BAND_PLAIN[b] for b in bands)
            return FitResult("no_fit", reason=f"it's for families whose youngest is {wanted}")
    if programs_any:
        have = {b.program.value for b in user.benefits}
        if not have & set(programs_any):
            return FitResult("no_fit", reason=f"it's for families on {' or '.join(programs_any)}")
    for key in facts_needed:
        if not any(f.fact_key == key and f.confirmed_at for f in user.facts):
            return FitResult("unknown", missing=key)
    return FitResult("fits")
