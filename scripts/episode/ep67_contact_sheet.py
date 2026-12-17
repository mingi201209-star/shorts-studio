"""EP.67 storyboard contact sheet: each rendered frame with the edit layer (cards, hit circles, flashes), labelled, plus its
telemetry printed per frame (the part's box, the subject's box, how much of the subject clutter hides, clips, the render time).
Usage: python3 scripts/episode/ep67_contact_sheet.py <frames dir> <out.jpg> [raw] [cols]"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.wide_turn import turn_overlay as ov  # noqa: E402
from benchmarks.wide_turn import turn_timeline as tl  # noqa: E402


def _pts(v):
    if v is None or isinstance(v, (int, float)):
        return v
    if v and isinstance(v[0], (int, float)):
        return [v[0], v[1]]
    return [_pts(q) for q in v]


src, out = Path(sys.argv[1]), Path(sys.argv[2])
edit = not (len(sys.argv) > 3 and sys.argv[3] == "raw")
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 6
recs = {}
for js in src.glob("turn-film-frames-*.json"):
    for fr in json.loads(js.read_text())["frames"]:
        recs[fr["frame"]] = fr
segs = tl.segments()
tw, th = 270, 480
fs = sorted(f for f in recs if (src / f"frame_{f:05d}.png").exists())
rows = (len(fs) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * (th + 22)), (20, 20, 20))
d = ImageDraw.Draw(sheet)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
for k, f in enumerate(fs):
    fr = recs[f]
    im = Image.open(src / f"frame_{f:05d}.png").convert("RGB").resize((1080, 1920), Image.LANCZOS)
    if edit:
        st = tl.frame_state(f, segs)
        im = ov.frame(im, [], st, {kk: _pts(v) for kk, v in fr["parts"][0]["points"].items()})
    x, y = (k % cols) * tw, (k // cols) * (th + 22)
    sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 22))
    p = fr["parts"][0]
    d.text((x + 3, y + 3), f"{f} {fr['segment'][:16]}", fill=(255, 255, 0), font=font)
    pb = p.get("part_box")
    print(f, fr["segment"], "part", p.get("part"), "box", [round(v, 2) for v in pb] if pb else None,
          "w%.2f h%.2f" % (pb[1] - pb[0], pb[3] - pb[2]) if pb else "", "vis", p.get("part_visible"),
          "subject", [round(v, 2) for v in p["subject_box"]], "clutter", p.get("subject_clutter"),
          "clips", len(p.get("clips") or []), "sec", fr.get("render_seconds"))
sheet.save(out, quality=88)
