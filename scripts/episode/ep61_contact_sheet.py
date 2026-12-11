"""EP.61 storyboard contact sheet: each rendered frame with the edit layer (cards, marks, arrows), labelled, plus its telemetry
printed per frame. Usage: python3 scripts/episode/ep61_contact_sheet.py <frames dir> <out.jpg> [raw]"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.radiator_cap import cap_timeline as tl, cap_overlay as ov
from benchmarks.radiator_cap.assemble_cap_film import _pts
src, out = Path(sys.argv[1]), Path(sys.argv[2])
edit = len(sys.argv) < 4 or sys.argv[3] != "raw"
recs = {}
for js in src.glob("cap-film-frames-*.json"):
    for fr in json.loads(js.read_text())["frames"]:
        recs[fr["frame"]] = fr
segs = tl.segments()
tw, th = 216, 384
cols = 7
fs = sorted(recs)
rows = (len(fs) + cols - 1) // cols
sheet = Image.new("RGB", (cols * tw, rows * (th + 22)), (20, 20, 20))
d = ImageDraw.Draw(sheet)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
for k, f in enumerate(fs):
    fr = recs[f]
    im = Image.open(src / f"frame_{f:05d}.png").convert("RGB").resize((1080, 1920), Image.LANCZOS)
    if edit:
        st = tl.frame_state(f, segs)
        im = ov.frame(im, [], st, {kk: _pts(v) for kk, v in fr["parts"][0]["points"].items()})
    x, y = (k % cols) * tw, (k // cols) * (th + 22)
    sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 22))
    p = fr["parts"][0]
    d.text((x + 3, y + 3), f"{f} {fr['segment'][:11]}", fill=(255, 255, 0), font=font)
    pb = p.get("part_box")
    print(f, fr["segment"], "box", [round(v, 2) for v in pb] if pb else None,
          "w%.2f h%.2f" % (pb[1] - pb[0], pb[3] - pb[2]) if pb else "", "vis", p.get("part_visible"), "hdri", p.get("hdri_text"),
          "sec", fr.get("render_seconds"), {kk: p[kk] for kk in ("bubbles", "ice", "crack", "lift", "pressure", "drops_top", "puffs") if kk in p})
sheet.save(out, quality=88)
