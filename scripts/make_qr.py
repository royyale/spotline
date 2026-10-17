"""Print-ready QR codes for the poster and flyers. Scanning opens Messages with 'hi' typed.

Run: uv run python scripts/make_qr.py +18885550123 [out_dir]
Produces: qr-text-hi-en.png, qr-text-hola-es.png (1200px, quiet zone included).
"""

import sys
from pathlib import Path

import qrcode
from qrcode.constants import ERROR_CORRECT_H


def sms_link(number_e164: str, body: str) -> str:
    # SMSTO: is the most widely supported QR form for prefilled texts (iOS and Android).
    return f"SMSTO:{number_e164}:{body}"


def make(number_e164: str, body: str, path: Path) -> Path:
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_H, box_size=24, border=4)
    qr.add_data(sms_link(number_e164, body))
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1B1A17", back_color="#FBF7F0")
    img.save(path)
    return path


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    number = sys.argv[1]
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("deploy")
    out.mkdir(parents=True, exist_ok=True)
    for body, name in (("hi", "qr-text-hi-en.png"), ("hola", "qr-text-hola-es.png")):
        print(make(number, body, out / name))


if __name__ == "__main__":
    main()
