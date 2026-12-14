"""EP.62 the edit's layer over each rendered frame (wheel_timeline.frame_state's "fx" and the renderer's projected points), stacked
as EP.61's (cap_overlay, from EP.60's fuel_overlay): the rewind's smear, the freeze's grade, what is drawn, the cut's zoom or whip,
the keyword card, the rewind's icon, the white flash, the vignette and the grain. No text is drawn here except the cards.

What is drawn (a red marker's hand-drawn strokes; amber and white lines with a glow):
- circle: a loop round a pair of points (the nut that never moved, the crooked arrow);
- circles: a quick row of small loops, one after another, round each point of a list in the picture (the ten nuts, the hubs);
- trace: an amber line run along a part (the threads the nut grips);
- torque: a marker arc with its head round the nut, clockwise as the nut turns (tighten);
- bracket: the stretch's dimension, two ticks and a line between the stud's old tip (a dashed ghost line, from the timeline's
  "ghost") and its tip now;
- updown: a double arrow beside the discs, riding up and down with them;
- pairs: a dashed white line through each pair of orange arrows' tips (they point at each other);
- break: the crooked pair's two arrows' own lines, the turned one's in red, going off its partner's."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import _glow
from benchmarks.fuel_breakaway.fuel_overlay import (AMBER, RED, WHITE, YELLOW, _marker, _trace, _xy, finish, flash, grade, hand_circle,
                                                    rewind, rewind_icon, transition)
from benchmarks.ignition.ignition_overlay import card

CROOK_PAIR = 1                     # wheel_place.CROOK_NUT = 2: the pair (2, 3)


def _ok(p, size) -> bool:
    return p is not None and -0.1 * size[0] <= p[0] <= 1.1 * size[0] and -0.1 * size[1] <= p[1] <= 1.1 * size[1]


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def small_circle(d, c, r, progress, s, seed=11, col=RED):
    """A quick marker loop round one point: 1.1 turns from the upper left, the radius wobbling a little."""
    p = max(0.0, min(1.0, progress))
    if p <= 0.0:
        return
    m = max(3, int(60 * p))
    th = -2.3 + 2 * math.pi * 1.1 * p * np.linspace(0, 1, m)
    rng = np.random.default_rng(seed)
    k = rng.normal(0, 1, 3)
    wob = 1.0 + 0.05 * k[0] * np.sin(th * 2 + k[1]) + 0.03 * np.sin(th * 3 + k[2])
    pts = np.stack([c[0] + r * 1.08 * np.cos(th) * wob, c[1] + r * np.sin(th) * wob], 1)
    _marker(d, pts.tolist(), col, max(3, int(10 * s)))


def circles(d, pts: list, age: float, stagger: float, dur: float, size, s):
    """One small loop round each point in the picture, each starting `stagger` seconds after the one before (left to right as
    the eye reads), sized from the points' spacing."""
    q = [(_xy(p)) for p in pts or []]
    q = [p for p in q if _ok(p, size) and 0 <= p[0] <= size[0] and 0 <= p[1] <= size[1]]
    if not q:
        return
    q.sort(key=lambda p: (p[0], p[1]))
    if len(q) > 1:
        dmin = min(math.dist(a, b) for i, a in enumerate(q) for b in q[i + 1:])
    else:
        dmin = 200 * s
    r = max(22 * s, min(0.42 * dmin, 95 * s))
    for j, c in enumerate(q):
        small_circle(d, c, r, _ease((age - j * stagger) / dur), s, seed=31 + j)


def torque_arc(d, c, progress, s, r=None, col=RED):
    """A marker arc round the nut, clockwise on screen, its head at the moving end (the nut tightening)."""
    p = max(0.0, min(1.0, progress))
    if p <= 0.02:
        return
    r = r or 150 * s
    a0 = math.radians(-160.0)
    a1 = a0 + math.radians(250.0) * p                          # screen y is down: increasing angle runs clockwise
    th = np.linspace(a0, a1, max(4, int(50 * p)))
    pts = np.stack([c[0] + r * np.cos(th), c[1] + r * 0.92 * np.sin(th)], 1)
    w = max(3, int(12 * s))
    _marker(d, pts.tolist(), col, w)
    tip = pts[-1]
    tang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
    for side in (-1, 1):
        a = tang + math.pi + side * 0.55
        ln = 44 * s
        _marker(d, [tuple(tip), (tip[0] + ln * math.cos(a), tip[1] + ln * math.sin(a))], col, w)


