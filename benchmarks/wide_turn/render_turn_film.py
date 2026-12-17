"""EP.67 why trucks swing wide on a right turn: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Each frame: the timeline's state (turn_timeline.frame_state) names the scenario and its clock (turn_sim: the tight turn whose
tandem climbs the curb, the jug handle with the car slipping into the gap and the crash after it, the button hook), the camera
(already in the world's frame), the car (slipping in, crashed, waiting behind the truck, or none), what is drawn on the road (the
wheels' tracks revealed up to the wheels, the off-tracking, the gap) and the blinker's phase. The shutter is real: the tractor, the
trailer, every wheel end, the trailer's suspension, the car and its wheels and the camera keyed a quarter of a frame either side of
the frame (their own clock's values; a sample past the hit is held at the hit, so no shutter smears the cut to the crash).

The crash's front end (the hood and the front bent down round the duals) is worked out once at build: the crushed meshes are copies
of the car's own, shown after the hit, the intact ones before it.

Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup), the
overlay's points and, with --clip-check, every pair of parts whose surfaces cross where they must not: the car against the rig and
the street, the rig against the street, the tractor against the trailer and each wheel end against its own unit (pairs that already
touch with the rig standing straight, by design, are left out; static_clips reports those).

  blender -b -P benchmarks/wide_turn/render_turn_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only] [--clip-check] [--no-trees]"""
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
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.wheel_off import render_wheel_film as RW
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_world as WW
from benchmarks.mud_flaps import flap_set as FSET
from benchmarks.wide_turn import turn_geom as G
from benchmarks.wide_turn import turn_set as TSET
from benchmarks.wide_turn import turn_sim as TS
from benchmarks.wide_turn import turn_timeline as tl
from benchmarks.wide_turn import turn_world as TW

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM, SUN_ELEV = (1.0, -0.35), 22.0             # mid-morning, from the east-south-east (frame 1 as the owner saw it)
KEY_FRAME = RW.KEY_FRAME
GROUND = ("road", "gutter", "paint", "curb", "walk", "grass")    # what tyres stand on (26 mm into it: the loaded flat)
SKIP = (None, "graphic", "nut", "stud")             # never checked (drawn on the road; enclosed by the rims)
ALLOWED = {frozenset(p) for p in (
    *[(w, gr) for w in ("wheel_out", "wheel_in", "car_wheel") for gr in GROUND],
    ("wheel_in", "wheel_out"), ("car_wheel", "car"), ("glass", "car"), ("car_in", "car"), ("car_in", "glass"), ("crack", "glass"),
    ("crack", "car"))}


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    p.add_argument("--clip-check", action="store_true")
    p.add_argument("--no-trees", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_turn_film.py", "turn_set.py", "turn_geom.py", "turn_sim.py", "turn_timeline.py", "turn_world.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("wheel_off/rig.py", "wheel_off/wheel_set.py", "wheel_off/wheel_geom.py", "wheel_off/wheel_world.py",
              "mud_flaps/flap_set.py", "mud_flaps/flap_geom.py", "doorhandle/door_real.py", "fuel_breakaway/fuel_set.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- build

def film_cams() -> list[dict]:
    """Every shot's camera at five moments (the trees standing in any of them are not planted)."""
    out = []
    for seg in tl.segments():
        for u in (0.0, 0.25, 0.5, 0.75, 1.0):
            t = seg["t0"] + (seg["t1"] - seg["t0"]) * u - (1e-3 if u == 1.0 else 0.0)
            c = tl._camera(seg, t)
            out.append({"loc": c["loc"], "target": c["target"], "lens": c["lens"]})
    return out


def build(source: Path, samples: int, trees: bool = True) -> dict:
    t0 = time.time()
    C = TSET.car(source)                                   # (opens the car's file: first)
    cr = TSET.crush_prepare(C)
    sc = bpy.context.scene
    S.render_setup(sc, samples)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.motion_blur_position = "CENTER"
    wd = S.world(sc, Vector((SUN_FROM[0], SUN_FROM[1], 0.0)), sun_elev_deg=SUN_ELEV, strength=0.75, sun_strength=6.0)
    env_map = next(n for n in sc.world.node_tree.nodes if n.bl_idname == "ShaderNodeMapping")
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA"))
    sc.collection.objects.link(fill)
    fill.data.shape, fill.data.size = "DISK", 0.6
    fill.data.color = (1.0, 0.95, 0.90)
    fill.data.energy = 0.0
    fill.visible_camera = False
    fill.rotation_mode = "QUATERNION"
    M = S.materials()
    RG.rig_materials(M)
    M["van"] = TSET.van_sides()                 # plate joints and rivet lines on the sides
    r = TSET.rig(M)
    lit = TSET.blinkers(r)
    sign = TSET.door_sign(r)
    W = TW.build(trees=trees, clear=film_cams())
    WW.grade(sc)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update()
    rig_objs = [o for o in r["root"].children_recursive if o.type == "MESH" and o.get("part") not in SKIP and len(o.data.polygons)]
    own_pairs = _rig_pairs(r, rig_objs)
    rest = rest_pairs(own_pairs)                           # (the rig straight at the origin, as rig() leaves it)
    # the crash, once: the rig and the car as frame 1 shows them, the front bent round the duals (kept as copies), the crack
    fl = TS.path("jug")
    pose = TSET.crash_pose(r, C, fl)
    ty = TSET.tyre_of(r, C, "trailer2R")
    dent = TSET.crush(cr, [ty])
    crushed, intact = [], []
    for m in cr["meshes"].values():
        o = m["obj"]
        o2 = o.copy()
        o2.data = o.data.copy()
        o2.name = o.name + " crushed"
        for col in o.users_collection:
            col.objects.link(o2)
        crushed.append(o2)
        intact.append(o)
    TSET.uncrush(cr)
    crack = TSET.windshield_crack(C, TSET.crack_web(tuple(TS.CRASH["crack_origin"])))
    hit = _pair_centre(r)
    tracks = {"tight": TSET.tracks("tight", s_from=70.0), "jug": TSET.tracks("jug", s_from=50.0),
              "hook": TSET.tracks("hook", s_from=70.0)}
    offtrack = TSET.offtrack_fill("tight", 80.0)
    gaps = {"green": TSET.gap_sheet("Gap"), "red": TSET.gap_sheet("Gap red", (1.0, 0.08, 0.04), hatch=True)}
    car_nodes = [w["node"] for w in C["wheels"].values()]
    ends = list(r["ends"].values())
    susp = [o for parts in r["susp"].values() for k, o in parts.items() if k in ("Trailing arms", "Bag seat", "Brake chambers")]
    movers = [r["tractor"]["root"], r["trailer"]["root"]] + [e["root"] for e in ends] + [e["spin"] for e in ends] + susp + \
        [C["root"]] + car_nodes
    for o in movers:
        o.rotation_mode = "QUATERNION"
    for e in ends:
        for o in [e["spin"]] + [w["root"] for w in (e["outer"], e["inner"]) if w]:
            o.cycles.motion_steps = 3
    sc.cycles.transparent_max_bounces = 24
    bpy.context.view_layer.update()
    ctx = {"sc": sc, "cam": cam, "M": M, "rig": r, "car": C, "W": W, "lit": lit, "sign": sign, "crushed": crushed, "intact": intact,
           "crack": crack, "hit_point": hit, "tracks": tracks, "offtrack": offtrack, "gaps": gaps, "rest": rest, "own_pairs": own_pairs,
           "flap_r": bpy.data.objects.get("Mud flap R"), "sun": wd["sun"], "env_map": env_map, "env_rot0": wd["rot"], "fill": fill,
           "ev0": sc.view_settings.exposure, "movers": movers, "build_s": round(time.time() - t0, 1)}
    ctx["all"] = [o for o in sc.objects if o.type == "MESH"]
    fr = ctx["flap_r"]
    if fr is not None:                                     # its hinge: the top edge's middle, in the trailer's frame
        co = np.array([v.co[:] for v in fr.data.vertices])
        ctx["flap_hinge"] = Vector(((co[:, 0].min() + co[:, 0].max()) / 2, (co[:, 1].min() + co[:, 1].max()) / 2, co[:, 2].max()))
        ctx["flap_rest"] = fr.matrix_basis.copy()
    ctx["groups"] = groups(ctx)
    print("TURN_BUILD " + json.dumps({"seconds": ctx["build_s"], "objects": len(bpy.data.objects), "dent_m": dent["deepest"],
                                      "trailer_roll_deg": round(pose["roll_deg"], 2), "car": [round(v, 3) for v in pose["car"]],
                                      "car_final": TS.CAR_FINAL, "rest_pairs": len(rest)}), flush=True)
    return ctx


def _pair_centre(r) -> tuple:
    """The trailer's right rear pair's centre (between its two tyres, on the axle) where it stands now (the crash: on the hood)."""
    e = r["ends"]["trailer2R"]["root"].matrix_world
    axis = (e.to_3x3() @ Vector((1, 0, 0))).normalized()
    p = e.translation + axis * ((G.DUAL_X[0] + G.DUAL_X[1]) / 2 - 0.965)
    return (p.x, p.y, p.z)


def _meshes(objs):
    return [o for o in objs if o is not None and o.type == "MESH"]


def _end_objs(r, name: str, tyres_only: bool = False) -> list:
    e = r["ends"][name]
    out = []
    for w in (e["outer"], e["inner"]):
        if w:
            out += [o for o in w["root"].children_recursive if o.type == "MESH"
                    and (not tyres_only or o.name.endswith(("tyre", "sidewall")))]
    return out


def groups(ctx) -> dict:
    r, C = ctx["rig"], ctx["car"]
    G_ = {}
    G_["rig"] = _meshes(list(r["root"].children_recursive))
    G_["trailer"] = _meshes(list(r["trailer"]["root"].children_recursive))
    G_["tractor"] = _meshes(list(r["tractor"]["root"].children_recursive))
    G_["car"] = [o for o in _meshes(list(C["root"].children_recursive)) if o.get("part") in ("car", "car_wheel", "glass")]
    G_["tandem_R"] = _end_objs(r, "trailer1R", True) + _end_objs(r, "trailer2R", True)
    G_["pair_hit"] = _end_objs(r, "trailer2R", True)
    G_["sign"] = list(ctx["sign"])
    G_["tracks"] = [o for d in ctx["tracks"].values() for o in d.values()] + [ctx["offtrack"]]
    G_["gap"] = list(ctx["gaps"].values())
    return G_


# ---------------------------------------------------------------- the camera and the shutter

cam_matrix = RW.cam_matrix
key_shutter = RW.key_shutter


def apply_cam(ctx, c: dict) -> dict:
    d = ctx["cam"].data
    d.sensor_fit, d.sensor_width, d.lens = "AUTO", 36.0, c["lens"]
    d.clip_start, d.clip_end = c.get("clip", 0.02), 20000.0
    fstop = c.get("fstop", 0.0) or 0.0
    d.dof.use_dof = fstop > 0
    if d.dof.use_dof:
        d.dof.focus_distance = c.get("focus") or (Vector(c["target"]) - Vector(c["loc"])).length
        d.dof.aperture_fstop = fstop
    return {"fstop": fstop}


# ---------------------------------------------------------------- one moment of the scene

def _park_car(C) -> None:
    TSET.place_car(C, 0.0, -800.0, 0.0)


def _pose(ctx, st, tau: float) -> None:
    """The rig and the car at one clock value of the frame's scenario (a value past the hit held at the hit unless the frame itself
    is after it: then the crash as frame 1 shows it)."""
    r, C = ctx["rig"], ctx["car"]
    fl = TS.path(st["path"])
    if st["after"]:
        TSET.crash_pose(r, C, fl)
        TSET.roll_car_wheels(C, TS.car_pose(0.0)["dist"])
        return
    if st["scen"] == "crash":
        tau = min(tau, 0.0)
    s = TS.scen_s(st["scen"], tau)
    i = TS.s_index(fl, s)
    lift = TSET.curb_lift(fl, i) if st["path"] == "tight" else None
    TSET.place_rig(r, fl, i, lift)
    car = st["car"]
    if car is None:
        _park_car(C)
    elif car.get("wait"):
        TSET.place_car(C, car["x"], car["y"], car["h"])
        TSET.roll_car_wheels(C, 0.0)
    else:
        p = TS.car_pose(tau)
        TSET.place_car(C, p["x"], p["y"], p["h"])
        TSET.roll_car_wheels(C, p["dist"])


def place_scene(ctx, st) -> dict:
    r, C = ctx["rig"], ctx["car"]
    taus = [st["tau_sh"][0], st["tau_sh"][1], st["tau"]]
    cams = [st["cam_sh"][0], st["cam_sh"][1], st["cam"]]
    samples = []
    for tau, c in zip(taus, cams):                         # (the centre last: the bent suspension meshes keep its pose)
        _pose(ctx, st, tau)
        m = {o.name: o.matrix_basis.copy() for o in ctx["movers"]}
        m[ctx["cam"].name] = cam_matrix(c)
        samples.append(m)
    samples = [samples[0], samples[2], samples[1]]           # (early, centre, late)
    ctx["sc"].render.use_motion_blur = True
    ctx["sc"].render.motion_blur_shutter = st.get("shutter", 0.5)
    key_shutter(ctx, samples, ctx["movers"] + [ctx["cam"]])
    after = st["after"]
    car_on = st["car"] is not None
    # the car: shown or not, intact or crushed, its glass from outside or from the driver's seat, its brake lights
    crushed = {o.name for o in ctx["crushed"]}
    intact = {o.name for o in ctx["intact"]}
    for o in C["root"].children_recursive:
        if o.type != "MESH" or o in C["inside"] or o is ctx["crack"]:
            continue
        if o.name in crushed:
            o.hide_render = not (car_on and after)
        elif o.name in intact:
            o.hide_render = not car_on or after
        else:
            o.hide_render = not car_on
    ctx["crack"].hide_render = not (car_on and after)
    FSET.set_glass_view(C, st.get("glass") == "pov" and car_on)
    TSET.set_brakes(C, bool(st.get("brakes")) and car_on)
    if ctx["flap_r"] is not None:
        ctx["flap_r"].hide_render = after
    # the blinker
    for mt in ctx["lit"].values():
        TSET._set_values(mt, blink=1.0 if st["blink"] else 0.0)
    # drawn on the road
    for d in ctx["tracks"].values():
        TSET.set_track(d, None)
    tr = st.get("tracks")
    if tr:
        TSET.set_track({k: ctx["tracks"][tr["path"]][k] for k in tr["which"]}, tr["reveal"], tr["start"])
    ctx["offtrack"].hide_render = not st.get("offtrack")
    if st.get("offtrack"):
        TSET._set_values(ctx["offtrack"].data.materials[0], reveal=1e9, start=-1e9, opacity=1.0)
    gap = st.get("gap")
    fl = TS.path(st["path"])
    i = TS.s_index(fl, st["s"])
    for kind, o in ctx["gaps"].items():
        if gap and gap["kind"] == kind:
            car = st["car"]
            TSET.set_gap(o, fl, i, gap["opacity"], car=(car["x"], car["y"], car["h"]) if car else None)
        else:
            o.hide_render = True
    ctx["hit_point"] = _pair_centre(r) if after else None
    flap = push_flap(ctx, st)
    return {"after": after, "car": car_on, "flap_deg": flap}


# degrees about the hanger, the smallest first and forward (toward the tyre, at most 16) before back: the car's nose meets the flap's
# lower outer corner and a forward swing grows with it a degree or so a frame (1-12 before the hit); the old back-first search
# had to jump 36 degrees in one frame to lift the flap over the bumper (a visible snap in J1's slow replay)
FLAP_SWINGS = sorted(range(-60, 17), key=lambda a: (abs(a), a < 0))


def push_flap(ctx, st) -> float:
    """A rubber flap gives way. In the last frames before the hit (F3, J1) the car's nose reaches the trailer's right mud flap: the flap
    swings about its hanger by the smallest angle that clears every car part it would cross (a degree at a time, forward first, short
    of the tyre). Elsewhere it hangs straight. Returns the angle in degrees."""
    fl = ctx["flap_r"]
    if fl is None:
        return 0.0
    fl.matrix_basis = ctx["flap_rest"]
    if fl.hide_render or st["car"] is None or st["after"]:
        return 0.0
    ctx["sc"].frame_set(KEY_FRAME)                         # the centre of the shutter, as the clip check sees it
    bpy.context.view_layer.update()
    C = ctx["car"]
    car = [o for o in C["root"].children_recursive
           if o.type == "MESH" and not o.hide_render and o.get("part") not in SKIP and len(o.data.polygons)]
    if not car:
        return 0.0
    # the same test as clip_check's (boxes first, then the meshes), against every car part: the old pick of parts near the hinge
    # left the bumper out, so a swing could clear the headlamp and still cross the bumper below the flap's corner
    boxes = {o.name: _aabb(o) for o in car}
    h = ctx["flap_hinge"]
    T, Ti = Matrix.Translation(h), Matrix.Translation(-h)
    for deg in FLAP_SWINGS:
        fl.matrix_basis = ctx["flap_rest"] @ T @ Matrix.Rotation(math.radians(deg), 4, "X") @ Ti
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        boxes[fl.name] = _aabb(fl)
        if not _overlaps([(fl, o) for o in car], boxes, dg):
            return float(deg)
    return float(deg)


# ---------------------------------------------------------------- projection, boxes, visibility, clipping

px = RW.px
proj = RW.proj
union_box = RW.union_box
_is_point = RW._is_point
_bvh = RW._bvh
_aabb = RW._aabb


def subject_box(ctx, keys) -> list[float]:
    G_ = ctx["groups"]
    return union_box(ctx, [o for k in keys if k in G_ for o in G_[k]])


def points_box(ctx, P) -> list[float]:
    """World points' box in the picture, [x0, x1, y0, y1] in 0..1 (vectorised world_to_camera_view); a point behind the camera:
    the part runs out of the picture."""
    sc, cam = ctx["sc"], ctx["cam"]
    vf = cam.data.view_frame(scene=sc)
    d = -vf[0].z
    x0, x1, y0, y1 = vf[2].x, vf[1].x, vf[1].y, vf[0].y
    M = np.array(cam.matrix_world.normalized().inverted())
    P = np.asarray(P, float).reshape(-1, 3)
    c = P @ M[:3, :3].T + M[:3, 3]
    z = -c[:, 2]
    if not len(c) or np.any(z <= 1e-6):
        return [-1.0, 2.0, -1.0, 2.0]
    u = (c[:, 0] * d / z - x0) / (x1 - x0)
    w = (c[:, 1] * d / z - y0) / (y1 - y0)
    return [round(float(u.min()), 4), round(float(u.max()), 4), round(float(w.min()), 4), round(float(w.max()), 4)]


def vert_box(ctx, objs) -> list[float]:
    """A part's box in the picture from its evaluated vertices (its true outline's bounds)."""
    dg = bpy.context.evaluated_depsgraph_get()
    P = []
    for o in objs:
        if o.hide_render or o.type != "MESH":
            continue
        me = o.evaluated_get(dg).data
        n = len(me.vertices)
        if not n:
            continue
        co = np.empty(3 * n, np.float64)
        me.vertices.foreach_get("co", co)
        mw = np.array(o.matrix_world)
        P.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])
    return points_box(ctx, np.concatenate(P)) if P else [0.0, 0.0, 0.0, 0.0]


