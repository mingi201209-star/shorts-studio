"""EP.54 the drawn layer (the reference look: glowing force and current lines), and the number cards (EP.53's card).

- "press": a thick arrow pushing into the flush handle from outside (orange; red once the press has done nothing).
- "power": the wire from the battery to the latch's motor as a glowing line (green with a healthy battery, red with a flat one).
- "cable": the release cable(s) to the latch as a glowing orange line, brightening as it is pulled."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import ORANGE, RED, _glow, _line
from benchmarks.ignition.ignition_overlay import card  # noqa: F401  (re-exported for the assembler)

GREEN = (60, 255, 120)


def _poly(d, pts, col, width):
    pts = [p for p in pts if p is not None]
    for a, b in zip(pts, pts[1:]):
        _line(d, a, b, col, width)


def draw(im: Image.Image, p: dict) -> Image.Image:
    ov = p.get("overlay")
    if ov is None:
        return im
    pts = p.get("points", {})
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if ov == "press":
        a, b = pts.get("press_from"), pts.get("press")
        if a is None or b is None or not p.get("pressed"):
            return im
        failed = p.get("pressed") and not p.get("released")
        col = RED if failed else ORANGE
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy)
        if ln < 1:
            return im
        k = max(1.0, 170.0 / ln)
        a = (b[0] - dx * k, b[1] - dy * k)
        ux, uy = dx / ln, dy / ln
        tip = (b[0] - 18 * ux, b[1] - 18 * uy)
        _line(d, a, tip, col, 16)
        hx, hy = tip[0] - 40 * ux, tip[1] - 40 * uy
        d.polygon([tip, (hx - 26 * uy, hy + 26 * ux), (hx + 26 * uy, hy - 26 * ux)], fill=col + (255,))
    elif ov == "power":
        col = GREEN if p.get("powered") else RED
        _poly(d, pts.get("wire", []), col, 10)
    elif ov == "cable":
        w = 9 + int(5 * p.get("cable_pull", 0.0))
        _poly(d, pts.get("cable", []), ORANGE, w)
    return _glow(im, layer).convert("RGB")
