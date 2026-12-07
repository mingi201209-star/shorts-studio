"""EP.54 electric door handles: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Two sets in one scene, on EP.49's country highway under the afternoon sky:
- the road: the pinned CC0 sedan in dark red, parked on the shoulder (the wide shots);
- the door set (door_geom.py): the right side of a car built panel by panel (front fender, front door, the rear door, rear quarter,
  pillars, a dark glass roof, the far side, floor, wheels), with the rear door complete inside: its skin, the flush handle in its
  pocket with the microswitch behind it, the latch (fork, pawl, housing) closing on the striker pin of the C-pillar, the latch's
  release motor and worm, the wire back to the 12-volt battery in the front of the car, the cable from the release loop in the door
  pocket (and, for the fix, from the handle) to the pawl; the trim inside with the armrest, the electric open button, the window
  switch and the pocket with its rubber mat; the window, which can craze into a web of cracks; the rear seat with a child seat and a
  child in it.
  Every state from door_model.py at the frame's model time: the handle's press, the motor's spin, the pawl's lift, the fork's turn,
  the door's pop and swing. "xray" turns the door's skin (and the front fender over the battery) see-through and lights the parts;
  "mat" turns the pocket's mat see-through over the loop; the battery's charge shows as a glowing bar on its top.

No text in the scene. Each frame's record carries the projected boxes of the subject and of the part the line explains
(hook_gate.part_closeup) and the overlay's points.

  blender -b -P benchmarks/doorhandle/render_door_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate
from benchmarks.doorhandle import door_geom as g
from benchmarks.doorhandle import door_model as dm
from benchmarks.doorhandle import door_timeline as tl
from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import film_dress as fd
from benchmarks.rollover import render_rollover_3d as rr
from benchmarks.doorhandle import door_real as R
from benchmarks.doorhandle import door_set_real as DS

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
PAINT = (0.30, 0.014, 0.016, 1)
SUN_FROM = Vector((-0.55, -1.0, 0.0))      # the sun behind the camera side and the car's tail: it rakes along the doors
ORANGE = (1.0, 0.35, 0.05)
GREEN = (0.2, 1.0, 0.45)
RED = (1.0, 0.06, 0.03)


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_door_film.py", "door_model.py", "door_geom.py", "door_timeline.py", "door_real.py", "door_set_real.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("rollover/render_rollover_3d.py", "rollover/rural.py", "reentry_shield/film_dress.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- helpers

def empty(name, parent=None, mb=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    if mb is not None:
        o.matrix_basis = mb
    return o


def _adopt(o, name, mat, parent, mb=None):
    o.name = name
    if mat is not None:
        o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
    if mb is not None:
        o.matrix_basis = mb
    return o


def slab(name, lo, hi, mat, parent=None, bevel=0.0, seg=3):
    """A box from corner lo to corner hi, built at its true size (object coordinates in metres)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    _adopt(o, name, mat, parent)
    if bevel > 0:
        md = o.modifiers.new("Bevel", "BEVEL")
        md.width, md.segments = bevel, seg
        md.limit_method = "ANGLE"
        o.modifiers.new("Normal", "WEIGHTED_NORMAL")
    return o


def cyl(name, r, depth, centre, axis, mat, parent=None, verts=48, smooth=True, bevel=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    o = bpy.context.object
    q = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    _adopt(o, name, mat, parent, Matrix.Translation(centre) @ q)
    if smooth:
        o.data.shade_smooth()
        if bevel:
            md = o.modifiers.new("Bevel", "BEVEL")
            md.width, md.segments = min(r, depth) * 0.12, 2
            md.limit_method = "ANGLE"
    return o


def sphere(name, r, centre, mat, parent=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16)
    o = bpy.context.object
    _adopt(o, name, mat, parent, Matrix.Translation(centre) @ Matrix.Diagonal((*scale, 1.0)))
    o.data.shade_smooth()
    return o


def capsule(name, r, a, b, mat, parent=None):
    """A rounded limb from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    out = [cyl(name, r, d.length, (a + b) / 2, d, mat, parent, 24, bevel=False)]
    out.append(sphere(f"{name} end a", r, a, mat, parent))
    out.append(sphere(f"{name} end b", r, b, mat, parent))
    return out


def tube(name, pts, r, mat, parent=None):
    """A wire or cable through points (a smooth curve with a round section)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1.0)
    sp.use_endpoint_u = True
    sp.order_u = 3
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    return _adopt(o, name, mat, parent)


def bsdf(mt):
    return mt.node_tree.nodes["Principled BSDF"]


def set_emit(mt, colour, strength):
    b = bsdf(mt)
    b.inputs["Emission Color"].default_value = (*colour, 1)
    b.inputs["Emission Strength"].default_value = strength