def _dashed(d, a, b, col, w, dash, gap, alpha=235):
    L = math.dist(a, b)
    if L < 1:
        return
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    t = 0.0
    while t < L:
        e = min(L, t + dash)
        d.line([(a[0] + ux * t, a[1] + uy * t), (a[0] + ux * e, a[1] + uy * e)], fill=col + (alpha,), width=w)
        t = e + gap


def bracket(d, pts: dict, progress, s):
    """The stretch's dimension over the stud: ticks at the old tip and at the tip now, a line with arrowheads between them."""
    g = pts.get("gap") or []
    if len(g) < 2 or g[0] is None or g[1] is None:
        return
    a, b = _xy(g[0]), _xy(g[1])
    p = _ease(progress)
    lift = 70 * s                                               # above the stud's crest
    ya = min(a[1], b[1]) - lift
    w = max(2, int(6 * s))
    for x, y in ((a[0], a[1]), (b[0], b[1])):
        d.line([(x, y - 8 * s), (x, ya - 22 * s)], fill=WHITE + (int(240 * p),), width=w)
    x0, x1 = a[0], a[0] + (b[0] - a[0]) * p
    d.line([(x0, ya), (x1, ya)], fill=WHITE + (240,), width=w)
    for x, sgn in ((x0, 1), (x1, -1)):
        if abs(x1 - x0) > 14 * s:
            d.polygon([(x, ya), (x + sgn * 16 * s, ya - 8 * s), (x + sgn * 16 * s, ya + 8 * s)], fill=WHITE + (240,))


def ghost_line(d, pts: dict, k: float, s):
    """The stud's old tip: a dashed white line across it (the timeline's "ghost", fading in)."""
    gl = [q for q in (pts.get("ghost") or []) if q is not None]
    if k <= 0.01 or len(gl) < 2:
        return
    _dashed(d, _xy(gl[0]), _xy(gl[-1]), WHITE, max(2, int(5 * s)), 16 * s, 10 * s, alpha=int(230 * min(1.0, k)))


def updown(d, pts: dict, progress, age, s):
    """A double-headed arrow beside the discs, bobbing up and down with them (2.2 times a second, as the timeline's shift)."""
    q = [_xy(p) for p in (pts.get("discs") or []) if p is not None]
    if len(q) < 2:
        return
    p = _ease(progress)
    top, bot = q[0], q[1]
    cx = (top[0] + bot[0]) / 2 - 120 * s
    bob = 18 * s * math.sin(2 * math.pi * 2.2 * age)
    h = 150 * s * p
    cy = (top[1] + bot[1]) / 2 + bob
    w = max(3, int(12 * s))
    a, b = (cx, cy - h), (cx, cy + h)
    d.line([a, b], fill=YELLOW + (240,), width=w)
    for tip, sgn in ((a, 1), (b, -1)):
        d.polygon([tip, (tip[0] - 26 * s, tip[1] + sgn * 34 * s), (tip[0] + 26 * s, tip[1] + sgn * 34 * s)], fill=YELLOW + (240,))


def pair_lines(d, pts: dict, progress, s, skip=None):
    """A dashed white line through each pair of arrows' tips, drawn out from the first tip as the shot runs."""
    p = _ease(progress)
    for j, pr in enumerate(pts.get("pairs") or []):
        if j == skip or not pr or len(pr) != 2 or pr[0] is None or pr[1] is None:
            continue
        a, b = _xy(pr[0]), _xy(pr[1])
        e = (a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p)
        _dashed(d, a, e, WHITE, max(2, int(6 * s)), 18 * s, 11 * s)


