"""EP.64 why one box in the wrong spot can make a trailer flip the car towing it: photoreal 3D renderer (Blender, Cycles CPU),
1080x1920.

Each frame: the timeline's state (sway_timeline.frame_state) names the set ("road": the cherry sedan towing the camper on EP.62's
interstate, on one of sway_sim's runs, the semi passing on the semi runs; "studio": the brake controller under a dash), the camera
and what is drawn over it. On the road the shutter is real: the car, its wheels, the trailer, its wheels, the semi and the camera are
keyed a quarter of a frame either side of the frame on the run's own clock, so the wheels' spin and the road under a tracking camera
blur as film does.

The rig on the road: the car's centre of mass where the run puts it, turned to its heading; its body leans with the tyres' side force
and dives when it brakes; in the crash it rolls about its outer tyres' edge (sway_sim's pivot) and, once over, rests on whatever of
it touches the ground. The trailer hangs on the posed ball at its own heading and roll, pitched so its wheels (or, on its side, its
shell) meet the ground; if the ground holds its front higher than the ball (both bodies on their sides) the coupler stays on the ball
and the tongue holds the car's tail up (the car turned about its front's lowest point: tail_lift in the frame's record, and the
leftover coupler_gap, which the clip check would catch). The verge beside the crash is kept shallow (no ditch under the bodies).

Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup), the
overlay's points and, with --clip-check, every pair of parts whose surfaces cross where they must not.

  blender -b -P benchmarks/trailer_sway/render_sway_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only] [--clip-check] [--no-trees] [--no-fx]"""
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
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate
from benchmarks.trailer_sway import sway_fx as FX
from benchmarks.trailer_sway import sway_geom as g
from benchmarks.trailer_sway import sway_set as SS
from benchmarks.trailer_sway import sway_sim as ss
from benchmarks.trailer_sway import sway_timeline as tl
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_geom as wg
from benchmarks.wheel_off import wheel_model as wm
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off import wheel_world as WW
from benchmarks.wheel_off.render_wheel_film import _aabb, _bvh, _seg_boxes, cam_matrix, clear_keys, key_shutter

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM, SUN_ELEV = (0.70, -0.70), 20.0           # from behind on the right: the rig's back and right side lit (most cameras)
SUN_COLOUR = (1.0, 0.80, 0.60)
KEY_FRAME = 10
HALF1 = g.TRACK_X + 0.09                            # the car's roll pivot: its outer tyres' edge (sway_sim's half track)
BALL = Vector(g.BALL)
REAR_Y = -2.5                                       # the trailer's points behind this (its frame) set its pitch on the ground
CRASH_ZONE = (-480.0, -385.0)                       # world y of the flip run's crash: the verge beside it kept shallow
FLAT_Z = -0.05
SEMI_NOSE = wg.TRACTOR_Y + 1.52                     # the semi's bumper ahead of its rig's origin
SEMI_PAINT = (0.010, 0.045, 0.17)                   # the semi's tractor: deep blue
LEAN_PER_G = math.radians(4.0)                      # the car's body roll in a turn (a sedan's few degrees a g)
DIVE = math.radians(1.6)                            # its nose-down pitch at 0.8 g of braking
TAIL_ON = 7.0                                       # brake lamps' emission when lit
# parts that touch by design: tyres (and in the crash, bodies) on the road and the ground; the coupler and the coupling's head on
# the A-frame they are bolted to; the semi on its road
ALLOWED = {frozenset(p) for p in (
    ("car", "road"), ("car", "line"), ("car", "verge"), ("wheel", "road"), ("wheel", "line"), ("wheel", "verge"),
    ("coupler", "trailer"), ("pads", "trailer"), ("semi", "road"), ("semi", "line"), ("controller", "dash"),
    # the semi rolls straight down its lane on the flat road (a test keeps its footprint inside the lane, the ground 3 cm under
    # the asphalt there): checking its hundreds of parts against the grass each frame took 25 s a frame
    ("semi", "verge"))}
# in the crash (from the trailer's first tip-up): the bodies on the ground, and the coupler jammed on the ball: the trailer rolls up
# to 48 degrees against the car, past what a coupler turns on a ball, so its lip bears on the ball's neck and collar (a few mm of
# overlap at the 2 in ball, measured; the steel bends there) and that is what rolls the car
CRASH_ALLOWED = {frozenset(p) for p in (("trailer", "road"), ("trailer", "line"), ("trailer", "verge"), ("hitch", "road"),
                                        ("hitch", "verge"), ("coupler", "road"), ("coupler", "verge"), ("hitch", "coupler"))}
