"""EP.55 thumbnail with words: the rendered photo (render_pedal_thumb.py) with "SOAP JAMMED / THE GAS PEDAL" over the dark top and
"3,878 RECALLED" over the floor, in the channel's caption font, a red ring on the jam.

  python -m benchmarks.pedal.thumb_text PHOTO.png OUT.png [--ring X,Y]"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from benchmarks.identity import captions

YELLOW = (255, 214, 0)
RED = (255, 45, 30)


def _text(im, xy_centre, text, size, fill):
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(str(captions.FONT_FILE), size)
    w = d.textlength(text, font=font)
    x, y = xy_centre[0] - w / 2, xy_centre[1] - size / 2
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((x, y + 8), text, font=font, fill=(0, 0, 0, 220))
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))
    d.text((x, y), text, font=font, fill=fill + (255,), stroke_width=max(4, size // 14), stroke_fill=(0, 0, 0, 255))


def compose(photo: Path, out: Path, ring: tuple | None = None) -> None:
    im = Image.open(photo).convert("RGBA")
    W, H = im.size
    k = W / 1080
    if ring is not None:
        glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
        r = 95 * k
        ImageDraw.Draw(glow).ellipse([ring[0] - r, ring[1] - r, ring[0] + r, ring[1] + r], outline=RED + (255,), width=int(16 * k))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14 * k)))
        im.alpha_composite(glow)
    if H > W:
        _text(im, (W / 2, 0.11 * H), "SOAP JAMMED", int(128 * k), (255, 255, 255))
        _text(im, (W / 2, 0.19 * H), "THE GAS PEDAL", int(118 * k), YELLOW)
        _text(im, (W / 2, 0.86 * H), "3,878 RECALLED", int(120 * k), (255, 255, 255))
    else:
        k = H / 720
        _text(im, (0.5 * W, 0.12 * H), "SOAP JAMMED THE GAS PEDAL", int(92 * k), YELLOW)
        _text(im, (0.5 * W, 0.88 * H), "3,878 RECALLED", int(84 * k), (255, 255, 255))
    im.convert("RGB").save(out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("photo", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--ring", default="")
    a = p.parse_args()
    compose(a.photo, a.out, tuple(float(v) for v in a.ring.split(",")) if a.ring else None)
