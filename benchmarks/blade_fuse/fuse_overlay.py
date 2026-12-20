"""Wordless edit shared by the muted contact sheets and the film."""

from PIL import Image, ImageDraw

from benchmarks.fuel_breakaway.fuel_overlay import transition
from benchmarks.ignition.ignition_overlay import card, eo
from benchmarks.wheel_off.wheel_overlay import small_circle

from . import fuse_timeline as tl


def frame(im, st, points, marks, muted=False):
    im = transition(im, st["fx"])
    t = st["t"]
    for line, word, name in [(3, "edge", "edge"), (4, "bare", "wire"), (8, "gap", "link")]:
        since = tl.word_at(line, word)
        if 0 <= t - since < 0.64 and name in points:
            x, y = points[name]
            marker = Image.new("RGBA", im.size)
            small_circle(
                ImageDraw.Draw(marker),
                (x, y),
                144,
                min(1, (t - since + 0.04) / 0.24),
                1,
                col=(255, 222, 64),
            )
            im = Image.alpha_composite(im.convert("RGBA"), marker).convert("RGB")
            marks.append({"kind": "ring", "on": name, "since": since, "size": 288})
    if st["card"] and not muted:
        age = st["card_age"]
        # Same channel lettering and pop, clear of the moving parts.
        old_y, old_size = eo.CARD_Y, eo.CARD_SIZE
        try:
            eo.CARD_Y = 150 if st["set"] == "lamp" or st["segment"] == tl.REVEAL else 222
            eo.CARD_SIZE = 154
            im = card(im, st["card"], max(age, 0.18) if t - age < 1e-6 else age)
        finally:
            eo.CARD_Y, eo.CARD_SIZE = old_y, old_size
    return im
