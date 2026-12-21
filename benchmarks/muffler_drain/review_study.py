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
    if mode in ("low", "high"):
        ctx["bounce"].data.energy = 0.006 if mode == "low" else 0.065


film._lights = lamps
for mode in ("base", "low", "high"):
    for f in (0, 312, 736, 800, 808, 820, 1080, 1130, 1186, 1194, 1201, 1236) if mode == "base" else (808,):
        film.render_one(ctx, f, segs, a.out / f"{f:05d}_{mode}_camera_solid.png")