def visible_share(ctx, objs, n: int = 160) -> float:
    """The share of points spread over these meshes (those in the picture) that no other visible solid hides."""
    dg = bpy.context.evaluated_depsgraph_get()
    cam, sc = ctx["cam"], ctx["sc"]
    o = cam.matrix_world.translation.copy()
    own = {x.name for x in objs}
    own_parts = {x.get("part") for x in objs}
    touching = {q for pair in ALLOWED if pair & own_parts for q in pair} - own_parts
    occl = [x for x in ctx["all"] if not x.hide_render and x.get("part") not in ("graphic", "tree", "crack")
            and x.name not in own and x.get("part") not in touching and len(x.data.polygons)
            and not (x.get("part") == "glass" and len(x.data.materials) and x.data.materials[0] is ctx["car"]["glass_pov"])]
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
        co = co.reshape(-1, 3)[np.sort(np.random.default_rng(len(x.name)).choice(nv, min(nv, n), replace=False))]
        mw = np.array(x.matrix_world)
        pts += [Vector(q) for q in co @ mw[:3, :3].T + mw[:3, 3]]
    vis = []
    for p in pts:
        q = world_to_camera_view(sc, cam, p)
        if q.z > 0 and 0.0 <= q.x <= 1.0 and 0.0 <= q.y <= 1.0:
            vis.append(p)
    if not vis:
        return 0.0
    if not occl:
        return 1.0
    P = np.array([tuple(p) for p in vis])
    D = P - np.array(tuple(o))
    Ls = np.linalg.norm(D, axis=1)
    D = D / Ls[:, None]
    cand = RW._seg_boxes(tuple(o), D, Ls, np.array([boxes[x.name][0] for x in occl]).reshape(-1, 3),
                         np.array([boxes[x.name][1] for x in occl]).reshape(-1, 3))
    trees = {}
    seen = 0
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


