"""EP.65 the edit's layer over each rendered frame (pawl_timeline.frame_state's "fx" and the renderer's projected points), stacked as
EP.64's (sway_overlay): what is drawn, the cut's zoom or whip, the keyword card, the white flash, the vignette and the grain. No text
is drawn here except the cards.

What is drawn (a red marker's hand-drawn strokes, amber for the order):
- circle: a loop round the pawl's tooth (its tip, where it sits in the notch);
- force: nothing here: the push on the tooth is a 3D amber arrow in the picture (the renderer's "Force arrow", shown while a force
  item runs), so it passes behind the case's edge and lies on the gear's face;
- step: the order, without numbers: an amber loop round the first part (the hand brake's grip), then one round the second (the
  shift lever's knob) and a marker arrow from the first to the second."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from benchmarks.fuel_breakaway.fuel_overlay import AMBER, _xy, finish, flash, hand_arrow, transition
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import small_circle

STEP_R = 95                        # px at 1080 wide: the loops round the order's parts


def _in(p, size, margin=0.0) -> bool:
    return (p is not None and -margin * size[0] <= p[0] <= (1 + margin) * size[0]
            and -margin * size[1] <= p[1] <= (1 + margin) * size[1])


def draw(im: Image.Image, fx: dict, pts: dict) -> Image.Image:
    """The drawn items of this frame over the picture (pts: the renderer's projected points, in this picture's pixels)."""
    items = fx.get("draw", [])
    if not items:
        return im
    s = im.size[0] / 1080
    marker = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dm = ImageDraw.Draw(marker)
    steps = {}
    for it in items:
        k, on = it["kind"], it.get("on")
        p = it.get("progress", 1.0)
        c = _xy(pts.get(on))
        if k == "circle" and _in(c, im.size, 0.0):
            small_circle(dm, c, 95 * s, p, s)
        elif k == "step" and _in(c, im.size, 0.0):
            steps[it.get("step", 1)] = (c, p)
            small_circle(dm, c, STEP_R * s, min(1.0, p / 0.7), s, seed=20 + it.get("step", 1), col=AMBER)
    if 1 in steps and 2 in steps:                               # the arrow from the first to the second, drawn with the second loop
        (a, _pa), (b, pb) = steps[1], steps[2]
        L = math.dist(a, b)
        if L > 2.6 * STEP_R * s:
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            r = 1.15 * STEP_R * s
            frm, to = (a[0] + ux * r, a[1] + uy * r), (b[0] - ux * r, b[1] - uy * r)
            hand_arrow(dm, to, max(0.0, (pb - 0.3) / 0.7), s, seed=9, col=AMBER, frm=frm)
    out = Image.alpha_composite(im.convert("RGBA"), marker).convert("RGB")
    return out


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
