"""Crisis routing. Runs on every inbound text before any other flow (VOICE.md section 5).

Deterministic and conservative: pattern lists in English and Spanish decide; the live intent
classifier is only a backstop. A false positive costs one caring message and a navigator look,
which is the right trade. No AI-only handling of a crisis, ever.
"""

import re
from dataclasses import dataclass

from app.engine.parsing import normalize

# Category -> patterns matched against the normalized (uppercased, accent-stripped) text.
PATTERNS: dict[str, list[str]] = {
    "self_harm": [
        r"\bKILL MYSELF\b",
        r"\bEND MY LIFE\b",
        r"\bWANT TO DIE\b",
        r"\bSUICID",
        r"\bHURT MYSELF\b",
        r"\bDON ?T WANT TO (BE HERE|LIVE)\b",
        r"\bNO QUIERO VIVIR\b",
        r"\bQUITARME LA VIDA\b",
        r"\bMATARME\b",
        r"\bSUICIDAR",
    ],
    "domestic_violence": [
        r"\b(HE|SHE|THEY|MY (EX|HUSBAND|BOYFRIEND|PARTNER|WIFE|GIRLFRIEND)) (HIT|HITS|BEAT|BEATS|CHOKED|THREATENED|THREATENS) ME\b",
        r"\bHITS? ME\b",
        r"\bBEATS? ME\b",
        r"\bAFRAID OF (HIM|HER|MY)\b",
        r"\bABUSING ME\b",
        r"\bME (PEGA|GOLPEA|AMENAZA)\b",
        r"\bME PEGO\b",
        r"\bTENGO MIEDO DE (EL|ELLA|MI)\b",
    ],
    "child_at_risk": [
        r"\b(HURT|HIT|HITTING|BEATING|TOUCHED|TOUCHING|MOLEST)\w* (MY|THE) (KID|KIDS|CHILD|SON|DAUGHTER|BABY)\b",
        r"\b(KID|KIDS|CHILD|SON|DAUGHTER|BABY) (IS|ARE|GOT) (HURT|IN DANGER|NOT SAFE|UNSAFE)\b",
        r"\b(LASTIM|GOLPE|PEG)\w* A (MI|MIS) (HIJ|NIN|BEB)\w*\b",
        r"\bMIS? HIJ\w* (ESTA|ESTAN) EN PELIGRO\b",
    ],
    "danger": [
        r"\bIN DANGER\b",
        r"\bNOT SAFE\b",
        r"\bUNSAFE\b",
        r"\bSOMEONE IS GOING TO HURT\b",
        r"\bHAS A GUN\b",
        r"\bEN PELIGRO\b",
        r"\bNO ESTOY SEGUR[AO]\b",
        r"\bTIENE UNA PISTOLA\b",
    ],
    "medical": [
        r"\bCAN ?T BREATHE\b",
        r"\bNOT BREATHING\b",
        r"\bOVERDOS",
        r"\bUNCONSCIOUS\b",
        r"\bHEART ATTACK\b",
        r"\bBLEEDING (A LOT|BADLY|WON ?T STOP)\b",
        r"\bNO PUEDE RESPIRAR\b",
        r"\bSOBREDOSIS\b",
        r"\bINCONSCIENTE\b",
    ],
}

_COMPILED = {k: [re.compile(p) for p in v] for k, v in PATTERNS.items()}


@dataclass(frozen=True)
class CrisisSignal:
    category: str
    matched: str


def detect(text: str | None) -> CrisisSignal | None:
    n = normalize(text)
    if not n:
        return None
    for category, patterns in _COMPILED.items():
        for pat in patterns:
            m = pat.search(n)
            if m:
                return CrisisSignal(category=category, matched=m.group(0))
    return None


# Copy keys per category. Each gives the right resource and nothing else.
COPY_KEY = {
    "self_harm": "crisis_self_harm",
    "domestic_violence": "crisis_dv",
    "child_at_risk": "crisis_child",
    "danger": "crisis_danger",
    "medical": "crisis_medical",
}
