"""Generate the four printable SPELLBOUND QR spell cards."""

from pathlib import Path

try:
    import qrcode
    from PIL import Image, ImageDraw, ImageFont
except ImportError as error:
    raise SystemExit(
        "Install the project dependencies first with: pip install -r requirements.txt"
    ) from error

from game.config import CARD_DIR, SPELLS


def load_font(size):
    for font_name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(font_name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def create_spell_card(spell_id, spell):
    """Create one printable card containing its spell ID as a QR code."""
    CARD_DIR.mkdir(parents=True, exist_ok=True)
    payload = f"SPELLBOUND:{spell_id}"

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=8,
        border=3,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    qr_image = qr.make_image(fill_color="#17182c", back_color="white").convert("RGB")
    qr_image = qr_image.resize((250, 250), Image.Resampling.NEAREST)

    card = Image.new("RGB", (360, 500), "#10152a")
    draw = ImageDraw.Draw(card)
    accent = spell["color"]

    draw.rounded_rectangle((10, 10, 350, 490), radius=24, outline=accent, width=5)
    draw.text((28, 30), "SPELLBOUND", fill="#f2d79a", font=load_font(25))
    draw.text((28, 78), spell["name"].upper(), fill=accent, font=load_font(25))
    draw.text((28, 120), spell["element"] + " MAGIC", fill="#d7ddf6", font=load_font(16))
    draw.rounded_rectangle((50, 160, 310, 420), radius=12, fill="white")
    card.paste(qr_image, (55, 165))
    draw.text((28, 445), "SCAN TO UNLOCK SPELL", fill="#f2d79a", font=load_font(17))

    output = CARD_DIR / f"{spell_id.lower()}.png"
    card.save(output)
    return output


def main():
    for spell_id, spell in SPELLS.items():
        print("Created:", create_spell_card(spell_id, spell))


if __name__ == "__main__":
    main()
