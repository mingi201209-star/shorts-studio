"""EP.49 a car rolling over: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The pinned CC0 sedan (a deep blue here) slides
sideways off a country highway (rural.py), trips at the shoulder and rolls a turn and a half across a grass field to rest on its roof,
under a real afternoon sky (Poly Haven's CC0 HDRI, film_dress). Every state comes from the model (rollover_motion.py) at the frame's
simulated time: the roll angle, the slide, the body's height over its lowest corner, the roof giving a few centimetres where it lands,
the side windows bursting, the paint picking up dirt, gouges in the turf, clods, glass and dust. No text anywhere.

  blender -b -P benchmarks/rollover/render_rollover_3d.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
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
from benchmarks.launch_deluge.pad import _volume_mat  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress as fd  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.rollover import rollover_motion as m  # noqa: E402
from benchmarks.rollover import rollover_timeline as tl  # noqa: E402
from benchmarks.rollover import rural  # noqa: E402
from benchmarks.rollover.render_times import _side_down_s, impacts  # noqa: E402
from benchmarks.side_pole.render_pole_3d import _crazed_glass  # noqa: E402

FRAME = (1080, 1920)
SUN_FROM = Vector((0.55, -0.8, 0.0)).normalized()      # a low afternoon sun from behind the first camera's side
HERE = Path(__file__).resolve().parent
G = 9.81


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
    for f in ("render_rollover_3d.py", "rural.py", "rollover_motion.py", "rollover_timeline.py", "render_times.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    return h.hexdigest()


class RoofGive:
    """The roof giving where it lands (the car's own frame, built with its root at the origin): vertices in the top 35 cm pushed down
    by the crush, a little more on the +x side (the side it rolls onto first), none at the beltline (the pillars hold)."""

    def __init__(self, ob, roof: float, hw: float):
        mesh = ob.data
        if mesh.users > 1:
            ob.data = mesh = mesh.copy()
        self.mesh = mesh
        n = len(mesh.vertices)
        co = np.zeros(n * 3)
        mesh.vertices.foreach_get("co", co)
        self.local0 = co.reshape(n, 3)
        mw = np.array(ob.matrix_world)
        self.m3, self.t = mw[:3, :3], mw[:3, 3]
        p0 = self.local0 @ self.m3.T + self.t
        self.p0, self.minv = p0, np.linalg.inv(self.m3)
        self.w = np.clip((p0[:, 2] - (roof - 0.35)) / 0.35, 0.0, 1.0) * (1.0 + 0.4 * np.clip(p0[:, 0] / hw, -1.0, 1.0)) / 1.4
        self.idx = np.where(self.w > 0)[0]
        self.last = None

    def apply(self, s: float):
        if self.last is not None and abs(self.last - s) < 1e-6:
            return
        self.last = s
        out = self.local0.copy()
        if s > 1e-9 and len(self.idx):
            p = self.p0[self.idx].copy()
            p[:, 2] -= s * self.w[self.idx]
            out[self.idx] = (p - self.t) @ self.minv.T
        self.mesh.vertices.foreach_set("co", out.ravel())
        self.mesh.update()


def _dirty_paint(paint):
    """The body paint picks up earth as it rolls: a noise mask mixes a dull brown into the base colour by an amount set each frame."""
    nt = paint.node_tree
    b = nt.nodes.get("Principled BSDF")
    col = tuple(b.inputs["Base Color"].default_value)
    geo = nt.nodes.new("ShaderNodeTexCoord")
    no = nt.nodes.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 6.0
    no.inputs["Detail"].default_value = 8.0
    amt = nt.nodes.new("ShaderNodeValue")
    amt.name = "Dirt amount"
    amt.outputs[0].default_value = 0.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.45, 0.65
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = col
    mix.inputs[7].default_value = (0.16, 0.11, 0.07, 1)
    nt.links.new(geo.outputs["Object"], no.inputs["Vector"])
    nt.links.new(no.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mul.inputs[0])
    nt.links.new(amt.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.22, 0.85
    nt.links.new(mul.outputs[0], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], b.inputs["Roughness"])
    return amt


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
    sc.view_settings.exposure = -0.2
    sc.render.use_persistent_data = True
    paint = bpy.data.materials.get("blue")                  # the CC0 car's body paint, a deep metallic blue
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    ps = paint.node_tree.nodes.get("Principled BSDF")
    ps.inputs["Base Color"].default_value = (0.015, 0.05, 0.2, 1)
    ps.inputs["Metallic"].default_value = 0.55
    ps.inputs["Roughness"].default_value = 0.22
    ps.inputs["Coat Weight"].default_value = 0.8
    dirt = _dirty_paint(paint)
    camob = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(camob)
    sc.camera = camob
    sun_dir = fd.hdri_sky(sc, SUN_FROM, strength=1.0)
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    fd._aim_sun(sun, sun_dir, 4.0)
    sun.data.color = (1.0, 0.86, 0.7)
    rural.field()
    wheel_nodes = {w["node"] for w in wheels.values()}

    def anc(o):
        p = o.parent
        while p is not None:
            yield p
            p = p.parent
    root.location = (0.0, 0.0, 0.0)
    root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    tyre_ys = sorted({round(w["base"].y, 2) for w in wheels.values()})
    marks = rural.yaw_marks(tyre_ys)
    parts = [o for o in root.children_recursive if o.type == "MESH" and not any(p in wheel_nodes for p in anc(o))]
    hw, roof = geom["body_half_width"], geom["roof"]
    gives = [RoofGive(o, roof, hw) for o in parts]
    side = []
    for o in parts:
        if "side glass" in o.name.lower():
            xs = [(o.matrix_world @ Vector(v)).x for v in o.bound_box]
            if sum(xs) / len(xs) > 0:
                side.append(o)
    wind = [o for o in parts if "windscreen" in o.name.lower() or "windshield" in o.name.lower()]
    for o in side + wind:
        o.material_slots[0].link = "OBJECT"
    clear = bpy.data.materials.get("glass")
    crazed = _crazed_glass()
    for o in side + wind:
        o.material_slots[0].material = clear
    y_mid = (geom["nose"] - geom["tail"]) / 2
    gg = rural.gouges(8)
    bits = rural.bits()
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3)
    dust = bpy.context.object
    dust.name = "Roll dust"
    dust.data.materials.append(_volume_mat("Roll dust", (0.42, 0.34, 0.25), 1.2, noise_scale=0.3))
    dust.hide_render = True
    fd.grade(sc, bloom=(1.2, 0.25, 0.55), dispersion=0.008, haze=((0.74, 0.72, 0.68), 60.0, 900.0, 0.3))
    return {"cam": camob, "sc": sc, "root": root, "body": body, "wheels": wheels, "geom": geom, "gives": gives, "side": side,
            "wind": wind, "clear": clear, "crazed": crazed, "marks": marks, "gouges": gg, "bits": bits, "dust": dust, "dirt": dirt,
            "y_mid": y_mid, "hw": hw, "half_h": roof / 2}


def car_matrix(t: float, ctx) -> Matrix:
    """The car's root: its body's centre over the ground at the model's height, turned by the roll angle about its long axis."""
    hh, hw = ctx["half_h"], ctx["hw"]
    zc = m.centre_height(t, hw, hh)
    phi = math.radians(m.phi_deg(t))
    return (Matrix.Translation((m.x_at(t), 0.0, zc)) @ Matrix.Rotation(phi, 4, "Y") @
            Matrix.Translation((0.0, -ctx["y_mid"], -hh)))


def place_bits(ctx, t: float):
    """Clods and turf thrown at the trip and at each landing; glass from the side windows' burst and the roof's first landing.
    Each bit flies ballistically from its event's contact point and lies where it lands."""
    evs = impacts()
    for k, b in enumerate(ctx["bits"]):
        ob = b["ob"]
        if b["kind"] == "glass":
            choices = [e for e in evs if e[1] in ("side", "roof")][:2]
        else:
            choices = evs[:5]
        t0, kind = choices[k % len(choices)]
        dt = t - t0
        if dt < 0:
            ob.hide_render = True
            continue
        ob.hide_render = False
        x0 = m.x_at(t0) + ctx["hw"] * (0.6 if kind in ("trip", "side") else 0.0)
        y0 = (b["r"] - 0.5) * 4.0
        sp = 3.0 + 5.0 * b["b"]
        vx = m.V * (1.0 - t0 / m.ROLL_S) * (0.4 + 0.5 * b["c"]) + sp * 0.4 * math.cos(b["a"])
        vy = sp * 0.6 * math.sin(b["a"])
        vz = 2.0 + 4.0 * b["c"]
        t_land = 2.0 * vz / G
        tt = min(dt, t_land)
        x, y, z = x0 + vx * tt, y0 + vy * tt, max(0.02, 0.2 + vz * tt - 0.5 * G * tt * tt)
        ob.location = (x, y, z)
        ob.rotation_euler = tuple(s * tt for s in b["spin"])


def place(ctx, st):
    t = st["t"]
    root = ctx["root"]
    root.matrix_world = car_matrix(t, ctx)
    s = m.roof_crush(t)
    for d in ctx["gives"]:
        d.apply(s)
    burst = t >= _side_down_s()
    for o in ctx["side"]:
        o.material_slots[0].material = ctx["crazed"] if burst else ctx["clear"]
    first_roof = m.roof_landings()[0]
    for o in ctx["wind"]:
        o.material_slots[0].material = ctx["crazed"] if t >= first_roof else ctx["clear"]
    ctx["dirt"].outputs[0].default_value = 0.0 if t <= 0 else min(1.0, 0.25 + 0.75 * t / m.ROLL_S)
    evs = [e for e in impacts() if e[1] != "trip"]
    for g, (te, kind) in zip(ctx["gouges"], [(0.0, "trip")] + evs):        # the turf torn where each face came down
        if t < te:
            g.hide_render = True
            continue
        g.hide_render = False
        w = 0.6 if kind in ("trip", "wheels") else (1.2 if kind == "side" else 1.6)
        g.location = (m.x_at(te) + (ctx["hw"] * 0.7 if kind == "trip" else 0.0), 0.0, -0.005)
        g.scale = (w, 4.0, 0.03)
    place_bits(ctx, t)
    du = ctx["dust"]
    if t > 0.05:
        k = min(1.0, t / 1.2)
        fade = 1.0 if t < m.ROLL_S else max(0.0, 1.0 - (t - m.ROLL_S) / 3.0)
        du.hide_render = fade <= 0.0
        lag = 0.25
        du.location = (m.x_at(max(0.0, t - lag)), 0.0, 0.6 + 0.6 * k)
        du.scale = (1.2 + 2.2 * k, 2.4 + 1.4 * k, 0.6 + 0.9 * k)
    else:
        du.hide_render = True
    for mk in ctx["marks"]:
        mk.hide_render = False
    cam = dict(st["cam"])
    shake = c.jitter(st["film_t"], 0.01 if 0 < t < 0.6 else 0.0)
    c.apply_cam(ctx["cam"], cam, clip=(0.05, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    mw = root.matrix_world
    geom = ctx["geom"]
    lo, hi = (-ctx["hw"], -geom["tail"], 0.0), (ctx["hw"], geom["nose"], geom["roof"])
    info = {"t": round(t, 6), "phi_deg": round(m.phi_deg(t), 2), "x_m": round(m.x_at(t), 4), "roof_crush_m": round(s, 4),
            "side_glass": "burst" if burst else "intact", "dirt": round(ctx["dirt"].outputs[0].default_value, 3)}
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
        print("ROLLOVER_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"rollover-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
