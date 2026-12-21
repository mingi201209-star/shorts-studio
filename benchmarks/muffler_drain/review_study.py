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


def lamps(ctx, st):
    normal(ctx, st)
    if mode != "base":
        ctx["under"].data.energy = ctx["bounce"].data.energy = float(mode)


film._lights = lamps
for mode in ("base", "0.25", "1.5", "3.0"):
    for f in (0, 312, 798, 802, 808, 820, 1055, 1080, 1110, 1134, 1182, 1186, 1188, 1194, 1201, 1236) if mode == "base" else (0, 312):
        film.render_one(ctx, f, segs, a.out / f"{f:05d}_{mode}_camera_solid.png")
