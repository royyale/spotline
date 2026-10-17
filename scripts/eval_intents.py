"""Run the intent eval set against the live classifier and score it.

Scores intent accuracy, slot accuracy for stated slots, and whether confidence lands in the
same band (act / guess / ignore). Run: uv run python scripts/eval_intents.py
"""

import json
import sys
from datetime import date

from app.config import get_settings
from app.engine.intent import CONFIDENT, FIXTURE_PATH, GUESS, ClaudeIntentClassifier, IntentResult

CONTEXT = (
    "First name: Tasha. Language: en. Programs: SNAP (renewal 11/15/2026), Medicaid (date "
    "unknown). Youngest child: 14 to 17. Hours this month: 4 logged, 4 confirmed, 80 needed."
)
TODAY = date(2026, 10, 16)
SLOTS = (
    "program",
    "renewal_date",
    "hours",
    "hours_date",
    "activity",
    "youngest_child_band",
    "goal",
)


def band(c: float) -> str:
    return "act" if c >= CONFIDENT else "guess" if c >= GUESS else "ignore"


def main() -> int:
    s = get_settings()
    if not s.anthropic_api_key:
        print("ANTHROPIC_API_KEY not set")
        return 1
    clf = ClaudeIntentClassifier(s.anthropic_api_key, s.intent_model)
    rows = json.loads(FIXTURE_PATH.read_text())
    ok_intent = ok_band = ok_slots = n_slots = 0
    print("| text | expected | live | conf | band | slots |")
    print("|---|---|---|---|---|---|")
    for row in rows:
        exp = IntentResult.model_validate(row["expected"])
        live = clf.classify(row["text"], CONTEXT, TODAY)
        if live is None:
            print(f"| {row['text']} | {exp.intent} | NONE | | | |")
            continue
        intent_ok = live.intent == exp.intent
        band_ok = band(live.confidence) == band(exp.confidence)
        slot_notes = []
        for slot in SLOTS:
            want = getattr(exp, slot)
            if want is None:
                continue
            n_slots += 1
            got = getattr(live, slot)
            if got == want:
                ok_slots += 1
            else:
                slot_notes.append(f"{slot}: {got} != {want}")
        ok_intent += intent_ok
        ok_band += band_ok
        mark = "" if intent_ok else " **MISS**"
        print(
            f"| {row['text']} | {exp.intent} | {live.intent}{mark} | {live.confidence:.2f} | "
            f"{band(live.confidence)}{'' if band_ok else ' (exp ' + band(exp.confidence) + ')'} | "
            f"{'; '.join(slot_notes) or 'ok'} |"
        )
    n = len(rows)
    print(f"\nintent accuracy: {ok_intent}/{n}   confidence band: {ok_band}/{n}")
    print(f"slots: {ok_slots}/{n_slots}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
