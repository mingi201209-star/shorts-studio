"""EP.65 why a car in Park can still roll away: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Each frame: the timeline's state (pawl_timeline.frame_state) names the set ("street": the cherry sedan and the pearl one parked on
the 20 % hill street, on pawl_sim's crash run or parked; "mech": the parking gear, its pawl, the cone and rod in the gearbox's
case; "cabin": the console between the seats, its shift lever and hand brake or the newer switch; "brake": a rear disc brake whose
caliper carries the parking brake's motor), the camera and what is drawn over it. Only that set renders (each studio set is its own
collection with its own lamps; on the street the sun and the sky, in a studio a near-black world). The shutter is real where things
move fast: on the street the cars, their wheels and their crush keys, in the mechanism the gear, the pawl, the cone and the rod, in
the brake the motor's gears, each keyed a quarter of a frame either side of the frame.

Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup), the
overlay's points and, with --clip-check, every pair of parts whose surfaces cross where they must not.

  blender -b -P benchmarks/parking_pawl/render_pawl_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only] [--clip-check] [--no-trees] [--no-fx]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate
from benchmarks.parking_pawl import pawl_brake as PB
from benchmarks.parking_pawl import pawl_cabin as PK
from benchmarks.parking_pawl import pawl_cars as PC
from benchmarks.parking_pawl import pawl_fx as PF
from benchmarks.parking_pawl import pawl_geom as g
from benchmarks.parking_pawl import pawl_mech as PM
from benchmarks.parking_pawl import pawl_sim as ps
from benchmarks.parking_pawl import pawl_timeline as tl
from benchmarks.parking_pawl import pawl_world as PW
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW
from benchmarks.wheel_off.render_wheel_film import KEY_FRAME, _aabb, _bvh, _seg_boxes, cam_matrix, clear_keys, key_shutter

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM, SUN_ELEV = (0.60, -0.80), 18.0           # low from down the hill on the right: the cars' noses and right sides lit
SUN_COLOUR = (1.0, 0.84, 0.66)
HAZE = 0.22
XRAY_WHEELS = 0.85                                   # the red car's wheels in its x-ray shots (its brakes and drivetrain show)
# parts that touch by design: tyres on the road and its lines; in the crash the two cars' crushed ends meet
ALLOWED = {frozenset(p) for p in (
    ("red_wheel", "road"), ("red_wheel", "line"), ("white_wheel", "road"), ("white_wheel", "line"))}
# the mechanism's designed fits, by name: the pin through its boss into the case, the torsion spring's fixed leg hooked on the boss, the
# rod through the cone's bore and the case's seal, the rod's spring seated on the collar and on the cone's back
ALLOWED_NAMES = {frozenset(p) for p in (
    ("Pawl pin", "Pin boss"), ("Pawl pin", "Transmission case"), ("Pin boss", "Torsion spring fixed leg"), ("Rod collar", "Rod spring"),
    ("Park cone", "Park rod"), ("Park rod", "Rod seal"), ("Park cone", "Rod spring"))}
CRASH_ALLOWED = {frozenset(p) for p in (("red", "white"),)}
NOT_PARTS = (None, "graphic", "tree", "fx", "backdrop", "hill", "xray", "gobo", "window")
ARROW_X, ARROW_L, ARROW_GAP = 0.0165, 0.05, 0.0045   # the force arrow: in front of the gear's face, its head this far off the tooth
# a shot's part that is a piece of a group's meshes, as a mask over each mesh's own vertex coordinates: the pawl without its bore
# (the bore's dense ring of vertices is inside the pin by design: it made the pawl count as half hidden behind its own pin), the
# pawl's tooth (below its arm, between its fillets), the shift lever above the console's top (its pivot and the stalk's foot are
# inside the console), the lever's knob (its ring, knob, cap and button)
PART_REGIONS = {
    "pawl": ("pawl", lambda co: np.hypot(co[:, 1] - g.PIVOT[0], co[:, 2] - g.PIVOT[1]) > g.PIN_R + 0.0008),
    "pawl_tooth": ("pawl", lambda co: (co[:, 2] <= g.LEVER_V[0] + 0.0002) & (np.abs(co[:, 1]) <= g.TOOTH_HALF + 0.0010)),
    "shift_lever": ("shifter", lambda co: co[:, 2] >= PK.TOP - PK.SHIFT_PIVOT[2] - 0.002),
    "shift_knob": ("shifter", lambda co: co[:, 2] >= 0.147),
}


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=Path("/opt/bl/car.blend"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    p.add_argument("--clip-check", action="store_true")
    p.add_argument("--no-trees", action="store_true")
    p.add_argument("--no-fx", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_pawl_film.py", "pawl_geom.py", "pawl_sim.py", "pawl_timeline.py", "pawl_world.py", "pawl_cars.py", "pawl_mech.py",
              "pawl_cabin.py", "pawl_brake.py", "pawl_fx.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "brake_vanes/vane_set.py", "brake_vanes/vane_geom.py", "trailer_sway/sway_set.py",
              "trailer_sway/sway_fx.py", "wheel_off/wheel_set.py", "wheel_off/wheel_world.py", "wheel_off/rig.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- the build

def _meshes(objs):
    return [o for o in objs if o.type == "MESH"]


def _into(name: str, objs) -> bpy.types.Collection:
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    for o in objs:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return col


def _new_objects(fn):
    """Run a set's build and return it with every object it made."""
    before = set(bpy.data.objects.keys())
    out = fn()
    return out, [o for o in bpy.data.objects if o.name not in before]


