"""EP.60 the edit's layer over each rendered frame (fuel_timeline.frame_state's "fx" and the renderer's projected points), in the
order a person's edit stacks it:

1. the rewind: the last frames ghosting behind, the colour channels a little apart;
2. the grade: a grey, cool what-if look; the freeze frame a little drained;
3. what is drawn: a red marker's arrow and circle (hand-drawn: wobbly, the stroke running past its start), amber traces along a part,
   a white ring where the halves click, yellow tug arrows and the orange arrow of the hard pull;
4. the cut's transition: a zoom (radial blur, scaling) or a whip pan (sideways blur and slide);
5. the keyword card (EP.53's), the rewind's icon, the white flash;
6. a soft vignette and film grain on every frame.

No text is drawn here except the timeline's cards."""
from __future__ import annotations

import functools
import math

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from benchmarks.elk_test.elk_overlay import _glow
from benchmarks.ignition.ignition_overlay import card
from benchmarks.pedal.pedal_overlay import arrow

RED = (236, 38, 38)
AMBER = (255, 176, 40)
YELLOW = (255, 222, 60)
ORANGE = (255, 120, 30)
WHITE = (255, 255, 255)
ICON = (255, 255, 255)


def _xy(p):
    return None if p is None else (float(p[0]), float(p[1]))


def _marker(d, pts, col, w, shadow=True):
    """A marker stroke: a soft dark shadow under a solid line with round ends."""
    pts = [tuple(q) for q in pts]
    if len(pts) < 2:
        return
    if shadow:
        d.line([(x + 3, y + 4) for x, y in pts], fill=(0, 0, 0, 90), width=w + 4, joint="curve")
    d.line(pts, fill=col + (255,), width=w, joint="curve")
    for q in (pts[0], pts[-1]):
        d.ellipse([q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2], fill=col + (255,))


def _wobble(seed: int, n: int, amp: float) -> np.ndarray:
    rng = np.random.default_rng(seed)
    k = rng.normal(0, 1, (4,))
    s = np.linspace(0, 1, n)
    return amp * (k[0] * np.sin(2 * np.pi * (1.3 * s + k[1])) + 0.5 * k[2] * np.sin(2 * np.pi * (3.1 * s + k[3])))


def hand_circle(d, top, bot, progress, s, seed=7, col=RED):
    """A hand-drawn loop round the coupling: an ellipse along its axis, started at the upper left, running 1.15 turns so the
    stroke overshoots its start, its radius wobbling a little."""
    (x0, y0), (x1, y1) = top, bot
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ln = max(math.hypot(x1 - x0, y1 - y0), 60 * s)
    a_axis = math.atan2(y1 - y0, x1 - x0)
    ra, rb = 0.5 * ln + 40 * s, max(0.30 * ln, 70 * s) + 18 * s
    n = 90
    turns = 1.15 * max(0.0, min(1.0, progress))
    m = max(2, int(n * turns / 1.15))
    th = -2.4 + 2 * math.pi * turns * np.linspace(0, 1, m)
    wob = 1.0 + _wobble(seed, m, 0.035)
    grow = 1.0 + 0.06 * np.linspace(0, 1, m)                   # a hand spirals out a little as it closes the loop
    ex, ey = ra * np.cos(th) * wob * grow, rb * np.sin(th) * wob * grow
    ca, sa = math.cos(a_axis), math.sin(a_axis)
    pts = np.stack([cx + ex * ca - ey * sa, cy + ex * sa + ey * ca], 1)
    _marker(d, pts.tolist(), col, int(13 * s))


def hand_arrow(d, to, progress, s, fade=1.0, seed=3, col=RED, frm=None):
    """A marker arrow drawn toward `to`: a slightly curved shaft from up and to the left (or `frm`), then the two strokes of its head."""
    tx, ty = to
    fx, fy = frm if frm is not None else (tx - 260 * s, ty - 230 * s)
    p = max(0.0, min(1.0, progress))
    n = 40
    u = np.linspace(0, 1, n)
    bend = 40 * s * np.sin(np.pi * u)                           # bowed like a quick hand stroke
    dx, dy = tx - fx, ty - fy
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    stop = 1.0 - 34 * s / L                                     # the head's tip stops short of the part
    xs = fx + dx * u * stop + nx * bend
    ys = fy + dy * u * stop + ny * bend
    k = max(2, int(n * min(1.0, p / 0.75)))
    col = tuple(int(c * fade + 0 * (1 - fade)) for c in col) if fade < 1 else col
    _marker(d, np.stack([xs[:k], ys[:k]], 1).tolist(), col, int(13 * s))
    if p > 0.75:
        h = (p - 0.75) / 0.25
        tip = (xs[-1], ys[-1])
        ang = math.atan2(ys[-1] - ys[-4], xs[-1] - xs[-4])
        for side in (-1, 1):
            a = ang + math.pi + side * 0.55
            ln = 62 * s * h
            _marker(d, [tip, (tip[0] + ln * math.cos(a), tip[1] + ln * math.sin(a))], col, int(13 * s))