def _units(r) -> dict:
    """Each rig mesh's unit: "tractor", "trailer" or its wheel end's name (an end's meshes ride its root)."""
    out = {}
    for name, e in r["ends"].items():
        for o in e["root"].children_recursive:
            if o.type == "MESH":
                out[o.name] = name
    for unit in ("tractor", "trailer"):
        for o in r[unit]["root"].children_recursive:
            if o.type == "MESH" and o.name not in out:
                out[o.name] = unit
    return out


def _end_unit(name: str) -> str:
    return "trailer" if name.startswith("trailer") else "tractor"


def _rig_pairs(r, objs) -> list:
    """The rig's own pairs worth checking: the tractor against the trailer, and each wheel end against its own unit's body."""
    unit = _units(r)
    objs = [o for o in objs if o.name in unit]
    out = []
    for a_i, a in enumerate(objs):
        ua = unit[a.name]
        for b in objs[a_i + 1:]:
            ub = unit[b.name]
            if ua == ub:
                continue
            pair = {ua, ub}
            if pair == {"tractor", "trailer"}:
                out.append((a, b))
            elif ua in r["ends"] and ub == _end_unit(ua):
                out.append((a, b))
            elif ub in r["ends"] and ua == _end_unit(ub):
                out.append((a, b))
    return out