def build(source: Path, samples: int, trees: bool = True, fx: bool = True) -> dict:
    t0 = time.time()
    Cr, Cw = PC.build(source)                              # (opens the car's file: first)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.motion_blur_position = "CENTER"
    wd = WS.world(sc, Vector((SUN_FROM[0], SUN_FROM[1], 0.0)), sun_elev_deg=SUN_ELEV, strength=0.8, sun_strength=5.5)
    wd["sun"].data.color = SUN_COLOUR
    W = PW.build(with_trees=trees)
    WW.grade(sc)
    Fx = PF.build() if fx else None
    outdoor = [o for o in bpy.data.objects if o.type != "LIGHT"]
    X, mech = _new_objects(PM.build)
    K, cabin = _new_objects(PK.build)
    B, brake = _new_objects(PB.build)
    cols = {"mech": _into("Mechanism set", mech), "cabin": _into("Cabin set", cabin), "brake": _into("Brake set", brake)}
    bpy.context.view_layer.update()
    for name, o in (("mech", X["root"]), ("cabin", K["root"]), ("brake", B["root"])):
        want = tl.set_origin(name)
        got = tuple(o.matrix_world.translation)
        if max(abs(a - b) for a, b in zip(want, got)) > 1e-6:
            raise ValueError(f"the {name} set sits at {got}, the timeline's cameras expect {want}")
    for o in outdoor:                                      # (what the street keeps hidden for good: _show_set leaves it so)
        if o.hide_render and not (Fx and o in (Fx["shards"], Fx["puffs"])):
            o["_hidden"] = True
    _, ghosts = _new_objects(lambda: PC.drivetrain(Cr, X))
    outdoor += ghosts
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    spins = [w["node"] for C in (Cr, Cw) for w in C["wheels"].values()]
    movers = [Cr["root"], Cr["body"], Cw["root"], Cw["body"]] + spins + [X["gear"]["node"], X["pawl"]["node"], X["cone_node"],
                                                                        X["rod_node"], B["motor"]["pinion"], B["motor"]["big"]]
    movers += list(B["parents"].values())
    for o in movers:
        o.rotation_mode = "QUATERNION"
    for s in spins + [X["gear"]["node"], B["motor"]["pinion"], B["motor"]["big"]]:
        for o in [s] + list(s.children_recursive):
            o.cycles.motion_steps = 3
    bpy.context.view_layer.update()
    ctx = {"sc": sc, "cam": cam, "Cr": Cr, "Cw": Cw, "X": X, "K": K, "B": B, "W": W, "Fx": Fx, "sun": wd["sun"], "cols": cols,
           "movers": movers, "outdoor": [o for o in outdoor if o.name in bpy.data.objects],
           "world_strength": sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value,
           "build_s": round(time.time() - t0, 1)}
    ctx["set_mesh"] = {"street": [o for o in ctx["outdoor"] if o.type == "MESH" and o.name in sc.objects],
                       "mech": _meshes(mech), "cabin": _meshes(cabin), "brake": _meshes(brake)}
    ctx["groups"] = groups(ctx)
    if Fx:
        sc.cycles.transparent_max_bounces = 32                # (the dust's cards, one behind another)
    print("PAWL_BUILD " + json.dumps({"seconds": ctx["build_s"], "objects": len(bpy.data.objects),
                                      "sets": {k: len(v) for k, v in ctx["set_mesh"].items()}}), flush=True)
    return ctx


