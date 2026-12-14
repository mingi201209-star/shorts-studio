"""EP.63 the edit's layer over each rendered frame (hydro_timeline.frame_state's "fx" and the renderer's projected points), stacked
as EP.62's (wheel_overlay): what is drawn, the cut's zoom or whip, the keyword card, the white flash, the vignette and the grain. No
text is drawn here except the cards.

What is drawn (a red marker's hand-drawn strokes; amber, cyan and white lines with a glow):
- circle: a loop round the part (the intake's slot, the bent rod);
- airflow: cyan chevrons streaming into a mouth (the slot, the snorkel's head): the air the engine breathes;
- trace: an amber line run up the snorkel from its foot to its head;
- bracket: a dimension beside the cylinder's top, two ticks and a line with arrowheads (the squeezed air's thin space, the water's
  layer that will not shrink);
- spin: a marker arc round the crank, its head at the moving end (it keeps turning);
- depth: a white dimension from the road up to the water's surface beside the front wheel (knee-deep);
- arrow: a marker arrow down onto the wave's crest ahead of the bumper;
- level: a dashed white line at the still water's level along the car's side, and a red marker arrow down to the trough under the
  intake."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import _glow
from benchmarks.fuel_breakaway.fuel_overlay import (AMBER, RED, WHITE, _marker, _trace, _xy, finish, flash, grade, hand_arrow,
                                                    hand_circle, transition)
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import _dashed, scale_points  # noqa: F401 (scale_points: the assembler's)

CYAN = (120, 220, 255)


def _ok(p) -> bool:
    return p is not None and len(p) == 2 and p[0] is not None and p[1] is not None


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def circle_box(d, box, progress, s):
    """A loop round the projected corners of a part (the slot's four corners): its diagonal's ends."""
    q = [_xy(p) for p in box or [] if _ok(p)]
    if len(q) < 2:
        return
    xs, ys = [p[0] for p in q], [p[1] for p in q]
    hand_circle(d, (min(xs), min(ys)), (max(xs), max(ys)), progress, s)


def airflow(d, mouth, age: float, k: float, s, toward=(-0.55, -0.25)):
    """Cyan chevrons streaming into the mouth along a short path from beside it (toward: the direction they come from, in the
    picture), each sliding in and fading as it arrives; k fades the whole stream in."""
    if not _ok(mouth):
        return
    c = _xy(mouth)
    L = 300 * s
    ux, uy = toward
    n = math.hypot(ux, uy) or 1.0
    ux, uy = ux / n, uy / n
    px_, py_ = -uy, ux
    w = max(3, int(8 * s))
    for j in range(7):
        ph = (age * 1.6 + j / 7.0) % 1.0                         # 0 far out, 1 at the mouth
        lane = (j % 3 - 1) * 34 * s
        x = c[0] + ux * L * (1 - ph) + px_ * lane * (1 - ph)
        y = c[1] + uy * L * (1 - ph) + py_ * lane * (1 - ph)
        a = int(235 * k * min(1.0, ph / 0.2) * min(1.0, (1 - ph) / 0.15))
        if a <= 4:
            continue
        sz = 20 * s
        tip = (x - ux * sz * 0.6, y - uy * sz * 0.6)
        for sg in (-1, 1):
            d.line([(x + ux * sz * 0.4 + px_ * sg * sz * 0.7, y + uy * sz * 0.4 + py_ * sg * sz * 0.7), tip], fill=CYAN + (a,), width=w)


def bracket(d, pair, progress, s, side=-1, col=WHITE):
    """A vertical dimension beside two points (bottom, top) of the cut: ticks at each, a line with arrowheads between them, to the
    side (side -1: left) of the cylinder."""
    if not pair or len(pair) < 2 or not _ok(pair[0]) or not _ok(pair[1]):
        return
    a, b = _xy(pair[0]), _xy(pair[1])
    p = _ease(progress)
    x = min(a[0], b[0]) + side * 150 * s
    w = max(2, int(6 * s))
    for q in (a, b):
        d.line([(q[0] + side * 40 * s, q[1]), (x + side * 18 * s, q[1])], fill=col + (int(240 * p),), width=w)
    y0, y1 = a[1], a[1] + (b[1] - a[1]) * p
    d.line([(x, y0), (x, y1)], fill=col + (240,), width=w)
    if abs(y1 - y0) > 20 * s:
        for y, sg in ((y0, 1 if y1 > y0 else -1), (y1, -1 if y1 > y0 else 1)):
            d.polygon([(x, y), (x - 9 * s, y + sg * 18 * s), (x + 9 * s, y + sg * 18 * s)], fill=col + (240,))


def spin_arc(d, pair, progress, age, s):
    """A marker arc round the crank (pair: its centre and a point at the arc's radius), its head running on with the crank."""
    if not pair or len(pair) < 2 or not _ok(pair[0]) or not _ok(pair[1]):
        return
    c, e = _xy(pair[0]), _xy(pair[1])
    r = max(math.dist(c, e), 60 * s) * 1.25
    p = _ease(progress)
    a0 = -2.6 + 2.2 * age
    a1 = a0 + math.radians(220.0) * p
    th = np.linspace(a0, a1, max(4, int(50 * p)))
    pts = np.stack([c[0] + r * np.cos(th), c[1] + r * np.sin(th)], 1)
    w = max(3, int(12 * s))
    if len(pts) < 2 or p < 0.03:
        return
    _marker(d, pts.tolist(), RED, w)
    tip = pts[-1]
    tang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
    for sg in (-1, 1):
        a = tang + math.pi + sg * 0.55
        _marker(d, [tuple(tip), (tip[0] + 42 * s * math.cos(a), tip[1] + 42 * s * math.sin(a))], RED, w)


def level(dm, dg, pts, progress, s):
    """The still water's level as a dashed white line along the car's side (drawn out from ahead of the bumper), then a red arrow
    down to the trough's bottom under the intake."""
    ln = pts.get("level") or []
    if len(ln) < 2 or not _ok(ln[0]) or not _ok(ln[1]):
        return
    a, b = _xy(ln[0]), _xy(ln[1])
    p = _ease(progress)
    e = (a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p)
    _dashed(dg, a, e, WHITE, max(2, int(6 * s)), 18 * s, 11 * s)
    dp = pts.get("dip")
    if _ok(dp) and progress > 0.6:
        q = _xy(dp)
        hand_arrow(dm, q, min(1.0, (progress - 0.6) / 0.4), s, frm=(q[0], q[1] - 210 * s))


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
        k, on = it["kind"], it.get("on")
        p, age = it.get("progress", 1.0), it.get("age", 0.0)
        if k == "circle":
            if on == "slot":
                circle_box(dm, pts.get("slot_box"), p, s)
            else:
                c = pts.get(on)
                if _ok(c):
                    q = _xy(c)
                    hand_circle(dm, (q[0] - 90 * s, q[1] - 150 * s), (q[0] + 90 * s, q[1] + 150 * s), p, s)
        elif k == "airflow":
            airflow(dg, pts.get("slot" if on == "slot" else "head"), age, _ease(age / 0.3), s,
                    toward=(-0.75, -0.15) if on == "slot" else (-0.2, -0.9))
        elif k == "trace":
            line = [q for q in (pts.get("pipe") or []) if _ok(q)]
            _trace(dg, [_xy(q) for q in line], p, AMBER, max(3, int(11 * s)))
        elif k == "bracket":
            bracket(dg, pts.get(on), p, s, col=WHITE if on == "gas" else AMBER)
        elif k == "spin":
            spin_arc(dm, pts.get("crank"), p, age, s)
        elif k == "depth":
            bracket(dg, pts.get("depth"), p, s, side=-1)
        elif k == "wave":
            line = [q for q in (pts.get("crest_line") or []) if _ok(q)]
            _trace(dg, [_xy(q) for q in line], p, WHITE, max(3, int(9 * s)))
        elif k == "arrow":
            c = pts.get("crest")
            if _ok(c):
                q = _xy(c)
                hand_arrow(dm, (q[0], q[1] - 20 * s), p, s, frm=(q[0] + 60 * s, q[1] - 260 * s))
        elif k == "level":
            level(dm, dg, pts, p, s)
    out = _glow(im, glow) if glow.getbbox() else im.convert("RGBA")
    out = Image.alpha_composite(out, marker)
    return out.convert("RGB")


def frame(im: Image.Image, st: dict, pts: dict) -> Image.Image:
    """Every layer of the edit on one frame."""
    fx = st["fx"]
    im = grade(im, fx)
    im = draw(im, fx, pts)
    im = transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (slammed on the first frame, not popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    im = flash(im, fx)
    return finish(im, st["frame"])
