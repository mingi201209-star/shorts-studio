"""Long-form 2 storyboard: one still from the middle of every shot (or of one set's shots), and contact sheets with each shot's
line under it (the sheets are for the owner's review; the film has no text but the captions).

  python3 -m benchmarks.lf02_moon.storyboard frames [SET]          -> the frame list for render.py --list
  python3 -m benchmarks.lf02_moon.storyboard sheet DIR OUT.jpg [SET]"""
from __future__ import annotations

import sys
import textwrap
from pathlib import Path

from benchmarks.lf02_moon import timeline as tl


def mids(set_name: str | None = None) -> list[tuple[int, dict]]:
    out = []
    for s in tl.segments():
        if set_name and s["set"] != set_name:
            continue
        if not set_name and s["set"] == "nasa":
            continue
        out.append((int(round((s["t0"] + 0.55 * (s["t1"] - s["t0"])) * tl.FPS)), s))
    return out


def sheet(d: Path, out: Path, set_name: str | None = None, cols: int = 4, w: int = 480):
    from PIL import Image, ImageDraw, ImageFont
    rows = mids(set_name)
    lines = {(x["chapter"], x["line"]): x["text"] for x in tl.lines()}
    h = w * 9 // 16
    cap_h = 70
    W = cols * w
    H = ((len(rows) + cols - 1) // cols) * (h + cap_h)
    im = Image.new("RGB", (W, H), (20, 20, 22))
    dr = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except OSError:
        font = ImageFont.load_default()
    for i, (f, s) in enumerate(rows):
        x, y = (i % cols) * w, (i // cols) * (h + cap_h)
        p = d / f"frame_{f:05d}.png"
        if p.exists():
            im.paste(Image.open(p).convert("RGB").resize((w, h)), (x, y))
        label = f"{s['label']}  |  " + lines[(s["chapter"], s["line"])]
        dr.multiline_text((x + 6, y + h + 4), "\n".join(textwrap.wrap(label, 70)[:4]), fill=(230, 230, 230), font=font)
    im.save(out, quality=88)


if __name__ == "__main__":
    if sys.argv[1] == "frames":
        print(",".join(str(f) for f, _ in mids(sys.argv[2] if len(sys.argv) > 2 else None)))
    else:
        sheet(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else None)
