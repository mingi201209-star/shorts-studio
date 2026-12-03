"""EP.47 a car sliding sideways into a pole: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The pinned CC0 sedan (a deep red
here) slides driver's side first into a street-light pole on a wet suburban street at dusk (street.py); on contact its side folds in
around the pole, the side windows burst and the curtain airbag drops down; every state from the model (pole_motion.py) at the frame's
simulated time. No text anywhere.

  blender -b -P benchmarks/side_pole/render_pole_3d.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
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
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress as fd  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.side_pole import pole_motion as m  # noqa: E402
from benchmarks.side_pole import pole_timeline as tl  # noqa: E402
from benchmarks.side_pole import street  # noqa: E402

FRAME = (1080, 1920)
SUN_FROM = Vector((-0.5, 0.85, 0.0)).normalized()     # the last of the sun, low behind the houses
HERE = Path(__file__).resolve().parent
R = m.POLE_D / 2
LEFT_GLASS = ("Front side glass.002", "Front side glass.003", "Rear side glass.002", "Rear side glass.003")
TYRES = ((-0.71, 1.09), (0.71, 1.09), (-0.71, -1.22), (0.71, -1.22))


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
    for f in ("render_pole_3d.py", "street.py", "pole_motion.py", "pole_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    return h.hexdigest()


class Wrap:
    """The side folding around the pole: in the car's own frame, points on its left half are pushed in (+x) to at least the pole's
    face, by the fold's depth at the pole's line and less away from it (a bell along the car, WRAP_M wide)."""

    def __init__(self, ob, y_c: float | None = None):
        mesh = ob.data
        if mesh.users > 1:
            ob.data = mesh = mesh.copy()
        if y_c is not None:
            _cut_loops(ob, y_c)
        self.mesh = mesh
        n = len(mesh.vertices)
        co = np.zeros(n * 3)
        mesh.vertices.foreach_get("co", co)
        self.local0 = co.reshape(n, 3)
        mw = np.array(ob.matrix_world)                 # built with the car's root at the origin: world here is the car's frame
        self.m3, self.t = mw[:3, :3], mw[:3, 3]
        self.p0 = self.local0 @ self.m3.T + self.t
        self.minv = np.linalg.inv(self.m3)
        self.idx = np.where(self.p0[:, 0] < 0.0)[0]

    def apply(self, depth: float, y_c: float, hw: float):
        out = self.local0.copy()
        if depth > 0 and len(self.idx):
            p = self.p0[self.idx].copy()
            dy = p[:, 1] - y_c
            bell = np.exp(-(dy / m.WRAP_M) ** 2)
            face = -hw + depth * bell
            ripple = 0.012 * depth / m.STOP_M * np.sin(dy * 38.0) * bell      # the sheet metal buckles as it folds
            pushed = p[:, 0] < face
            p[:, 0] = np.where(pushed, face + ripple * (p[:, 2] > 0.3), p[:, 0])
            p[:, 2] -= np.where(pushed, 0.02 * depth * bell, 0.0)
            out[self.idx] = (p - self.t) @ self.minv.T
        self.mesh.vertices.foreach_set("co", out.ravel())
        self.mesh.update()


def _cut_loops(ob, y_c: float):
    """The car's panels are big flat faces: add edge loops across the car (planes of constant y in the car's frame) every 4 cm around
    the pole's line, so the side can fold round the pole instead of staying a flat sheet."""
    import bmesh
    mw = ob.matrix_world
    inv = mw.inverted()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    no = (inv.to_3x3().transposed() @ Vector((0.0, 1.0, 0.0))).normalized()
    for k in range(-22, 23):
        co = inv @ Vector((0.0, y_c + 0.04 * k, 0.0))
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def _crazed_glass():
    """Tempered glass the instant it bursts: a web of small cubes, frosted white where the cracks are (a Voronoi edge pattern)."""
    mt = base.material("Crazed side glass", (0.75, 0.8, 0.82), rough=0.25)
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.feature = "DISTANCE_TO_EDGE"
    vo.inputs["Scale"].default_value = 70.0
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.0, 0.08
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.92, 0.25
    nt.links.new(vo.outputs["Distance"], ramp.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.95, 0.97, 1.0, 1)
    mix.inputs[7].default_value = (0.08, 0.1, 0.12, 1)
    nt.links.new(vo.outputs["Distance"], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    nt.links.new(ramp.outputs["Result"], b.inputs["Roughness"])
    bm = nt.nodes.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.4
    nt.links.new(vo.outputs["Distance"], bm.inputs["Height"])
    nt.links.new(bm.outputs["Normal"], b.inputs["Normal"])
    return mt


def _skid_mat():
    mt = base.material("Tyre marks", (0.015, 0.015, 0.015), rough=0.35)
    return mt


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
    sc.view_settings.exposure = 0.4
    sc.render.use_persistent_data = True
    paint = bpy.data.materials.get("blue")                  # the CC0 car's body paint, made a deep metallic red
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    ps = paint.node_tree.nodes.get("Principled BSDF")
    ps.inputs["Base Color"].default_value = (0.38, 0.02, 0.025, 1)
    ps.inputs["Metallic"].default_value = 0.5
    ps.inputs["Roughness"].default_value = 0.2
    ps.inputs["Coat Weight"].default_value = 0.9
    for name, col, k in (("lamp", (1.0, 0.95, 0.85), 18.0), ("tail", (1.0, 0.05, 0.03), 10.0)):     # headlamps and tail lamps on
        mt = bpy.data.materials.get(name)
        if mt is not None:
            b = mt.node_tree.nodes.get("Principled BSDF")
            b.inputs["Emission Color"].default_value = (*col, 1)
            b.inputs["Emission Strength"].default_value = k
    camob = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(camob)
    sc.camera = camob
    sun_dir = fd.hdri_sky(sc, SUN_FROM, strength=0.05)
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    fd._aim_sun(sun, sun_dir, 0.25)
    sun.data.color = (1.0, 0.6, 0.35)
    street.street()
    pieces = street.shards()
    bag = street.curtain()
    bag.parent = root
    bag.matrix_parent_inverse = Matrix.Identity(4)
    sm = _skid_mat()
    skids = []
    for k in range(4):
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        o = bpy.context.object
        o.name = f"Tyre mark {k}"
        o.data.materials.append(sm)
        skids.append(o)
    wheel_nodes = {w["node"] for w in wheels.values()}

    def anc(o):
        p = o.parent
        while p is not None:
            yield p
            p = p.parent
    root.location = (0.0, 0.0, 0.0)
    root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    parts = [o for o in root.children_recursive if o.type == "MESH" and o is not bag and not any(p in wheel_nodes for p in anc(o))]
    glass = [bpy.data.objects[n] for n in LEFT_GLASS if n in bpy.data.objects]
    fg = [o for o in glass if o.name.startswith("Front side glass")]
    ys = [(o.matrix_world @ Vector(v)).y for o in fg for v in o.bound_box]
    y_c = (min(ys) + max(ys)) / 2 - 0.12                    # the pole lines up with the driver's head (the test's rule)
    for o in glass:
        o.material_slots[0].link = "OBJECT"
    clear, crazed = bpy.data.materials.get("glass"), _crazed_glass()
    wraps = [Wrap(o, y_c if o.name in ("Cab and roof", "Coachwork lower body", "Underbody") else None) for o in parts]
    fd.grade(sc, bloom=(1.0, 0.45, 0.7), dispersion=0.008, haze=((0.32, 0.3, 0.36), 30.0, 400.0, 0.3))
    return {"cam": camob, "sc": sc, "root": root, "body": body, "wheels": wheels, "geom": geom, "wraps": wraps, "pieces": pieces,
            "bag": bag, "glass": glass, "clear": clear, "crazed": crazed, "skids": skids, "y_c": y_c}


def car_matrix(t: float, geom, y_c: float) -> Matrix:
    """The car's root: its left side at the pole's face at contact (t = 0), its head line on the pole; then the fold's travel, the
    slide along, and the small swing about the pole as it stops."""
    x = R + geom["body_half_width"] - m.travel(t)
    y = -y_c + m.along(t)
    return Matrix.Rotation(math.radians(-m.yaw_deg(t)), 4, "Z") @ Matrix.Translation((x, y, 0.0))


def place(ctx, st):
    t = st["t"]
    geom, y_c = ctx["geom"], ctx["y_c"]
    hw = geom["body_half_width"]
    root = ctx["root"]
    mw = car_matrix(t, geom, y_c)
    root.matrix_world = mw
    ctx["body"].rotation_euler = (0.0, math.radians(1.5 * m.intrusion(t) / m.INTRUSION_M), 0.0)   # rocks onto its struck side
    spin = m.along(t) / geom["tyre_radius"]
    for w in ctx["wheels"].values():
        w["node"].rotation_euler = (-spin, 0.0, 0.0)
    depth = max(0.0, m.travel(t))
    for wr in ctx["wraps"]:
        wr.apply(depth, y_c, hw)
    burst = t > street.BURST_S
    for o in ctx["glass"]:                                       # the driver's side windows craze white and spray bits
        o.material_slots[0].material = ctx["crazed"] if burst else ctx["clear"]
    street.place_shards(ctx["pieces"], t, 0.0)
    bag, fill = ctx["bag"], m.curtain(t)
    bag.hide_render = fill <= 0.0
    if fill > 0:
        bag.location = (-0.56 + 0.9 * depth, y_c - 0.25, 1.13 - 0.2 * fill)
        bag.scale = (0.4 + 0.6 * fill, 1.0, max(0.06, fill))
    vdir = Vector((-m.v_side(), m.v_along(), 0.0)).normalized()
    t0 = -0.75                                                   # the skid began well before the pole
    for o, (tx, ty) in zip(ctx["skids"], TYRES):
        a = car_matrix(t0, geom, y_c) @ Vector((tx, ty, 0.0))
        b = car_matrix(min(t, 0.0), geom, y_c) @ Vector((tx, ty, 0.0))
        L = max(0.01, (b - a).length)
        mid = (a + b) / 2
        o.location = (mid.x, mid.y, 0.004 if ty > 0 else 0.0045)
        o.rotation_euler = (0.0, 0.0, math.atan2(vdir.y, vdir.x))
        o.scale = (L, 0.17, 1.0)
        o.hide_render = t < t0 + 0.02
    cam = dict(st["cam"])
    shake = c.jitter(st["film_t"], 0.012 if 0 < t < 0.09 else 0.0)
    c.apply_cam(ctx["cam"], cam, clip=(0.03, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    lo, hi = (-hw, -geom["tail"], 0.0), (hw, geom["nose"], geom["roof"])
    info = {"t": round(t, 6), "travel_m": round(m.travel(t), 4), "intrusion_m": round(m.intrusion(t), 4), "fold_m": round(depth, 4),
            "curtain": round(fill, 3), "glass_burst": burst, "yaw_deg": round(m.yaw_deg(t), 3)}
    info["subject_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], mw, lo, hi)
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
        print("POLE_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"pole-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
