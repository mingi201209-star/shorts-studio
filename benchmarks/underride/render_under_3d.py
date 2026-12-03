"""EP.46 a car hitting the back of a truck: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The pinned CC0 sedan (its nose
crushed by crumple_motion's crush map), the parked semitrailer and its guard, the country road (semi.py), under a real sky (Poly
Haven's CC0 HDRI, film_dress); every state from the model (under_motion.py) at the frame's simulated time. No text anywhere.

  blender -b -P benchmarks/underride/render_under_3d.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate  # noqa: E402
from benchmarks.attenuator_truck.render_tma_3d import Deformable  # noqa: E402
from benchmarks.launch_deluge.pad import _volume_mat  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress as fd  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.underride import semi  # noqa: E402
from benchmarks.underride import under_motion as m  # noqa: E402
from benchmarks.underride import under_timeline as tl  # noqa: E402

FRAME = (1080, 1920)
SUN_FROM = Vector((0.8, -0.6, 0.0)).normalized()      # a late-afternoon sun from the camera side, low over the road
HERE = Path(__file__).resolve().parent
CAR_X = 0.0                                          # the car hits square on the trailer's middle (a full-width hit)


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_under_3d.py", "semi.py", "under_motion.py", "under_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    return h.hexdigest()


def build(source: Path, samples: int):
    root, body, wheels, geom = base.load_source_car(source)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.3
    sc.render.use_persistent_data = True
    paint = bpy.data.materials.get("blue")                  # the CC0 car's body paint, made a deep metallic blue
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    ps = paint.node_tree.nodes.get("Principled BSDF")
    ps.inputs["Base Color"].default_value = (0.03, 0.12, 0.42, 1)
    ps.inputs["Metallic"].default_value = 0.55
    ps.inputs["Roughness"].default_value = 0.22
    ps.inputs["Coat Weight"].default_value = 0.8
    camob = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(camob)
    sc.camera = camob
    sun_dir = fd.hdri_sky(sc, SUN_FROM, strength=1.0)
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    fd._aim_sun(sun, sun_dir, 4.0)
    sun.data.color = (1.0, 0.88, 0.72)
    tr = semi.trailer()
    gd = semi.guard(tr)
    semi.road()
    pieces = semi.debris()
    wheel_nodes = {w["node"] for w in wheels.values()}

    def anc(o):
        p = o.parent
        while p is not None:
            yield p
            p = p.parent
    parts = [o for o in root.children_recursive if o.type == "MESH" and not any(p in wheel_nodes for p in anc(o))]
    root.location = (CAR_X, -20.0, 0.0)
    bpy.context.view_layer.update()
    deform = [Deformable(o, geom["nose"] - 20.0) for o in parts]
    steam = bpy.data.objects.new("Steam", bpy.data.meshes.new("Steam"))
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3)
    steam = bpy.context.object
    steam.data.materials.append(_volume_mat("Radiator steam", (0.85, 0.86, 0.88), 2.5, noise_scale=0.25))
    steam.hide_render = True
    fd.grade(sc, bloom=(1.3, 0.2, 0.55), dispersion=0.008, haze=((0.7, 0.74, 0.8), 40.0, 600.0, 0.25))
    return {"cam": camob, "sc": sc, "root": root, "body": body, "wheels": wheels, "geom": geom, "deform": deform, "guard": gd,
            "pieces": pieces, "steam": steam, "y_build": -20.0}


def car_y(t: float, geom) -> float:
    """The car's root: its undeformed nose at -setback + travel (the crush map then pulls the nose back by the crush)."""
    return -m.GUARD_SETBACK + m.travel(t, True) - geom["nose"]


def place(ctx, st):
    t = st["t"]
    geom = ctx["geom"]
    y = car_y(t, geom)
    root = ctx["root"]
    root.location = (CAR_X, y, 0.0)
    ctx["body"].rotation_euler = (math.radians(m.pitch_deg(t)), 0.0, 0.0)
    r = geom["tyre_radius"]
    spin = (m.travel(t, True) + 20.0) / r
    for w in ctx["wheels"].values():
        w["node"].rotation_euler = (-spin, 0.0, 0.0)
    crush = m.car_crush(t)
    for d in ctx["deform"]:                          # the crush map works in the build-time frame: the nose there was at y_build + nose
        d.apply(crush, geom["nose"] + ctx["y_build"])
    semi.bend_guard(ctx["guard"], m.guard_bend(t))
    nose_y = -m.GUARD_SETBACK + m.guard_bend(t)
    semi.place_debris(ctx["pieces"], t, nose_y)
    s = ctx["steam"]
    if t > 0.08:
        k = min(1.0, (t - 0.08) / 0.4)
        s.hide_render = False
        s.location = (CAR_X, nose_y - 0.7, 0.95 + 0.6 * k)
        s.scale = (0.5 + 0.5 * k, 0.6 + 0.4 * k, 0.3 + 0.5 * k)
    else:
        s.hide_render = True
    cam = dict(st["cam"])
    shake = c.jitter(st["film_t"], 0.012 if 0 < t < 0.07 else 0.0)
    c.apply_cam(ctx["cam"], cam, clip=(0.05, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    hw = geom["body_half_width"]
    lo = (CAR_X - hw, y - geom["tail"], 0.0)
    hi = (CAR_X + hw, nose_y, geom["roof"])
    info = {"t": round(t, 6), "travel_m": round(m.travel(t, True), 4), "car_crush_m": round(crush, 4), "guard_bend_m": round(m.guard_bend(t), 4),
            "speed_mps": round(m.speed(t, True), 3), "car_y": round(y, 4)}
    info["subject_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], Matrix.Identity(4), lo, hi)
    return info


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        info = place(ctx, st)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("UNDER_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"under-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