def break_lines(dm, dg, pts: dict, progress, s):
    """The crooked pair: each arrow's own line from its tip along where it points; the good one in white reaches its partner's
    place, the turned one's in red runs off it."""
    prs = pts.get("pairs") or []
    nuts = pts.get("nuts") or []
    if len(prs) <= CROOK_PAIR or len(nuts) < 2 * CROOK_PAIR + 2:
        return
    tips = prs[CROOK_PAIR]
    cen = nuts[2 * CROOK_PAIR:2 * CROOK_PAIR + 2]
    if None in tips or None in cen:
        return
    p = _ease(progress)
    span = math.dist(_xy(tips[0]), _xy(tips[1]))
    for k, col, layer in ((1, WHITE, dg), (0, RED, dm)):        # nut 2 (k = 0) is the one that turned
        t, c = _xy(tips[k]), _xy(cen[k])
        dx, dy = t[0] - c[0], t[1] - c[1]
        L = math.hypot(dx, dy) or 1.0
        e = (t[0] + dx / L * span * 0.75 * p, t[1] + dy / L * span * 0.75 * p)
        if col == RED:
            _marker(layer, [t, e], RED, max(3, int(9 * s)))
        else:
            _dashed(layer, t, e, WHITE, max(2, int(6 * s)), 18 * s, 11 * s)


def draw(im: Image.Image, fx: dict, pts: dict, st: dict | None = None) -> Image.Image:
    """The drawn items of this frame over the picture (pts: the renderer's projected points, in this picture's pixels)."""
    items = fx.get("draw", [])
    ghost = (st or {}).get("sec", {}).get("ghost", 0.0)
    if not items and ghost <= 0.01:
        return im
    s = im.size[0] / 1080
    marker = Image.new("RGBA", im.size, (0, 0, 0, 0))
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dm, dg = ImageDraw.Draw(marker), ImageDraw.Draw(glow)
    ghost_line(dg, pts, ghost, s)
    breaking = any(it["kind"] == "break" for it in items)
    for it in items:
        k, on = it["kind"], it.get("on")
        p = it.get("progress", 1.0)
        if k == "circle":
            v = pts.get(on) or []
            if len(v) == 2 and v[0] is not None and v[1] is not None:
                hand_circle(dm, _xy(v[0]), _xy(v[1]), p, s)
        elif k == "circles":
            circles(dm, pts.get(on), it["age"], it["stagger"], it["dur"], im.size, s)
        elif k == "trace":
            line = [q for q in (pts.get(on) or []) if q is not None]
            _trace(dg, [_xy(q) for q in line], p, AMBER, max(3, int(11 * s)))
        elif k == "torque":
            c = _xy((pts.get("torque") or [None])[0]) if pts.get("torque") else _xy(pts.get(on))
            if c:
                torque_arc(dm, c, p, s)
        elif k == "bracket":
            bracket(dg, pts, p, s)
        elif k == "updown":
            updown(dg, pts, p, it.get("age", 0.0), s)
        elif k == "pairs":
            pair_lines(dg, pts, p, s, skip=CROOK_PAIR if breaking else None)
        elif k == "break":
            break_lines(dm, dg, pts, p, s)
    out = _glow(im, glow) if glow.getbbox() else im.convert("RGBA")
    out = Image.alpha_composite(out, marker)
    return out.convert("RGB")


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict) -> Image.Image:
    """Every layer of the edit on one frame (prev: the raw frames before it in its shot, newest first, for the rewind's smear)."""
    fx = st["fx"]
    im = rewind(im, prev, fx)
    im = grade(im, fx)
    im = draw(im, fx, pts, st)
    im = transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title slammed on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    im = rewind_icon(im, fx, st["film_t"])
    im = flash(im, fx)
    return finish(im, st["frame"])


def scale_points(pts: dict, k: float) -> dict:
    """The renderer's points (1080x1920 pixels) for a picture k times that size."""
    def sc(v):
        if v is None:
            return None
        if len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
            return [v[0] * k, v[1] * k]
        return [sc(q) for q in v]
    return {name: sc(v) for name, v in pts.items()}