def _overlaps(pairs, boxes, dg) -> list:
    bad = []
    for a, b in pairs:
        (la, ha), (lb, hb) = boxes[a.name], boxes[b.name]
        if np.any(ha < lb - 1e-4) or np.any(hb < la - 1e-4):
            continue
        if _bvh(a, dg).overlap(_bvh(b, dg)):
            bad.append(frozenset((a.name, b.name)))
    return bad


def rest_pairs(pairs) -> set:
    """The rig's own pairs that touch with it standing straight at rest (by design: the fifth wheel under the trailer's coupler, the
    arms on their hangers, the axles in their arms...), left out of the per-frame check."""
    dg = bpy.context.evaluated_depsgraph_get()
    boxes = {o.name: _aabb(o) for p in pairs for o in p}
    return set(_overlaps(pairs, boxes, dg))


def clip_check(ctx, st) -> list[str]:
    """Pairs of visible meshes whose surfaces cross where they must not: the car against the rig and the street, the rig against
    the street (tyres may stand on the ground), the tractor against the trailer and each wheel end against its own unit (pairs
    touching at rest left out). ALLOWED pairs touch by design."""
    dg = bpy.context.evaluated_depsgraph_get()
    r, C = ctx["rig"], ctx["car"]
    vis = [o for o in ctx["all"] if not o.hide_render and o.get("part") not in SKIP and len(o.data.polygons)]
    car_names = {o.name for o in C["root"].children_recursive}
    rig_names = {o.name for o in r["root"].children_recursive}
    car = [o for o in vis if o.name in car_names]
    rig = [o for o in vis if o.name in rig_names]
    world = [o for o in vis if o.name not in car_names and o.name not in rig_names]
    boxes = {o.name: _aabb(o) for o in vis}

    def near(objs, others):
        if not objs:
            return []
        lo = np.min([boxes[o.name][0] for o in objs], axis=0) - 0.05
        hi = np.max([boxes[o.name][1] for o in objs], axis=0) + 0.05
        return [b for b in others if not (np.any(boxes[b.name][1] < lo) or np.any(boxes[b.name][0] > hi))]
    pairs = []
    for a in car:
        for b in near([a], rig + world):
            if frozenset((a.get("part"), b.get("part"))) not in ALLOWED:
                pairs.append((a, b))
    for a in rig:
        for b in near([a], world):
            if frozenset((a.get("part"), b.get("part"))) not in ALLOWED:
                pairs.append((a, b))
    bad = _overlaps(pairs, boxes, dg)
    shown = {o.name for o in rig}
    own_pairs = [p for p in ctx["own_pairs"] if p[0].name in shown and p[1].name in shown]
    own = [p for p in _overlaps(own_pairs, boxes, dg) if p not in ctx["rest"]]
    return sorted(" x ".join(sorted(p)) for p in set(bad) | set(own))


