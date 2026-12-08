"""EP.55 the drawn layer (the reference look: glowing force lines) and the number card (EP.53's card).

- "push": a thick arrow of the foot's push into the pad (orange; red once the pad has wedged).
- "slide": an arrow up the pad, the way it slides (orange; red once wedged).
- "stuck": the jam: a red glow along the pad's top edge into the trim's lip, and a red arrow showing the pedal held down.
- "brake": a green arrow pushing the brake pedal.
- "power": the drive unit's power cable and a ring on its motor glowing orange, going dark as the brake cuts the power.
- "reject": a red ring and slash over the soap bottle (the change that was never approved)."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from benchmarks.elk_test.elk_overlay import ORANGE, RED, _glow, _line
from benchmarks.ignition.ignition_overlay import card  # noqa: F401  (re-exported for the assembler)

GREEN = (60, 255, 120)


def _poly(d, pts, col, width, alpha=255):
    pts = [p for p in pts if p is not None]
    for a, b in zip(pts, pts[1:]):
        d.line([tuple(a), tuple(b)], fill=col + (alpha,), width=width)
        for q in (a, b):
            d.ellipse([q[0] - width / 2, q[1] - width / 2, q[0] + width / 2, q[1] + width / 2], fill=col + (alpha,))


def arrow(d, a, b, col, w=16, min_len=170.0, head=40):
    """A thick arrow ending at b, coming from a's direction, at least min_len long."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    if ln < 1:
        return
    k = max(1.0, min_len / ln)
    a = (b[0] - dx * k, b[1] - dy * k)
    ux, uy = dx / ln, dy / ln
    tip = (b[0] - 0.4 * head * ux, b[1] - 0.4 * head * uy)
    hx, hy = tip[0] - head * ux, tip[1] - head * uy
    _line(d, a, (hx, hy), col, w)
    d.polygon([tip, (hx - 0.65 * head * uy, hy + 0.65 * head * ux), (hx + 0.65 * head * uy, hy - 0.65 * head * ux)], fill=col + (255,))


def draw(im: Image.Image, p: dict) -> Image.Image:
    ov = p.get("overlay")
    if ov is None:
        return im
    pts = p.get("points", {})
    s = im.size[0] / 1080
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    wedged = p.get("wedged", False)
    if ov == "push":
        a, b = pts.get("push_from"), pts.get("contact")
        if a is not None and b is not None and p.get("pressed"):
            arrow(d, a, b, RED if wedged else ORANGE, int(16 * s), 170 * s, int(40 * s))
    elif ov == "slide":
        a, b = pts.get("pad_mid"), pts.get("pad_top")
        if a is not None and b is not None and (p.get("slide_m", 0) > 0.002):
            dx, dy = b[0] - a[0], b[1] - a[1]
            tip = (b[0] + 0.35 * dx, b[1] + 0.35 * dy)
            arrow(d, a, tip, RED if wedged else ORANGE, int(16 * s), 200 * s, int(40 * s))
    elif ov == "stuck":
        top, lip = pts.get("pad_top"), pts.get("lip")
        if wedged and top is not None and lip is not None:
            r = 70 * s
            d.ellipse([lip[0] - r, lip[1] - r, lip[0] + r, lip[1] + r], outline=RED + (255,), width=int(12 * s))
            mid, bot = pts.get("pad_mid"), pts.get("pad_bottom")
            if mid is not None and bot is not None and p.get("lifted"):
                dx, dy = bot[0] - top[0], bot[1] - top[1]
                ln = math.hypot(dx, dy) or 1.0
                nx, ny = dy / ln, -dx / ln                               # across the pad: the way the pedal is held down
                if nx < 0:
                    nx, ny = -nx, -ny
                b = (mid[0] + 60 * s * nx, mid[1] + 60 * s * ny)
                arrow(d, (b[0] - nx, b[1] - ny), b, RED, int(14 * s), 150 * s, int(36 * s))
    elif ov == "brake":
        a, b = pts.get("brake_from"), pts.get("brake")
        if a is not None and b is not None and p.get("brake", 0) > 0.05:
            arrow(d, a, b, GREEN, int(16 * s), 170 * s, int(40 * s))
    elif ov == "power":
        pw = p.get("power", 0.0)
        hv = pts.get("hv", [])
        if pw > 0.02:
            _poly(d, hv, ORANGE, int(12 * s), int(255 * pw))
        else:
            _poly(d, hv, (70, 70, 70), int(8 * s), 160)
        m = pts.get("motor")
        if m is not None:                                                 # the motor glows while powered, then goes dark
            r = 120 * s
            col = ORANGE if pw > 0.02 else (90, 90, 90)
            d.ellipse([m[0] - r, m[1] - r, m[0] + r, m[1] + r], outline=col + (int(255 * max(pw, 0.6)),), width=int(14 * s))
    elif ov == "reject":
        b = pts.get("bottle")
        if b is not None:
            r = 190 * s
            d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], outline=RED + (255,), width=int(22 * s))
            k = r * 0.707
            _line(d, (b[0] - k, b[1] - k), (b[0] + k, b[1] + k), RED, int(22 * s))
    return _glow(im, layer).convert("RGB")
