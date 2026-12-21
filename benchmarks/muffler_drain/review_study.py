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
normal = film._lights
original = film.sim.pose


def lamps(ctx, st):
    normal(ctx, st)
    if st["segment"] == "F4-through":
        ctx["under"].data.energy = energy / 1000


def place(st):
    poses = original(st)
    if "Return tube" in poses:
        poses["Return tube"] = film.sim.T((0, offset / 1000, 0)) @ poses["Return tube"]
    return poses


film._lights = lamps
film.sim.pose = place
for offset, energy in ((5, 8), (5, 12), (6, 8), (6, 12), (7, 8), (7, 12)):
    for f in (798, 800, 808):
        film.render_one(ctx, f, segs, a.out / f"{f:05d}_{offset}_{energy}_camera_solid.png")
