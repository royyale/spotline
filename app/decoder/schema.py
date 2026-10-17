"""Notice decoder contract (docs/PLAN.md section 5). The LLM fills this in; rules act on it."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

ProgramGuess = Literal["SNAP", "Medicaid", "WIC", "TANF", "CCAP", "other", "unknown"]
NoticeType = Literal[
    "renewal",
    "request_for_info",
    "approval",
    "denial",
    "termination",
    "appointment",
    "other",
]

HANDOFF_NOTICE_TYPES = {"denial", "termination"}
CONFIDENCE_THRESHOLD = 0.7


class DecodedNotice(BaseModel):
    program: ProgramGuess
    notice_type: NoticeType
    action_required: str = Field(
        description="What the family must do, in plain language, 1 to 2 short sentences."
    )
    deadline: date | None = Field(
        default=None, description="A date printed on the notice that the family must act by."
    )
    phone_to_call: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    agency: str | None = Field(default=None, description="Sender, e.g. IDHS, HFS.")
    language_of_notice: Literal["en", "es", "other"] = "en"

    @property
    def needs_handoff(self) -> bool:
        return self.confidence < CONFIDENCE_THRESHOLD or self.notice_type in HANDOFF_NOTICE_TYPES