def groups(ctx) -> dict:
    Cr, Cw, X, K, B = ctx["Cr"], ctx["Cw"], ctx["X"], ctx["K"], ctx["B"]
    return {"red": [o for o in _meshes(Cr["root"].children_recursive) if o.get("part") in ("red", "red_wheel")],
            "white": [o for o in _meshes(Cw["root"].children_recursive) if o.get("part") in ("white", "white_wheel")],
            "gear": _meshes(X["gear"]["parts"]), "pawl": _meshes([X["pawl"]["pawl"]]),
            "case": _meshes(X["case"]["parts"]), "shifter": _meshes(K["shifter"]["parts"]),
            "brake_lever": _meshes(K["brake"]["parts"]), "switch": [o for o in _meshes(K["modern"]["parts"]) if o.get("part") == "switch"],
            "motor": _meshes(B["motor"]["parts"]), "caliper": _meshes(B["caliper"]["body"])}


# ---------------------------------------------------------------- the sets

def apply_cam(ctx, c: dict, setname: str) -> dict:
    d = ctx["cam"].data
    d.sensor_fit, d.sensor_width, d.lens = "AUTO", 36.0, c["lens"]
    d.clip_start, d.clip_end = {"mech": (0.004, 20.0), "brake": (0.005, 20.0), "cabin": (0.01, 30.0)}.get(setname, (0.03, 20000.0))
    fstop = c.get("fstop", 0.0)
    d.dof.use_dof = fstop > 0
    if d.dof.use_dof:
        d.dof.focus_distance = (Vector(c["target"]) - Vector(c["loc"])).length
        d.dof.aperture_fstop = fstop
    return {"fstop": fstop}


def _show_set(ctx, setname: str) -> None:
    sc = ctx["sc"]
    street = setname == "street"
    for k, col in ctx["cols"].items():
        col.hide_render = k != setname
    for o in ctx["outdoor"]:
        o.hide_render = not street or o.get("_hidden", False)
    ctx["sun"].hide_render = not street
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = ctx["world_strength"] if street else 0.02
    sc.compositing_node_group.nodes["Haze amount"].inputs[1].default_value = HAZE if street else 0.0


def _car_pose(C, which: str, t: float) -> dict:
    """The car at the run's clock t (pawl_sim: its reference point on the road, turned to face down the hill and pitched with it;
    its body's pitch about the axle it pivots on; its wheels' turn)."""
    a = ps.at(max(t, 0.0))
    cx, cy, cz = ps.car_world(which, max(t, 0.0))
    root = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(-g.THETA, 4, "X")
    phi = a["pitch_red"] if which == "red" else a["pitch_white"]
    piv = Vector((0.0, g.FRONT_AXLE, g.TYRE_R)) if phi > 0 else Vector((0.0, -g.REAR_AXLE, g.TYRE_R))
    body = Matrix.Translation(piv) @ Matrix.Rotation(-phi, 4, "X") @ Matrix.Translation(-piv)
    spin = a["spin_red"] if which == "red" else 0.0
    return {"root": root, "body": body, "spin": spin, "crush": a["crush_red"] if which == "red" else a["crush_white"], "a": a}


