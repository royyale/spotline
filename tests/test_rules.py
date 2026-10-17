from datetime import date

import pytest
import yaml
from pydantic import ValidationError

from app.models import Program
from app.rules import (
    WorkStatus,
    estimate_next_renewal,
    get_rules,
    hours_progress,
    programs_with_work_requirement,
    reminder_schedule,
    upcoming_reminders,
    work_requirement_status,
)
from app.rules.loader import RULES_PATH, Rules

TODAY = date(2026, 10, 16)


def test_rules_load_and_cover_every_program_enum():
    rules = get_rules()
    assert set(rules.programs) == {p.value for p in Program}


def _walk(node, path=""):
    if isinstance(node, dict):
        yield path, node
        for k, v in node.items():
            yield from _walk(v, f"{path}.{k}" if path else k)


def test_every_rule_entry_has_source_and_last_verified():
    """CLAUDE.md rule #2, checked against the raw YAML so nothing slips past the models."""
    raw = yaml.safe_load(RULES_PATH.read_text())
    for path, node in _walk(raw):
        states_a_rule = any(
            k in node for k in ("period_months", "hours_per_month", "effective_date", "disclaimer")
        )
        if states_a_rule:
            assert "source_url" in node, f"{path} missing source_url"
            assert "last_verified" in node, f"{path} missing last_verified"
            assert node["verification"] in ("official", "secondary"), path


def test_loader_rejects_missing_source(tmp_path):
    raw = yaml.safe_load(RULES_PATH.read_text())
    del raw["programs"]["SNAP"]["renewal"]["source_url"]
    with pytest.raises(ValidationError):
        Rules.model_validate(raw)


def test_reminder_schedule_offsets():
    renewal = date(2026, 11, 30)
    slots = reminder_schedule(renewal)
    assert [s.offset_days for s in slots] == [30, 14, 7, 2]
    assert slots[0].send_on == date(2026, 10, 31)
    assert slots[-1].send_on == date(2026, 11, 28)
    assert slots[-1].kind == "t2"


def test_upcoming_reminders_drops_past_ones():
    renewal = date(2026, 10, 25)  # 9 days out
    slots = upcoming_reminders(renewal, TODAY)
    assert [s.offset_days for s in slots] == [7, 2]


def test_estimate_next_renewal_rolls_months():
    assert estimate_next_renewal("SNAP", date(2026, 10, 31)) == date(2027, 4, 28)
    assert estimate_next_renewal("Medicaid", date(2026, 3, 1)) == date(2027, 3, 1)


@pytest.mark.parametrize(
    "band,expected",
    [
        ("under_6", WorkStatus.exempt),
        ("6_13", WorkStatus.exempt),
        ("14_17", WorkStatus.subject),
        ("18_plus", WorkStatus.subject),
        ("none", WorkStatus.subject),
        (None, WorkStatus.unknown),
    ],
)
def test_snap_work_requirement_by_youngest_child(band, expected):
    r = work_requirement_status("SNAP", band, TODAY)
    assert r.status is expected
    assert r.hours_per_month == 80
    assert r.source_url and r.source_url.startswith("https://www.dhs.state.il.us")


def test_medicaid_not_in_effect_until_2027_and_routes_14_17_to_navigator():
    assert work_requirement_status("Medicaid", "none", TODAY).status is WorkStatus.not_yet_in_effect
    # An unclear case goes to the navigator even before the rule starts: never guess.
    assert work_requirement_status("Medicaid", "14_17", TODAY).status is WorkStatus.ask_navigator
    assert (
        work_requirement_status("Medicaid", "none", date(2027, 1, 1)).status is WorkStatus.subject
    )
    assert work_requirement_status("Medicaid", "6_13", date(2027, 6, 1)).status is WorkStatus.exempt
    assert (
        work_requirement_status("Medicaid", "14_17", date(2027, 6, 1)).status
        is WorkStatus.ask_navigator
    )


def test_programs_without_work_rules():
    assert work_requirement_status("WIC", "none", TODAY).status is WorkStatus.not_applicable
    assert work_requirement_status("CCAP", "none", TODAY).status is WorkStatus.not_applicable
    assert set(programs_with_work_requirement()) == {"SNAP", "Medicaid", "TANF"}


def test_hours_progress():
    p = hours_progress("SNAP", logged=52.5, verified=40)
    assert p.required == 80
    assert p.remaining == 27.5
    assert not p.met
    assert hours_progress("SNAP", 80, 80).met