def cut(target, cutter):
    """Subtract cutter from target once (applied), then drop the cutter."""
    bo = target.modifiers.new("Cut", "BOOLEAN")
    bo.object, bo.operation, bo.solver = cutter, "DIFFERENCE", "EXACT"
    target.modifiers.move(len(target.modifiers) - 1, 0)
    bpy.context.view_layer.update()
    with bpy.context.temp_override(object=target, active_object=target, selected_objects=[target]):
        bpy.ops.object.modifier_apply(modifier="Cut")
    bpy.data.objects.remove(cutter, do_unlink=True)


# ---------------------------------------------------------------- build

def build(source: Path, samples: int):
    ctx = rr.build(source, samples)
    sc = ctx["sc"]
    ctx["dirt"].outputs[0].default_value = 0.0
    car = set(o for o in ctx["root"].children_recursive)
    # v2: the rural set goes; a real place (the HDRI) and real asphalt take its place
    for o in bpy.data.objects:
        if o.type in ("MESH", "CURVE") and o not in car:
            o.hide_render = True
        if o.type == "LIGHT":
            o.data.energy = 0.0
    ctx["hdri_rot"] = R.world(sc, SUN_FROM)
    ctx["ground"] = R.ground([(tl.PARK["x"], tl.PARK["y"]), (g.SET_ORIGIN[0], g.SET_ORIGIN[1])])
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.blur_glossy = 0.5
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.1
    fd.grade(sc, bloom=(1.0, 0.18, 0.5), dispersion=0.005)
    root = ctx["root"]
    bpy.context.view_layer.update()
    paint = R.car_paint("Car paint", PAINT[:3])
    gl = R.glass("Car glass", 0.3)
    for o in car:
        if o.type != "MESH":
            continue
        for sl in o.material_slots:
            if sl.material is not None and sl.material.name in ("blue",):
                sl.material = paint
            elif sl.material is not None and sl.material.name.lower().startswith("glass"):
                sl.material = gl
    ctx["car_meshes"] = [o for o in root.children_recursive if o.type == "MESH"]
    fa = ctx["geom"]["front_axle"]
    root.matrix_world = Matrix.Translation((tl.PARK["x"], tl.PARK["y"], 0.0)) @ Matrix.Rotation(-tl.PARK["psi"], 4, "Z") @ Matrix.Translation((0.0, -fa, 0.0))
    M = R.materials(PAINT[:3])
    ctx["ds"] = ds = DS.door_set(M)
    for k in ("skin_x", "handle_x", "pocket", "fender_x"):
        R.cutaway(M[k], ds["root"])
        R.set_cut(M[k], (99.0, 99.0), (99.0, 99.0))
    return ctx


# ---------------------------------------------------------------- per frame

def px(ctx, p: Vector) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], p)
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def union_box(ctx, objs) -> list[float]:
    boxes = []
    for o in objs:
        if o.hide_render:
            continue
        bb = [Vector(v) for v in o.bound_box]
        lo = [min(v[i] for v in bb) for i in range(3)]
        hi = [max(v[i] for v in bb) for i in range(3)]
        boxes.append(hook_gate.project_box(ctx["sc"], ctx["cam"], o.matrix_world, lo, hi))
    if not boxes:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)]


CUT = {"mechanism": ((-0.95, 0.70), (-0.60, 0.955)), "cables": ((-0.95, 0.45), (-0.15, 0.97)), "battery": ((1.78, 0.52), (2.28, 0.93))}


def _cut_box(region, xr):
    if xr < 0.01:
        return (99.0, 99.0), (99.0, 99.0)
    (x0, z0), (x1, z1) = CUT[region]
    cx, cz, hx, hz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    k = min(1.0, xr / 0.85)                                       # the hole opens from its centre as the see-through ramps
    return (cx - hx * k, cz - hz * k), (cx + hx * k, cz + hz * k)


def _dof(cam: dict) -> dict:
    """Depth of field like a real lens: the subject sharp, a depth of field about a third of the focus distance (closer = shallower)."""
    if cam["fstop"] > 0:
        return cam
    u = (Vector(cam["target"]) - Vector(cam["loc"])).length * 1000.0
    n = 0.3 * cam["lens"] ** 2 / (0.03 * u)
    return dict(cam, fstop=round(min(64.0, max(2.8, n)), 2)) if n < 64.0 else cam


