"""EP.50 a car hitting sand barrels: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The pinned CC0 sedan (pearl white here)
drives straight into an array of yellow sand barrels guarding a concrete overpass pier at a highway exit (gore.py), under a real
afternoon sky (Poly Haven's CC0 HDRI, film_dress). Every state comes from the model (barrels_motion.py, the project's unit-tested
sand-barrel physics) at the frame's simulated time: the car's travel, speed and nose dive, each barrel squashing and then bursting as
the nose pushes into it, every clump of sand and shell chip flying on its own ballistic path at the speed the car gave it, the piles
and the drift the sand leaves. No text anywhere. The subject (for the opening-hook gate) is the car (v2: the camera is in among the barrels, so the array runs out of the picture).

  blender -b -P benchmarks/sand_barrels/render_barrels_3d.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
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
from benchmarks.launch_deluge.pad import _volume_mat  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress as fd  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.sand_barrels import barrels_motion as m  # noqa: E402
from benchmarks.sand_barrels import barrels_timeline as tl  # noqa: E402
from benchmarks.sand_barrels import gore  # noqa: E402

FRAME = (1080, 1920)
SUN_FROM = Vector((-0.5, -0.75, 0.0)).normalized()      # an afternoon sun from behind the car's left
HERE = Path(__file__).resolve().parent
HIDDEN = (0.0, 0.0, -50.0)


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
    for f in ("render_barrels_3d.py", "gore.py", "barrels_motion.py", "barrels_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "road_safety/crash_cushion_motion.py").read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    return h.hexdigest()


def _sand_points(grains):
    """Every clump of sand and mote of dust as one point cloud (Mesh to Points with a per-point radius)."""
    mesh = bpy.data.meshes.new("Sand grains")
    mesh.vertices.add(len(grains))
    mesh.attributes.new("grain_radius", "FLOAT", "POINT")
    ob = bpy.data.objects.new("Sand grains", mesh)
    bpy.context.collection.objects.link(ob)
    mt = base.material("Sand grain", (0.62, 0.48, 0.28), rough=0.95)
    nt = mt.node_tree
    pi = nt.nodes.new("ShaderNodePointInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.42, 0.31, 0.17, 1)
    ramp.color_ramp.elements[1].color = (0.8, 0.65, 0.4, 1)
    nt.links.new(pi.outputs["Random"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes.get("Principled BSDF").inputs["Base Color"])
    g = bpy.data.node_groups.new("Sand points", "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi, go = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    tp = g.nodes.new("GeometryNodeMeshToPoints")
    tp.mode = "VERTICES"
    na = g.nodes.new("GeometryNodeInputNamedAttribute")
    na.data_type = "FLOAT"
    na.inputs["Name"].default_value = "grain_radius"
    sm = g.nodes.new("GeometryNodeSetMaterial")
    sm.inputs["Material"].default_value = mt
    g.links.new(gi.outputs[0], tp.inputs["Mesh"])
    g.links.new(na.outputs["Attribute"], tp.inputs["Radius"])
    g.links.new(tp.outputs["Points"], sm.inputs["Geometry"])
    g.links.new(sm.outputs["Geometry"], go.inputs[0])
    ob.modifiers.new("Sand points", "NODES").node_group = g
    return ob, mesh


def _chips(chips):
    mesh = bpy.data.meshes.new("Shell chip")
    mesh.from_pydata([(-.06, -.035, -.006), (.06, -.035, -.006), (.05, .04, -.006), (-.055, .03, -.006),
                      (-.06, -.035, .006), (.06, -.035, .006), (.05, .04, .006), (-.055, .03, .006)], [],
                     [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    mesh.materials.append(bpy.data.materials.get("Barrel yellow"))
    out = []
    for k, _ in enumerate(chips):
        ob = bpy.data.objects.new(f"Shell chip {k}", mesh)
        bpy.context.collection.objects.link(ob)
        ob.rotation_mode = "AXIS_ANGLE"
        out.append(ob)
    return out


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
    sc.view_settings.exposure = -0.1
    sc.render.use_persistent_data = True
    paint = bpy.data.materials.get("blue")                  # the CC0 car's body paint, made a pearl white
    if paint is None:
        raise ValueError("missing the CC0 car's body material")
    ps = paint.node_tree.nodes.get("Principled BSDF")
    ps.inputs["Base Color"].default_value = (0.78, 0.78, 0.76, 1)
    ps.inputs["Metallic"].default_value = 0.25
    ps.inputs["Roughness"].default_value = 0.2
    ps.inputs["Coat Weight"].default_value = 0.9
    camob = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(camob)
    sc.camera = camob
    sun_dir = fd.hdri_sky(sc, SUN_FROM, strength=1.0)
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    fd._aim_sun(sun, sun_dir, 4.0)
    sun.data.color = (1.0, 0.9, 0.78)
    gore.scene()
    arr = gore.barrel_array()
    drift = gore.drift()
    parts = m.particles()
    grains = [p for p in parts if p.kind != "chip"]
    chips = [p for p in parts if p.kind == "chip"]
    gob, gmesh = _sand_points(grains)
    chip_obs = _chips(chips)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=1.0, subdivisions=3)
    dust = bpy.context.object
    dust.name = "Sand dust"
    dust.data.materials.append(_volume_mat("Sand dust", (0.62, 0.52, 0.38), 1.0, noise_scale=0.35))
    dust.hide_render = True
    root.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    fd.grade(sc, bloom=(1.2, 0.25, 0.55), dispersion=0.008, haze=((0.74, 0.74, 0.72), 80.0, 1200.0, 0.3))
    return {"cam": camob, "sc": sc, "root": root, "body": body, "wheels": wheels, "geom": geom, "arr": arr, "drift": drift,
            "grains": grains, "chips": chips, "gob": gob, "gmesh": gmesh, "chip_obs": chip_obs, "dust": dust}


def place(ctx, st):
    t = st["t"]
    s = m.state(t)
    geom = ctx["geom"]
    root = ctx["root"]
    root.location = (0.0, s.nose - geom["nose"], 0.0)
    ctx["body"].rotation_euler = (-s.pitch, 0.0, 0.0)
    r = geom["tyre_radius"]
    for w in ctx["wheels"].values():
        w["node"].rotation_euler = (-(s.distance + 60.0) / r, 0.0, 0.0)
    bursts = m.burst_times()
    burst_rows = 0
    for b in ctx["arr"]:
        tb = bursts[b["row"]]
        if t < tb:
            f = m.crush_fraction(t, b["row"])
            sq = 1.0 - 0.55 * f
            b["node"].location = (b["x"], b["y"] + (1.0 - sq) * m.BARREL_D / 2, 0.0)
            b["node"].scale = (1.0 + 0.25 * f, sq, 1.0 - 0.05 * f)
            for p in b["parts"]:
                p.hide_render = False
            b["pile"].hide_render = True
        else:
            burst_rows = max(burst_rows, b["row"] + 1)
            for p in b["parts"]:
                p.hide_render = True
            g = min(1.0, (t - tb) / 0.25)
            b["pile"].hide_render = False
            b["pile"].scale = (0.85 + 0.2 * g, 0.85 + 0.35 * g, 0.08 + 0.1 * g)
    sp = m.stop()
    dr = ctx["drift"]
    if t > bursts[2]:
        g = min(1.0, (t - bursts[2]) / max(0.05, sp["t"] - bursts[2] + 0.3))
        dr.hide_render = False
        dr.location = (0.0, max(s.nose + 0.4, m.ARRAY_END - 1.0 - 0.0 * g), -0.05)
        dr.scale = (0.8 + 0.9 * g, 0.5 + 0.6 * g, 0.03 + 0.07 * g)
    else:
        dr.hide_render = True
    coords = [0.0] * (3 * len(ctx["grains"]))
    radii = [0.0] * len(ctx["grains"])
    flying = 0
    for i, p in enumerate(ctx["grains"]):
        ps = m.particle_state(p, t)
        if ps is None:
            coords[3 * i:3 * i + 3] = HIDDEN
            continue
        coords[3 * i:3 * i + 3] = ps[0]
        radii[i] = p.radius * (1.6 if p.kind == "sand" else 1.0)
        flying += 1 if ps[2] else 0
    ctx["gmesh"].vertices.foreach_set("co", coords)
    ctx["gmesh"].attributes["grain_radius"].data.foreach_set("value", radii)
    ctx["gmesh"].update()
    for p, ob in zip(ctx["chips"], ctx["chip_obs"]):
        ps = m.particle_state(p, t)
        if ps is None:
            ob.hide_render = True
            continue
        ob.hide_render = False
        ob.location = ps[0]
        ob.rotation_axis_angle = (ps[1], *p.axis)
    du = ctx["dust"]
    if t > 0.03:
        k = min(1.0, t / 0.5)
        fade = 1.0 if t < sp["t"] else max(0.0, 1.0 - (t - sp["t"]) / 2.0)
        du.hide_render = fade <= 0.05
        du.location = (0.0, min(s.nose, m.ARRAY_END) + 0.5, 0.7 + 0.5 * k)
        du.scale = ((1.4 + 1.6 * k) * fade + 0.01, (1.6 + 1.8 * k) * fade + 0.01, (0.7 + 0.8 * k) * fade + 0.01)
    else:
        du.hide_render = True
    shake = c.jitter(st["film_t"], 0.012 if 0 < t < sp["t"] else 0.0)
    c.apply_cam(ctx["cam"], dict(st["cam"]), clip=(0.05, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    lo, hi = (-geom["body_half_width"], -geom["tail"], 0.0), (geom["body_half_width"], geom["nose"], geom["roof"])
    car_box = hook_gate.project_box(ctx["sc"], ctx["cam"], root.matrix_world, lo, hi)
    hw = (max(b["x"] for b in ctx["arr"]) + m.BARREL_D / 2)
    arr_box = hook_gate.project_box(ctx["sc"], ctx["cam"], Matrix.Identity(4), (-hw, 0.0, 0.0), (hw, m.ARRAY_END, m.BARREL_H))
    union = [min(car_box[0], arr_box[0]), max(car_box[1], arr_box[1]), min(car_box[2], arr_box[2]), max(car_box[3], arr_box[3])]
    info = {"t": round(t, 6), "nose_m": round(s.nose, 4), "speed_mps": round(s.speed, 3), "pitch_deg": round(math.degrees(s.pitch), 2),
            "rows_burst": burst_rows, "sand_flying": flying,
            "subject_box": car_box, "union_box": union, "car_box": car_box, "array_box": arr_box}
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
        print("BARRELS_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"barrels-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
