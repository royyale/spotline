"""Print-ready QR codes for the poster and flyers.

Text mode (once the Twilio number is live): scanning opens Messages with 'hi' typed.
  uv run python scripts/make_qr.py +18885550123 [out_dir]
  -> qr-text-hi-en.png, qr-text-hola-es.png

Site mode (the Oct 24 demo): scanning opens the live landing page.
  uv run python scripts/make_qr.py --url https://spotline.fly.dev [out_dir]
  -> qr-site.png

All: error correction H (a logo or a crease can cover 30% and it still scans), at least 1200px,
quiet zone included, ink on cream from docs/DESIGN.md.
"""

import sys
from pathlib import Path

import qrcode
from qrcode.constants import ERROR_CORRECT_H

INK = "#2B2722"  # --ink
PAGE = "#FAF6EF"  # --page


def sms_link(number_e164: str, body: str) -> str:
    # SMSTO: is the most widely supported QR form for prefilled texts (iOS and Android).
    return f"SMSTO:{number_e164}:{body}"


def make(number_e164: str, body: str, path: Path) -> Path:
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_H, box_size=24, border=4)
    qr.add_data(sms_link(number_e164, body))
    qr.make(fit=True)
    img = qr.make_image(fill_color=INK, back_color=PAGE)
    img.save(path)
    return path


def make_url(url: str, path: Path) -> Path:
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_H, box_size=24, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color=INK, back_color=PAGE).get_image()
    if (
        img.width < 1200
    ):  # box_size already gives 1200+ for a short URL; be safe for very short ones
        scale = -(-1200 // img.width)
        img = img.resize((img.width * scale, img.height * scale), resample=0)
    img.save(path)
    return path


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    if sys.argv[1] == "--url":
        url = sys.argv[2]
        out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("deploy")
        out.mkdir(parents=True, exist_ok=True)
        print(make_url(url, out / "qr-site.png"))
        return
    number = sys.argv[1]
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("deploy")
    out.mkdir(parents=True, exist_ok=True)
    for body, name in (("hi", "qr-text-hi-en.png"), ("hola", "qr-text-hola-es.png")):
        print(make(number, body, out / name))


if __name__ == "__main__":
    main()
