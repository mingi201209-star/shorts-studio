"""Long-form 2 thumbnails (1280x720), from the long-form analysis: one hero object, big and saturated, 2-4 words.
A: NASA's photo of Artemis I's heat shield after flight, three char-loss spots circled, "IT CAME BACK BROKEN".
B: our entry render, the capsule wrapped in plasma over the Pacific, "25,000 MPH".
  python3 -m benchmarks.lf02_moon.thumbnail OUT_DIR [ENTRY_FRAME.jpg]"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

from benchmarks.lf02_moon import footage
from benchmarks.longform import archive, graphics

W, H = 1280, 720


def _words(img, lines, xy, size, fill=(255, 255, 255), accent_last=False):
    d = ImageDraw.Draw(img)
    x, y = xy
    for k, ln in enumerate(lines):
        f = graphics.font(size)
        col = graphics.ACCENT if (accent_last and k == len(lines) - 1) else fill
        for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4), (4, 4)):
            d.text((x + dx, y + dy), ln, font=f, fill=(0, 0, 0))
        d.text((x, y), ln, font=f, fill=col)
        y += int(size * 1.02)


def shield(out: Path):
    p = archive.fetch(footage.ASSETS["a1_shield"], footage.CACHE)
    im = Image.open(p).convert("RGB")
    w, h = im.size
    box = (int(w * 0.18), int(h * 0.12), int(w * 0.98), int(h * 0.12) + int(w * 0.8 * 9 / 16))
    im = im.crop(box).resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.25)
    im = ImageEnhance.Color(im).enhance(1.15)
    d = ImageDraw.Draw(im)
    for cx, cy, r in ((850, 330, 44), (745, 505, 42), (560, 615, 40)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(235, 30, 30), width=9)
    _words(im, ["IT CAME", "BACK", "BROKEN"], (48, 70), 112, accent_last=True)
    im.save(out / "lf02-thumb-A-shield.jpg", quality=92)


def plasma(out: Path, frame: Path):
    im = Image.open(frame).convert("RGB").resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.15)
    im = ImageEnhance.Color(im).enhance(1.3)
    _words(im, ["25,000", "MPH"], (52, 380), 150, accent_last=True)
    im.save(out / "lf02-thumb-B-plasma.jpg", quality=92)


if __name__ == "__main__":
    o = Path(sys.argv[1])
    o.mkdir(parents=True, exist_ok=True)
    shield(o)
    if len(sys.argv) > 2:
        plasma(o, Path(sys.argv[2]))