def place_door(ctx, st) -> dict:
    ds, M = ctx["ds"], ctx["ds"]["M"]
    d = st["door"]
    xr, mt = st["xray"], st["mat"]
    door_deg = d["door_deg"] + st["swing_deg"]
    ds["dfr"].matrix_basis = Matrix.Rotation(-math.radians(door_deg), 4, "Z")
    press = 1.0 if d["pressed"] and d["case"] != "cable" else 0.0
    ds["hf"].matrix_basis = Matrix.Translation((g.HANDLE[0] + g.HANDLE_L / 2, -0.004 * press, g.HANDLE[2])) @ Matrix.Rotation(
        math.radians(-4.0 * press), 4, "Z")
    ds["lvf"].matrix_basis = Matrix.Translation((g.SWITCH[0] + 0.0085, -0.0279, g.SWITCH[2])) @ Matrix.Rotation(math.radians(7.0 * press), 4, "Z")
    ds["ff"].matrix_basis = Matrix.Translation((g.LATCH[0] - 0.012, g.LATCH[1] + 0.034, g.LATCH[2])) @ Matrix.Rotation(
        -math.radians(d["fork_deg"]), 4, "Y")
    pivot = (g.LATCH[0] + 0.016, g.LATCH[1] + 0.034, g.LATCH[2] + 0.022)
    ds["pf"].matrix_basis = Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(d["pawl_deg"]), 4, "Y")
    spin = 0.0
    if d["case"] != "cable" and d["pressed"]:
        run = min(max(0.0, d["t"] - dm.PRESS_T), 0.5 if not d["released"] else 0.06)
        spin = run * (90.0 if d["case"] == "healthy" else 6.0) * (1.0 if d["case"] == "healthy" else math.sin(min(run, 0.06) / 0.06 * math.pi))
    mx, my, mz = g.MOTOR
    ds["wf"].matrix_basis = Matrix.Translation((mx - 0.014, my, mz)) @ Matrix.Rotation(spin, 4, "X")
    ds["gf"].matrix_basis = Matrix.Translation((mx - 0.017, my, mz - 0.0185)) @ Matrix.Rotation(-spin / 44.0 * 2.0, 4, "Y")
    pull = 0.0
    if d["case"] == "cable" and d["pressed"]:
        pull = min(1.0, (d["t"] - dm.PRESS_T) / dm.CABLE_TRAVEL_S)
    ds["lf"].matrix_basis = Matrix.Translation((g.LOOP[0] + 0.02 * pull, g.LOOP[1] - 0.03 * pull, g.LOOP[2] + 0.05 * pull)) @ Matrix.Rotation(
        math.radians(-35 * pull), 4, "Y")
    ds_hit = M["glass"].node_tree.nodes["Hit"]
    ds_hit.inputs[0].default_value, ds_hit.inputs[1].default_value, ds_hit.inputs[2].default_value = g.GLASS_HIT[0], -0.03, g.GLASS_HIT[2]
    M["glass"].node_tree.nodes["Craze radius"].outputs[0].default_value = 0.75 * st["smash"]
    # the cutaway: a hole opens in the skin (door, handle, pocket) or the fender over the battery
    powered = d["case"] == "healthy"
    region = "battery" if st["part"] == "battery" else ("cables" if st["overlay"] == "cable" and st["part"] == "cable" else "mechanism")
    door_box = _cut_box(region if region != "battery" else "mechanism", xr if region != "battery" else 0.0)
    for k in ("skin_x", "handle_x", "pocket"):
        R.set_cut(M[k], *door_box)
    R.set_cut(M["fender_x"], *_cut_box("battery", xr if region == "battery" else 0.0))
    # the pocket mat lifts away (see-through) over the loop
    ds["pmat"].hide_render = mt > 0.5
    for o in ds["mat_ribs"]:
        o.hide_render = mt > 0.5
    R.bsdf(M["button"]).inputs["Emission Strength"].default_value = 2.0 if powered else 0.0
    c.show(ds["cable_handle_parts"], d["case"] == "cable")
    kid = not st["inside"] or st.get("child", False)
    c.show(ds["child"] + ds["child_seat"], kid)                     # most inside shots are the child's own view
    soc = d["soc"]
    R.bsdf(M["eye_green"]).inputs["Base Color"].default_value = (0.05, 0.6, 0.12, 1) if soc > 0.6 else (0.012, 0.012, 0.012, 1)
    ds["macro"].data.energy = 2.5 * xr if region == "mechanism" or region == "cables" else 0.0
    ds["bat_lamp"].data.energy = 12.0 * xr if region == "battery" else 0.0
    ds["fill"].data.energy = 40.0 if st["inside"] else 60.0
    ds["pocket_lamp"].data.energy = 4.0 if st["inside"] else 0.0
    cam = _dof(st["cam"])
    c.apply_cam(ctx["cam"], cam, clip=(0.003 if cam["lens"] >= 45 or xr > 0 else 0.01, 3000.0))
    if st["part"] in ("child", "window") and not st["inside"]:
        # shot through the glass like a real camera would: focus on the window (its reflections crisp), the child soft behind it
        lx_, tx_ = cam["loc"][0], cam["target"][0]
        gx = g.SET_ORIGIN[0] + 0.03
        ctx["cam"].data.dof.aperture_fstop = max(cam["fstop"], 5.6)
        if abs(lx_ - tx_) > 1e-6:
            ctx["cam"].data.dof.focus_distance = (Vector(cam["target"]) - Vector(cam["loc"])).length * max(0.05, (gx - lx_) / (tx_ - lx_))
    bpy.context.view_layer.update()
    Rw = ds["root"].matrix_world
    D = ds["dfr"].matrix_world

    def pts(lst, mw):
        return [px(ctx, mw @ Vector(p)) for p in lst]
    hp = D @ Vector(g.HANDLE)
    parts = {"handle": ds["handle"], "switch": ds["switch"], "motor": ds["motor"], "latch": ds["latch"], "battery": ds["battery"],
             "child": ds["child"], "window": [ds["glass"]], "trim": ds["trim"], "release": ds["loop"],
             "cable": [ds["cable_loop"], ds["cable_handle"]]}
    subject = union_box(ctx, ds["handle"] + ds["child"])
    info = {"set": "door", "case": d["case"], "t": round(d["t"], 5), "pressed": d["pressed"], "pawl_deg": d["pawl_deg"],
            "fork_deg": d["fork_deg"], "released": d["released"], "door_deg": round(door_deg, 3), "motor_on": d["motor_on"],
            "soc": soc, "v_loaded": d["v_loaded"], "warning": d["warning"], "xray": xr, "mat": mt, "smash": st["smash"],
            "cable_pull": round(pull, 4), "powered": powered, "subject_box": subject, "card": st["card"], "overlay": st["overlay"],
            "fstop": cam["fstop"], "child_shown": kid,
            "points": {"press": px(ctx, hp), "press_from": px(ctx, D @ Vector((g.HANDLE[0], 0.12, g.HANDLE[2]))),
                       "battery": px(ctx, Rw @ Vector((g.BATTERY[0] + 0.15, g.BATTERY[1] + 0.09, g.BATTERY[2]))),
                       "wire": pts(ds["wire_pts"], Rw), "cable": pts(ds["cable_loop_pts"], D) + pts(ds["cable_handle_pts"], D)
                       if d["case"] == "cable" else pts(ds["cable_loop_pts"], D)}}
    if st["part"]:
        info["part"] = st["part"]
        info["part_box"] = union_box(ctx, parts[st["part"]])
    return info


