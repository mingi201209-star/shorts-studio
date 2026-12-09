"""EP.57 the drawn layer (glowing lines, the channel look) and the keyword card (EP.53's card).

- "air": the air trapped between the rubber and the steel, a soft cyan glow along each pocket (it shrinks as the rubber rises).
- "vent_air": the air leaving up the vent bore, cyan arrows climbing it.
- "valve_air": the air slipping round the spring vent's open head and up past its stem, cyan arrows; gone once the head is shut."""
from __future__ import annotations

from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import _glow
from benchmarks.ignition.ignition_overlay import card  # noqa: F401  (re-exported for the assembler)
from benchmarks.pedal.pedal_overlay import arrow

CYAN = (110, 225, 255)


def draw(im: Image.Image, p: dict) -> Image.Image:
    ov = p.get("overlay")
    if ov is None:
        return im
    pts = p.get("points", {})
    s = im.size[0] / 1080
    u = p.get("u", 0.0)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if ov == "air":
        for q in pts.get("air", []):
            if q is not None:
                r = 26 * s
                d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=CYAN + (150,))
    elif ov == "vent_air":
        line = [q for q in pts.get("vent_air", []) if q is not None]
        if len(line) >= 2:
            k = (u * 2.0) % 1.0                                           # arrows ride up the bore, two a second-ish
            for j in range(3):
                f = (k + j / 3.0) % 1.0
                i = int(f * (len(line) - 2))
                a, b = line[i], line[min(len(line) - 1, i + 1)]
                arrow(d, tuple(a), (a[0] + 2.2 * (b[0] - a[0]), a[1] + 2.2 * (b[1] - a[1])), CYAN, int(18 * s), 120 * s, int(46 * s))
    elif ov == "valve_air":
        if pts.get("closed", 1.0) < 0.95:
            line = pts.get("valve_air", [])
            half = len(line) // 2
            for side in (line[:half], line[half:]):
                for a, b in zip(side, side[1:]):
                    if a is not None and b is not None:
                        d.line([tuple(a), tuple(b)], fill=CYAN + (220,), width=int(12 * s))
                if len(side) >= 2 and side[-1] is not None and side[-2] is not None:
                    a, b = side[-2], side[-1]
                    arrow(d, tuple(a), tuple(b), CYAN, int(14 * s), 0.0, int(44 * s))
    return _glow(im, layer).convert("RGB")
