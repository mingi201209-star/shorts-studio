"""EP.56 the drawn layer (the reference look: glowing lines) and the keyword card (EP.53's card).

- "uv": the sun's UV rays, violet arrows coming down onto the bare urethane bead.
- "uv_block": the same rays stopped at the black band, a short orange flash where each one lands on it.
- "ring": an orange ring round the patch of dots behind the mirror (the third visor).
- "trace_band": a glowing orange line drawn round the glass along the black band, growing over the shot (what "the frit" is).
- "trace_bead": a glowing yellow line drawn round the glass along the hidden glue bead under the band (what the band holds).
- "fade_bead": the same yellow line, fading out as the band is painted over it (the band hides the glue)."""
from __future__ import annotations

from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import ORANGE, _glow
from benchmarks.ignition.ignition_overlay import card  # noqa: F401  (re-exported for the assembler)
from benchmarks.pedal.pedal_overlay import arrow

VIOLET = (205, 120, 255)
YELLOW = (255, 214, 60)
RAY = (-0.45, 1.0)                     # the rays' screen direction: down and to the left, the way the sun's light falls on the glass


def _rays(d, targets, s, col, stop=False):
    for k, b in enumerate(targets):
        if b is None:
            continue
        if k % 2:                          # every other point: a ray each 8 cm along the edge
            continue
        a = (b[0] - RAY[0] * 330 * s, b[1] - RAY[1] * 330 * s)
        arrow(d, a, b, col, int(22 * s), 330 * s, int(56 * s))
        if stop:
            r = 40 * s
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
    elif ov in ("trace_band", "trace_bead"):
        line = pts.get("rim_band" if ov == "trace_band" else "rim_bead", [])
        k = max(2, int(len(line) * min(1.0, 0.15 + 1.4 * p.get("u", 1.0))))      # the line draws itself round the glass
        col = (ORANGE if ov == "trace_band" else YELLOW) + (255,)
        for a, b in zip(line[:k - 1], line[1:k]):
            if a is not None and b is not None:
                d.line([tuple(a), tuple(b)], fill=col, width=int(16 * s))
    elif ov == "fade_bead":
        a = int(255 * max(0.0, 1.0 - 1.3 * p.get("frit", 1.0)))
        line = pts.get("rim_bead", [])
        for q, r in zip(line, line[1:]):
            if a and q is not None and r is not None:
                d.line([tuple(q), tuple(r)], fill=YELLOW + (a,), width=int(16 * s))
    elif ov == "ring":
        c = pts.get("patch")
        if c is not None:
            rx, ry = 300 * s, 170 * s
            d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], outline=ORANGE + (255,), width=int(14 * s))
    return _glow(im, layer).convert("RGB")