def _pose_cars(ctx, t: float) -> dict:
    out = {}
    for C, which in ((ctx["Cr"], "red"), (ctx["Cw"], "white")):
        P = _car_pose(C, which, t)
        C["root"].matrix_basis = P["root"]
        C["body"].matrix_basis = P["body"]
        for w in C["wheels"].values():
            w["node"].matrix_basis = (Matrix.Translation(w["node"].matrix_basis.translation)
                                      @ Matrix.Rotation(-P["spin"], 4, "X"))
        out[which] = P
    return out


def place_street(ctx, st) -> dict:
    Cr, Cw = ctx["Cr"], ctx["Cw"]
    sc = ctx["sc"]
    sc.render.use_motion_blur = True
    clock = st["clock"]
    t = 0.0 if clock is None else clock
    sh = [t, t] if clock is None else st["clock_sh"]
    objs = [Cr["root"], Cr["body"], Cw["root"], Cw["body"]] + [w["node"] for C in (Cr, Cw) for w in C["wheels"].values()]
    samples = []
    for tt in (sh[0], t, sh[1]):
        _pose_cars(ctx, tt)
        samples.append({o.name: o.matrix_basis.copy() for o in objs})
    key_shutter(ctx, samples, objs)
    P = _pose_cars(ctx, t)
    broken = clock is not None and t >= ps.first_contact()
    for C, which in ((Cr, "red"), (Cw, "white")):
        PC.set_crush(C, P[which]["crush"], broken)
        kb = PC.crush_keys(C)
        for o, key in kb:                                   # the crush over the shutter (it grows within a frame at the hit)
            if o.data.shape_keys.animation_data:
                o.data.shape_keys.animation_data_clear()
            for fr, tt in zip((KEY_FRAME - 0.25, KEY_FRAME, KEY_FRAME + 0.25), (sh[0], t, sh[1])):
                key.value = max(0.0, min(1.0, _car_pose(C, which, tt)["crush"] / PC.CRUSH_KEY))
                key.keyframe_insert("value", frame=fr)
    xr = st.get("xray", 0.0)
    PC.set_xray(Cr, xr, XRAY_WHEELS * xr)
    PC.set_brake_glow(Cr, st.get("brake_glow", 0.0))
    PM.set_load(ctx["X"]["M"]["gear"], st.get("gear_glow", 0.0))
    PM.set_load(ctx["X"]["M"]["pawl"], st.get("gear_glow", 0.0))
    if ctx["Fx"]:
        PF.place(ctx["Fx"], clock, st["cam"]["loc"])
    cm = [cam_matrix(c) for c in (st["cam_sh"][0], st["cam"], st["cam_sh"][1])]
    key_shutter(ctx, [{ctx["cam"].name: m} for m in cm], [ctx["cam"]])
    return {"red": P["red"]["a"], "crush_red": P["red"]["crush"], "crush_white": P["white"]["crush"]}


def place_mech(ctx, st) -> dict:
    X = ctx["X"]
    sc = ctx["sc"]
    sc.render.use_motion_blur = True
    objs = [X["gear"]["node"], X["pawl"]["node"], X["cone_node"], X["rod_node"]]
    samples = []
    for m in (st["mech_sh"][0], st["mech"], st["mech_sh"][1]):
        PM.pose(X, m["beta"], m["alpha"], m["tip"], m["rod"], m["load"])
        samples.append({o.name: o.matrix_basis.copy() for o in objs})
    key_shutter(ctx, samples, objs)
    m = st["mech"]
    PM.pose(X, m["beta"], m["alpha"], m["tip"], m["rod"], m["load"])
    force = next((d for d in st["fx"]["draw"] if d["kind"] == "force"), None)
    X["arrow"].hide_render = force is None
    if force is not None:                                  # the gear's push on the tooth: a glowing arrow growing into its flank
        T = ps.tooth_at(m["alpha"])
        tip = T[np.argmin(T[:, 1])]
        k = max(0.05, force["progress"])
        X["arrow_node"].matrix_basis = (Matrix.Translation((ARROW_X, float(tip[0]) - ARROW_GAP - ARROW_L * k, float(tip[1]) + 0.0035))
                                        @ Matrix.Diagonal((1.0, k, 1.0, 1.0)))
    _static_cam(ctx, st)
    return {"tooth_depth_mm": round(1000 * ps.tooth_depth(m["alpha"]), 3)}


