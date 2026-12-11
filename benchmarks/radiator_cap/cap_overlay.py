"""EP.61 the edit's layer over each rendered frame (cap_timeline.frame_state's "fx" and the renderer's projected points), stacked
as EP.60's (fuel_overlay): the rewind's smear, the freeze's grade, what is drawn (a red marker's hand-drawn circle round the seal or
the cap, amber traces along the coolant's path, the water jacket and the crack, a white ring where the cap pops), the cut's zoom or
whip, the keyword card, the rewind's icon, the white flash, the vignette and the grain. No text is drawn here except the cards."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import _glow
from benchmarks.fuel_breakaway.fuel_overlay import (AMBER, WHITE, _trace, _xy, finish, flash, grade, hand_circle, rewind, rewind_icon,
                                                    transition)
from benchmarks.ignition.ignition_overlay import card


def _lines(v) -> list:
    """A projected polyline, or several, as a list of polylines (points may be None behind the camera)."""
    if not v:
        return []
    first = v[0]
    if first is None or (len(first) == 2 and all(isinstance(x, (int, float)) for x in first)):
        return [v]
    return list(v)


def _pair(pts: dict, on: str):
    """The two ends a circle goes round: the seal's two sides (the cap's section) or a named pair of points."""
    if on == "seal":
        return _xy(pts.get("seal_l")), _xy(pts.get("seal_r"))
    v = pts.get(on) or []
    if len(v) == 2:
        return _xy(v[0]), _xy(v[1])
    return None, None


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
        k, p, on = it["kind"], it["progress"], it["on"]
        if k == "circle":
            a, b = _pair(pts, on)
            if a and b:
                # the circle's axis runs across the pair: hand_circle draws its long axis from "top" to "bottom"
                hand_circle(dm, a, b, p, s)
        elif k == "trace":
            for line in _lines(pts.get(on)):
                _trace(dg, [_xy(q) for q in line], p, AMBER, int(11 * s))
        elif k == "ring":
            c = _xy(pts.get(on))
            if c:
                r = (24 + 150 * p) * s
                a = int(255 * (1 - p) ** 1.5)
                dg.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=WHITE + (a,), width=max(2, int(10 * s * (1 - 0.6 * p))))
    out = _glow(im, glow) if glow.getbbox() else im.convert("RGBA")
    out = Image.alpha_composite(out, marker)
    return out.convert("RGB")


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


def scale_points(pts: dict, k: float) -> dict:
    """The renderer's points (1080x1920 pixels) for a picture k times that size."""
    def sc(v):
        if v is None:
            return None
        if len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
            return [v[0] * k, v[1] * k]
        return [sc(q) for q in v]
    return {name: sc(v) for name, v in pts.items()}


__all__ = ["draw", "frame", "scale_points", "math"]
