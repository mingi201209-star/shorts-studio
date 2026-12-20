"""Isolate the two practical lights on the same water. No verdict or video."""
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
lighting = film._lights
old = ctx['M']['water']
new = film.MS.liquid("Test", (0.30, 0.36, 0.37), (0.34, 0.212, 0.115), rough=0.065)
film.MS.R.bsdf(new).inputs["Transmission Weight"].default_value = 0.94


def lamps(ctx, st):
    lighting(ctx, st)
    if mode in ("off", "tube"):
        ctx["bounce"].data.energy = 0
    if mode == "off":
        ctx["under"].data.energy = 0
    if mode == "soft":
        ctx["bounce"].visible_glossy = ctx["bounce"].visible_transmission = False
        ctx["under"].visible_transmission = False
        ctx["bounce"].data.size = 0.255
        ctx["bounce"].data.size_y = 0.12
        ctx["bounce"].data.energy = 0.004


film._lights = lamps
for mode in ("off", "tube", "soft"):
    ctx["film"]["Puddle"].data.materials[0] = new if mode == "soft" else old
    for f in (547, 585, 682, 736, 776, 784) if mode != "tube" else (547, 736, 776):
        film.render_one(ctx, f, segs, a.out / f"{f:05d}_{mode}_camera_solid.png")