def _trace(d, line, frac, col, w):
    pts = [q for q in line if q is not None]
    if len(pts) < 2:
        return
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    left = sum(seg) * max(0.0, min(1.0, frac))
    out = [pts[0]]
    for (a, b), ln in zip(zip(pts, pts[1:]), seg):
        if left <= 0:
            break
        k = min(1.0, left / ln) if ln > 0 else 1.0
        out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
        left -= ln
    d.line([tuple(q) for q in out], fill=col + (240,), width=w, joint="curve")
    for q in (out[0], out[-1]):
        d.ellipse([q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2], fill=col + (240,))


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
        k, p = it["kind"], it["progress"]
        top, bot, joint = _xy(pts.get("cpl_top")), _xy(pts.get("cpl_bot")), _xy(pts.get("joint"))
        if k == "circle" and top and bot:
            hand_circle(dm, top, bot, p, s)
        elif k == "arrow" and joint:
            a = Image.new("RGBA", im.size, (0, 0, 0, 0))
            hand_arrow(ImageDraw.Draw(a), joint, p, s)
            if it.get("fade", 1.0) < 1.0:
                a.putalpha(a.getchannel("A").point(lambda v, f=it["fade"]: int(v * f)))
            marker = Image.alpha_composite(marker, a)
            dm = ImageDraw.Draw(marker)
        elif k == "trace":
            for line in pts.get(it["on"], []) or []:
                _trace(dg, [_xy(q) for q in line], p, AMBER, int(11 * s))
        elif k == "ring" and joint:
            r = (24 + 150 * p) * s
            a = int(255 * (1 - p) ** 1.5)
            dg.ellipse([joint[0] - r, joint[1] - r, joint[0] + r, joint[1] + r], outline=WHITE + (a,), width=max(2, int(10 * s * (1 - 0.6 * p))))
        elif k in ("tug", "pull"):
            a0, b0 = _xy(pts.get("tug_a")), _xy(pts.get("tug_b"))
            if a0 and b0 and p > 0.06:
                dx, dy = b0[0] - a0[0], b0[1] - a0[1]
                L = math.hypot(dx, dy) or 1.0
                ux, uy = dx / L, dy / L
                ln = (120 + 150 * p) * s if k == "tug" else (160 + 260 * p) * s
                start = (a0[0] + ux * 30 * s, a0[1] + uy * 30 * s)
                end = (start[0] + ux * ln, start[1] + uy * ln)
                arrow(dg, start, end, YELLOW if k == "tug" else ORANGE, int((18 if k == "tug" else 26) * s), 10.0, int((52 if k == "tug" else 70) * s))
    out = _glow(im, glow) if glow.getbbox() else im.convert("RGBA")
    out = Image.alpha_composite(out, marker)
    return out.convert("RGB")


# ---------------------------------------------------------------- the edit's picture effects

def _desat(im: Image.Image, k: float) -> Image.Image:
    return ImageEnhance.Color(im).enhance(1.0 - k) if k > 0 else im


def grade(im: Image.Image, fx: dict) -> Image.Image:
    if fx.get("grade") == "whatif" and fx.get("grade_k", 0) > 0:
        # the what-if: nearly black and white, cold, darker and harder, closed in by a heavy vignette (it did not happen)
        k = fx["grade_k"]
        im = _desat(im, 0.9 * k)
        a = np.asarray(im).astype(np.float32)
        a = a * np.array([1 - 0.06 * k, 1 - 0.02 * k, 1 + 0.05 * k], np.float32)
        a = (a - 118.0) * (1 + 0.28 * k) + 118.0 - 22.0 * k
        h, w = a.shape[:2]
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 * 0.7 + ((y - h / 2) / (h / 2)) ** 2)
        a *= (1.0 - 0.45 * k * np.clip((r - 0.35) / 0.85, 0, 1) ** 1.4)[..., None]
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if fx.get("freeze", 0) > 0:
        im = ImageEnhance.Brightness(_desat(im, 0.3 * fx["freeze"])).enhance(1.0 + 0.04 * fx["freeze"])
    return im