def static_clips(ctx) -> list[str]:
    """Once: the parts this film adds (the door's sign, the blinking lamps split off, the crack, the crushed copies) against their
    own vehicle, and the rig's pairs that touch at rest (left out of the per-frame check: listed so they can be looked at)."""
    dg = bpy.context.evaluated_depsgraph_get()
    r, C = ctx["rig"], ctx["car"]
    trailer = [o for o in r["trailer"]["root"].children_recursive if o.type == "MESH" and o.get("part") not in SKIP]
    tractor = [o for o in r["tractor"]["root"].children_recursive if o.type == "MESH" and o.get("part") not in SKIP]
    added = list(ctx["sign"]) + [o for o in trailer + tractor if o.name.endswith("R blink")]
    out = []
    for a in added:
        own = trailer if a in trailer else tractor
        la, ha = _aabb(a)
        for b in own:
            if a is b or b in added or not len(b.data.polygons):
                continue
            lb, hb = _aabb(b)
            if np.any(ha < lb - 1e-4) or np.any(hb < la - 1e-4):
                continue
            if _bvh(a, dg).overlap(_bvh(b, dg)):
                out.append(f"{a.name} x {b.name}")
    return {"added": out, "rest_pairs": sorted(" x ".join(sorted(p)) for p in ctx["rest"])}


