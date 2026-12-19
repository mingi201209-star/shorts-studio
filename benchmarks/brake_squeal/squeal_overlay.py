"""EP.69 the edit's layer over each rendered frame (squeal_timeline.frame_state's "fx" and the renderer's projected points), stacked as
EP.68's (brake_overlay): the red marker's loop round the tab's tip (D2, E2), the marker's squeal lines off it once it touches the disc
(E2), the whip and zoom cuts, the keyword card, the vignette and the grain. No text is drawn here except the cards."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from benchmarks.fuel_breakaway.fuel_overlay import RED, _marker, _xy, finish, flash, transition
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import small_circle

RADIUS = {"tab": 120}                     # px at 1080 wide: the loop round the tab's tip
WAVE_PERIOD = 0.32                        # s: a new squeal line leaves the tip this often


def _in(p, size, margin=0.0) -> bool:
    return (p is not None and -margin * size[0] <= p[0] <= (1 + margin) * size[0]
            and -margin * size[1] <= p[1] <= (1 + margin) * size[1])


def waves(d, c, age: float, s: float) -> None:
    """Three short marker arcs off the tip, up and to the right (the squeal), each moving out and shrinking as the next starts."""
    for k in range(3):
        a = age - k * WAVE_PERIOD / 3
        if a < 0:
            continue
        ph = (a % WAVE_PERIOD) / WAVE_PERIOD
        r = (150 + 150 * ph + 70 * k) * s
        half = 0.5 * (1.0 - 0.6 * ph)
        th = np.linspace(-0.85 - half, -0.85 + half, 18)
        pts = np.stack([c[0] + r * np.cos(th), c[1] + r * np.sin(th)], 1)
        _marker(d, pts.tolist(), RED, max(3, int(9 * s * (1.0 - 0.5 * ph))))


def draw(im: Image.Image, fx: dict, pts: dict) -> Image.Image:
    """The drawn items of this frame over the picture (pts: the renderer's projected points, in this picture's pixels)."""
    items = fx.get("draw", [])
    if not items:
        return im
    s = im.size[0] / 1080
    marker = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dm = ImageDraw.Draw(marker)
    for it in items:
        k, on, p = it["kind"], it.get("on"), it.get("progress", 1.0)
        c = _xy(pts.get(on))
        if not _in(c, im.size, 0.0):
            continue
        if k == "circle":
            small_circle(dm, c, RADIUS.get(on, 90) * s, p, s, seed=11 + len(on))
        elif k == "waves":
            waves(dm, c, it.get("age", 0.0), s)
    out = Image.alpha_composite(im.convert("RGBA"), marker)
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
