"""Natural-language understanding for free text. Claude picks which deterministic action to run
and fills in slots; it never decides eligibility. English only for now (Spanish uses keywords).

Fallback order: live Claude -> fixture (tests/fixtures/intents.json) -> None (keyword behavior).
"""

import json
import logging
from datetime import date
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, Field

from app.engine.parsing import normalize

log = logging.getLogger(__name__)

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "intents.json"

Intent = Literal[
    "greeting",  # hi, thanks, ok
    "decode_letter",  # wants to send or understand a letter/notice
    "log_hours",  # reports work/volunteer/training hours
    "hours_status",  # asks how many hours they have
    "proof_letter",  # wants the hours record/letter
    "show_dates",  # asks when something is due
    "add_program",  # mentions a benefit they have that we should track (maybe with a date)
    "update_child_age",  # youngest child's age changed / given
    "ask_question",  # a question about rules, benefits, what a word means
    "talk_to_person",  # wants a human
    "menu",  # what can you do
    "set_goal",  # looking for work, training, housing, a kids program
    "explore",  # wants to see what's out there for a need (food, bills, legal help...)
    "start_program",  # wants to sign up for / apply for / get a specific program or listing
    "renewal_done",  # says they finished/renewed/got approved
    "crisis",  # danger, abuse, self-harm, a child at risk, medical emergency (backstop)
    "yes",
    "no",
    "unknown",
]

CONFIDENT = 0.6  # at or above: act
GUESS = 0.3  # between GUESS and CONFIDENT: offer one best guess


class IntentResult(BaseModel):
    intent: Intent
    confidence: float = Field(ge=0.0, le=1.0)
    program: Literal["SNAP", "Medicaid", "WIC", "TANF", "CCAP"] | None = None
    renewal_date: date | None = Field(
        default=None, description="A renewal/due date the person stated. Never inferred."
    )
    hours: float | None = Field(default=None, ge=0, le=24)
    hours_date: date | None = Field(
        default=None, description="The day the hours were worked, if stated. Null means today."
    )
    activity: Literal["work", "volunteer", "training"] | None = None
    site_name: str | None = Field(default=None, description="Where the hours happened, verbatim.")
    youngest_child_band: Literal["under_6", "6_13", "14_17", "18_plus", "none"] | None = None
    goal: Literal["job", "training", "kids_program", "housing"] | None = None
    need: (
        Literal[
            "food",
            "health",
            "kids_school",
            "bills_money",
            "housing",
            "work_training",
            "phone_internet",
            "legal",
        ]
        | None
    ) = Field(default=None, description="The need an explore request is about.")
    kids_ages: str | None = Field(
        default=None, description="Ages of their kids as stated, e.g. '9 and 15'. Verbatim."
    )
    question: str | None = Field(default=None, description="The question, rephrased in one line.")
    listing_query: str | None = Field(
        default=None,
        description="For start_program: the program or listing in their words, e.g. 'SUN Bucks'.",
    )


SYSTEM_PROMPT = """You are the understanding layer of Spotline, a text-message service that helps \
Chicago families keep SNAP, Medicaid and other benefits. You read one incoming text and decide \
which action the service should take. You do not answer the person. You never decide whether \
anyone qualifies for anything.

Pick exactly one intent from the list. Fill in only the slots the person actually stated. Dates: \
resolve month/day to the nearest sensible date given today's date (renewals in the future, hours \
in the past). Child ages map to bands: under 6, 6 to 13, 14 to 17, 18 or older, or no children at \
home. Program names: food stamps / LINK card / EBT mean SNAP; medical card / HealthChoice / \
CountyCare / Meridian mean Medicaid; cash assistance means TANF; child care help means CCAP.

Asking whether a job, class, training, housing, or a program for their kids exists for them is \
set_goal (with the goal slot), not ask_question. Questions about benefit rules are ask_question. \
Asking what help exists for a need (food this week, a light bill, a lawyer, a phone, housing) \
is explore with the need slot. Saying a renewal went through, got approved, or is done is \
renewal_done. Wanting to sign up for, apply for, start, get, or know more about one \
specific program or listing (SUN Bucks, LIHEAP, SNAP, a camp, a bus pass) is start_program: \
fill program if it is one of ours, and always fill listing_query with their words for it. \
Any sign of danger, abuse, self-harm, a child at risk, or a medical emergency is \
crisis, even if unsure.

Confidence is how sure you are the intent is right. Short or vague texts get low confidence. \
Anything that could be read two ways gets below 0.6. Never put a Social Security number, case \
number, or address in any field."""


class IntentClassifier(Protocol):
    name: str

    def classify(self, text: str, context: str, today: date) -> IntentResult | None: ...


class ClaudeIntentClassifier:
    name = "claude"

    def __init__(self, api_key: str, model: str) -> None:
        import anthropic

        self._client = anthropic.Anthropic(api_key=api_key, timeout=20.0, max_retries=1)
        self._model = model

    def classify(self, text: str, context: str, today: date) -> IntentResult | None:
        import anthropic

        try:
            response = self._client.messages.parse(
                model=self._model,
                max_tokens=512,
                system=[
                    {
                        "type": "text",
                        "text": SYSTEM_PROMPT,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[
                    {
                        "role": "user",
                        "content": (
                            f"Today: {today.isoformat()}\nFamily: {context}\n"
                            f"Incoming text: {text.strip()[:500]}"
                        ),
                    }
                ],
                output_format=IntentResult,
            )
        except anthropic.APIStatusError as e:
            log.warning("intent API error %s: %s", e.status_code, e.message)
            return None
        except Exception as e:  # connection, timeout, or a reply we couldn't parse: keywords
            log.warning("intent failed: %s", type(e).__name__)
            return None
        if response.stop_reason == "refusal" or response.parsed_output is None:
            return None
        return response.parsed_output


class FixtureIntentClassifier:
    """Canned results keyed by normalized text. The eval set doubles as the test fixture."""

    name = "fixture"

    def __init__(self, path: Path | None = None) -> None:
        path = path or FIXTURE_PATH
        self._by_text: dict[str, dict] = {}
        if path.exists():
            for row in json.loads(path.read_text()):
                self._by_text[normalize(row["text"])] = row["expected"]

    def classify(self, text: str, context: str, today: date) -> IntentResult | None:
        data = self._by_text.get(normalize(text))
        return IntentResult.model_validate(data) if data else None


class FallbackIntentClassifier:
    name = "fallback"

    def __init__(self, classifiers: list[IntentClassifier]) -> None:
        self._chain = classifiers
        self.last_used: str | None = None

    def classify(self, text: str, context: str, today: date) -> IntentResult | None:
        for c in self._chain:
            r = c.classify(text, context, today)
            if r is not None:
                self.last_used = c.name
                return r
        self.last_used = None
        return None


def build_classifier(settings) -> IntentClassifier:
    chain: list[IntentClassifier] = []
    if settings.anthropic_api_key:
        chain.append(ClaudeIntentClassifier(settings.anthropic_api_key, settings.intent_model))
    chain.append(FixtureIntentClassifier())
    return FallbackIntentClassifier(chain)


def get_classifier(ctx) -> IntentClassifier:
    c = ctx.extras.get("intent")
    if c is None:
        c = build_classifier(ctx.settings)
        ctx.extras["intent"] = c
    return c