# ---------------------------------------------------------------- the light

def _sun_dir(yaw_deg: float) -> tuple[Vector, float]:
    d = Vector((SUN_FROM[0], SUN_FROM[1], 0.0)).normalized()
    d = Matrix.Rotation(math.radians(yaw_deg), 3, "Z") @ d
    el = math.radians(SUN_ELEV)
    return Vector((d.x * math.cos(el), d.y * math.cos(el), math.sin(el))), math.atan2(d.y, -d.x)


def light(ctx, st) -> dict:
    """The shot's exposure (stops over the film's), the sun cheated round for a close-up (its sky turned with it) and, where a shot
    asks, a soft fill from beside the lens (a bounce board)."""
    L = st.get("light") or {}
    sc = ctx["sc"]
    sc.view_settings.exposure = ctx["ev0"] + L.get("ev", 0.0)
    yaw = L.get("sun_yaw", 0.0)
    to_sun, want = _sun_dir(yaw)
    _, want0 = _sun_dir(0.0)
    ctx["sun"].rotation_quaternion = (-to_sun).to_track_quat("-Z", "Y")
    ctx["env_map"].inputs["Rotation"].default_value = (0.0, 0.0, ctx["env_rot0"] + want0 - want)
    f = ctx["fill"]
    fill = L.get("fill")
    if fill:
        power, side, up = (list(fill) + [0.35, 0.25])[:3]
        c = st["cam"]
        loc, tgt = Vector(c["loc"]), Vector(c["target"])
        fwd = (tgt - loc).normalized()
        right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
        f.location = loc + right * side + Vector((0.0, 0.0, up)) - fwd * 0.2
        f.rotation_quaternion = (tgt - f.location).to_track_quat("-Z", "Y")
        f.data.energy = float(power)
    else:
        f.data.energy = 0.0
    return {"ev": round(sc.view_settings.exposure, 3), "sun_yaw": yaw, "fill": fill}


