"""EP.68 cab faces: the gauge faces, the warning lamps' legends and the knobs' lettering, drawn with PIL (system Python) into
assets/ep68_cab, where cab_set.py (Blender, which has no PIL) loads them. Run once after a change:
    python3 -m benchmarks.air_brake.cab_faces
Layouts follow real truck gauges: a 270-degree sweep from the zero mark at about 7:30, white ticks every minor step and numerals on
the major ones; the air gauge 0-150 psi with its low-air zone in red to 60 and a key to its two needles (primary green, secondary
red); the yellow diamond reads PARKING BRAKE and the red octagon TRAILER AIR SUPPLY, with PULL TO APPLY / PUSH TO RELEASE beside
them (CDL manual 5.1.14)."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from benchmarks.air_brake import brake_geom as bg

ROOT = Path(__file__).resolve().parents[2]
TEX_DIR = ROOT / "assets/ep68_cab"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def path(name: str) -> Path:
    return TEX_DIR / f"{name}.png"


def _font(size, bold=True):
    from PIL import ImageFont
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def _pt(c, rho, deg):
    a = math.radians(deg)
    return c + rho * math.sin(a), c - rho * math.cos(a)


def dial_deg(v, vmax):
    """A value's angle on a 270-degree dial, clockwise from 12 o'clock (0 at -135)."""
    return -135.0 + math.degrees(bg.GAUGE_SWEEP) * v / vmax


def _text_c(d, xy, txt, f, fill):
    bb = d.textbbox((0, 0), txt, font=f)
    d.text((xy[0] - (bb[2] - bb[0]) / 2 - bb[0], xy[1] - (bb[3] - bb[1]) / 2 - bb[1]), txt, font=f, fill=fill)


def draw_dial(path: Path, vmax, minor, major, labels, title, sub=None, red=None, legend=None, size=1024):
    """A gauge face: a black face a little lighter toward its middle, white ticks and numerals, a red zone inside the ticks."""
    from PIL import Image, ImageDraw
    c = size / 2
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.hypot(xx - c + 0.5, yy - c + 0.5) / c
    k = 9.0 + 10.0 * np.clip(1.0 - r, 0.0, 1.0) ** 1.6
    im = Image.fromarray(np.dstack([k, k, k + 2.0]).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im)
    R0 = 0.94 * c
    if red:
        a0, a1 = dial_deg(red[0], vmax), dial_deg(red[1], vmax)
        bb = [c - 0.80 * c, c - 0.80 * c, c + 0.80 * c, c + 0.80 * c]
        d.arc(bb, a0 - 90, a1 - 90, fill=(205, 22, 18), width=int(0.055 * c))
    n = int(round(vmax / minor))
    for i in range(n + 1):
        v = i * minor
        is_major = abs(v / major - round(v / major)) < 1e-6
        deg = dial_deg(v, vmax)
        r1 = R0 - (0.13 if is_major else 0.07) * c
        d.line([_pt(c, r1, deg), _pt(c, R0, deg)], fill=(240, 240, 236), width=int((0.024 if is_major else 0.011) * c))
    f = _font(int(0.165 * c))
    for val in labels:
        _text_c(d, _pt(c, 0.64 * c, dial_deg(val, vmax)), f"{val:g}", f, (244, 244, 240))
    _text_c(d, (c, c - 0.34 * c), title, _font(int(0.13 * c)), (232, 232, 228))
    if sub:
        _text_c(d, (c, c + 0.32 * c), sub, _font(int(0.085 * c), bold=False), (205, 205, 200))
    if legend:
        fl = _font(int(0.075 * c))
        for j, (txt, col) in enumerate(legend):
            x0, y0 = c + (-0.33 + 0.36 * j) * c, c + 0.50 * c
            d.rectangle([x0, y0 + 0.012 * c, x0 + 0.07 * c, y0 + 0.055 * c], fill=col)
            d.text((x0 + 0.09 * c, y0 - 0.004 * c), txt, font=fl, fill=(225, 225, 220))
    im.save(path)


def draw_label(path: Path, lines, size=(512, 256), fg=(255, 255, 255), sizes=None):
    """Lettering on transparency: lines centred, their sizes as fractions of the height."""
    from PIL import Image, ImageDraw
    W, H = size
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sizes = sizes or [0.30] * len(lines)
    total = sum(sizes) * H * 1.22
    y = (H - total) / 2
    for txt, sz in zip(lines, sizes):
        f = _font(int(sz * H))
        bb = d.textbbox((0, 0), txt, font=f)
        d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y - bb[1]), txt, font=f, fill=(*fg, 255))
        y += sz * H * 1.22
    im.save(path)


def main() -> None:
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    draw_dial(path("air"), bg.GAUGE_MAX, 5.0, 25.0, [0, 25, 50, 75, 100, 125, 150], "AIR", "PSI", red=(0.0, 60.0),
              legend=[("PRI", (40, 200, 70)), ("SEC", (225, 35, 25))])
    draw_dial(path("tach"), 30.0, 1.0, 5.0, [0, 5, 10, 15, 20, 25, 30], "RPM", "x100", red=(21.0, 30.0))
    draw_dial(path("speed"), 90.0, 2.5, 10.0, [0, 10, 20, 30, 40, 50, 60, 70, 80, 90], "MPH")
    for k, txt in (("low_air", "LOW AIR"), ("park", "PARK"), ("abs", "ABS")):
        draw_label(path(f"lamp_{k}"), [txt], size=(512, 216), sizes=[0.34])
    draw_label(path("knob_park"), ["PARKING", "BRAKE"], size=(512, 512), fg=(14, 12, 8), sizes=[0.150, 0.150])
    draw_label(path("knob_trailer"), ["TRAILER", "AIR", "SUPPLY"], size=(512, 512), fg=(245, 240, 230), sizes=[0.150] * 3)
    for k in ("park", "trailer"):
        draw_label(path(f"plate_{k}"), ["PULL TO APPLY", "PUSH TO RELEASE"], size=(512, 160), fg=(225, 225, 218), sizes=[0.30, 0.30])
    print("CAB_FACES", sorted(p.name for p in TEX_DIR.glob("*.png")))


if __name__ == "__main__":
    main()
