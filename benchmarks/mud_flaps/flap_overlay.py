"""EP.66 the edit's layer over each rendered frame (flap_timeline.frame_state's "fx" and the renderer's projected points), stacked as
EP.65's (pawl_overlay): what is drawn, the cut's zoom, the keyword card, the white flash at the hit, the vignette and the grain. No
text is drawn here except the cards.

What is drawn (a red marker's hand-drawn strokes; the stone's path in glowing amber; measures in white):
- circle: a quick loop round a point (the torn flap's stub, the stone, the anti-sail bracket);
- xarrow: the throw the truck's driver would think he saw: a marker arrow from the duals' back to the hanging stone, then struck
  out with a red cross (C2, "THROWN BACK?");
- trace: the stone's path so far (flap_timeline.points' "trace"), drawn on along its length, with a soft glow;
- dim: the gap under the parked flap: a white measure with arrowheads at the flap's bottom edge and at the lot (E2, "8 INCHES");
- angle: the sail's angle: a dashed white plumb line down from the clamp, the flap's line, and a marker arc from one to the other
  with its head on the flap (F3, "LIKE A SAIL")."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import _glow
from benchmarks.fuel_breakaway.fuel_overlay import AMBER, RED, WHITE, _marker, _trace, _xy, finish, flash, hand_arrow, transition
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import _dashed, small_circle

RADIUS = {"hero": 62, "stub": 95, "bracket": 105}         # px at 1080 wide: the loops' sizes
XARROW_X_AT = 0.55                                          # s into the item: the cross strikes the arrow out
XARROW_X_DUR = 0.22


def _in(p, size, margin=0.0) -> bool:
    return (p is not None and -margin * size[0] <= p[0] <= (1 + margin) * size[0]
            and -margin * size[1] <= p[1] <= (1 + margin) * size[1])


def _cross(d, c, r, progress, s, seed=5):
    """Two quick marker slashes through c: the first down to the right, the second (after it) down to the left."""
    p = max(0.0, min(1.0, progress))
    rng = np.random.default_rng(seed)
    j = rng.normal(0, 0.06, 4)
    w = max(4, int(14 * s))
    for k, (a, b) in enumerate((((-1.0 + j[0], -1.0), (1.0, 1.0 + j[1])), ((1.0 + j[2], -1.0), (-1.0, 1.0 + j[3])))):
        q = max(0.0, min(1.0, p * 2.0 - k))
        if q <= 0.0:
            continue
        ax, ay = c[0] + a[0] * r, c[1] + a[1] * r
        bx, by = c[0] + b[0] * r, c[1] + b[1] * r
        _marker(d, [(ax, ay), (ax + (bx - ax) * q, ay + (by - ay) * q)], RED, w)


def xarrow(d, pts: dict, age: float, progress: float, s, size):
    """The arrow from the duals to the stone (stopping short of it), then the cross over its middle."""
    a = pts.get("xarrow") or []
    if len(a) < 2 or a[0] is None or a[1] is None:
        return
    frm, to = _xy(a[0]), _xy(a[1])
    L = math.dist(frm, to)
    if L < 80 * s:
        return
    ux, uy = (to[0] - frm[0]) / L, (to[1] - frm[1]) / L
    stop = (to[0] - ux * 70 * s, to[1] - uy * 70 * s)          # the head's tip short of the stone's loop
    hand_arrow(d, stop, progress, s, seed=4, col=RED, frm=frm)
    k = (age - XARROW_X_AT) / XARROW_X_DUR
    if k > 0:
        mid = (frm[0] + (stop[0] - frm[0]) * 0.55, frm[1] + (stop[1] - frm[1]) * 0.55)
        _cross(d, mid, 58 * s, k, s)


def dim(d, pts: dict, progress: float, s):
    """A white measure beside the gap: ticks at the flap's bottom edge and at the lot, a line between with arrowheads, drawn
    down from the edge."""
    g = pts.get("gap") or []
    if len(g) < 2 or g[0] is None or g[1] is None:
        return
    a, b = _xy(g[0]), _xy(g[1])
    p = max(0.0, min(1.0, progress))
    off = 70 * s                                               # beside the edge (to its left on screen)
    xa, xb = a[0] - off, b[0] - off
    w = max(2, int(6 * s))
    al = int(240 * p)
    for (x, y), (x0, y0) in (((xa, a[1]), a), ((xb, b[1]), b)):
        d.line([(x0 - 6 * s, y0), (x - 24 * s, y)], fill=WHITE + (al,), width=w)
    ye = a[1] + (b[1] - a[1]) * p
    xe = xa + (xb - xa) * p
    d.line([(xa, a[1]), (xe, ye)], fill=WHITE + (240,), width=w)
    L = math.dist((xa, a[1]), (xb, b[1])) or 1.0
    ux, uy = (xb - xa) / L, (b[1] - a[1]) / L
    for (x, y), sgn in (((xa, a[1]), 1), ((xe, ye), -1)):
        if math.dist((xa, a[1]), (xe, ye)) > 30 * s:
            hx, hy = x + sgn * ux * 18 * s, y + sgn * uy * 18 * s
            d.polygon([(x, y), (hx - uy * 9 * s, hy + ux * 9 * s), (hx + uy * 9 * s, hy - ux * 9 * s)], fill=WHITE + (240,))


def angle(d, pts: dict, progress: float, s):
    """The plumb line from the clamp (dashed), the flap's line, and the arc between them (its head on the flap's line)."""
    q = pts.get("sail") or []
    if len(q) < 3 or any(v is None for v in q[:3]):
        return
    top, plumb, edge = (_xy(v) for v in q[:3])
    p = max(0.0, min(1.0, progress))
    w = max(3, int(7 * s))
    _dashed(d, top, plumb, WHITE, w, 22 * s, 14 * s, alpha=int(235 * min(1.0, 2 * p)))
    a0 = math.atan2(plumb[1] - top[1], plumb[0] - top[0])
    a1 = math.atan2(edge[1] - top[1], edge[0] - top[0])
    da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    if abs(da) < math.radians(3.0) or p < 0.15:
        return
    r = 0.55 * min(math.dist(top, plumb), math.dist(top, edge))
    u = (p - 0.15) / 0.85
    th = np.linspace(a0, a0 + da * u, max(4, int(40 * u)))
    arc = np.stack([top[0] + r * np.cos(th), top[1] + r * np.sin(th)], 1)
    _marker(d, arc.tolist(), RED, max(4, int(11 * s)))
    if u > 0.85:
        tip = arc[-1]
        tang = math.atan2(arc[-1][1] - arc[-2][1], arc[-1][0] - arc[-2][0])
        for side in (-1, 1):
            b = tang + math.pi + side * 0.55
            _marker(d, [tuple(tip), (tip[0] + 40 * s * math.cos(b), tip[1] + 40 * s * math.sin(b))], RED, max(4, int(11 * s)))


def draw(im: Image.Image, fx: dict, pts: dict) -> Image.Image:
    """The drawn items of this frame over the picture (pts: the renderer's projected points, in this picture's pixels)."""
    items = fx.get("draw", [])
    if not items:
        return im
    s = im.size[0] / 1080
    marker = Image.new("RGBA", im.size, (0, 0, 0, 0))
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dm, dg = ImageDraw.Draw(marker), ImageDraw.Draw(glow)
    for it in items:
        k, on, p, age = it["kind"], it.get("on"), it.get("progress", 1.0), it.get("age", 1.0)
        if k == "circle":
            c = _xy(pts.get(on))
            if _in(c, im.size, 0.0):
                small_circle(dm, c, RADIUS.get(on, 80) * s, p, s, seed=11 + len(on))
        elif k == "xarrow":
            xarrow(dm, pts, age, p, s, im.size)
        elif k == "trace":
            for line in pts.get("trace") or []:
                _trace(dg, [_xy(q) for q in line], p, AMBER, int(10 * s))
        elif k == "dim":
            dim(dm, pts, p, s)
        elif k == "angle":
            angle(dm, pts, p, s)
    out = _glow(im, glow) if glow.getbbox() else im.convert("RGBA")
    out = Image.alpha_composite(out, marker)
    return out.convert("RGB")


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict) -> Image.Image:
    """Every layer of the edit on one frame (prev unused: this film has no rewind)."""
    fx = st["fx"]
    im = draw(im, fx, pts)
    im = transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title slammed on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    im = flash(im, fx)
    return finish(im, st["frame"])


def scale_points(pts: dict, k: float) -> dict:
    """The renderer's points (1080x1920 pixels) for a picture k times that size (scalars kept as they are)."""
    def sc(v):
        if v is None or isinstance(v, (int, float)):
            return v
        if len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
            return [v[0] * k, v[1] * k]
        return [sc(q) for q in v]
    return {name: sc(v) for name, v in pts.items()}
