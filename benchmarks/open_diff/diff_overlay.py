"""EP.71. Mark the tooth contact and link the equal torque arrows to the output shafts."""

from __future__ import annotations

from PIL import Image, ImageDraw

from benchmarks.brake_squeal.squeal_overlay import _in
from benchmarks.fuel_breakaway.fuel_overlay import _xy, finish, flash, transition
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import small_circle

RADIUS = {"mesh": 114}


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
    out = Image.alpha_composite(im.convert("RGBA"), marker)
    return out.convert("RGB")


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict) -> Image.Image:
    """Every layer of the edit on one frame (prev unused: this film has no rewind)."""
    fx = st["fx"]
    im = draw(im, fx, pts)
    if st["segment"] == "H2-torque":
        d = ImageDraw.Draw(im)
        for k in ("left", "right"):
            x, y = pts[k]
            d.arc((x - 45, y - 103, x + 45, y + 103), -85, 95, fill="#ffe06b", width=13)
            d.polygon([(x - 25, y + 102), (x + 11, y + 76), (x + 15, y + 122)], fill="#ffe06b")
    im = transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title slammed on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    im = flash(im, fx)
    return finish(im, st["frame"])
