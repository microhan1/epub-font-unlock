"""Draws the picture the exe shows while PyInstaller unpacks it (assets/splash.png).

    python docs/make_splash.py [assets/splash.png]

The only words on it are the tool's file name, which is the same in all four
languages; a localized "starting..." would need four pictures. Drawn four times
larger and shrunk, so the edges come out smooth.
"""
from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(os.path.dirname(HERE), "assets", "splash.png")
SCALE = 4
W, H = 320, 104
INK, ACCENT, RULE, PAGE = "#17202B", "#0F766E", "#D9E0E6", "#DDF0EC"


def main(path: str) -> None:
    s = SCALE
    img = Image.new("RGB", (W * s, H * s), "white")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W * s - 1, H * s - 1), outline=RULE, width=s)

    # A page with lines of text, and an opened padlock on its corner.
    x0, y0, x1, y1 = 26 * s, 22 * s, 70 * s, 82 * s
    d.rectangle((x0, y0, x1, y1), fill=PAGE)
    for k in range(5):
        yy = y0 + (10 + k * 10) * s
        d.rectangle((x0 + 7 * s, yy, x1 - (7 + (k == 4) * 14) * s, yy + 3 * s), fill=ACCENT)
    lx, ly = x1 - 8 * s, y1 - 6 * s            # padlock body centre
    d.rounded_rectangle((lx - 9 * s, ly - 6 * s, lx + 9 * s, ly + 8 * s), radius=2 * s, fill=INK)
    d.arc((lx - 2 * s, ly - 22 * s, lx + 12 * s, ly - 4 * s), 180, 360, fill=INK, width=3 * s)
    d.line((lx + 11 * s, ly - 13 * s, lx + 11 * s, ly - 7 * s), fill=INK, width=3 * s)
    d.line((lx - 1 * s, ly - 13 * s, lx - 1 * s, ly - 11 * s), fill=INK, width=3 * s)

    font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 26 * s)
    d.text((90 * s, 52 * s), "epub-font-unlock", font=font, fill=INK, anchor="lm")

    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.resize((W, H), Image.LANCZOS).save(path, optimize=True)
    print(path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
