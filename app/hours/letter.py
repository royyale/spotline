"""PDF hours record a family can hand to a caseworker. Built with reportlab."""

from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models import HoursEntry

NOTE = (
    "Prepared by Spotline from hours the family logged by text message. Entries marked "
    "Confirmed were confirmed by a text reply from the contact at the site listed. This is a "
    "record kept on the family's behalf, not an official IDHS or HFS document."
)


def build_hours_letter(
    path: Path, first_name: str, month: date, entries: list[HoursEntry], navigator: str
) -> Path:
    doc = SimpleDocTemplate(str(path), pagesize=letter, title="Spotline hours record")
    styles = getSampleStyleSheet()
    body = []
    body.append(Paragraph("Spotline hours record", styles["Title"]))
    body.append(Paragraph(f"For: {first_name}", styles["Normal"]))
    body.append(Paragraph(f"Month: {month.strftime('%B %Y')}", styles["Normal"]))
    body.append(Spacer(1, 0.25 * inch))

    rows = [["Date", "Hours", "Activity", "Site", "Status"]]
    total = confirmed = 0.0
    for e in sorted(entries, key=lambda e: e.date):
        status = "Confirmed" if e.verified_at else "Logged"
        rows.append(
            [
                e.date.strftime("%m/%d/%Y"),
                f"{e.hours:g}",
                e.activity.value.title(),
                e.site.name if e.site else "",
                status,
            ]
        )
        total += e.hours
        if e.verified_at:
            confirmed += e.hours
    rows.append(["Total", f"{total:g}", "", "Confirmed", f"{confirmed:g}"])
    table = Table(rows, colWidths=[1.1 * inch, 0.7 * inch, 1.1 * inch, 2.6 * inch, 1.0 * inch])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ]
        )
    )
    body.append(table)
    body.append(Spacer(1, 0.3 * inch))
    body.append(Paragraph(NOTE, styles["Normal"]))
    body.append(Spacer(1, 0.2 * inch))
    body.append(Paragraph(f"Questions: {navigator} (Spotline navigator)", styles["Normal"]))
    doc.build(body)
    return path
