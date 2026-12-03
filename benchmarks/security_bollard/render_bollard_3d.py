"""EP.48 a car hitting a security bollard: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The pinned CC0 sedan (a deep green
here) runs off the street onto a plaza into the middle of a row of crash-rated bollards (plaza.py), under a real afternoon sky (Poly
Haven's CC0 HDRI, film_dress); its nose crushes (crumple_motion's crush map) and folds round the post (a notch the post's width);
every state from the model (bollard_motion.py) at the frame's simulated time. No text anywhere.

  blender -b -P benchmarks/security_bollard/render_bollard_3d.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate  # noqa: E402
from benchmarks.crumple_zone import crumple_motion as cm  # noqa: E402
from benchmarks.launch_deluge.pad import _volume_mat  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress as fd  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.security_bollard import bollard_motion as m  # noqa: E402
from benchmarks.security_bollard import bollard_timeline as tl  # noqa: E402
from benchmarks.security_bollard import plaza  # noqa: E402
from benchmarks.underride import semi  # noqa: E402

FRAME = (1080, 1920)
SUN_FROM = Vector((0.7, -0.7, 0.0)).normalized()      # an afternoon sun from behind the camera's side
HERE = Path(__file__).resolve().parent
R = m.POST_D / 2
NOTCH_SHARE = 0.45                                   # of the crush taken as a notch the post's width (the rest across the nose)
NOTCH_W = 0.24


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
    for f in ("render_bollard_3d.py", "plaza.py", "bollard_motion.py", "bollard_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    return h.hexdigest()


def _cut_x(ob):
    """Edge loops along the car (planes of constant x in the car's frame) every 4 cm across the middle, so the nose can fold round
    a post instead of staying a flat panel."""
    import bmesh
    inv = ob.matrix_world.inverted()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    no = (inv.to_3x3().transposed() @ Vector((1.0, 0.0, 0.0))).normalized()
    for k in range(-16, 17):
        co = inv @ Vector((0.04 * k, 0.0, 0.0))
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


class Crush:
    """The nose against the post, in the car's frame (built with the car's root at the origin): crumple_motion's crush map takes part
    of the crush evenly across the nose; the rest is a notch the post's width at the middle, fading out a metre back."""

    def __init__(self, ob, nose: float, cut: bool):
        mesh = ob.data
        if mesh.users > 1:
            ob.data = mesh = mesh.copy()
        if cut:
            _cut_x(ob)
        self.mesh = mesh
        n = len(mesh.vertices)
        co = np.zeros(n * 3)
        mesh.vertices.foreach_get("co", co)
        self.local0 = co.reshape(n, 3)
        mw = np.array(ob.matrix_world)
        self.m3, self.t = mw[:3, :3], mw[:3, 3]
        self.p0 = self.local0 @ self.m3.T + self.t
        self.minv = np.linalg.inv(self.m3)
        self.nose = nose
        self.idx = np.where(self.p0[:, 1] > nose - cm.CRUSH_LENGTH - 0.1)[0]

    def apply(self, s: float):
        out = self.local0.copy()
        if s > 1e-9 and len(self.idx):
            p0 = self.p0[self.idx]
            p = cm.crush_map(p0, s * (1 - NOTCH_SHARE), self.nose)
            bell = np.exp(-(p0[:, 0] / NOTCH_W) ** 2)
            reach = np.clip((p0[:, 1] - (self.nose - 1.0)) / 1.0, 0.0, 1.0)
            p[:, 1] -= s * NOTCH_SHARE * bell * reach
            p[:, 2] += 0.05 * s * bell * reach * (p0[:, 2] > 0.6)              # the hood buckles up over the post
            out[self.idx] = (p - self.t) @ self.minv.T
        self.mesh.vertices.foreach_set("co", out.ravel())
        self.mesh.update()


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
    paint = bpy.data.materials.get("blue")                  # the CC0 car's body paint, made a deep metallic green
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    ps = paint.node_tree.nodes.get("Principled BSDF")
    ps.inputs["Base Color"].default_value = (0.02, 0.16, 0.09, 1)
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
    sun.data.color = (1.0, 0.9, 0.78)
    plaza.plaza()
    posts = [plaza.bollard(x, f"Bollard {k}") for k, x in enumerate(plaza.BOLLARD_X)]
    pieces = semi.debris()
    wheel_nodes = {w["node"] for w in wheels.values()}

    def anc(o):
        p = o.parent
        while p is not None:
            yield p
            p = p.parent
    root.location = (0.0, 0.0, 0.0)
    root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    parts = [o for o in root.children_recursive if o.type == "MESH" and not any(p in wheel_nodes for p in anc(o))]
    big = ("Cab and roof", "Coachwork lower body", "Underbody", "Bumper", "Front windscreen")
    crush = [Crush(o, geom["nose"], o.name in big) for o in parts]
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3)
    steam = bpy.context.object
    steam.name = "Steam"
    steam.data.materials.append(_volume_mat("Radiator steam", (0.85, 0.86, 0.88), 2.5, noise_scale=0.25))
    steam.hide_render = True
    fd.grade(sc, bloom=(1.3, 0.2, 0.55), dispersion=0.008, haze=((0.7, 0.74, 0.8), 40.0, 600.0, 0.25))
    mid = next(p for p in posts if p["x"] == 0.0)
    return {"cam": camob, "sc": sc, "root": root, "body": body, "wheels": wheels, "geom": geom, "crush": crush, "posts": posts,
            "post": mid, "pieces": pieces, "steam": steam}


def car_y(t: float, geom) -> float:
    """The car's root: its undeformed nose at the post's face (y = -R) plus the travel; the crush then takes the nose back to it."""
    return -R + m.travel(t) - geom["nose"]


def place(ctx, st):
    t = st["t"]
    geom = ctx["geom"]
    y = car_y(t, geom)
    root = ctx["root"]
    root.location = (0.0, y, 0.0)
    ctx["body"].rotation_euler = (math.radians(m.pitch_deg(t)), 0.0, 0.0)
    spin = (m.travel(t) + 20.0) / geom["tyre_radius"]
    for w in ctx["wheels"].values():
        w["node"].rotation_euler = (-spin, 0.0, 0.0)
    s = m.crush(t)
    for d in ctx["crush"]:
        d.apply(s)
    bend = m.post_bend(t)
    for o in ctx["post"]["above"]:                                  # the post's top gives a few millimetres and springs back
        o.rotation_euler = (math.atan2(bend, m.POST_ABOVE), 0.0, 0.0)
    semi.place_debris(ctx["pieces"], t, -R)
    sm = ctx["steam"]
    if t > 0.08:
        k = min(1.0, (t - 0.08) / 0.4)
        sm.hide_render = False
        sm.location = (0.0, -R - 0.7, 0.95 + 0.6 * k)
        sm.scale = (0.5 + 0.5 * k, 0.6 + 0.4 * k, 0.3 + 0.5 * k)
    else:
        sm.hide_render = True
    cam = dict(st["cam"])
    shake = c.jitter(st["film_t"], 0.012 if 0 < t < 0.09 else 0.0)
    c.apply_cam(ctx["cam"], cam, clip=(0.05, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    hw = geom["body_half_width"]
    lo, hi = (-hw, y - geom["tail"], 0.0), (hw, y + geom["nose"] - s, geom["roof"])
    info = {"t": round(t, 6), "travel_m": round(m.travel(t), 4), "car_crush_m": round(s, 4), "post_bend_m": round(bend, 5),
            "speed_mps": round(m.speed(t), 3), "car_y": round(y, 4)}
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
        print("BOLLARD_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"bollard-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