def place_cabin(ctx, st) -> dict:
    sc = ctx["sc"]
    sc.render.use_motion_blur = False
    clear_keys(ctx["movers"] + [ctx["cam"]])
    v = st["cabin"]
    PK.pose(ctx["K"], v["shift"], button=v["button"], brake=v["brake"], brake_button=v["brake_button"], modern=v["modern"],
            epb=v["epb"], gear_lamp=v["gear_lamp"], gobo=v["gobo"])
    _static_cam(ctx, st)
    return {}


def place_brake(ctx, st) -> dict:
    B = ctx["B"]
    sc = ctx["sc"]
    sc.render.use_motion_blur = True
    v = st["brake"]
    objs = [B["motor"]["pinion"], B["motor"]["big"]] + list(B["parents"].values())
    seg = next(x for x in tl.segments() if x["label"] == st["segment"])
    samples = []
    for ft in (st["film_t"] - tl.SHUTTER / 2, st["film_t"], st["film_t"] + tl.SHUTTER / 2):
        PB.pose(B, float(tl._value(seg, "squeeze", ft, 0.0)), float(tl._value(seg, "motor_turns", ft, 0.0)), v["xray"], v["glow"])
        samples.append({o.name: o.matrix_basis.copy() for o in objs})
    key_shutter(ctx, samples, objs)
    PB.pose(B, v["squeeze"], v["motor_turns"], v["xray"], v["glow"])
    _static_cam(ctx, st)
    return {}


def _static_cam(ctx, st) -> None:
    clear_keys([ctx["cam"]])
    m = cam_matrix(st["cam"])
    ctx["cam"].location, ctx["cam"].rotation_quaternion = m.translation, m.to_quaternion()


# ---------------------------------------------------------------- projection, boxes, visibility

def px(ctx, p) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], Vector(p))
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def union_box(ctx, objs) -> list[float]:
    boxes = []
    for o in objs:
        if o.hide_render or o.type != "MESH" or not len(o.data.vertices) or not _visible_col(ctx, o):
            continue
        bb = [Vector(v) for v in o.bound_box]
        lo = [min(v[i] for v in bb) for i in range(3)]
        hi = [max(v[i] for v in bb) for i in range(3)]
        if max(hi[i] - lo[i] for i in range(3)) <= 0:
            continue
        boxes.append(hook_gate.project_box(ctx["sc"], ctx["cam"], o.matrix_world, lo, hi))
    if not boxes:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)]


def _visible_col(ctx, o) -> bool:
    return not any(c.hide_render for c in o.users_collection)


def project(ctx, W: np.ndarray) -> np.ndarray:
    """World points (n, 3) into the camera's view: (x, y) in 0..1 across the picture and the depth (as world_to_camera_view)."""
    cam, sc = ctx["cam"], ctx["sc"]
    M = np.array(cam.matrix_world.normalized().inverted())
    L = W @ M[:3, :3].T + M[:3, 3]
    z = -L[:, 2]
    vf = cam.data.view_frame(scene=sc)
    vz = -vf[0].z
    zz = np.where(np.abs(z) < 1e-12, 1e-12, z)
    x = (L[:, 0] * vz / zz - vf[2].x) / (vf[1].x - vf[2].x)
    y = (L[:, 1] * vz / zz - vf[1].y) / (vf[0].y - vf[1].y)
    return np.stack([x, y, z], 1)


