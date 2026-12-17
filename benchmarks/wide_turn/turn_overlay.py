"""EP.67 the edit's layer over each rendered frame (turn_timeline.frame_state's "fx" and the renderer's projected points), stacked as
EP.66's (flap_overlay): the red marker's loop round the hit, the cut's zoom, the keyword card, the white flash at the hit, the
vignette and the grain. No text is drawn here except the cards.

The tracks (the wheels' paths drawn on the road), the off-tracking's swept band and the lit gap are drawn in the scene itself by
the renderer (they lie on the asphalt, under the rig, in the picture's perspective), so this layer only adds what an editor would
add on top: one hand-drawn loop round the car under the trailer in A2, the flashes and the cards."""
from __future__ import annotations

from PIL import Image, ImageDraw

from benchmarks.fuel_breakaway.fuel_overlay import _xy, finish, flash, transition
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import small_circle

RADIUS = {"hit": 110}                                       # px at 1080 wide: the loop round the duals in the hood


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
    for it in items:
        k, on, p = it["kind"], it.get("on"), it.get("progress", 1.0)
        if k == "circle":
            c = _xy(pts.get(on))
            if _in(c, im.size, 0.0):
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


def scale_points(pts: dict, k: float) -> dict:
    """The renderer's points (1080x1920 pixels) for a picture k times that size (scalars kept as they are)."""
    def sc(v):
        if v is None or isinstance(v, (int, float)):
            return v
        if len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
            return [v[0] * k, v[1] * k]
        return [sc(q) for q in v]
    return {name: sc(v) for name, v in pts.items()}
