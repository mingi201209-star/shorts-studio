"""EP72 isolated comparison stills. No verdict or video."""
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
for f in (0, 312, 736, 798, 799, 800, 801, 808, 820, 827, 1080, 1130, 1186, 1194, 1201, 1236):
    film.render_one(ctx, f, segs, a.out / f"{f:05d}_base_camera_solid.png")

original = film.sim.pose


def place(st):
    poses = original(st)
    if "Return tube" in poses:
        poses["Return tube"] = film.sim.T((0, (offset - 3.4) / 1000, 0)) @ poses["Return tube"]
    return poses


film.sim.pose = place
for offset in (2, 4.3):
    for f in (798, 800, 808):
        film.render_one(ctx, f, segs, a.out / f"{f:05d}_{offset}_camera_solid.png")