def part_meshes(ctx, keys) -> list:
    """(mesh, vertex mask or None) for a shot's part: group keys, or PART_REGIONS keys for a piece of a group's meshes."""
    G, out = ctx["groups"], []
    for k in keys:
        grp, mask = PART_REGIONS.get(k, (k, None))
        out += [(o, mask) for o in G.get(grp, []) if not o.hide_render and o.type == "MESH" and _visible_col(ctx, o)]
    return out


def _world_verts(o, dg, mask=None) -> np.ndarray:
    me = o.evaluated_get(dg).data
    nv = len(me.vertices)
    co = np.empty(3 * nv, np.float64)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    if mask is not None:
        co = co[mask(co)]
    mw = np.array(o.matrix_world)
    return co @ mw[:3, :3].T + mw[:3, 3]


def part_box(ctx, keys) -> list[float]:
    """The part's projected box [x0, x1, y0, y1] from its own vertices (a bounding box's corners project far wider than the part
    when the camera is close: EP.42's lesson); any of it behind the camera counts as cut off."""
    dg = bpy.context.evaluated_depsgraph_get()
    W = [_world_verts(o, dg, m) for o, m in part_meshes(ctx, keys)]
    W = np.concatenate([w for w in W if len(w)]) if any(len(w) for w in W) else np.zeros((0, 3))
    if not len(W):
        return [0.0, 0.0, 0.0, 0.0]
    P = project(ctx, W)
    if (P[:, 2] <= 0).any():
        return [-1.0, 2.0, -1.0, 2.0]
    return [float(P[:, 0].min()), float(P[:, 0].max()), float(P[:, 1].min()), float(P[:, 1].max())]


# the hit's subject (A1): the red car's front half in the white car's rear half, the two crush zones and their wheels (a car's own
# frame: +y is its nose). Two whole cars nose to tail are 9 m long; a portrait picture that holds both cannot show the hit.
SUBJECT_HALVES = {"red_front": ("red", "Cr", lambda y: y >= 0.0), "white_rear": ("white", "Cw", lambda y: y <= 0.0)}


def subject_box(ctx, keys) -> list[float]:
    G = ctx["groups"]
    boxes = []
    objs = [o for k in keys if k in G for o in G[k]]
    if objs:
        boxes.append(union_box(ctx, objs))
    dg = bpy.context.evaluated_depsgraph_get()
    for k in keys:
        if k not in SUBJECT_HALVES:
            continue
        grp, car, keep = SUBJECT_HALVES[k]
        W = [_world_verts(o, dg) for o in G[grp] if not o.hide_render and o.type == "MESH" and _visible_col(ctx, o)]
        W = np.concatenate([w for w in W if len(w)])
        inv = np.array(ctx[car]["root"].matrix_world.inverted())
        W = W[keep((W @ inv[:3, :3].T + inv[:3, 3])[:, 1])]
        P = project(ctx, W)
        if (P[:, 2] <= 0).any():
            return [-1.0, 2.0, -1.0, 2.0]
        boxes.append([float(P[:, 0].min()), float(P[:, 0].max()), float(P[:, 1].min()), float(P[:, 1].max())])
    if not boxes:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)]


