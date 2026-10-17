"""Load and validate rules/benefits.yaml.

Validation enforces CLAUDE.md rule #2: every rule entry has `source_url` and `last_verified`.
"""

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

RULES_PATH = Path(__file__).resolve().parents[2] / "rules" / "benefits.yaml"

Verification = Literal["official", "secondary"]
AgeBandKey = Literal["under_6", "6_13", "14_17", "18_plus", "none"]


class Sourced(BaseModel):
    """Anything that states a rule must say where it came from and when we checked."""

    model_config = ConfigDict(extra="allow")

    source_url: HttpUrl
    secondary_source_url: HttpUrl | None = None
    last_verified: date
    verification: Verification
    verify_note: str | None = None


class Localized(BaseModel):
    en: str
    es: str


class General(Sourced):
    abe_url: HttpUrl
    abe_phone: str
    abe_tty: str
    fcrc_locator_url: HttpUrl
    disclaimer: Localized


class Renewal(Sourced):
    period_months: int = Field(gt=0, le=36)
    how: str
    grace_note: str
    period_months_aca_adult_from: date | None = None
    period_months_aca_adult: int | None = None


class TimeLimit(BaseModel):
    months_allowed: int
    period_start: date
    period_end: date
    note: str


class WorkRequirement(Sourced):
    applies: Literal[True] = True
    effective_date: date
    adult_age_min: int | None = None
    adult_age_max: int | None = None
    hours_per_month: int
    hours_per_week: int | None = None
    hours_per_week_if_youngest_under_6: int | None = None
    income_alternative_monthly_usd: int | None = None
    exempt_youngest_child_bands: list[AgeBandKey] = Field(default_factory=list)
    subject_youngest_child_bands: list[AgeBandKey] = Field(default_factory=list)
    navigator_youngest_child_bands: list[AgeBandKey] = Field(default_factory=list)
    qualifying_activities: list[Literal["work", "volunteer", "training"]]
    activity_note: str
    other_exemptions: list[str] = Field(default_factory=list)
    time_limit: TimeLimit | None = None
    compliance_note: str | None = None
    report_how: str


class NoWorkRequirement(BaseModel):
    applies: Literal[False]


class ProgramRules(BaseModel):
    name: Localized
    agency: str
    help_phone: str
    help_url: HttpUrl
    renewal: Renewal
    work_requirement: WorkRequirement | NoWorkRequirement


class Reminders(BaseModel):
    offsets_days: list[int] = Field(min_length=1)


class Glossary(Sourced):
    model_config = ConfigDict(extra="allow")


class Rules(BaseModel):
    version: int
    state: str
    last_reviewed: date
    reminders: Reminders
    general: General
    glossary: Glossary | None = None
    programs: dict[str, ProgramRules]

    def program(self, key: str) -> ProgramRules:
        try:
            return self.programs[key]
        except KeyError as e:
            raise KeyError(f"unknown program {key!r}; known: {sorted(self.programs)}") from e


def load_rules(path: Path | None = None) -> Rules:
    with open(path or RULES_PATH, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    return Rules.model_validate(raw)


@lru_cache
def get_rules() -> Rules:
    return load_rules()
