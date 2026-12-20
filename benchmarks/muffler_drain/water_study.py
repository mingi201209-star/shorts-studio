"""Five isolated material stills per light setting. Never renders video or issues a gate verdict."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.muffler_drain import render_muffler_film as film

a = film.arguments()
a.out.mkdir(parents=True, exist_ok=True)
ctx = film.build(a.source, samples=32)
sc = ctx["sc"]
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 270, 480, 100
segs = film.tl.segments()
for mw in (72, 0, 9):
    ctx["study_w"] = mw / 1000
    for f in (547, 585, 682, 736, 776):
        film.render_one(ctx, f, segs, a.out / f"{f:05d}_{mw:02d}_camera_solid.png")
