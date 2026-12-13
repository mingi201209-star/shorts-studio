"""EP.64 the edit's layer over each rendered frame (sway_timeline.frame_state's "fx" and the renderer's projected points), stacked
as EP.62's (wheel_overlay): the rewind's smear, what is drawn, the cut's zoom or whip, the keyword card, the rewind's icon, the white
flash, the vignette and the grain. No text is drawn here except the cards.

What is drawn (a red marker's hand-drawn strokes; amber, white and cyan lines with a glow):
- circle: a loop round a part (the crate, the ball in its coupler, the car's tail lamps, the pads, the controller's lever);
- swing: the arc the trailer's tail sweeps about the ball (white, dashed), a tick where each of its last swings reached (amber, the
  newest brightest) and the tail now (an amber dot);
- pivot: the hitch ball as the pendulum's pivot (a white ring) and the pendulum's arm from it to the tail;
- axle: a dashed line through the trailer's axle and a fulcrum under it;
- lever: the floor from the ball to the back wall as a beam on the axle (its fulcrum), the crate's weight pressing down on it and
  the nose at the ball: lifted (red, up) with the crate behind the axle, pressed down (amber) with it ahead;
- force: what presses down on the ball (an amber arrow, its length the tongue's load, 200 lb full);
- air: the wall of air from the passing semi, cyan wavy arrows streaming into the trailer's flank;
- pads: the pads clamping the ball (two amber jaws closing either side of it);
- push: the trailer still coming, an amber arrow from the ball along it (red is lost on the red car);
- shove: the car's tail shoved sideways, an amber arrow;
- anchor: the trailer's braked wheels dragging, amber arrows trailing back from their contacts."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import _glow
from benchmarks.fuel_breakaway.fuel_overlay import (AMBER, RED, WHITE, _marker, _xy, finish, flash, hand_arrow, hand_circle, rewind,
                                                    rewind_icon, transition)
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import _dashed, small_circle

CYAN = (120, 220, 255)
FULL_LB = 200.0                    # the tongue's load drawn at full length


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def _in(p, size, margin=0.0) -> bool:
    return (p is not None and -margin * size[0] <= p[0] <= (1 + margin) * size[0]
            and -margin * size[1] <= p[1] <= (1 + margin) * size[1])


def _pts(v) -> list:
    return [_xy(q) for q in (v or []) if q is not None]


def _head(d, tip, frm, col, w, ln):
    ang = math.atan2(tip[1] - frm[1], tip[0] - frm[0])
    for side in (-1, 1):
        a = ang + math.pi + side * 0.55
        _marker(d, [tip, (tip[0] + ln * math.cos(a), tip[1] + ln * math.sin(a))], col, w)


def _arrow(d, a, b, progress, col, w, s, shadow=True):
    """A straight arrow from a to b, drawn out from a (its head once the shaft is there)."""
    p = _ease(progress)
    if p <= 0.02 or math.dist(a, b) < 6 * s:
        return
    e = (a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p)
    _marker(d, [a, e], col, w, shadow=shadow)
    if p > 0.6:
        _head(d, e, a, col, w, min(48 * s, 0.45 * math.dist(a, e)) * min(1.0, (p - 0.6) / 0.3))


def _fulcrum(d, apex, s, col=WHITE, size=34.0, alpha=235):
    h = size * s
    d.polygon([apex, (apex[0] - 0.8 * h, apex[1] + h), (apex[0] + 0.8 * h, apex[1] + h)], fill=col + (alpha,))


# ---------------------------------------------------------------- the items

def circle(dm, pts: dict, on: str, progress: float, size, s):
    if on == "box":
        q = _pts(pts.get("box_corners"))
        if len(q) >= 2:
            xs, ys = [p[0] for p in q], [p[1] for p in q]
            cy = (min(ys) + max(ys)) / 2
            hand_circle(dm, (min(xs), cy), (max(xs), cy), progress, s)
        return
    if on in ("ball", "pads"):
        q = _pts(pts.get("pads"))
        if len(q) == 4:
            a, b = (q[1], q[3]) if math.dist(q[1], q[3]) >= math.dist(q[0], q[2]) else (q[0], q[2])
            hand_circle(dm, a, b, progress, s)
        return
    if on == "lamps":
        q = [p for p in _pts(pts.get("lamps")) if _in(p, size)]
        if len(q) == 2:
            hand_circle(dm, q[0], q[1], progress, s)
        elif len(q) == 1:
            small_circle(dm, q[0], 90 * s, progress, s)
        return
    if on == "lever":                                           # the knob itself (the slot runs past the frame once pushed in)
        q = _pts([pts.get("lever")])
        if q:
            small_circle(dm, q[0], 105 * s, progress, s)
        return
    v = pts.get(on)
    v = _pts(v) if v and isinstance(v[0], (list, tuple)) else _pts([v])
    if len(v) == 1:
        small_circle(dm, v[0], 90 * s, progress, s)
    elif len(v) >= 2:
        hand_circle(dm, v[0], v[-1], progress, s)


def swing(dg, pts: dict, progress: float, s):
    arc = _pts(pts.get("swing_arc"))
    if len(arc) < 2:
        return
    p = _ease(progress)
    w = max(2, int(5 * s))
    n = max(2, int(len(arc) * p))
    mid = len(arc) // 2                                         # drawn out from the middle both ways
    lo, hi = max(0, mid - n // 2), min(len(arc), mid + n // 2 + 1)
    for a, b in zip(arc[lo:hi], arc[lo + 1:hi]):
        _dashed(dg, a, b, WHITE, w, 14 * s, 9 * s, alpha=int(210 * p))
    peaks = _pts(pts.get("swing_peaks"))
    for j, c in enumerate(peaks):
        k = (j + 1) / len(peaks)                                # the newest swing brightest and biggest
        r = (9 + 7 * k) * s
        dg.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=AMBER + (int(255 * p * (0.45 + 0.55 * k)),))
    now = _xy(pts.get("swing_now"))
    if now is not None:
        r = 15 * s
        dg.ellipse([now[0] - r, now[1] - r, now[0] + r, now[1] + r], fill=AMBER + (int(255 * p),))


def pivot(dg, pts: dict, progress: float, s):
    b, now = _xy(pts.get("ball")), _xy(pts.get("swing_now"))
    if b is None:
        return
    p = _ease(progress)
    w = max(2, int(5 * s))
    r = 20 * s
    dg.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], outline=WHITE + (int(240 * p),), width=max(3, int(6 * s)))
    if now is not None:
        e = (b[0] + (now[0] - b[0]) * p, b[1] + (now[1] - b[1]) * p)
        _dashed(dg, b, e, WHITE, w, 18 * s, 10 * s, alpha=int(220 * p))


def axle(dg, pts: dict, progress: float, s):
    wl = _pts(pts.get("wheels"))
    if len(wl) != 2:
        return
    p = _ease(progress)
    a, b = wl
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    ext = 0.25
    a2 = (a[0] + (a[0] - b[0]) * ext, a[1] + (a[1] - b[1]) * ext)
    b2 = (b[0] + (b[0] - a[0]) * ext, b[1] + (b[1] - a[1]) * ext)
    e1 = (c[0] + (a2[0] - c[0]) * p, c[1] + (a2[1] - c[1]) * p)
    e2 = (c[0] + (b2[0] - c[0]) * p, c[1] + (b2[1] - c[1]) * p)
    _dashed(dg, c, e1, WHITE, max(3, int(7 * s)), 18 * s, 10 * s, alpha=int(240 * p))
    _dashed(dg, c, e2, WHITE, max(3, int(7 * s)), 18 * s, 10 * s, alpha=int(240 * p))
    g = _xy(pts.get("axle_ground"))
    if g is not None and p > 0.5:
        _fulcrum(dg, (g[0], g[1] - 6 * s), s, alpha=int(235 * min(1.0, (p - 0.5) / 0.3)))


def lever(dm, dg, pts: dict, on: str, progress: float, s):
    """The floor as a beam on the axle: drawn ball to back wall, then the crate's weight and the nose's answer."""
    fl = [_xy(q) for q in (pts.get("floor") or [])]
    if len(fl) != 5 or any(q is None for q in fl):
        return
    ball, front, ax, box, back = fl
    p = min(1.0, progress / 0.55)
    beam = [ball, front, ax, back]
    seg = [math.dist(a, b) for a, b in zip(beam, beam[1:])]
    left = sum(seg) * _ease(p)
    out = [beam[0]]
    for (a, b), ln in zip(zip(beam, beam[1:]), seg):
        if left <= 0:
            break
        k = min(1.0, left / ln) if ln > 0 else 1.0
        out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
        left -= ln
    w = max(4, int(10 * s))
    dg.line(out, fill=WHITE + (240,), width=w, joint="curve")
    _fulcrum(dg, (ax[0], ax[1] + 6 * s), s, col=WHITE, size=40)
    q = max(0.0, (progress - 0.45) / 0.55)
    if q <= 0:
        return
    bw = [_xy(v) for v in (pts.get("box_weight") or [])]
    if len(bw) == 2 and None not in bw:
        _arrow(dm, bw[0], (bw[0][0] + (bw[1][0] - bw[0][0]) * 0.75, bw[0][1] + (bw[1][1] - bw[0][1]) * 0.75), q, AMBER,
               max(4, int(12 * s)), s)
    top, low = _xy(pts.get("ball_top")), _xy(pts.get("ball_low"))
    if top is None or low is None:
        return
    if on == "back":                                            # the crate behind the axle: the nose lifts
        _arrow(dm, ball, (ball[0] + (top[0] - ball[0]) * 0.85, ball[1] + (top[1] - ball[1]) * 0.85), q, RED, max(4, int(12 * s)), s)
    else:                                                       # ahead of it: the nose presses down
        _arrow(dm, top, (ball[0] + (top[0] - ball[0]) * 0.12, ball[1] + (top[1] - ball[1]) * 0.12), q, AMBER, max(4, int(12 * s)), s)


def force(dm, pts: dict, lb: float | None, progress: float, s):
    """The load on the ball: an amber arrow down onto it from above, as long as the load is big (200 lb full); a tick when ~0."""
    b, top = _xy(pts.get("ball")), _xy(pts.get("ball_top"))
    if b is None or top is None or lb is None:
        return
    k = max(0.0, min(1.0, lb / FULL_LB))
    p = _ease(progress)
    gap = 0.18
    tip = (b[0] + (top[0] - b[0]) * gap, b[1] + (top[1] - b[1]) * gap)
    if k < 0.06:                                                # almost nothing: a flat dash over the ball
        L = 34 * s * p
        _marker(dm, [(tip[0] - L, tip[1]), (tip[0] + L, tip[1])], AMBER, max(4, int(12 * s)))
        return
    tail = (tip[0] + (top[0] - b[0]) * 1.6 * k, tip[1] + (top[1] - b[1]) * 1.6 * k)
    _arrow(dm, tail, tip, p, AMBER, max(5, int((8 + 10 * k) * s)), s)


def air(dg, pts: dict, age: float, progress: float, s):
    """Wavy cyan streams from the semi's side into the trailer's flank, flowing (their dashes run along them)."""
    src, dst = _pts(pts.get("flank_out")), _pts(pts.get("flank"))
    if len(src) != len(dst) or not src:
        return
    p = _ease(progress)
    w = max(3, int(7 * s))
    for j, (a, b) in enumerate(zip(src, dst)):
        L = math.dist(a, b)
        if L < 20 * s:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = -uy, ux
        u = np.linspace(0.0, p, 40)
        wav = 14 * s * np.sin(2 * math.pi * (2.2 * u - 1.6 * age) + j)
        line = [(a[0] + ux * L * uu + nx * ww, a[1] + uy * L * uu + ny * ww) for uu, ww in zip(u, wav)]
        off = (age * 160 * s) % (34 * s)                        # the dashes flow towards the flank
        acc, prev = -off, line[0]
        for q in line[1:]:
            seg = math.dist(prev, q)
            if int((acc % (34 * s)) // (20 * s)) == 0:
                dg.line([prev, q], fill=CYAN + (int(235 * p),), width=w)
            acc += seg
            prev = q
        if p > 0.9:
            _head(dg, line[-1], line[-4], CYAN, w, 26 * s)


def pads(dg, pts: dict, age: float, progress: float, s):
    q = _pts(pts.get("pads"))
    b = _xy(pts.get("ball"))
    if len(q) != 4 or b is None:
        return
    p = _ease(progress)
    a, c = (q[1], q[3]) if math.dist(q[1], q[3]) >= math.dist(q[0], q[2]) else (q[0], q[2])
    half = max(26 * s, 0.5 * math.dist(a, c) + 10 * s)
    ux, uy = (c[0] - a[0]), (c[1] - a[1])
    L = math.hypot(ux, uy) or 1.0
    ux, uy = ux / L, uy / L
    squeeze = 1.0 + 0.9 * (1 - p) + 0.06 * math.sin(2 * math.pi * 3.0 * age)
    w = max(4, int(11 * s))
    for sgn in (-1, 1):
        cx, cy = b[0] + sgn * ux * half * squeeze, b[1] + sgn * uy * half * squeeze
        ang = math.atan2(uy, ux) + (math.pi if sgn > 0 else 0.0)
        th = np.linspace(ang - 1.0, ang + 1.0, 16)
        r = 0.9 * half
        arc = [(cx + r * 0.35 * math.cos(t), cy + r * math.sin(t)) for t in th] if abs(ux) > abs(uy) else \
              [(cx + r * math.cos(t), cy + r * 0.35 * math.sin(t)) for t in th]
        dg.line(arc, fill=AMBER + (int(245 * p),), width=w, joint="curve")


def anchor(dm, pts: dict, age: float, progress: float, s):
    cs, dr = _pts(pts.get("contacts")), _pts(pts.get("drag"))
    if len(cs) != 2 or len(dr) != 2:
        return
    p = _ease(progress)
    for j, (a, b) in enumerate(zip(cs, dr)):
        _arrow(dm, a, b, p, AMBER, max(5, int(13 * s)), s)
        for k in (0.35, 0.7):                                  # speed lines either side, flickering a little
            off = (10 + 6 * math.sin(2 * math.pi * 4 * age + j + k)) * s
            L = math.dist(a, b) or 1.0
            nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
            m = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            for sg in (-1, 1):
                q0 = (m[0] + sg * nx * (22 * s + off), m[1] + sg * ny * (22 * s + off))
                q1 = (q0[0] + (b[0] - a[0]) * 0.18 * p, q0[1] + (b[1] - a[1]) * 0.18 * p)
                _marker(dm, [q0, q1], AMBER, max(3, int(6 * s)), shadow=False)


def draw(im: Image.Image, fx: dict, pts: dict, st: dict | None = None) -> Image.Image:
    """The drawn items of this frame over the picture (pts: the renderer's projected points, in this picture's pixels)."""
    items = fx.get("draw", [])
    if not items:
        return im
    st = st or {}
    s = im.size[0] / 1080
    marker = Image.new("RGBA", im.size, (0, 0, 0, 0))
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dm, dg = ImageDraw.Draw(marker), ImageDraw.Draw(glow)
    for it in items:
        k, on = it["kind"], it.get("on")
        p, age = it.get("progress", 1.0), it.get("age", 0.0)
        if k == "circle":
            circle(dm, pts, on, p, im.size, s)
        elif k == "swing":
            swing(dg, pts, p, s)
        elif k == "pivot":
            pivot(dg, pts, p, s)
        elif k == "axle":
            axle(dg, pts, p, s)
        elif k == "lever":
            lever(dm, dg, pts, on, p, s)
        elif k == "force":
            force(dm, pts, st.get("tongue_lb"), p, s)
        elif k == "air":
            air(dg, pts, age, p, s)
        elif k == "pads":
            pads(dg, pts, age, p, s)
        elif k == "push":
            q = _pts(pts.get("push"))
            if len(q) == 2:
                hand_arrow(dm, q[1], p, s, frm=q[0], col=AMBER)        # amber: a red arrow is lost on the red car
        elif k == "shove":
            q = _pts(pts.get("shove"))
            if len(q) == 2:
                hand_arrow(dm, q[1], p, s, frm=q[0], seed=5, col=AMBER)
        elif k == "anchor":
            anchor(dm, pts, age, p, s)
    out = _glow(im, glow) if glow.getbbox() else im.convert("RGBA")
    out = Image.alpha_composite(out, marker)
    return out.convert("RGB")


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict) -> Image.Image:
    """Every layer of the edit on one frame (prev: the raw frames before it in its shot, newest first, for the rewind's smear)."""
    fx = st["fx"]
    im = rewind(im, prev, fx)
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
    """The renderer's points (1080x1920 pixels) for a picture k times that size (scalars kept as they are)."""
    def sc(v):
        if v is None or isinstance(v, (int, float)):
            return v
        if len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
            return [v[0] * k, v[1] * k]
        return [sc(q) for q in v]
    return {name: sc(v) for name, v in pts.items()}
