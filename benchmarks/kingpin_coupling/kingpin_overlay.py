"""EP.75. The edit's layer: the few cards, a hand-drawn ring round the pin, two measurement marks, the cuts. The steel tells the rest."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from benchmarks.brake_squeal.squeal_overlay import _in
from benchmarks.fuel_breakaway.fuel_overlay import _xy, finish, flash, transition
from benchmarks.ignition.ignition_overlay import card
from benchmarks.wheel_off.wheel_overlay import small_circle

from benchmarks.identity import captions

from .kingpin_say_show import ring_px

CHALK = (236, 232, 220)


def draw(im: Image.Image, st: dict, pts: dict) -> Image.Image:
    """The ring over the picture (pts: the renderer's projected points, in this picture's pixels)."""
    items = [it for it in st["fx"].get("draw", []) if it["kind"] == "circle"]
    if not items:
        return im
    s = im.size[0] / 1080
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for it in items:
        c = _xy(pts.get(it["on"]))
        if _in(c, im.size, 0.0):
            small_circle(d, c, ring_px(st, it["on"]) * s, it["progress"], s, seed=11 + len(it["on"]), col=CHALK)
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def measure(im: Image.Image, mark: dict, a, b) -> Image.Image:
    """A thin dimension line between two of the renderer's points, its end ticks, and the figure over its middle."""
    a, b = _xy(a), _xy(b)
    if a is None or b is None:
        return im
    k = min(1.0, max(0.0, mark["age"] / 0.30))
    k = k * k * (3 - 2 * k)
    s = im.size[0] / 1080
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    p, q = np.array(a), np.array(b)
    u = (q - p) / max(1e-6, np.linalg.norm(q - p))
    v = np.array((-u[1], u[0]))
    mid = (p + q) / 2
    p, q = mid + (p - mid) * k, mid + (q - mid) * k
    for col, off, w in (((0, 0, 0, 120), 2.0 * s, 6.0 * s), ((*CHALK, 255), 0.0, 4.0 * s)):
        o = np.array((off, off))
        d.line([tuple(p + o), tuple(q + o)], fill=col, width=max(1, round(w)))
        for e in (p, q):
            d.line([tuple(e + v * 17 * s + o), tuple(e - v * 17 * s + o)], fill=col, width=max(1, round(w)))
    if mark["text"] and k > 0.35:
        font = ImageFont.truetype(str(captions.FONT_FILE), max(8, round(58 * s)))
        w = font.getlength(mark["text"])
        seen = np.clip([a, b], 0, im.size)  # (the figure stays over the part of the line that is in the picture)
        x = min(max(float(seen[:, 0].mean()), w / 2 + 40 * s), im.size[0] - w / 2 - 40 * s)
        y = float(min(a[1], b[1])) - 34 * s
        fade = round(255 * min(1.0, (k - 0.35) / 0.4))
        d.text((x, y), mark["text"], font=font, anchor="ms", fill=(*CHALK, fade), stroke_width=max(1, round(4 * s)), stroke_fill=(12, 12, 14, fade))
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
    im = draw(im, st, pts)
    if st.get("mark"):
        im = measure(im, st["mark"], pts.get("line a"), pts.get("line b"))
    move = fx.get("trans")
    im = whip(im, adjacent, move) if move and move["kind"] == "whip" else transition(im, fx)
    if st.get("card"):
        # the opening's card is already up on frame 0 (a title on the first frame, not one popping in after it)
        age = st["card_age"] if st["film_t"] - st["card_age"] > 1e-6 else max(st["card_age"], 0.18)
        im = card(im, st["card"], age)
    return finish(flash(im, fx), st["frame"])
