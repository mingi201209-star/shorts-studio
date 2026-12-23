"""EP.74. The edit's layer: the few cards, one hand-drawn ring round the gap, the cuts. The fuel and the steel tell the rest."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from benchmarks.brake_squeal.squeal_overlay import _in
from benchmarks.fuel_breakaway.fuel_overlay import _xy, finish, flash, transition
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import _marker

from .tanker_say_show import RING_FLAT, RING_PX


def flat_ring(d, c, rx, ry, progress, s, seed, col):
    """A quick marker loop drawn along a strip: small_circle's hand, flattened."""
    p = min(1.0, max(0.0, progress))
    if p <= 0:
        return
    th = -2.6 + 2 * np.pi * 1.08 * p * np.linspace(0, 1, max(3, int(70 * p)))
    k = np.random.default_rng(seed).normal(0, 1, 3)
    wob = 1 + 0.03 * k[0] * np.sin(2 * th + k[1]) + 0.02 * np.sin(3 * th + k[2])
    _marker(d, np.stack([c[0] + rx * np.cos(th) * wob, c[1] + ry * np.sin(th) * wob], 1).tolist(), col, max(3, int(10 * s)))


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
            r = RING_PX[it["on"]] * s
            flat_ring(d, c, r, r * RING_FLAT[it["on"]], it["progress"], s, seed=11 + len(it["on"]), col=(236, 232, 220))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def adjacent_picture(records, st):
    """Use the real frame across the cut, never a wrapped copy of the current shot."""
    move = st["fx"].get("trans")
    if move and move["kind"] == "whip":
        with Image.open(records[move["adjacent"]][1]) as other:
            return other.convert("RGB")
    return None


def whip(im, adjacent, move):
    """Pan across two overlapping shots. Integrate every pixel in the horizontal shutter interval."""
    if adjacent is None or adjacent.size != im.size:
        raise ValueError("Whip requires a matching frame from the next or preceding shot")
    w, h = im.size
    outgoing = move["side"] == "out"
    first, second = (im, adjacent) if outgoing else (adjacent, im)
    overlap = round(w * 0.32)
    span = w - overlap
    strip = Image.new("RGB", (w + span, h))
    strip.paste(first)
    mix = np.linspace(0, 1, overlap)
    mask = Image.fromarray(np.uint8(255 * mix * mix * (3 - 2 * mix))[None, :]).resize((overlap, h))
    alpha = Image.new("L", (w, h), 255)
    alpha.paste(mask)
    strip.paste(second, (span, 0), alpha)

    t = 0.42 * move["amount"]
    offset = round(span * (t if outgoing else 1 - t))
    # A dense box integration prevents the separated repeated contours of a sparse multi-tap roll.
    radius = min(offset, span - offset, max(16, round(w * 0.14 * move["amount"])))
    crop = np.asarray(strip.crop((offset - radius, 0, offset + w + radius, h)))
    total = np.zeros((h, crop.shape[1] + 1, 3), dtype=np.uint32)
    np.cumsum(crop, axis=1, dtype=np.uint32, out=total[:, 1:])
    width = 2 * radius + 1
    return Image.fromarray(((total[:, width:] - total[:, :-width]) // width).astype(np.uint8))


def frame(im: Image.Image, prev: list[Image.Image], st: dict, pts: dict, adjacent=None) -> Image.Image:
    """Every layer of the edit on one frame (prev unused: this film has no rewind)."""
    fx = st["fx"]
    im = draw(im, fx, pts)
    move = fx.get("trans")
    im = whip(im, adjacent, move) if move and move["kind"] == "whip" else transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    return finish(flash(im, fx), st["frame"])
