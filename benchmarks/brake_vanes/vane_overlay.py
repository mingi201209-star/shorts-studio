"""EP.59 the drawn layer (glowing lines, the channel look) and the keyword card (EP.53's card).

- "pressure": the brake pressure running down the hose into the caliper, a warm line growing from the hose's top to the caliper.
- "force": the two pads pushed onto the disc from either side, orange arrows.
- "grip": the pads' grip on the disc (the friction force, against the turning), a yellow arrow that shrinks as the pads fade.
- "plates": the two plates traced round their cut faces on the sectioned disc, drawn on over the first part of the shot.
- "solid": the rear disc's one slab traced the same way."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import _glow
from benchmarks.ignition.ignition_overlay import card  # noqa: F401  (re-exported for the assembler)
from benchmarks.pedal.pedal_overlay import arrow

WARM = (255, 196, 70)
FORCE = (255, 150, 50)
GRIP = (255, 226, 80)


def _trace(d, line, frac, col, w):
    """Draw the polyline up to `frac` of its length."""
    pts = [q for q in line if q is not None]
    if len(pts) < 2:
        return None
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    left = total * max(0.0, min(1.0, frac))
    out = [pts[0]]
    for (a, b), ln in zip(zip(pts, pts[1:]), seg):
        if left <= 0:
            break
        k = min(1.0, left / ln) if ln > 0 else 1.0
        out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
        left -= ln
    d.line([tuple(q) for q in out], fill=col + (235,), width=w, joint="curve")
    for q in (out[0], out[-1]):
        d.ellipse([q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2], fill=col + (235,))
    return out[-1]


def draw(im: Image.Image, p: dict) -> Image.Image:
    ov = p.get("overlay")
    if ov is None:
        return im
    pts = p.get("points", {})
    s = im.size[0] / 1080
    u = p.get("u", 0.0)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if ov == "pressure":
        head = _trace(d, pts.get("hose", []), min(1.0, 0.15 + 1.1 * u), WARM, int(14 * s))
        if head is not None:
            r = 22 * s
            d.ellipse([head[0] - r, head[1] - r, head[0] + r, head[1] + r], fill=WARM + (255,))
    elif ov == "force":
        f = pts.get("force", [])
        grow = min(1.0, 0.25 + 1.5 * u)
        for a, b in ((f[0], f[1]), (f[2], f[3])) if len(f) == 4 else ():
            if a is None or b is None:
                continue
            a2 = (b[0] + (a[0] - b[0]) * grow, b[1] + (a[1] - b[1]) * grow)
            arrow(d, a2, tuple(b), FORCE, int(20 * s), 60 * s * grow, int(48 * s))
    elif ov == "grip":
        g = pts.get("grip", [])
        if len(g) == 2 and None not in g:
            arrow(d, tuple(g[0]), tuple(g[1]), GRIP, int(30 * s), 40 * s, int(72 * s))
    elif ov in ("plates", "solid"):
        frac = min(1.0, 0.1 + u / 0.4)
        for key in ("plate_in", "plate_out", "solid"):
            _trace(d, pts.get(key, []), frac, WARM, int(9 * s))
    return _glow(im, layer).convert("RGB")