NOT_PARTS = (None, "graphic", "tree", "fx", "backdrop", "hill")          # (the hills: 1.5 km out and more, 8 m down at their foot)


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
    for f in ("render_sway_film.py", "sway_set.py", "sway_geom.py", "sway_sim.py", "sway_timeline.py", "sway_fx.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "brake_vanes/vane_set.py", "radiator_cap/cap_set.py", "fuel_breakaway/fuel_set.py",
              "wheel_off/wheel_set.py", "wheel_off/wheel_world.py", "wheel_off/rig.py", "wheel_off/wheel_geom.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- the ground

def _smooth(e0: float, e1: float, x):
    u = np.clip((np.asarray(x, np.float64) - e0) / (e1 - e0), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _crash_window(y):
    return _smooth(CRASH_ZONE[0] - 40.0, CRASH_ZONE[0], y) * (1.0 - _smooth(CRASH_ZONE[1], CRASH_ZONE[1] + 40.0, y))


def ground_h(x, y):
    """The ground's height: EP.62's, its right verge kept shallow beside the crash (no ditch)."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    z = WW.ground_z(x, y)
    w = _crash_window(y) * (x > 0.0)
    return z + w * (np.maximum(z, FLAT_Z) - z)


def _surface_exact(x, y):
    off = (x < WW.X_LS[0]) | (x > WW.X_RS[1])
    out = np.zeros(x.shape)
    if off.any():
        out[off] = ground_h(x[off], y[off])
    return out


_GRID = {}
GRID_X, GRID_Y, GRID_STEP = (-16.0, 44.0), (CRASH_ZONE[0] - 80.0, CRASH_ZONE[1] + 60.0), 0.1


def surface_h(x, y):
    """What a body rests on: the pavement (z = 0, shoulder to shoulder) or the ground beside it. Over the crash it is looked up on
    a 0.1 m grid made once (the ground's rolling waves are slow to sum again for every point of every pose)."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    if not _GRID:
        xs = np.arange(GRID_X[0], GRID_X[1] + 1e-9, GRID_STEP)
        ys = np.arange(GRID_Y[0], GRID_Y[1] + 1e-9, GRID_STEP)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        _GRID["Z"] = _surface_exact(X.ravel(), Y.ravel()).reshape(X.shape)
    Z = _GRID["Z"]
    i, j = (x - GRID_X[0]) / GRID_STEP, (y - GRID_Y[0]) / GRID_STEP
    inside = (i >= 0) & (j >= 0) & (i < Z.shape[0] - 1) & (j < Z.shape[1] - 1)
    out = np.empty(x.shape)
    if (~inside).any():
        out[~inside] = _surface_exact(x[~inside], y[~inside])
    if inside.any():
        ii, jj = np.floor(i[inside]).astype(int), np.floor(j[inside]).astype(int)
        fi, fj = i[inside] - ii, j[inside] - jj
        out[inside] = (Z[ii, jj] * (1 - fi) * (1 - fj) + Z[ii + 1, jj] * fi * (1 - fj) + Z[ii, jj + 1] * (1 - fi) * fj +
                       Z[ii + 1, jj + 1] * fi * fj)
    return out


def _flatten_crash_verge(ground) -> None:
    me = ground.data
    n = len(me.vertices)
    co = np.empty(3 * n, np.float64)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    mw = np.array(ground.matrix_world)
    wco = co @ mw[:3, :3].T + mw[:3, 3]
    z = ground_h(wco[:, 0], wco[:, 1])
    co[:, 2] += z - wco[:, 2]
    me.vertices.foreach_set("co", co.ravel())
    me.update()


# ---------------------------------------------------------------- build

def _meshes(objs):
    return [o for o in objs if o is not None and o.type == "MESH"]


def _hull(objs, frame_inv: Matrix) -> np.ndarray:
    """The convex hull's corners of these meshes in a frame (the lowest point of a rigid body, however it is turned, is one)."""
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in _meshes(objs):
        me = o.evaluated_get(dg).data
        n = len(me.vertices)
        if not n:
            continue
        co = np.empty(3 * n, np.float64)
        me.vertices.foreach_get("co", co)
        mw = np.array(frame_inv @ o.matrix_world)
        pts.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
    P = np.unique(np.round(np.concatenate(pts), 5), axis=0)
    bm = bmesh.new()
    for p in P:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    inner = {id(v) for v in res["geom_interior"]}
    H = np.array([tuple(v.co) for v in bm.verts if v.is_valid and id(v) not in inner and v.link_faces])
    bm.free()
    return H


def build(source: Path, samples: int, trees: bool = True, fx: bool = True) -> dict:
    t0 = time.time()
    C, M, T = SS.load(source)                              # (opens the car's file: first)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.motion_blur_position = "CENTER"
    wd = WS.world(sc, Vector((SUN_FROM[0], SUN_FROM[1], 0.0)), sun_elev_deg=SUN_ELEV, strength=0.8, sun_strength=5.5)
    wd["sun"].data.color = SUN_COLOUR
    W = WW.build(with_trees=trees)
    WW.grade(sc)
    _flatten_crash_verge(W["ground"])
    SM = WS.materials()                                    # EP.62's semi, its own materials
    RG.rig_materials(SM)
    SM["paint"] = RG.R.car_paint("Tractor blue", SEMI_PAINT)      # (not our car's red: two red vehicles read as one)
    semi = RG.rig(SM, indicators=False)
    for o in semi["root"].children_recursive:
        if o.type == "MESH":
            o["part"] = "semi"
    Fx = FX.build(M) if fx else None
    outdoor = [o for o in bpy.data.objects if o.type != "LIGHT"]
    X = SS.studio(M, tl.STUDIO)
    studio = [X["root"]] + list(X["root"].children_recursive)
    col = bpy.data.collections.new("Studio")
    sc.collection.children.link(col)
    for o in studio:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    spins = [w["node"] for w in C["wheels"].values()] + [w["node"] for w in T["wheels"]] + [e["spin"] for e in semi["ends"].values()]
    movers = [C["root"], C["body"], T["root"], semi["root"]] + spins
    if Fx:
        movers += Fx["movers"]
    for o in movers:
        o.rotation_mode = "QUATERNION"
    for s in spins:
        for o in [s] + list(s.children_recursive):
            o.cycles.motion_steps = 3
    bpy.context.view_layer.update()
    tails = [o for o in C["root"].children_recursive if o.type == "MESH" and o.name.startswith("Tail lamp")]
    ctx = {"sc": sc, "cam": cam, "C": C, "M": M, "T": T, "X": X, "W": W, "semi": semi, "Fx": Fx, "sun": wd["sun"], "studio_col": col,
           # (not the semi's wheel-end templates: hidden for good, at the world's origin; _show_set un-hid them on every road frame)
           "movers": movers, "car_tails": tails,
           "outdoor": [o for o in outdoor if o.name in bpy.data.objects and o.get("part") != "template"],
           "world_strength": sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value,
           "build_s": round(time.time() - t0, 1)}
    # the bodies' hulls (their rest frames): the car's (with its hitch) under its root, the trailer's under its own
    ctx["hull_car"] = _hull(list(C["root"].children_recursive), C["root"].matrix_world.inverted())
    Ht = _hull([o for o in T["root"].children_recursive if o.get("part") != "interior"], T["root"].matrix_world.inverted())
    ctx["hull_tr_rear"], ctx["hull_tr_front"] = Ht[Ht[:, 1] < REAR_Y], Ht[Ht[:, 1] >= REAR_Y]
    ctx["groups"] = groups(ctx)
    if Fx:
        sc.cycles.transparent_max_bounces = 48                # (the smoke's cards, one behind another)

        def sample(t):
            P = pose(ctx, "flip", t)
            return P["mats"][C["root"].name], P["mats"][T["root"].name], P["rig"]
        t1 = time.time()
        FX.prepare(Fx, sample, ctx["hull_car"], Ht, surface_h)
        print("SWAY_FX " + json.dumps({"seconds": round(time.time() - t1, 1), "sparks": len(Fx["sparks_b"]), "puffs": len(Fx["puffs_b"]),
                                       "shards": len(Fx["shard_tracks"]), "marks": len(Fx["marks_b"])}), flush=True)
    ctx["studio_mesh"] = [o for o in studio if o.type == "MESH"]
    ctx["outdoor_mesh"] = [o for o in ctx["outdoor"] if o.type == "MESH" and o.name in sc.objects]
    print("SWAY_BUILD " + json.dumps({"seconds": ctx["build_s"], "objects": len(bpy.data.objects), "hull_car": len(ctx["hull_car"]),
                                      "hull_trailer": len(Ht)}), flush=True)
    return ctx


def groups(ctx) -> dict:
    C, T, X = ctx["C"], ctx["T"], ctx["X"]
    car = _meshes(list(C["root"].children_recursive))
    tr = _meshes(list(T["root"].children_recursive))
    G = {"car": [o for o in car if o.get("part") in ("car", "hitch")], "trailer": [o for o in tr if o.get("part") != "interior"],
         "box": _meshes(T["box"]["parts"]), "coupler": _meshes(T["coupler"]),
         "pads": _meshes([T["stab"]["pads"]] + [o for o in T["stab"]["parts"] if o.name.startswith(("Pad housings", "Stabiliser nose"))]),
         "stab": _meshes(T["stab"]["parts"]),
         "wheels_tr": _meshes([o for w in T["wheels"] for o in w["parts"]]),
         "lamps": list(ctx["car_tails"]), "hitch": [o for o in car if o.get("part") == "hitch"],
         "controller": _meshes(X["parts"]), "lever": _meshes(list(X["lever"].children_recursive)),
         "semi": _meshes(list(ctx["semi"]["root"].children_recursive))}
    return G


# ---------------------------------------------------------------- the sets

def apply_cam(ctx, c: dict, setname: str) -> dict:
    d = ctx["cam"].data
    d.sensor_fit, d.sensor_width, d.lens = "AUTO", 36.0, c["lens"]
    studio = setname == "studio"
    d.clip_start, d.clip_end = (0.005, 50.0) if studio else (0.03, 20000.0)
    fstop = c.get("fstop", 0.0)
    d.dof.use_dof = fstop > 0
    if d.dof.use_dof:
        d.dof.focus_distance = (Vector(c["target"]) - Vector(c["loc"])).length
        d.dof.aperture_fstop = fstop
    return {"fstop": fstop}


def _show_set(ctx, setname: str) -> None:
    sc = ctx["sc"]
    studio = setname == "studio"
    ctx["studio_col"].hide_render = not studio
    for o in ctx["outdoor"]:
        o.hide_render = studio
    ctx["sun"].hide_render = studio
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.02 if studio else ctx["world_strength"]
    sc.compositing_node_group.nodes["Haze amount"].inputs[1].default_value = 0.0 if studio else 0.26


def _rz(a):
    return Matrix.Rotation(a, 4, "Z")


def _rx(a):
    return Matrix.Rotation(a, 4, "X")


def _ry(a):
    return Matrix.Rotation(a, 4, "Y")


def _clear(P: np.ndarray, m: Matrix) -> float:
    """How far the lowest of these points (a body's frame, posed by m) stands over what it rests on."""
    A = np.array(m)
    W = P @ A[:3, :3].T + A[:3, 3]
    return float(np.min(W[:, 2] - surface_h(W[:, 0], W[:, 1])))


def trailer_matrix(ctx, ball_w: Vector, yaw: float, roll: float) -> tuple[Matrix, float, float]:
    """The trailer's frame in the world: its coupler on the ball (ball_w), its heading yaw, its roll (+: top to its left) about its
    own length, pitched so its rear (its wheels, or its shell once over) meets the ground. If its front would go into the ground
    (both bodies on their sides: the car holds the ball lower than the trailer's side holds its coupler) it is lifted clear and the
    coupler stands off the ball by that much (returned with the pitch)."""
    bz = Vector((0.0, 0.0, g.BALL[2]))
    Hr, Hf = ctx["hull_tr_rear"], ctx["hull_tr_front"]

    def mat(theta, dz):
        R = _rz(yaw) @ _rx(theta) @ _ry(-roll)
        o = ball_w + Vector((0.0, 0.0, dz)) - R.to_3x3() @ bz
        return Matrix.Translation(o) @ R
    dz, theta = 0.0, 0.0
    for _ in range(4):
        lo, hi = -0.45, 0.45
        for _ in range(32):
            mid = 0.5 * (lo + hi)
            if _clear(Hr, mat(mid, dz)) > 0.0:
                lo = mid
            else:
                hi = mid
        theta = 0.5 * (lo + hi)
        fc = _clear(Hf, mat(theta, dz))
        if fc >= -2e-4:
            break
        dz += -fc + 1e-4
    return mat(theta, dz), theta, dz


def pose(ctx, run: str, clock: float) -> dict:
    """Everything on the road at the run's clock: the movers' matrix_basis by name, the posed ball, the rig's state."""
    C, T = ctx["C"], ctx["T"]
    r = tl.rig_at(run, clock)
    yaw1, yaw2, roll1, roll2 = r["car_yaw"], r["trailer_yaw"], r["car_roll"], r["trailer_roll"]
    cx, cy = r["car_xy"]
    k = 1.0 - float(_smooth(math.radians(0.5), math.radians(5.0), abs(roll1)))
    lean = k * max(-math.radians(4.0), min(math.radians(4.0), -LEAN_PER_G * r["f_car"] / (g.CAR_M * g.GRAV)))
    dive = k * DIVE * min(1.0, r["car_brake"] / 0.8) * float(_smooth(0.5, 3.0, abs(r["speed"])))
    pc = Vector((0.0, 0.0, 0.45))
    body = Matrix.Translation(pc) @ _ry(lean) @ _rx(-dive) @ Matrix.Translation(-pc)
    side = 1.0 if roll1 >= 0.0 else -1.0
    piv = Vector((-side * HALF1, 0.0, 0.0))
    root = Matrix.Translation((cx, cy, 0.0)) @ _rz(yaw1) @ Matrix.Translation(piv) @ _ry(-roll1) @ Matrix.Translation(-piv)
    lift = 0.0
    if abs(roll1) > 1e-4:
        lift = -_clear(ctx["hull_car"], root)
        root = Matrix.Translation((0.0, 0.0, lift)) @ root
    ball_w = root @ body @ BALL
    tm, theta, gap = trailer_matrix(ctx, ball_w, yaw2, roll2)
    tail = 0.0
    if gap > 1e-4:
        root, ball_w, tm, theta, gap, tail = _tongue_holds_tail(ctx, root, body, yaw1, yaw2, roll2, gap)
    out = {C["root"].name: root, C["body"].name: body, T["root"].name: tm}
    for w in C["wheels"].values():
        out[w["node"].name] = Matrix.Translation(w["base"]) @ _rx(-r["dist1"] / g.TYRE_R)
    for sx, w in zip((-1, 1), T["wheels"]):
        out[w["node"].name] = Matrix.Translation((sx * g.TRAILER_TRACK, -g.AXLE_E, g.TRAILER_TYRE_R)) @ _rx(-r["dist2"] / g.TRAILER_TYRE_R)
    semi = ctx["semi"]
    if "semi_nose_y" in r:
        out[semi["root"].name] = Matrix.Translation((g.SEMI_LANE_X, r["semi_nose_y"] - SEMI_NOSE, 0.0))
        roll_s = g.SEMI_SPEED * clock / wm.R_LOADED
    else:
        out[semi["root"].name] = Matrix.Translation((g.SEMI_LANE_X, -5000.0, -50.0))      # (out of the world: hidden too)
        roll_s = 0.0
    for name, e in semi["ends"].items():
        out[e["spin"].name] = _rx(roll_s if name.endswith("L") else -roll_s)
    return {"mats": out, "ball": ball_w, "rig": r, "pitch": theta, "coupler_gap": gap, "car_lift": lift, "tail_lift": tail, "lean": lean,
            "dive": dive}


def _tongue_holds_tail(ctx, root: Matrix, body: Matrix, yaw1: float, yaw2: float, roll2: float, gap: float) -> tuple:
    """Both bodies on their sides with the trailer's front held higher than the car holds the ball: the coupler stays on the ball
    and the tongue holds the car's tail up. The car turns about a level axis across it through the lowest point of its front half
    (resting again on whatever of it then touches the ground) until the trailer, hung on the raised ball, no longer needs lifting.
    Returns the car's root, the ball, the trailer's matrix, pitch and leftover gap, and the car's tail-up angle (rad)."""
    H = ctx["hull_car"]
    A = np.array(root)
    W = H @ A[:3, :3].T + A[:3, 3]
    front = H[:, 1] > 0.0
    k = int(np.argmin(np.where(front, W[:, 2] - surface_h(W[:, 0], W[:, 1]), np.inf)))
    pv = Vector(W[k])
    axis = Vector((math.cos(yaw1), math.sin(yaw1), 0.0))
    ball0 = root @ body @ BALL
    reach = max(0.5, math.hypot(ball0.x - pv.x, ball0.y - pv.y))
    phi = 0.0
    for _ in range(12):
        phi -= gap / reach                                           # tail up: about this axis a negative turn lowers the nose
        turned = Matrix.Translation(pv) @ Matrix.Rotation(phi, 4, axis) @ Matrix.Translation(-pv) @ root
        turned = Matrix.Translation((0.0, 0.0, -_clear(H, turned))) @ turned
        ball_w = turned @ body @ BALL
        tm, theta, gap = trailer_matrix(ctx, ball_w, yaw2, roll2)
        if gap <= 1e-4:
            break
    return turned, ball_w, tm, theta, gap, -phi


def place_road(ctx, st) -> dict:
    run = st["run"]
    clocks = [st["clock_sh"][0], st["clock_sh"][1], st["clock"]]
    cams = [st["cam_sh"][0], st["cam_sh"][1], st["cam"]]
    samples, P = [], None
    for t, c in zip(clocks, cams):                                    # early, late, then the centre last
        P = pose(ctx, run, t)
        m = dict(P["mats"])
        if ctx["Fx"]:
            m.update(FX.mats(ctx["Fx"], run, t, st))
        m[ctx["cam"].name] = cam_matrix(c)
        samples.append(m)
    ctx["sc"].render.use_motion_blur = True
    key_shutter(ctx, [samples[0], samples[2], samples[1]], ctx["movers"] + [ctx["cam"]])
    T, M, C = ctx["T"], ctx["M"], ctx["C"]
    # what the line shows: the crate where it is, the glass shell or the glass coupling, the crate's glow, the pads
    SS.place_box(T, st["box_y"])
    SS.show_stabiliser(T, st["stab"])
    head = st["xray"] if st["stab"] else 0.0
    SS.set_xray_all(M, 0.0 if st["stab"] else st["xray"], head)
    SS.set_emission(M["crate"], 2.5 * st["glow"])
    SS.set_emission(M["pad"], 4.0 * st["pads"])
    cz = g.BALL[2]
    s = (g.BALL_R + 0.0003 + 0.004 + (0.0015 - 0.0003) * (1.0 - st["clamp"])) / (g.BALL_R + 0.0015 + 0.004)
    T["stab"]["pads"].matrix_basis = Matrix.Translation((0.0, 0.0, cz)) @ Matrix.Diagonal((s, s, 1.0, 1.0)) @ \
        Matrix.Translation((0.0, 0.0, -cz))
    # the brake lamps: the car's when it brakes; the trailer's with the car's (they share the circuit) or the controller's lever
    SS.set_emission(C["lamps"]["tail"], TAIL_ON * float(_smooth(0.02, 0.12, st["car_brake"])))
    on_t = max(float(_smooth(0.02, 0.12, st["car_brake"])), float(_smooth(0.02, 0.12, st["trailer_brake"])))
    SS.set_emission(M["tail"], TAIL_ON * on_t)
    semi_on = st["semi"]
    for o in ctx["groups"]["semi"]:
        o.hide_render = not semi_on
    if ctx["Fx"]:
        FX.place(ctx["Fx"], run, st["clock"], st)
    return P


def place_studio(ctx, st) -> dict:
    clear_keys(ctx["movers"] + [ctx["cam"]])
    ctx["sc"].render.use_motion_blur = False
    v = st["studio"]
    SS.place_controller(ctx["X"], v["lever"], v["lamp"])
    m = cam_matrix(st["cam"])
    ctx["cam"].location, ctx["cam"].rotation_quaternion = m.translation, m.to_quaternion()
    return {}


# ---------------------------------------------------------------- projection, boxes, visibility

def px(ctx, p) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], Vector(p))
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def _is_point(v) -> bool:
    return len(v) == 3 and all(isinstance(x, (int, float, np.floating)) for x in v)


def proj(ctx, v):
    return px(ctx, v) if _is_point(v) else [proj(ctx, q) for q in v]


def union_box(ctx, objs) -> list[float]:
    boxes = []
    for o in objs:
        if o.hide_render or o.type != "MESH" or not len(o.data.vertices):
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


def subject_box(ctx, keys) -> list[float]:
    G = ctx["groups"]
    objs = [o for k in keys if k in G for o in G[k]]
    return union_box(ctx, objs) if objs else [0.0, 0.0, 0.0, 0.0]


def visible_share(ctx, objs, n: int = 160, points=None, through=()) -> float:
    """The share of points spread over these meshes (those inside the picture) that no other solid hides from the camera: a ray
    from the camera to each against every other visible solid of the set in view. `through`: parts the shot looks through on
    purpose (the glass shell over the crate, the glass coupling over the pads)."""
    dg = bpy.context.evaluated_depsgraph_get()
    cam, sc = ctx["cam"], ctx["sc"]
    o = cam.matrix_world.translation.copy()
    own = {x.name for x in objs}
    pool = ctx["studio_mesh"] if not ctx["studio_col"].hide_render else ctx["outdoor_mesh"]
    occl = [x for x in pool if not x.hide_render and x.get("part") not in NOT_PARTS and x.name not in own
            and x.get("part") not in through and len(x.data.polygons)]
    boxes = {x.name: _aabb(x) for x in occl}
    pts = list(points or [])
    for x in objs:
        if x.hide_render or x.type != "MESH":
            continue
        me = x.evaluated_get(dg).data
        nv = len(me.vertices)
        if not nv:
            continue
        co = np.empty(3 * nv, np.float64)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)[np.sort(np.random.default_rng(len(x.name)).choice(nv, min(nv, n), replace=False))]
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

