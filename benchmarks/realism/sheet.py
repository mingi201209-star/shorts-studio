"""The before/after sheet of benchmarks/realism/ab.py's renders: one row per frame, before on the left, after on the right, the
render seconds under each, and DIR/realism-ab.jpg written. Plain Python (Pillow).

  python3 -m benchmarks.realism.sheet DIR"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

PAD, LABEL = 6, 18


def sheet(out: Path, rows: list[dict], cols_per_row: int = 2) -> Path:
    pairs = [(r, out / "before" / f"{r['frame']:05d}.png", out / "after" / f"{r['frame']:05d}.png") for r in rows]
    pairs = [p for p in pairs if p[1].exists() and p[2].exists()]
    if not pairs:
        raise SystemExit(f"no before/after pairs in {out}")
    w, h = Image.open(pairs[0][1]).size
    per = max(1, cols_per_row)
    nrows = (len(pairs) + per - 1) // per
    cell_w = 2 * w + PAD
    S = Image.new("RGB", (per * cell_w + (per + 1) * PAD * 2, nrows * (h + LABEL) + (nrows + 1) * PAD), (20, 20, 22))
    d = ImageDraw.Draw(S)
    for i, (r, pb, pa) in enumerate(pairs):
        x = PAD * 2 + (i % per) * (cell_w + PAD * 2)
        y = PAD + (i // per) * (h + LABEL + PAD)
        S.paste(Image.open(pb).convert("RGB").resize((w, h)), (x, y))
        S.paste(Image.open(pa).convert("RGB").resize((w, h)), (x + w + PAD, y))
        d.text((x + 3, y + h + 3), f"f{r['frame']} BEFORE {r.get('before_seconds', '?')}s", fill=(200, 200, 200))
        d.text((x + w + PAD + 3, y + h + 3), f"AFTER {r.get('after_seconds', '?')}s", fill=(140, 220, 140))
    p = out / "realism-ab.jpg"
    S.save(p, quality=90)
    return p


def main():
    out = Path(sys.argv[1])
    rep = json.loads((out / "realism-ab.json").read_text())
    print(sheet(out, rep["frames"]))
    print(json.dumps(rep["seconds"]))


if __name__ == "__main__":
    main()
