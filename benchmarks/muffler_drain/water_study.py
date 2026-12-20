"""Isolate the two practical lights on the same water. No verdict or video."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.muffler_drain import render_muffler_film as film

a = film.arguments()
a.out.mkdir(parents=True, exist_ok=True)
ctx = film.build(a.source, samples=16)
sc = ctx["sc"]
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 270, 480, 100
segs = film.tl.segments()
water = film.MS.R.bsdf(ctx["M"]["water"])
for mode in ("new", "low"):
    water.inputs["Coat IOR"].default_value = 2.15 if mode == "new" else 1.4
    for f in (547, 585, 682, 736, 776, 784) if mode == "new" else (547, 736, 776):
        film.render_one(ctx, f, segs, a.out / f"{f:05d}_{mode}_camera_solid.png")
water.inputs["Coat IOR"].default_value = 2.15
for f in (99, 369, 713, 808, 812, 1080, 1167, 1182, 1189, 1194, 1201):
    film.render_one(ctx, f, segs, a.out / f"{f:05d}_camera_solid.png")