# ---------------------------------------------------------------- one frame

CLUTTER = ("tree", "pole", "signal", "building", "hydrant", None)      # (None: the trees' instanced meshes carry no part)
SEE_THROUGH = ("glass", "graphic", "crack")


def clutter_hidden(ctx, objs, n: int = 72) -> float:
    """The share of points spread over these meshes (those in the picture) that the street's furniture hides from the camera:
    a tree, a pole, a building (the vehicles hiding each other are the story, not clutter). Rays pass through glass, the drawn
    graphics and whatever this frame hides from the render."""
    dg = bpy.context.evaluated_depsgraph_get()
    cam, sc = ctx["cam"], ctx["sc"]
    o = cam.matrix_world.translation.copy()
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
        k = max(1, n // max(1, len(objs)))
        co = co.reshape(-1, 3)[np.sort(np.random.default_rng(len(x.name)).choice(nv, min(nv, k), replace=False))]
        mw = np.array(x.matrix_world)
        pts += [Vector(q) for q in co @ mw[:3, :3].T + mw[:3, 3]]
    vis = [p for p in pts if (lambda q: q.z > 0 and 0.0 <= q.x <= 1.0 and 0.0 <= q.y <= 1.0)(world_to_camera_view(sc, cam, p))]
    if not vis:
        return 0.0
    hidden = 0
    for p in vis:
        start, d = o.copy(), (p - o)
        L = d.length
        d.normalize()
        left = L - 0.02
        for _ in range(6):
            hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, start, d, distance=left)
            if not hit:
                break
            part = ob.get("part") if ob is not None else None
            if part in SEE_THROUGH or ob.hide_render:            # (scene.ray_cast still meets objects hidden from the render)
                step = (loc - start).length + 0.003
                start, left = start + d * step, left - step
                if left <= 0:
                    break
                continue
            if part in CLUTTER:
                hidden += 1
            break
    return round(hidden / len(vis), 3)


