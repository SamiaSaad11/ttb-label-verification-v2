"""
Generates synthetic label images for local testing/demo purposes.
Not part of the application itself -- run manually with:  python generate.py
Requires Pillow (pip install pillow).
"""

import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
WIDTH, HEIGHT = 900, 1200

FONT_DIR = r"C:\Windows\Fonts"
REGULAR = os.path.join(FONT_DIR, "arial.ttf")
BOLD = os.path.join(FONT_DIR, "arialbd.ttf")

CORRECT_WARNING = (
    "GOVERNMENT WARNING: (1) According to the Surgeon General, women should not drink "
    "alcoholic beverages during pregnancy because of the risk of birth defects. "
    "(2) Consumption of alcoholic beverages impairs your ability to drive a car or "
    "operate machinery, and may cause health problems."
)


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def draw_wrapped(draw, text, xy, f, max_width, fill="black", line_spacing=6):
    x, y = xy
    avg_char_w = f.getbbox("x")[2] or 8
    wrap_width = max(10, int(max_width / max(avg_char_w, 1)))
    lines = textwrap.wrap(text, width=wrap_width)
    for line in lines:
        draw.text((x, y), line, font=f, fill=fill)
        bbox = draw.textbbox((x, y), line, font=f)
        y += (bbox[3] - bbox[1]) + line_spacing
    return y


def make_label(filename, brand, class_type, abv_line, net_contents, warning_text, warning_heading_bold=True):
    img = Image.new("RGB", (WIDTH, HEIGHT), color="#f5f0e1")
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, WIDTH - 20, HEIGHT - 20], outline="#4a3520", width=6)

    y = 80
    y = draw_wrapped(draw, brand, (60, y), font(BOLD, 54), WIDTH - 120) + 20
    y = draw_wrapped(draw, class_type, (60, y), font(REGULAR, 36), WIDTH - 120) + 30
    y = draw_wrapped(draw, abv_line, (60, y), font(REGULAR, 30), WIDTH - 120) + 10
    y = draw_wrapped(draw, net_contents, (60, y), font(REGULAR, 30), WIDTH - 120) + 60

    heading_font = font(BOLD if warning_heading_bold else REGULAR, 22)
    # Draw the whole warning as one paragraph using the same font throughout,
    # since the "bold heading" vs "rest of text" distinction here is style-only
    # for the synthetic demo image, not separately parsed by the generator.
    draw_wrapped(draw, warning_text, (60, y), heading_font, WIDTH - 120, line_spacing=8)

    path = os.path.join(OUT_DIR, filename)
    img.save(path, quality=92)
    print(f"wrote {path}")


if __name__ == "__main__":
    # 1. Clean match -- everything should pass.
    make_label(
        "old_tom.jpg",
        "OLD TOM DISTILLERY",
        "Kentucky Straight Bourbon Whiskey",
        "45% Alc./Vol. (90 Proof)",
        "750 mL",
        CORRECT_WARNING,
    )

    # 2. Brand name differs only in letter case from the application
    #    (application will be submitted as "STONE'S THROW").
    make_label(
        "stones_throw.jpg",
        "Stone's Throw",
        "Straight Rye Whiskey",
        "40% Alc./Vol. (80 Proof)",
        "750 mL",
        CORRECT_WARNING,
    )

    # 3. Warning heading in title case instead of required all-caps -- should fail.
    bad_case_warning = CORRECT_WARNING.replace("GOVERNMENT WARNING:", "Government Warning:")
    make_label(
        "bad_warning_case.jpg",
        "RIVERSIDE CELLARS",
        "Cabernet Sauvignon",
        "13.5% Alc./Vol.",
        "750 mL",
        bad_case_warning,
        warning_heading_bold=False,
    )

    # 4. ABV printed on the label is well outside tolerance of the application.
    make_label(
        "abv_mismatch.jpg",
        "HARBOR LIGHT BREWING",
        "India Pale Ale",
        "5.0% Alc./Vol.",
        "12 FL OZ",
        CORRECT_WARNING,
    )