def rewind(im: Image.Image, prev: list[Image.Image], fx: dict) -> Image.Image:
    """Scrubbing back: the frames just shown linger behind (a tape's smear), red and blue a few pixels apart."""
    if fx.get("rewind", 0) <= 0:
        return im
    a = np.asarray(im).astype(np.float32)
    w = 1.0
    for k, p in enumerate(prev[:2]):
        wk = 0.45 / (k + 1)
        a = a + wk * np.asarray(p.resize(im.size)).astype(np.float32)
        w += wk
    a /= w
    sh = max(2, int(6 * im.size[0] / 1080))
    out = a.copy()
    out[:, sh:, 0] = a[:, :-sh, 0]
    out[:, :-sh, 2] = a[:, sh:, 2]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def rewind_icon(im: Image.Image, fx: dict, t: float) -> Image.Image:
    if fx.get("rewind", 0) <= 0:
        return im
    s = im.size[0] / 1080
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x, y, h = 820 * s, 300 * s, 70 * s
    alpha = 235 if int(t * 6) % 2 == 0 else 170                 # it blinks, as a deck's does
    for k in range(2):
        x0 = x + k * 0.9 * h
        d.polygon([(x0, y), (x0 + 0.9 * h, y - h / 2), (x0 + 0.9 * h, y + h / 2)], fill=ICON + (alpha,))
    shadow = lay.filter(ImageFilter.GaussianBlur(6 * s))
    shadow = Image.merge("RGBA", (*Image.new("RGB", im.size, (0, 0, 0)).split(), shadow.getchannel("A").point(lambda v: v // 2)))
    out = Image.alpha_composite(im.convert("RGBA"), shadow)
    return Image.alpha_composite(out, lay).convert("RGB")


def transition(im: Image.Image, fx: dict) -> Image.Image:
    tr = fx.get("trans")
    if not tr:
        return im
    a, W, H = tr["amount"], im.size[0], im.size[1]
    if tr["kind"] == "zoom":
        # rushing in: the outgoing frame scales up into a radial blur, the incoming one settles from it
        base = 1.0 + (0.45 if tr["side"] == "out" else 0.3) * a
        acc = np.zeros((H, W, 3), np.float32)
        n = 8
        for k in range(n):
            sc = base * (1 + 0.16 * a * k / (n - 1))
            w2, h2 = int(W * sc), int(H * sc)
            z = im.resize((w2, h2), Image.BILINEAR).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
            acc += np.asarray(z).astype(np.float32)
        return Image.fromarray(np.clip(acc / n, 0, 255).astype(np.uint8))
    if tr["kind"] == "whip":
        # a fast pan: the picture slides out to the left (and the next one in from the right) in a sideways blur
        shift = (-1 if tr["side"] == "out" else 1) * 0.32 * W * a
        span = 0.22 * W * a
        src = np.asarray(im).astype(np.float32)
        acc = np.zeros_like(src)
        n = 14
        for k in range(n):
            dx = int(round(shift + span * (k / (n - 1) - 0.5)))
            acc += np.roll(src, dx, axis=1)
        return Image.fromarray(np.clip(acc / n, 0, 255).astype(np.uint8))
    return im


def flash(im: Image.Image, fx: dict) -> Image.Image:
    k = min(0.9, fx.get("flash", 0.0))
    if k <= 0.01:
        return im
    return Image.blend(im, Image.new("RGB", im.size, (255, 252, 245)), k)


@functools.lru_cache(maxsize=4)
def _vignette(w: int, h: int) -> np.ndarray:
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 * 0.8 + ((y - h / 2) / (h / 2)) ** 2)
    return (1.0 - 0.22 * np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6)[..., None]


def finish(im: Image.Image, f: int, grain: float = 4.0) -> Image.Image:
    """The vignette and a fine, frame-unique grain (as film and phone footage have)."""
    a = np.asarray(im).astype(np.float32) * _vignette(*im.size)
    rng = np.random.default_rng(6000 + f)
    g = rng.normal(0.0, grain, (im.size[1] // 2, im.size[0] // 2)).astype(np.float32)
    g = np.repeat(np.repeat(g, 2, 0), 2, 1)[:im.size[1], :im.size[0], None]
    return Image.fromarray(np.clip(a + g, 0, 255).astype(np.uint8))


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict) -> Image.Image:
    """Every layer of the edit on one frame (prev: the raw frames before it, newest first, for the rewind's smear)."""
    fx = st["fx"]
    im = rewind(im, prev, fx)
    im = grade(im, fx)
    im = draw(im, fx, pts)
    im = transition(im, fx)
    if st.get("card"):
        im = card(im, st["card"], st["card_age"])
    im = rewind_icon(im, fx, st["film_t"])
    im = flash(im, fx)
    return finish(im, st["frame"])