def place(ctx, st) -> dict:
    sc = ctx["sc"]
    extra = place_scene(ctx, st)
    lit = light(ctx, st)
    lens = apply_cam(ctx, st["cam"])
    sc.frame_set(KEY_FRAME)
    bpy.context.view_layer.update()
    pts3 = tl.points(st, ctx)
    out = {"scen": st.get("scen"), "segment": st.get("segment"), "fstop": lens["fstop"], "after": extra["after"],
           "flap_deg": extra.get("flap_deg", 0.0),
           "subject_box": [round(v, 4) for v in subject_box(ctx, st.get("subject") or ["rig"])],
           "points": {k: proj(ctx, list(v)) for k, v in pts3.items() if v is not None},
           "t": st.get("t"), "u": st.get("u"), "card": st.get("card"), "tau": st.get("tau"), "s": st.get("s"), "light": lit,
           "cam": {"loc": [round(x, 4) for x in st["cam"]["loc"]], "target": [round(x, 4) for x in st["cam"]["target"]],
                   "lens": round(st["cam"]["lens"], 3), "roll": round(st["cam"].get("roll", 0.0), 3)}}
    keys = st.get("subject") or ["rig"]
    out["subject_clutter"] = clutter_hidden(ctx, [o for k in keys for o in ctx["groups"].get(k, []) if not o.hide_render])
    if st.get("part"):
        out["part"] = st["part"]["name"]
        objs = [o for key in st["part"].get("groups", []) for o in ctx["groups"].get(key, []) if not o.hide_render]
        out["part_box"] = vert_box(ctx, objs) if objs else [0.0, 0.0, 0.0, 0.0]
        out["part_visible"] = round(visible_share(ctx, objs), 3) if objs else 0.0
    return out


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples, trees=not a.no_trees)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
    if a.clip_check:
        print("TURN_STATIC_CLIPS " + json.dumps(static_clips(ctx)), flush=True)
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
            print("TURN_CLIP " + json.dumps({"frame": f, "segment": st.get("segment"), "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st.get("segment"), "parts": [info]})
            print("TURN_TELEMETRY " + json.dumps({"frame": f, "segment": st.get("segment"), "part_box": info.get("part_box"),
                                                  "subject_box": info["subject_box"], "part_visible": info.get("part_visible")}),
                  flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st.get("segment"), "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("TURN_FILM_FRAME " + json.dumps(rec, default=str), flush=True)
    (a.out / f"turn-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1, default=str))


if __name__ == "__main__":
    main()
