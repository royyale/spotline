"""Open questions answered only from rules/benefits.yaml. AI explains, rules decide.

The model sees the relevant rules entries as text and must answer from them alone. If the rules
don't cover the question it says so and the question goes to the navigator. Every answer gets
the disclaimer appended by template, never by the model.
"""

import json
import logging
from pathlib import Path
from typing import Protocol

import yaml
from pydantic import BaseModel, Field

from app.engine import commands
from app.engine.context import EngineContext
from app.engine.parsing import normalize
from app.i18n import t
from app.models import User
from app.rules.loader import RULES_PATH

log = logging.getLogger(__name__)

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "answers.json"
MAX_ANSWER_CHARS = 240


class Answer(BaseModel):
    answer: str = Field(description="1 to 3 short sentences, plain English, 5th-grade level.")
    answered_from_rules: bool = Field(
        description="True only if the rules text provided actually answers the question."
    )
    programs_cited: list[str] = Field(default_factory=list)
    needs_navigator: bool = Field(
        default=False,
        description="True if the answer depends on this family's specific case or is uncertain.",
    )


SYSTEM_PROMPT = """You explain benefit rules to a Chicago parent over text message. You will be \
given the only rules you may use, as text, plus a short family context and a question.

Hard rules:
- Answer ONLY from the rules text. If it does not answer the question, set answered_from_rules \
to false and write one sentence saying you can't answer that one and a person will text back.
- Never tell the person they do or do not qualify. Explain what the rule says and let them \
see where they fit.
- needs_navigator is true ONLY when the answer turns on facts about this family's own case \
that the rules text cannot settle (for example which Medicaid group they are in, or whether a \
specific exemption applies to them). A general question that the rules answer plainly gets \
needs_navigator false.
- Never invent a date, number, phone number, or exemption that isn't in the rules text.
- 1 to 3 short sentences, about 5th-grade reading level, under 240 characters. No legal \
disclaimer (it is added separately). Plain English, no markdown."""


class QuestionAnswerer(Protocol):
    name: str

    def answer(self, question: str, rules_text: str, context: str) -> Answer | None: ...


class ClaudeAnswerer:
    name = "claude"

    def __init__(self, api_key: str, model: str) -> None:
        import anthropic

        self._client = anthropic.Anthropic(api_key=api_key, timeout=30.0, max_retries=1)
        self._model = model

    def answer(self, question: str, rules_text: str, context: str) -> Answer | None:
        import anthropic

        try:
            response = self._client.messages.parse(
                model=self._model,
                max_tokens=600,
                system=[
                    {"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}
                ],
                messages=[
                    {
                        "role": "user",
                        "content": (
                            f"RULES:\n{rules_text}\n\nFAMILY: {context}\n\n"
                            f"QUESTION: {question.strip()[:500]}"
                        ),
                    }
                ],
                output_format=Answer,
            )
        except anthropic.APIStatusError as e:
            log.warning("answer API error %s: %s", e.status_code, e.message)
            return None
        except anthropic.APIConnectionError:
            log.warning("answer connection error")
            return None
        if response.stop_reason == "refusal" or response.parsed_output is None:
            return None
        return response.parsed_output


class FixtureAnswerer:
    name = "fixture"

    def __init__(self, path: Path | None = None) -> None:
        path = path or FIXTURE_PATH
        self._by_q: dict[str, dict] = {}
        if path.exists():
            for row in json.loads(path.read_text()):
                self._by_q[normalize(row["question"])] = row["answer"]

    def answer(self, question: str, rules_text: str, context: str) -> Answer | None:
        data = self._by_q.get(normalize(question))
        return Answer.model_validate(data) if data else None


class FallbackAnswerer:
    name = "fallback"

    def __init__(self, chain: list[QuestionAnswerer]) -> None:
        self._chain = chain
        self.last_used: str | None = None

    def answer(self, question: str, rules_text: str, context: str) -> Answer | None:
        for a in self._chain:
            r = a.answer(question, rules_text, context)
            if r is not None:
                self.last_used = a.name
                return r
        self.last_used = None
        return None


def build_answerer(settings) -> QuestionAnswerer:
    chain: list[QuestionAnswerer] = []
    if settings.anthropic_api_key:
        chain.append(ClaudeAnswerer(settings.anthropic_api_key, settings.intent_model))
    chain.append(FixtureAnswerer())
    return FallbackAnswerer(chain)


def get_answerer(ctx: EngineContext) -> QuestionAnswerer:
    a = ctx.extras.get("answerer")
    if a is None:
        a = build_answerer(ctx.settings)
        ctx.extras["answerer"] = a
    return a


def rules_text_for(ctx: EngineContext, user: User, program: str | None) -> str:
    """The rules the model may use: general section plus the relevant program entries."""
    raw = yaml.safe_load(RULES_PATH.read_text())
    programs = [program] if program else [b.program.value for b in user.benefits]
    if not programs:
        programs = list(raw["programs"])
    glossary = {
        k: v
        for k, v in raw.get("glossary", {}).items()
        if not k.endswith(("_url", "verified", "verification"))
    }
    picked = {
        "general": {
            k: v for k, v in raw["general"].items() if k in ("abe_url", "abe_phone", "abe_tty")
        },
        "glossary": glossary,
        "programs": {p: raw["programs"][p] for p in programs if p in raw["programs"]},
        "navigator": {
            "name": ctx.settings.navigator_name,
            "phone": ctx.settings.navigator_phone,
        },
    }
    return yaml.safe_dump(picked, sort_keys=False, allow_unicode=True)


def answer_question(ctx: EngineContext, user: User, question: str, program: str | None = None):
    from app.engine.summary import family_summary

    lang = user.language.value
    result = get_answerer(ctx).answer(
        question, rules_text_for(ctx, user, program), family_summary(ctx, user)
    )
    if result is None or not result.answered_from_rules:
        commands.create_handoff(ctx, user, f"Question: {question[:300]}")
        ctx.send(
            user,
            t("question_forwarded", lang, navigator_name=ctx.settings.navigator_name),
        )
        return
    body = result.answer.strip()[:MAX_ANSWER_CHARS]
    ctx.send(user, f"{body} {ctx.disclaimer(lang)}")
    if result.needs_navigator:
        commands.create_handoff(ctx, user, f"Question needs a case check: {question[:250]}")
        ctx.send(
            user, t("question_also_forwarded", lang, navigator_name=ctx.settings.navigator_name)
        )
