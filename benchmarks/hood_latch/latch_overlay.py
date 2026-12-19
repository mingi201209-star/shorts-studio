"""EP.70 the edit's layer over each rendered frame (latch_timeline.frame_state's "fx" and the renderer's projected points), stacked as
EP.69's (squeal_overlay): the red marker's loop round the safety hook's lip as it catches the striker (E2), the whip and zoom cuts, the
keyword card, the vignette and the grain. No text is drawn here except the cards."""
from __future__ import annotations

from PIL import Image, ImageDraw

from benchmarks.brake_squeal.squeal_overlay import _in
from benchmarks.fuel_breakaway.fuel_overlay import _xy, finish, flash, transition
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import small_circle

RADIUS = {"lip": 130}                     # px at 1080 wide: the loop round the hook's lip over the bar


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
    im = transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title slammed on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    im = flash(im, fx)
    return finish(im, st["frame"])
