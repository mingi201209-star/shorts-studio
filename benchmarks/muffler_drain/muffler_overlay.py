"""EP.72. The edit's layer: the few cards, one hand-drawn ring round the lowest point, the cuts. The metal and the water tell the rest."""

from __future__ import annotations

from PIL import Image, ImageDraw

from benchmarks.brake_squeal.squeal_overlay import _in
from benchmarks.fuel_breakaway.fuel_overlay import _xy, finish, flash, transition
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import small_circle

from .muffler_say_show import RING_PX


def draw(im: Image.Image, fx: dict, pts: dict) -> Image.Image:
    """The ring over the picture (pts: the renderer's projected points, in this picture's pixels)."""
    items = [it for it in fx.get("draw", []) if it["kind"] == "circle"]
    if not items:
        return im
    s = im.size[0] / 1080
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for it in items:
        c = _xy(pts.get(it["on"]))
        if _in(c, im.size, 0.0):
            small_circle(d, c, RING_PX[it["on"]] * s, it["progress"], s, seed=11 + len(it["on"]), col=(236, 232, 220))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict) -> Image.Image:
    """Every layer of the edit on one frame (prev unused: this film has no rewind)."""
    fx = st["fx"]
    im = transition(draw(im, fx, pts), fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    return finish(flash(im, fx), st["frame"])