def visible_share(ctx, setname: str, objs, n: int = 160, through=(), masks=None) -> float:
    """The share of points spread over these meshes (those inside the picture) that no other solid of the set hides from the
    camera. `through`: parts the shot looks through on purpose (the red car's glass body over its drivetrain). `masks`: a mesh's
    name to a vertex mask (the part is that piece of it; the rest of the mesh does not hide it)."""
    dg = bpy.context.evaluated_depsgraph_get()
    cam, sc = ctx["cam"], ctx["sc"]
    o = cam.matrix_world.translation.copy()
    own = {x.name for x in objs}
    occl = [x for x in ctx["set_mesh"][setname] if not x.hide_render and x.get("part") not in NOT_PARTS and x.name not in own
            and x.get("part") not in through and len(x.data.polygons)]
    boxes = {x.name: _aabb(x) for x in occl}
    pts = []
    for x in objs:
        if x.hide_render or x.type != "MESH":
            continue
        me = x.evaluated_get(dg).data
        nv = len(me.vertices)
        if not nv:
            continue
        co = np.empty(3 * nv, np.float64)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        if masks and masks.get(x.name) is not None:
            co = co[masks[x.name](co)]
        if not len(co):
            continue
        co = co[np.sort(np.random.default_rng(len(x.name)).choice(len(co), min(len(co), n), replace=False))]
        mw = np.array(x.matrix_world)
        pts += [Vector(q) for q in co @ mw[:3, :3].T + mw[:3, 3]]
    vis = [p for p in pts if (lambda q: q.z > 0 and 0.0 <= q.x <= 1.0 and 0.0 <= q.y <= 1.0)(world_to_camera_view(sc, cam, p))]
    if not vis:
        return 0.0
    if not occl:
        return 1.0
    P = np.array([tuple(p) for p in vis])
    D = P - np.array(tuple(o))
    Ls = np.linalg.norm(D, axis=1)
    D = D / Ls[:, None]
    cand = _seg_boxes(tuple(o), D, Ls, np.array([boxes[x.name][0] for x in occl]).reshape(-1, 3),
                      np.array([boxes[x.name][1] for x in occl]).reshape(-1, 3))
    trees, seen = {}, 0
    for m, p in enumerate(vis):
        d = p - o
        L = d.length
        d.normalize()
        hidden = False
        for j in np.flatnonzero(cand[m]):
            x = occl[j]
            if x.name not in trees:
                trees[x.name] = _bvh(x, dg)
            if trees[x.name].ray_cast(o, d, L - 0.002 * min(1.0, L))[0] is not None:
                hidden = True
                break
        seen += not hidden
    return seen / len(vis)


# ---------------------------------------------------------------- the overlay's points

def _centre(objs) -> tuple:
    lo = np.min([_aabb(o)[0] for o in objs], axis=0)
    hi = np.max([_aabb(o)[1] for o in objs], axis=0)
    return tuple(round(float(v), 4) for v in 0.5 * (lo + hi))


def points(ctx, st) -> dict:
    """World points the overlay draws on: the pawl's tooth tip and a point along the gear's push on it (mech); the lever's knob
    and the hand brake's grip (cabin)."""
    if st["set"] == "mech":
        m = st["mech"]
        T = ps.tooth_at(m["alpha"])
        tip = T[np.argmin(T[:, 1])]
        root = ctx["X"]["root"].matrix_world
        p = root @ Vector((0.0, float(tip[0]), float(tip[1])))
        q = root @ Vector((0.0, float(tip[0]) + 0.012, float(tip[1])))
        return {"tooth": tuple(p), "push": tuple(q)}
    if st["set"] == "cabin":
        G = ctx["groups"]
        out = {}
        for k in ("shifter", "brake_lever"):
            objs = [o for o in G[k] if not o.hide_render]
            if k == "shifter":                                     # the knob: what the hand moves (the stalk's foot is in the console)
                objs = [o for o in objs if _base(o.name) in ("Shift knob", "Shift knob cap", "Knob ring")] or objs
            if objs:
                out[k] = _centre(objs)
        return out
    return {}


# ---------------------------------------------------------------- clipping

def _base(name: str) -> str:
    """An object's name without Blender's .001 suffix."""
    return re.sub(r"\.\d{3}$", "", name)