def _tr(m: Matrix, p) -> tuple:
    return tuple(round(float(v), 4) for v in (m @ Vector(p)))


def road_points(ctx, st, P) -> dict:
    """The overlay's world points on the road: the ball (and above it, the load's arrow), the trailer's axle and wheels, the crate,
    the trailer's tail, nose and left flank, the floor line from the ball to the back wall (the lever), the car's tail and tail
    lamps, the pads, the semi's nose, the push at the ball and the shove at the car's tail, the drag behind the trailer's wheels,
    and the swing: the arc the tail sweeps about the ball and where its last swings reached."""
    C, T = ctx["C"], ctx["T"]
    tm = T["root"].matrix_world.copy()
    root = C["root"].matrix_world.copy()
    r = P["rig"]
    ball = P["ball"]
    out = {"ball": tuple(ball), "ball_top": tuple(ball + Vector((0.0, 0.0, 0.32))), "ball_low": tuple(ball - Vector((0.0, 0.0, 0.32)))}
    y1, y0, fz = g.BODY_Y1, g.BODY_Y0, SS.FLOOR_TOP
    out["axle"] = _tr(tm, (0.0, -g.AXLE_E, g.TRAILER_TYRE_R))
    out["axle_ground"] = _tr(tm, (0.0, -g.AXLE_E, 0.0))
    out["axle_floor"] = _tr(tm, (0.0, -g.AXLE_E, fz))
    out["wheels"] = [_tr(tm, (sx * g.TRAILER_TRACK, -g.AXLE_E, g.TRAILER_TYRE_R)) for sx in (-1, 1)]
    out["contacts"] = [_tr(tm, (sx * g.TRAILER_TRACK, -g.AXLE_E, 0.0)) for sx in (-1, 1)]
    out["drag"] = [_tr(tm, (sx * g.TRAILER_TRACK, -g.AXLE_E - 1.6, 0.05)) for sx in (-1, 1)]
    by = st["box_y"]
    bx, byy, bz = g.BOX
    out["box"] = _tr(tm, (0.0, by, fz + bz / 2))
    out["box_bottom"] = _tr(tm, (0.0, by, fz))
    out["box_corners"] = [_tr(tm, (sx * bx / 2, by + sy * byy / 2, fz + sz * bz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (0, 1)]
    out["box_weight"] = [_tr(tm, (0.0, by, fz + bz + 0.05)), _tr(tm, (0.0, by, fz - 0.45))]
    out["floor"] = [_tr(tm, (0.0, 0.0, g.BALL[2])), _tr(tm, (0.0, y0, fz)), _tr(tm, (0.0, -g.AXLE_E, fz)), _tr(tm, (0.0, by, fz)),
                    _tr(tm, (0.0, y1, fz))]
    out["tail"] = _tr(tm, (0.0, y1 - 0.02, 1.30))
    out["tail_low"] = _tr(tm, (0.0, y1 - 0.02, 0.62))
    out["nose"] = _tr(tm, (0.0, y0 + 0.02, 1.20))
    out["flank"] = [_tr(tm, (-1.02, y, z)) for y in (-1.9, -3.7, -5.5) for z in (0.9, 1.6)]
    out["flank_out"] = [_tr(tm, (-3.2, y, z)) for y in (-1.9, -3.7, -5.5) for z in (0.9, 1.6)]
    out["trailer_lamps"] = [_tr(tm, (sx * 0.56, y1 - 0.02, 0.98)) for sx in (-1, 1)]
    out["car_tail"] = _tr(root, (0.0, -g.TAIL, 0.55))
    out["lamps"] = [tuple(round(float(v), 4) for v in (o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8.0)))
                    for o in ctx["car_tails"]]
    cz = g.BALL[2]
    out["pads"] = [_tr(tm, (math.sin(a) * (g.BALL_R + 0.006), math.cos(a) * (g.BALL_R + 0.006), cz))
                   for a in (0.0, math.pi / 2, math.pi, 1.5 * math.pi)]
    # the push the trailer gives the car at the ball (along the trailer, forwards) and its sideways part at the car's tail
    f2 = Vector((-math.sin(r["trailer_yaw"]), math.cos(r["trailer_yaw"]), 0.0))
    f1 = Vector((-math.sin(r["car_yaw"]), math.cos(r["car_yaw"]), 0.0))
    left1 = Vector((-f1.y, f1.x, 0.0))
    lat = f2.dot(left1)
    out["push"] = [tuple(ball), tuple(ball + f2 * 2.6)]
    tail = Vector(out["car_tail"])
    out["shove"] = [tuple(tail), tuple(tail + left1 * (1.0 if lat >= 0 else -1.0) * 2.2)]
    out["shove_side"] = round(lat, 4)
    if "semi_nose_y" in r:
        out["semi_nose"] = (g.SEMI_LANE_X, round(r["semi_nose_y"], 4), 1.6)
    # the swing: the arc the trailer's tail sweeps about the ball (on the road, at the trailer's length), and the last swings' reach
    L = -y1
    p1 = r["car_yaw"]
    pk = [(t, h) for t, h in ss.swing_peaks(st["run"], 0.3, st["clock"])][-4:]
    amp = max([abs(h) for _, h in pk] + [abs(r["hitch_deg"])]) if pk else abs(r["hitch_deg"])
    amp = max(amp, 1.0)

    def at_angle(a_deg, z=0.03):
        a = p1 - math.radians(a_deg)
        return (round(ball.x + L * math.sin(a), 4), round(ball.y - L * math.cos(a), 4), z)
    out["swing_arc"] = [at_angle(a) for a in np.linspace(-amp, amp, 25)]
    out["swing_now"] = at_angle(r["hitch_deg"])
    out["swing_peaks"] = [at_angle(h) for _, h in pk]
    out["swing_peak_deg"] = [round(h, 3) for _, h in pk]
    return out


def studio_points(ctx) -> dict:
    X = ctx["X"]
    k = X["lever"].matrix_world
    o = X["root"].matrix_world
    return {"lever": _tr(k, (0.0, 0.0, -0.023)), "slot": [_tr(o, (-0.06, 0.0, -0.02)), _tr(o, (0.06, 0.0, -0.02))],
            "leds": [_tr(o, (-0.04 + 0.02 * j, 0.004, 0.008)) for j in range(5)], "unit": _tr(o, (0.0, 0.0, 0.0))}


# ---------------------------------------------------------------- clipping

def clip_check(ctx, st) -> list[str]:
    """Pairs of visible meshes of different parts whose surfaces cross where they must not: on the road the car (with its hitch),
    the trailer's parts and the semi against each other and against the world (tyres on the road ALLOWED; in the crash the bodies
    on the ground); in the studio the controller against the dash."""
    dg = bpy.context.evaluated_depsgraph_get()
    G = ctx["groups"]
    if st["set"] == "road":
        moving = G["car"] + [o for o in G["trailer"]] + [o for o in G["box"] if o not in G["trailer"]] + G["semi"]
        pool = ctx["outdoor_mesh"]
        allowed = ALLOWED | (CRASH_ALLOWED if st.get("crash") else set())
    else:
        moving = G["controller"]
        pool = ctx["studio_mesh"]
        allowed = ALLOWED
    moving = [o for o in moving if not o.hide_render and len(o.data.polygons)]
    if not moving:
        return []
    boxes = {a.name: _aabb(a) for a in moving}
    near = []
    for o in pool:
        if o.hide_render or o.get("part") in NOT_PARTS or not len(o.data.polygons):
            continue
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
            if a is b or pa == pb or frozenset((pa, pb)) in allowed:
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
    _show_set(ctx, st["set"])
    P = place_road(ctx, st) if st["set"] == "road" else place_studio(ctx, st)
    lens = apply_cam(ctx, st["cam"], st["set"])
    sc.frame_set(KEY_FRAME)
    bpy.context.view_layer.update()
    pts3 = road_points(ctx, st, pose(ctx, st["run"], st["clock"])) if st["set"] == "road" else studio_points(ctx)
    scalars = {k: pts3.pop(k) for k in [k for k, v in pts3.items() if not isinstance(v, (tuple, list))]}
    peaks_deg = pts3.pop("swing_peak_deg", None)
    out = {"set": st["set"], "segment": st.get("segment"), "fstop": lens["fstop"],
           "subject_box": [round(v, 4) for v in subject_box(ctx, st.get("subject") or ["car"])],
           "points": {k: proj(ctx, v) for k, v in pts3.items()}, "scalars": scalars, "swing_peak_deg": peaks_deg,
           "t": st.get("t"), "u": st.get("u"), "card": st.get("card"), "clock": st.get("clock"), "run": st.get("run"),
           "cam": {"loc": [round(x, 4) for x in st["cam"]["loc"]], "target": [round(x, 4) for x in st["cam"]["target"]],
                   "lens": round(st["cam"]["lens"], 3), "roll": round(st["cam"]["roll"], 3)}}
    if st["set"] == "road":
        out["rig"] = {k: round(float(v), 5) for k, v in (("pitch", P["pitch"]), ("coupler_gap", P["coupler_gap"]), ("car_lift", P["car_lift"]),
                                                          ("tail_lift", P["tail_lift"]),
                                                          ("lean", P["lean"]), ("dive", P["dive"]))}
        for k in ("xray", "glow", "box_y", "tongue_lb", "pads", "clamp", "car_brake", "trailer_brake", "stab", "semi", "crash"):
            out[k] = st.get(k)
    else:
        out["studio"] = st["studio"]
    if st.get("part"):
        part = st["part"]
        out["part"] = part["name"]
        objs = [o for key in part.get("groups", []) for o in ctx["groups"].get(key, [])]
        out["part_box"] = [round(v, 4) for v in union_box(ctx, objs)] if objs else [0.0, 0.0, 0.0, 0.0]
        through = ("trailer", "interior") if st.get("xray", 0.0) > 0.5 else ()
        if st.get("stab") and st.get("xray", 0.0) > 0.5:
            through = ("pads",)
            objs = [ctx["T"]["stab"]["pads"]]
        out["part_visible"] = round(visible_share(ctx, objs, through=through), 3) if objs else 0.0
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
            print("SWAY_CLIP " + json.dumps({"frame": f, "segment": st.get("segment"), "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st.get("segment"), "parts": [info]})
            print("SWAY_TELEMETRY " + json.dumps({"frame": f, "segment": st.get("segment"), "part_box": info.get("part_box"),
                                                  "subject_box": info["subject_box"], "part_visible": info.get("part_visible"),
                                                  "rig": info.get("rig"), "seconds": round(time.time() - t0, 1)}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st.get("segment"), "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("SWAY_FILM_FRAME " + json.dumps(rec, default=str), flush=True)
    (a.out / f"sway-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1, default=str))


if __name__ == "__main__":
    main()
