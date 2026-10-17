"""Deterministic rule evaluation. No LLM anywhere in this module.

Everything here returns plain data plus the source URL it came from, so copy that states a rule
can cite it (compliance checklist: "every reply that states a rule includes the disclaimer").
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import StrEnum

from app.rules.loader import NoWorkRequirement, ProgramRules, Rules, WorkRequirement, get_rules


@dataclass(frozen=True)
class ReminderSlot:
    offset_days: int
    send_on: date

    @property
    def kind(self) -> str:
        return f"t{self.offset_days}"


def reminder_schedule(renewal_date: date, rules: Rules | None = None) -> list[ReminderSlot]:
    """All reminder dates for a renewal, earliest first. Caller filters out ones already past."""
    rules = rules or get_rules()
    slots = [
        ReminderSlot(offset_days=d, send_on=renewal_date - timedelta(days=d))
        for d in sorted(rules.reminders.offsets_days, reverse=True)
    ]
    return slots


def upcoming_reminders(
    renewal_date: date, today: date, rules: Rules | None = None
) -> list[ReminderSlot]:
    """Reminders that still make sense to send: send_on >= today and before the renewal date."""
    return [s for s in reminder_schedule(renewal_date, rules) if today <= s.send_on < renewal_date]


def estimate_next_renewal(program: str, from_date: date, rules: Rules | None = None) -> date:
    """Best-effort next renewal when the family doesn't know their date. Flagged as an estimate."""
    rules = rules or get_rules()
    months = rules.program(program).renewal.period_months
    month = from_date.month - 1 + months
    year = from_date.year + month // 12
    month = month % 12 + 1
    day = min(from_date.day, 28)
    return date(year, month, day)


class WorkStatus(StrEnum):
    not_applicable = "not_applicable"  # program has no work requirement
    not_yet_in_effect = "not_yet_in_effect"
    exempt = "exempt"
    subject = "subject"
    ask_navigator = "ask_navigator"
    unknown = "unknown"  # we don't have the youngest child's age band yet


@dataclass(frozen=True)
class WorkRequirementResult:
    program: str
    status: WorkStatus
    hours_per_month: int | None
    effective_date: date | None
    source_url: str | None
    reason: str
    other_exemptions: list[str] = field(default_factory=list)
    time_limit_note: str | None = None
    activity_note: str | None = None
    report_how: str | None = None


def work_requirement_status(
    program: str,
    youngest_child_band: str | None,
    today: date,
    rules: Rules | None = None,
) -> WorkRequirementResult:
    """Decide whether a parent is subject to a program's work requirement.

    Uses only the youngest child's age band. We don't collect the adult's age; the copy layer
    tells people 65+ (SNAP) / on Medicare (Medicaid) that they're exempt.
    """
    rules = rules or get_rules()
    prog: ProgramRules = rules.program(program)
    wr = prog.work_requirement
    if isinstance(wr, NoWorkRequirement):
        return WorkRequirementResult(
            program, WorkStatus.not_applicable, None, None, None, "no work requirement"
        )
    assert isinstance(wr, WorkRequirement)
    common = dict(
        program=program,
        hours_per_month=wr.hours_per_month,
        effective_date=wr.effective_date,
        source_url=str(wr.source_url),
        other_exemptions=list(wr.other_exemptions),
        time_limit_note=wr.time_limit.note if wr.time_limit else None,
        activity_note=wr.activity_note,
        report_how=wr.report_how,
    )
    if youngest_child_band is None:
        return WorkRequirementResult(status=WorkStatus.unknown, reason="age band unknown", **common)
    if youngest_child_band in wr.exempt_youngest_child_bands:
        return WorkRequirementResult(
            status=WorkStatus.exempt,
            reason="household includes a child age 13 or younger",
            **common,
        )
    # Unclear cases go to a person first, even before the rule starts: never guess.
    if youngest_child_band in wr.navigator_youngest_child_bands:
        return WorkRequirementResult(
            status=WorkStatus.ask_navigator,
            reason="depends on which eligibility group the parent is in",
            **common,
        )
    if today < wr.effective_date:
        return WorkRequirementResult(
            status=WorkStatus.not_yet_in_effect,
            reason=f"rule starts {wr.effective_date.isoformat()}",
            **common,
        )
    if youngest_child_band in wr.subject_youngest_child_bands:
        return WorkRequirementResult(
            status=WorkStatus.subject, reason="no child 13 or younger in household", **common
        )
    return WorkRequirementResult(
        status=WorkStatus.ask_navigator, reason="age band not covered by rule", **common
    )


@dataclass(frozen=True)
class HoursProgress:
    program: str
    required: int
    logged: float
    verified: float

    @property
    def remaining(self) -> float:
        return max(0.0, self.required - self.logged)

    @property
    def met(self) -> bool:
        return self.logged >= self.required


def hours_progress(
    program: str, logged: float, verified: float, rules: Rules | None = None
) -> HoursProgress:
    rules = rules or get_rules()
    wr = rules.program(program).work_requirement
    required = wr.hours_per_month if isinstance(wr, WorkRequirement) else 0
    return HoursProgress(program=program, required=required, logged=logged, verified=verified)


def programs_with_work_requirement(rules: Rules | None = None) -> list[str]:
    rules = rules or get_rules()
    return [k for k, p in rules.programs.items() if isinstance(p.work_requirement, WorkRequirement)]