def clip_check(ctx, st) -> list[str]:
    """Pairs of visible meshes of different parts whose surfaces cross where they must not: on the street the two cars against
    each other and the street (tyres on the road allowed; at the hit and after, the crushed ends meeting); in each studio set its
    parts against each other (the designed fits allowed)."""
    dg = bpy.context.evaluated_depsgraph_get()
    s = st["set"]
    pool = [o for o in ctx["set_mesh"][s] if not o.hide_render and o.get("part") not in NOT_PARTS and len(o.data.polygons)
            and _visible_col(ctx, o)]
    allowed = ALLOWED | (CRASH_ALLOWED if s == "street" and st.get("clock") is not None and st["clock"] >= ps.first_contact() else set())
    if s == "street":
        G = ctx["groups"]
        moving = [o for o in G["red"] + G["white"] if not o.hide_render]
    else:
        moving = pool
    boxes = {o.name: _aabb(o) for o in moving}
    near = []
    for o in pool:
        if o.name not in boxes:
            la, ha = _aabb(o)
            if not any(np.all(ha >= boxes[a.name][0] - 0.05) and np.all(la <= boxes[a.name][1] + 0.05) for a in moving):
                continue
            boxes[o.name] = (la, ha)
        near.append(o)
    bad, seen = [], set()
    for a in moving:
        la, ha = boxes[a.name]
        for b in near:
            pa, pb = a.get("part"), b.get("part")
            if a is b or pa == pb or frozenset((pa, pb)) in allowed or frozenset((_base(a.name), _base(b.name))) in ALLOWED_NAMES:
                continue
            key = frozenset((a.name, b.name))
            if key in seen:
                continue
            seen.add(key)
            lb, hb = boxes[b.name]
            if np.any(ha < lb - 1e-4) or np.any(hb < la - 1e-4):
                continue
            if _bvh(a, dg).overlap(_bvh(b, dg)):
                bad.append(f"{a.name} x {b.name}")
    return bad


# ---------------------------------------------------------------- one frame

def place(ctx, st) -> dict:
    sc = ctx["sc"]
    s = st["set"]
    _show_set(ctx, s)
    info = {"street": place_street, "mech": place_mech, "cabin": place_cabin, "brake": place_brake}[s](ctx, st)
    lens = apply_cam(ctx, st["cam"], s)
    sc.frame_set(KEY_FRAME)
    bpy.context.view_layer.update()
    pts3 = points(ctx, st)
    out = {"set": s, "segment": st.get("segment"), "fstop": lens["fstop"],
           "subject_box": [round(v, 4) for v in subject_box(ctx, st.get("subject") or ["red"])],
           "points": {k: px(ctx, v) for k, v in pts3.items()}, "info": info,
           "t": st.get("t"), "u": st.get("u"), "card": st.get("card"), "clock": st.get("clock"),
           "cam": {"loc": [round(x, 4) for x in st["cam"]["loc"]], "target": [round(x, 4) for x in st["cam"]["target"]],
                   "lens": round(st["cam"]["lens"], 3), "roll": round(st["cam"]["roll"], 3)}}
    for k in ("xray", "gear_glow", "brake_glow", "mech", "cabin", "brake"):
        if k in st:
            out[k] = st[k]
    if st.get("part"):
        part = st["part"]
        out["part"] = part["name"]
        pm = part_meshes(ctx, part.get("groups", []))
        objs = [o for o, _m in pm]
        out["part_box"] = [round(v, 4) for v in part_box(ctx, part.get("groups", []))] if objs else [0.0, 0.0, 0.0, 0.0]
        out["part_visible"] = round(visible_share(ctx, s, objs, masks={o.name: m for o, m in pm}), 3) if objs else 0.0
    return out


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples, trees=not a.no_trees, fx=not a.no_fx)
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
        if a.clip_check:
            info["clips"] = clip_check(ctx, st)
            print("PAWL_CLIP " + json.dumps({"frame": f, "segment": st.get("segment"), "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st.get("segment"), "parts": [info]})
            print("PAWL_TELEMETRY " + json.dumps({"frame": f, "segment": st.get("segment"), "part_box": info.get("part_box"),
                                                  "subject_box": info["subject_box"], "part_visible": info.get("part_visible"),
                                                  "seconds": round(time.time() - t0, 1)}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st.get("segment"), "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("PAWL_FILM_FRAME " + json.dumps(rec, default=str), flush=True)
    (a.out / f"pawl-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1, default=str))


if __name__ == "__main__":
    main()
