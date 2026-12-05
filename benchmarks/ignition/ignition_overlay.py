"""EP.53 the drawn layer: the bunch's pull on the key as a glowing line (the reference look), and the number cards (elk_overlay.card).

- cards: EP.52's, fitted to the frame's width.
- "pull": from the key's hole down the ring to the bunch's middle (orange), then an arrow straight down from there, as long as the
  bunch pulls (its weight times the column's jolt; red while the jolt makes it more than twice its weight)."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFont

from benchmarks.elk_test import elk_overlay as eo
from benchmarks.elk_test.elk_overlay import ORANGE, RED, _glow, _line
from benchmarks.identity import captions

CARD_MAX_W = 960


def card(im: Image.Image, text: str, age_s: float) -> Image.Image:
    """EP.52's number card (elk_overlay.card), its size cut so a long card ("2.6 MILLION") fits CARD_MAX_W."""
    font = ImageFont.truetype(str(captions.FONT_FILE), eo.CARD_SIZE)
    w = font.getlength(text)
    if w <= CARD_MAX_W:
        return eo.card(im, text, age_s)
    size = eo.CARD_SIZE
    try:
        eo.CARD_SIZE = int(eo.CARD_SIZE * CARD_MAX_W / w)
        return eo.card(im, text, age_s)
    finally:
        eo.CARD_SIZE = size


def pull(im: Image.Image, p: dict) -> Image.Image:
    if p.get("overlay") != "pull":
        return im
    pts = p["points"]
    hole, mid, end = pts.get("hole"), pts.get("bunch"), pts.get("pull")
    if None in (hole, mid, end):
        return im
    col = RED if p.get("column_g", 1.0) > 2.0 else ORANGE
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    _line(d, hole, mid, ORANGE, 9)
    dx, dy = end[0] - mid[0], end[1] - mid[1]
    ln = math.hypot(dx, dy)
    k = max(1.0, 140.0 / max(ln, 1e-6)) if ln > 1 else 1.0          # at least 140 px long so it reads on a phone
    o = (mid[0] + dx * k, mid[1] + dy * k)
    ln *= k
    if ln > 12:
        ux, uy = dx * k / ln, dy * k / ln
        _line(d, mid, o, col, 12)
        hx, hy = o[0] - 36 * ux, o[1] - 36 * uy
        d.polygon([tuple(o), (hx - 22 * uy, hy + 22 * ux), (hx + 22 * uy, hy - 22 * ux)], fill=col + (255,))
    r = 15
    d.ellipse([mid[0] - r, mid[1] - r, mid[0] + r, mid[1] + r], fill=col + (255,))
    return _glow(im, layer).convert("RGB")