# v2: the "road" shots are the real place itself: the camera frames a part of the HDRI photograph (u, v: fractions of its width and
# height), pushing in from lens a to lens b; the CG car and ground are hidden. A real photo can't look like CG.
PLATES = {"A2-car": (0.785, 0.556, 40.0, 46.0),          # a real car parked in front of a house
          "C3-normal": (0.15, 0.515, 30.0, 33.0),        # the quiet street: nothing warns you
          "F2-car": (0.885, 0.52, 34.0, 38.0)}           # the houses and their trees


def place_road(ctx, st) -> dict:
    u, v, la, lb = PLATES[st["segment"]]
    d = R.plate_dir(ctx["hdri_rot"], u, v)
    k = st["u"]
    lens = la + (lb - la) * (k * k * (3 - 2 * k))
    loc = Vector((0.0, 0.0, 1.6))
    c.apply_cam(ctx["cam"], {"loc": tuple(loc), "target": tuple(loc + d), "lens": lens, "fstop": 0.0, "roll": 0.0}, clip=(0.05, 3000.0),
                shake=c.jitter(st["film_t"], 0.0))
    bpy.context.view_layer.update()
    full = [0.0, float(FRAME[0]), 0.0, float(FRAME[1])]
    return {"set": "road", "t": round(st["t"], 5), "plate": [u, v, round(lens, 3)], "subject_box": full, "card": st["card"], "overlay": None,
            "points": {}}


def place(ctx, st) -> dict:
    door_on = st["set"] == "door"
    c.show(ctx["ds"]["all"], door_on)
    c.show(ctx["car_meshes"], False)
    c.show(ctx["ground"], door_on)
    if door_on:
        return place_door(ctx, st)
    return place_road(ctx, st)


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
        if a.telemetry_only:
            out.append({"frame": f, "segment": st["segment"], "parts": [info]})
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("DOOR_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"door-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1))


if __name__ == "__main__":
    main()
