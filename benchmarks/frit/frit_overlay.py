"""EP.56 the drawn layer (the reference look: glowing lines) and the keyword card (EP.53's card).

- "uv": the sun's UV rays, violet arrows coming down onto the bare urethane bead.
- "uv_block": the same rays stopped at the black band, a short orange flash where each one lands on it.
- "ring": an orange ring round the patch of dots behind the mirror (the third visor)."""
from __future__ import annotations

from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import ORANGE, _glow
from benchmarks.ignition.ignition_overlay import card  # noqa: F401  (re-exported for the assembler)
from benchmarks.pedal.pedal_overlay import arrow

VIOLET = (190, 110, 255)
RAY = (-0.45, 1.0)                     # the rays' screen direction: down and to the left, the way the sun's light falls on the glass


def _rays(d, targets, s, col, stop=False):
    for k, b in enumerate(targets):
        if b is None:
            continue
        if k % 2:                          # every other point: a ray each 8 cm along the edge
            continue
        a = (b[0] - RAY[0] * 260 * s, b[1] - RAY[1] * 260 * s)
        arrow(d, a, b, col, int(12 * s), 220 * s, int(32 * s))
        if stop:
            r = 26 * s
            d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=ORANGE + (230,))


def draw(im: Image.Image, p: dict) -> Image.Image:
    ov = p.get("overlay")
    if ov is None:
        return im
    pts = p.get("points", {})
    s = im.size[0] / 1080
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if ov == "uv":
        _rays(d, pts.get("bead", []), s, VIOLET)
    elif ov == "uv_block":
        _rays(d, pts.get("band", []), s, VIOLET, stop=True)
    elif ov == "ring":
        c = pts.get("patch")
        if c is not None:
            rx, ry = 300 * s, 170 * s
            d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], outline=ORANGE + (255,), width=int(14 * s))
    return _glow(im, layer).convert("RGB")
