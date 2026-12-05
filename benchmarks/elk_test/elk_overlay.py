"""EP.52 the drawn layer over the rendered frames (the reference channel's look, the owner's pick 2026-12-05): forces as glowing lines,
and two big number cards. Everything is placed from the renderer's projected points (render_elk_film.py), so it sits on the car.

- "cg": the centre of mass, a glowing orange dot; from it a glowing line to where the turn's push and the weight together meet the road
  (orange while that point is between the wheels; red once it is past the outside wheels, the car lifting); the two wheel tracks as
  short glowing marks on the road (the outside one red then).
- "arrow": the same, and a glowing arrow from the dot outward, as long as the turn is hard.
- "dims": the car's height (a glowing bar up its side) and its track (a bar between the wheels): tall and narrow.
- cards: "1997" and "37 MPH" in the caption font, big, in the upper middle of the frame, popping in."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from benchmarks.identity import captions

ORANGE = (255, 150, 30)
RED = (255, 45, 30)
WHITE = (255, 250, 235)
CARD_SIZE = 230
CARD_Y = 470


def _glow(base: Image.Image, layer: Image.Image, radius: int = 14, gain: float = 1.6) -> Image.Image:
    halo = layer.filter(ImageFilter.GaussianBlur(radius))
    a = halo.getchannel("A").point(lambda v: min(255, int(v * gain)))
    halo.putalpha(a)
    out = Image.alpha_composite(base.convert("RGBA"), halo)
    return Image.alpha_composite(out, layer)


def _line(d: ImageDraw.ImageDraw, a, b, col, w):
    d.line([tuple(a), tuple(b)], fill=col + (255,), width=w)
    for p in (a, b):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col + (255,))


def forces(im: Image.Image, p: dict) -> Image.Image:
    mode = p.get("overlay")
    pts = p["points"]
    if mode is None or pts.get("cg") is None:
        return im
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if mode == "dims":
        tl_, tr, rl = pts["track_left"], pts["track_right"], pts["roof_left"]
        if None not in (tl_, tr, rl):
            off = 26
            _line(d, (tl_[0] - off, tl_[1]), (rl[0] - off, rl[1]), ORANGE, 10)
            _line(d, (tl_[0], tl_[1] + off), (tr[0], tr[1] + off), ORANGE, 10)
        return _glow(im, layer).convert("RGB")
    past = bool(p.get("push_past_wheels"))
    col = RED if past else ORANGE
    for key in ("track_left", "track_right"):
        q = pts.get(key)
        if q is not None:
            outside = past and ((key == "track_right") == (p["ay_g"] > 0) if p["tip_deg"] == 0 else (key == "track_right") == (p["tip_deg"] > 0))
            _line(d, (q[0] - 26, q[1]), (q[0] + 26, q[1]), RED if outside else WHITE, 9)
    cg, hit = pts["cg"], pts.get("push_hit")
    if hit is not None:
        _line(d, cg, hit, col, 9)
    if mode == "arrow" and pts.get("outward") is not None:
        o = pts["outward"]
        dx, dy = o[0] - cg[0], o[1] - cg[1]
        ln = math.hypot(dx, dy)
        if ln > 12:
            ux, uy = dx / ln, dy / ln
            _line(d, cg, o, ORANGE, 11)
            hx, hy = o[0] - 34 * ux, o[1] - 34 * uy
            d.polygon([tuple(o), (hx - 20 * uy, hy + 20 * ux), (hx + 20 * uy, hy - 20 * ux)], fill=ORANGE + (255,))
    r = 17
    d.ellipse([cg[0] - r, cg[1] - r, cg[0] + r, cg[1] + r], fill=ORANGE + (255,))
    d.ellipse([cg[0] - 7, cg[1] - 7, cg[0] + 7, cg[1] + 7], fill=(255, 235, 200, 255))
    return _glow(im, layer).convert("RGB")


def card(im: Image.Image, text: str, age_s: float) -> Image.Image:
    """A big number card popping in (its first 0.18 s scale from 70%), white with an orange glow and a soft dark shadow."""
    k = min(1.0, age_s / 0.18)
    size = int(CARD_SIZE * (0.7 + 0.3 * (1 - (1 - k) ** 3)))
    font = ImageFont.truetype(str(captions.FONT_FILE), size)
    w = font.getlength(text)
    x, y = (im.size[0] - w) / 2, CARD_Y - size / 2
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((x + 6, y + 10), text, font=font, fill=(0, 0, 0, 170))
    base = Image.alpha_composite(im.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(10)))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((x, y), text, font=font, fill=(255, 255, 255, 255))
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).text((x, y), text, font=font, fill=ORANGE + (200,))
    base = Image.alpha_composite(base, glow.filter(ImageFilter.GaussianBlur(16)))
    return Image.alpha_composite(base, layer).convert("RGB")
