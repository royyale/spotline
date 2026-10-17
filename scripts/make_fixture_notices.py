"""Generate synthetic benefit notices (PNG) plus pre-recorded decoder results.

Everything here is fake: names, case numbers, dates. Rule #8: never real family data.
Run: uv run python scripts/make_fixture_notices.py
"""

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "notices"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1000, 1300
MARGIN = 70


def render(name: str, header: str, title: str, lines: list[str], crop: bool = False) -> bytes:
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    big = ImageFont.load_default(size=34)
    body = ImageFont.load_default(size=26)
    small = ImageFont.load_default(size=20)
    y = MARGIN
    d.text((MARGIN, y), header, fill="black", font=big)
    y += 50
    d.text((MARGIN, y), "SAMPLE NOTICE FOR DEMO. NOT A REAL LETTER.", fill="gray", font=small)
    y += 60
    d.line((MARGIN, y, W - MARGIN, y), fill="black", width=2)
    y += 30
    d.text((MARGIN, y), title, fill="black", font=big)
    y += 70
    for line in lines:
        if line == "":
            y += 18
            continue
        d.text((MARGIN, y), line, fill="black", font=body)
        y += 40
    if crop:
        img = img.crop((0, 0, W // 2 + 80, H // 3))  # a bad photo: half the page, cut off
    path = OUT / f"{name}.png"
    img.save(path)
    return path.read_bytes()


NOTICES = {
    "snap_renewal": dict(
        header="Illinois Department of Human Services",
        title="Notice of SNAP Redetermination",
        lines=[
            "Date: October 10, 2026",
            "Case name: SAMPLE FAMILY        Case number: 0000-SAMPLE",
            "",
            "It is time to redetermine your eligibility for SNAP",
            "(food) benefits.",
            "",
            "You must complete your redetermination by",
            "NOVEMBER 15, 2026 or your SNAP benefits will stop.",
            "",
            "You can complete it online at abe.illinois.gov under",
            "Manage My Case, by calling 1-800-843-6154, or by",
            "returning the enclosed form to your local office.",
            "",
            "If you have questions, call 1-800-843-6154",
            "(TTY 1-866-324-5553).",
        ],
        en=dict(
            program="SNAP",
            notice_type="renewal",
            action_required="Finish your SNAP renewal online at abe.illinois.gov, by phone, or by mailing the form back.",
            deadline="2026-11-15",
            phone_to_call="1-800-843-6154",
            confidence=0.96,
            agency="IDHS",
            language_of_notice="en",
        ),
        es=dict(
            program="SNAP",
            notice_type="renewal",
            action_required="Completa tu renovación de SNAP en abe.illinois.gov, por teléfono, o enviando el formulario por correo.",
            deadline="2026-11-15",
            phone_to_call="1-800-843-6154",
            confidence=0.96,
            agency="IDHS",
            language_of_notice="en",
        ),
    ),
    "medicaid_renewal": dict(
        header="Illinois Department of Healthcare and Family Services",
        title="It is time to renew your Medicaid coverage",
        lines=[
            "Date: October 12, 2026",
            "Case name: SAMPLE FAMILY        Case number: 0000-SAMPLE",
            "",
            "Your medical benefits renewal is due DECEMBER 1, 2026.",
            "",
            "We could not renew your coverage automatically. Please",
            "complete the enclosed renewal form and return it, or",
            "renew online at abe.illinois.gov (Manage My Case).",
            "",
            "If we do not hear from you by the due date, your",
            "medical coverage may end.",
            "",
            "Questions? Call the Health Benefits Hotline at",
            "1-877-805-5312.",
        ],
        en=dict(
            program="Medicaid",
            notice_type="renewal",
            action_required="Fill out and return the Medicaid renewal form, or renew online at abe.illinois.gov.",
            deadline="2026-12-01",
            phone_to_call="1-877-805-5312",
            confidence=0.95,
            agency="HFS",
            language_of_notice="en",
        ),
        es=dict(
            program="Medicaid",
            notice_type="renewal",
            action_required="Llena y devuelve el formulario de renovación de Medicaid, o renueva en línea en abe.illinois.gov.",
            deadline="2026-12-01",
            phone_to_call="1-877-805-5312",
            confidence=0.95,
            agency="HFS",
            language_of_notice="en",
        ),
    ),
    "snap_request_for_info": dict(
        header="Illinois Department of Human Services",
        title="Verification Checklist",
        lines=[
            "Date: October 14, 2026",
            "Case name: SAMPLE FAMILY        Case number: 0000-SAMPLE",
            "",
            "To continue processing your SNAP case we need the",
            "following proof:",
            "",
            "  [ ] Pay stubs for the last 30 days",
            "  [ ] Proof of child care costs",
            "",
            "Send these to us by OCTOBER 30, 2026. You can upload",
            "them in Manage My Case at abe.illinois.gov, or bring",
            "them to your Family Community Resource Center.",
            "",
            "If we do not receive the proof, your case may be denied.",
            "Questions: 1-800-843-6154",
        ],
        en=dict(
            program="SNAP",
            notice_type="request_for_info",
            action_required="Send your last 30 days of pay stubs and proof of child care costs. Upload them in Manage My Case or bring them to your local office.",
            deadline="2026-10-30",
            phone_to_call="1-800-843-6154",
            confidence=0.93,
            agency="IDHS",
            language_of_notice="en",
        ),
        es=dict(
            program="SNAP",
            notice_type="request_for_info",
            action_required="Envía tus talones de pago de los últimos 30 días y prueba de gastos de cuidado de niños. Súbelos en Manage My Case o llévalos a tu oficina local.",
            deadline="2026-10-30",
            phone_to_call="1-800-843-6154",
            confidence=0.93,
            agency="IDHS",
            language_of_notice="en",
        ),
    ),
    "snap_termination": dict(
        header="Illinois Department of Human Services",
        title="Notice of Cancellation",
        lines=[
            "Date: October 15, 2026",
            "Case name: SAMPLE FAMILY        Case number: 0000-SAMPLE",
            "",
            "Your SNAP benefits will be CANCELLED effective",
            "NOVEMBER 30, 2026.",
            "",
            "Reason: We did not receive your completed",
            "redetermination form.",
            "",
            "If you disagree with this decision you have the right",
            "to appeal. You must request an appeal within 90 days.",
            "Call 1-800-435-0774 to request a hearing.",
            "",
            "You may reapply at any time at abe.illinois.gov.",
        ],
        en=dict(
            program="SNAP",
            notice_type="termination",
            action_required="Your SNAP is being cancelled because the renewal form was not received. You can appeal or reapply right away.",
            # Nov 30 is the date benefits end, not an act-by date; live Claude returns null here.
            deadline=None,
            phone_to_call="1-800-435-0774",
            confidence=0.94,
            agency="IDHS",
            language_of_notice="en",
        ),
        es=dict(
            program="SNAP",
            notice_type="termination",
            action_required="Tu SNAP se va a cancelar porque no recibieron el formulario de renovación. Puedes apelar o volver a aplicar ahora mismo.",
            deadline=None,
            phone_to_call="1-800-435-0774",
            confidence=0.94,
            agency="IDHS",
            language_of_notice="en",
        ),
    ),
    "blurry_partial": dict(
        header="Illinois Department of Human Services",
        title="Notice",
        lines=[
            "Date: October 9, 2026",
            "Case name: SAMPLE FAMILY",
            "",
            "Important information about your",
            "benefits is enclosed. Please",
        ],
        crop=True,
        en=dict(
            program="unknown",
            notice_type="other",
            action_required="I can only see part of this letter. It looks like it is from IDHS about your benefits.",
            deadline=None,
            phone_to_call=None,
            confidence=0.35,
            agency="IDHS",
            language_of_notice="en",
        ),
        es=dict(
            program="unknown",
            notice_type="other",
            action_required="Solo puedo ver parte de esta carta. Parece ser de IDHS sobre tus beneficios.",
            deadline=None,
            phone_to_call=None,
            confidence=0.35,
            agency="IDHS",
            language_of_notice="en",
        ),
    ),
}


def main() -> None:
    fixtures = {}
    for name, spec in NOTICES.items():
        data = render(name, spec["header"], spec["title"], spec["lines"], spec.get("crop", False))
        digest = hashlib.sha256(data).hexdigest()
        fixtures[digest] = {"name": name, "en": spec["en"], "es": spec["es"]}
        print(f"{name}.png  sha256={digest[:12]}")
    (OUT / "fixtures.json").write_text(json.dumps(fixtures, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
