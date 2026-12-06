"""Long-form 2 thumbnails, round 2 (1280x720). The first thumbnail (A) got a 2.9% click-through rate: the damage was too small to
read and the photo too busy. These put one readable idea in the frame, with the damage made big:
C: split: the capsule in plasma (our render) | a magnified gouge in the real shield, "IT CRACKED".
D: the real shield darkened, one magnifier lens on a gouge, "100+ CHUNKS GONE".
E: the capsule in plasma, close and hot, "HOTTER THAN LAVA".
  python3 -m benchmarks.lf02_moon.thumbnail_v2 OUT_DIR PLASMA_FRAME.png"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from benchmarks.lf02_moon import footage
from benchmarks.longform import archive, graphics

W, H = 1280, 720
RED = (235, 30, 30)
YELLOW = (255, 214, 0)
GOUGE = (1075, 620)        # a gouge where chunks broke away, in NASA's 1920x1280 photo of the Artemis I shield


def _text(im, lines, xy, size, cols, stroke=6, anchor="la"):
    d = ImageDraw.Draw(im)
    x, y = xy
    for ln, col in zip(lines, cols):
        f = graphics.font(size)
        d.text((x, y), ln, font=f, fill=col, stroke_width=stroke, stroke_fill=(0, 0, 0), anchor=anchor)
        y += int(size * 1.0)


def _shield():
    return Image.open(archive.fetch(footage.ASSETS["a1_shield"], footage.CACHE)).convert("RGB")


def _lens(src, centre, src_r, out_r):
    """A round magnified patch of src around centre, with a red ring."""
    cx, cy = centre
    patch = src.crop((cx - src_r, cy - src_r, cx + src_r, cy + src_r)).resize((2 * out_r, 2 * out_r), Image.LANCZOS)
    patch = ImageEnhance.Contrast(patch).enhance(1.25).filter(ImageFilter.UnsharpMask(2, 60, 3))
    mask = Image.new("L", patch.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 2 * out_r - 1, 2 * out_r - 1), fill=255)
    return patch, mask


def _vignette(im, strength=0.75):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).ellipse((-im.width * 0.15, -im.height * 0.2, im.width * 1.15, im.height * 1.2), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(160))
    dark = ImageEnhance.Brightness(im).enhance(1 - strength)
    return Image.composite(im, dark, m)


def split(out: Path, plasma: Path):
    im = Image.new("RGB", (W, H))
    left = Image.open(plasma).convert("RGB")
    lw, lh = left.size
    # the capsule sits right of centre in the frame: keep it
    box = (int(lw * 0.30), int(lh * 0.05), int(lw * 0.30) + int(lh * 0.9 * 0.5 * W / H), int(lh * 0.95))
    left = left.crop(box).resize((W // 2, H), Image.LANCZOS)
    left = ImageEnhance.Color(ImageEnhance.Contrast(left).enhance(1.15)).enhance(1.35)
    im.paste(left, (0, 0))
    sh = _shield()
    right = sh.crop((GOUGE[0] - 190, GOUGE[1] - 270, GOUGE[0] + 190, GOUGE[1] + 270)).resize((W // 2, H), Image.LANCZOS)
    right = ImageEnhance.Contrast(right).enhance(1.25).filter(ImageFilter.UnsharpMask(2, 60, 3))
    im.paste(right, (W // 2, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((W // 2 - 4, 0, W // 2 + 4, H), fill=(255, 255, 255))
    # ring the gouge (it maps to the middle of the right half)
    gx, gy = W // 2 + W // 4, H // 2
    d.ellipse((gx - 120, gy - 110, gx + 120, gy + 110), outline=RED, width=12)
    # arrow from the hot shield to its scars
    ax, ay = W // 2 - 40, H - 150
    d.line((ax - 90, ay, ax + 150, ay), fill=YELLOW, width=22)
    d.polygon([(ax + 190, ay), (ax + 140, ay - 40), (ax + 140, ay + 40)], fill=YELLOW)
    _text(im, ["IT CRACKED"], (W // 2, 30), 128, [(255, 255, 255)], stroke=9, anchor="ma")
    im.save(out / "lf02-thumb-C-split.jpg", quality=92)


def lens(out: Path):
    sh = _shield()
    cw, ch = 1536, 864
    x0, y0 = GOUGE[0] - 936, GOUGE[1] - 456
    s = W / cw
    base = sh.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
    base = _vignette(ImageEnhance.Brightness(base).enhance(0.6), 0.5)
    gx, gy = (GOUGE[0] - x0) * s, (GOUGE[1] - y0) * s
    patch, mask = _lens(sh, GOUGE, 80, 200)
    lx, ly = 1060, 250
    d = ImageDraw.Draw(base)
    d.line((gx + 15, gy - 15, lx - 140, ly + 140), fill=RED, width=10)
    d.ellipse((gx - 26, gy - 26, gx + 26, gy + 26), outline=RED, width=8)
    base.paste(patch, (lx - 200, ly - 200), mask)
    d.ellipse((lx - 206, ly - 206, lx + 206, ly + 206), outline=RED, width=14)
    _text(base, ["100+", "CHUNKS", "GONE"], (40, 60), 140, [YELLOW, (255, 255, 255), (255, 255, 255)], stroke=10)
    base.save(out / "lf02-thumb-D-lens.jpg", quality=92)


def lava(out: Path, plasma: Path):
    im = Image.open(plasma).convert("RGB")
    lw, lh = im.size
    cw = int(lw * 0.78)
    ch = int(cw * 9 / 16)
    c = (lw - cw, (lh - ch) // 2, lw, (lh - ch) // 2 + ch)
    im = im.crop(c).resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.2)).enhance(1.45)
    _text(im, ["HOTTER", "THAN LAVA"], (40, 400), 140, [(255, 255, 255), YELLOW], stroke=10)
    im.save(out / "lf02-thumb-E-lava.jpg", quality=92)


if __name__ == "__main__":
    o = Path(sys.argv[1])
    o.mkdir(parents=True, exist_ok=True)
    split(o, Path(sys.argv[2]))
    lens(o)
    lava(o, Path(sys.argv[2]))
