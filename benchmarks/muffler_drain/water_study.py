"""Confirm the pool in six shots and check the seal and breach. No verdict or video."""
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
for f in (547, 585, 682, 736, 776, 784, 796, 804, 808, 812, 813, 814, 1154, 1167, 1182, 1194):
    film.render_one(ctx, f, segs, a.out / f"{f:05d}_camera_solid.png")
