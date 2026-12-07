#!/usr/bin/env python3
"""Generate CookTimes' og.png + favicon/icon PNGs (PIL).
Run once; outputs are committed. Colour #0277BD on pure white."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACCENT = (2, 119, 189)       # #0277BD
DARK = (1, 87, 155)          # #01579B
INK = (18, 33, 43)
WHITE = (255, 255, 255)

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
FONT = next((f for f in FONT_CANDIDATES if os.path.exists(f)), None)


def font(size):
    return ImageFont.truetype(FONT, size) if FONT else ImageFont.load_default()


def make_og():
    img = Image.new("RGB", (1200, 630), WHITE)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1200, 26], fill=ACCENT)
    d.rectangle([0, 604, 1200, 630], fill=ACCENT)
    # logo block
    d.rounded_rectangle([70, 70, 190, 190], radius=26, fill=ACCENT)
    f_logo = font(84)
    d.text((130, 128), "C", font=f_logo, fill=WHITE, anchor="mm")
    d.text((215, 105), "CookTimes", font=font(76), fill=INK)
    d.text((218, 168), "Cooking times & temperatures", font=font(37), fill=DARK)
    d.text((70, 268), "How long to cook it — answered in seconds.", font=font(52), fill=INK)
    stats = [("165°F", "chicken, safe"), ("20 min/lb", "roast chicken"), ("6–12 min", "boiled eggs")]
    x = 70
    for big, small in stats:
        d.rounded_rectangle([x, 380, x + 330, 520], radius=18, fill=ACCENT)
        d.text((x + 26, 408), big, font=font(54), fill=WHITE)
        d.text((x + 26, 472), small, font=font(29), fill=WHITE)
        x += 360
    d.text((70, 552), "USDA safe temperatures · a timer on every page · no life story first",
           font=font(28), fill=(84, 104, 122))
    img.save(os.path.join(ROOT, "assets", "og.png"))
    print("og.png written")


def make_icon(size, path):
    img = Image.new("RGB", (size, size), ACCENT)
    d = ImageDraw.Draw(img)
    f = font(int(size * 0.62))
    d.text((size / 2, size / 2 + size * 0.02), "C", font=f, fill=WHITE, anchor="mm")
    img.save(os.path.join(ROOT, path))
    print(path, "written")


if __name__ == "__main__":
    make_og()
    make_icon(16, "favicon-16.png")
    make_icon(32, "favicon-32.png")
    make_icon(180, "apple-touch-icon.png")
    make_icon(192, "icon-192.png")
    make_icon(512, "icon-512.png")
    # svg favicon source (fleet pattern: a simple letter tile)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
           '<rect width="64" height="64" rx="13" fill="#0277BD"/>'
           '<text x="32" y="45" font-family="Arial, sans-serif" font-size="36" '
           'font-weight="bold" fill="#ffffff" text-anchor="middle">C</text></svg>')
    with open(os.path.join(ROOT, "assets", "img", "favicon.svg"), "w") as fh:
        fh.write(svg)
    print("favicon.svg written")
