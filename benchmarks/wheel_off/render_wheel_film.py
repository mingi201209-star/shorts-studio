"""EP.62 why truck wheels wear little orange arrows: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Each frame: the timeline's state (wheel_timeline.frame_state) names the set ("road": the rig at 60 mph on the interstate through the
farmland, the subject's wheel end on wheel_sim's clock: its nuts working loose, its studs snapping, its pair flying; "yard": the rig
parked in the lot, the orange arrows and the torque wrench; "sec": the joint cut in half in its own dark studio, wheel_section), the
camera and what is drawn over it. On the road the shutter is real: each moving part and the camera are keyed at a quarter of a frame
either side of the frame (the clock's own values there), so the wheels' spin, the road under a tracking camera and the whoosh past a
roadside camera blur as film does (a freeze is sharp; the strobe time-lapse has a short shutter).

Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup), the
overlay's points and, with --clip-check, every pair of parts whose surfaces cross where they must not.

  blender -b -P benchmarks/wheel_off/render_wheel_film.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]
          [--telemetry-only] [--clip-check] [--no-trees]"""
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
from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_geom as g
from benchmarks.wheel_off import wheel_model as wm
from benchmarks.wheel_off import wheel_place as WP
from benchmarks.wheel_off import wheel_section as SX
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_sim as ws
from benchmarks.wheel_off import wheel_timeline as tl
from benchmarks.wheel_off import wheel_world as WW

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM, SUN_ELEV = (-0.95, -0.15), 14.0          # low from the left and a little behind: the rig's left side lit
SUN_COLOUR = (1.0, 0.74, 0.50)
KEY_FRAME = 10                                      # the scene frame every render is keyed round
ALLOWED = {frozenset(p) for p in (
    ("wheel_out", "road"), ("wheel_in", "road"), ("wheel_out", "line"), ("wheel_in", "line"), ("wheel_out", "lot"), ("wheel_in", "lot"),
    ("wheel_out", "verge"), ("wheel_in", "verge"), ("nut", "road"), ("stud", "road"), ("nut", "line"), ("stud", "line"),
    ("nut", "stud"), ("stud", "hub"), ("stud", "drum"), ("stud", "wheel_out"), ("stud", "wheel_in"), ("ind", "nut"),
    ("wheel_in", "wheel_out"), ("wheel_in", "drum"), ("hub", "drum"), ("hub", "wheel_in"), ("hub", "cap"), ("axle", "hub"),
    ("wrench", "nut"), ("sec_stud", "sec_hub"), ("sec_stud", "sec_nut"), ("sec_paint", "sec_disc"), ("sec_paint", "sec_drum"),
    ("sec_nut", "sec_paint"), ("sec_nut", "sec_disc"), ("sec_hub", "sec_drum"), ("sec_rim", "sec_disc"), ("sec_rim", "sec_tyre"),
    ("sec_paint", "sec_hub"))}
TYRES = ("wheel_out", "wheel_in")


def arguments():
    p = argparse.ArgumentParser()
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
    for f in ("render_wheel_film.py", "wheel_set.py", "wheel_geom.py", "wheel_sim.py", "wheel_model.py", "wheel_place.py",
              "wheel_world.py", "wheel_section.py", "wheel_timeline.py", "rig.py"):
        if (HERE / f).exists():
            h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "brake_vanes/vane_set.py", "reentry_shield/film_dress.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- the yard's torque wrench

def build_wrench(M: dict, parent) -> dict:
    """A 3/4-inch drive click torque wrench on the subject's top nut: a deep impact socket over the nut, an extension out past the
    tyre's face, the ratchet head and the long handle (its grip at the far end; no markings). Its frame: x along the stud (out), the
    handle along its own -z; the empty sits on the nut's seat."""
    chrome = VS.coated("Tool chrome", (0.86, 0.86, 0.87), rough=0.10, metal=1.0, flake=False)
    black = R.pbr("Socket black", (0.03, 0.03, 0.032), 0.38, 0.6)
    grip = R.pbr("Wrench grip", (0.02, 0.02, 0.022), 0.75, 0.0)
    root = S.empty("Wrench", parent=parent)
    parts = []
    u_s0, u_s1 = 0.012, 0.085
    parts.append(S.lathe_x("Wrench socket", [(0.0194, u_s0), (0.0258, u_s0), (0.0266, u_s0 + 0.002), (0.0266, u_s1 - 0.014),
                                             (0.0190, u_s1 - 0.004), (0.0190, u_s1), (0.0150, u_s1), (0.0150, u_s0 + 0.024),
                                             (0.0194, u_s0 + 0.020)],
                           [black], "wrench", parent=root, n=64))
    parts.append(S.lathe_x("Wrench extension", [(0.0001, u_s1 - 0.002), (0.0095, u_s1 - 0.002), (0.0095, u_s1 + 0.01),
                                                (0.0085, u_s1 + 0.016), (0.0085, 0.385), (0.0100, 0.392), (0.0100, 0.405),
                                                (0.0001, 0.405)], [chrome], "wrench", parent=root, n=48))
    head_u = 0.405
    parts.append(S.lathe_x("Wrench head", [(0.0001, head_u), (0.026, head_u), (0.028, head_u + 0.004), (0.028, head_u + 0.026),
                                           (0.024, head_u + 0.030), (0.0001, head_u + 0.030)], [chrome], "wrench", parent=root, n=64))
    hv, hf = g.revolve([(0.0001, 0.0), (0.0125, 0.0), (0.0125, 0.42), (0.0001, 0.42)], n=40)
    hv = np.stack([head_u + 0.015 + hv[:, 1], hv[:, 2], -0.02 - hv[:, 0]], 1)      # along -z from the head
    parts.append(S.obj("Wrench handle", (hv, hf), [chrome], "wrench", parent=root, sharp=40.0))
    gv, gf = g.revolve([(0.0001, 0.40), (0.0160, 0.40), (0.0170, 0.41), (0.0170, 0.60), (0.0150, 0.615), (0.0001, 0.615)], n=40)
    gv = np.stack([head_u + 0.015 + gv[:, 1], gv[:, 2], -0.02 - gv[:, 0]], 1)
    parts.append(S.obj("Wrench grip", (gv, gf), [grip], "wrench", parent=root, sharp=40.0))
    return {"root": root, "parts": parts}


def place_wrench(Wr: dict, sub_end: dict, on: float, turn: float) -> None:
    """On the subject's top nut (wheel_place.CROOK_NUT's stud, at the top), its handle level and forward (local -y: the truck's
    front); turned clockwise as seen from outside (tightening: the handle pulled up) by up to 12 degrees as it clicks."""
    for o in Wr["parts"]:
        o.hide_render = on < 0.5
    k = WP.CROOK_NUT
    y, z = g.stud_xy(k)
    Wr["root"].parent = sub_end["spin"]
    Wr["root"].matrix_basis = (Matrix.Translation((sub_end["nut_u"], y, z)) @ Matrix.Rotation(-math.radians(12.0) * turn, 4, "X") @
                               Matrix.Rotation(math.radians(-90.0), 4, "X"))


# ---------------------------------------------------------------- build

def build(samples: int, trees: bool = True) -> dict:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    S.render_setup(sc, samples)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"     # (the shutter's keys: straight between)
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.motion_blur_position = "CENTER"
    t0 = time.time()
    wd = S.world(sc, Vector((SUN_FROM[0], SUN_FROM[1], 0.0)), sun_elev_deg=SUN_ELEV, strength=0.75, sun_strength=6.0)
    wd["sun"].data.color = SUN_COLOUR
    M = S.materials()
    RG.rig_materials(M)
    r = RG.rig(M, indicators=True)
    WP.prepare(r, M)
    W = WW.build(with_trees=trees)
    WW.grade(sc)
    outdoor = [o for o in bpy.data.objects]
    Sx = SX.build(M)
    studio = [Sx["root"]] + Sx["objs"]
    Wr = build_wrench(M, r["ends"][ws.SUBJECT]["spin"])
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    # the studio in a collection of its own (switched per frame); everything else stays where it is
    col = bpy.data.collections.new("Studio")
    sc.collection.children.link(col)
    for o in studio:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    ctx = {"sc": sc, "cam": cam, "M": M, "rig": r, "W": W, "Sx": Sx, "Wr": Wr, "sun": wd["sun"], "studio_col": col,
           "world_strength": sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value,
           "outdoor": [o for o in outdoor if o.type != "LIGHT"] + Wr["parts"], "build_s": round(time.time() - t0, 1)}
    sub = r["ends"][ws.SUBJECT]
    movers = [r["root"]] + [e["spin"] for e in r["ends"].values()] + [sub["root"], sub["outer"]["root"], sub["inner"]["root"]]
    movers += sub["nuts"] + list(r["subject"]["tips"].values())
    for o in movers + [cam]:
        o.rotation_mode = "QUATERNION"
    for e in r["ends"].values():
        for o in [e["spin"]] + [p for w in (e["outer"], e["inner"]) if w for p in [w["root"]]]:
            o.cycles.motion_steps = 3
    ctx["movers"] = movers
    ctx["groups"] = groups(ctx)
    # (only what stands in the scene: the trees' source meshes sit at the world's origin in a collection kept out of it, to be
    # instanced, and the clip check met one there as the rig passed y = 0 in D4)
    ctx["all"] = [o for o in sc.objects if o.type == "MESH"]
    ctx["studio_mesh"] = [o for o in studio if o.type == "MESH"]
    ctx["outdoor_mesh"] = [o for o in ctx["outdoor"] if o.type == "MESH"]
    print("WHEEL_BUILD " + json.dumps({"seconds": ctx["build_s"], "objects": len(bpy.data.objects)}), flush=True)
    return ctx


def _meshes(objs):
    return [o for o in objs if o is not None and o.type == "MESH"]


def groups(ctx) -> dict:
    r, Sx, Wr = ctx["rig"], ctx["Sx"], ctx["Wr"]
    sub = r["ends"][ws.SUBJECT]
    G = {}
    G["pair"] = _meshes(list(sub["outer"]["root"].children_recursive) + list(sub["inner"]["root"].children_recursive))
    G["hub"] = _meshes([sub["hub"], sub["drum"], sub["cap"]] + sub["nuts"] + sub["studs"])
    G["nuts"] = _meshes(sub["nuts"])
    G["nut_top"] = _meshes([sub["nuts"][WP.CROOK_NUT]])
    G["inds"] = _meshes(sub["inds"] + sub["ptrs"])
    G["ind_pair"] = _meshes(sub["inds"][2:4] + sub["ptrs"][2:4] + sub["nuts"][2:4])
    G["wheels"] = _meshes([o for e in r["ends"].values() if e["kind"] == "trailer" for w in (e["outer"], e["inner"]) if w
                           for o in w["root"].children_recursive])
    G["rig"] = _meshes(list(r["root"].children_recursive))
    G["wrench"] = _meshes(Wr["parts"])
    G["wrench_drive"] = _meshes(Wr["parts"][:3])         # the socket on the nut, the extension and the head (the handle runs out of
                                                           # a close shot, as a long wrench does)
    G["sec_nut"] = _meshes([Sx["nut"]])
    G["sec_stud"] = _meshes([Sx["stud"]])
    G["sec_disc"] = _meshes(list(Sx["disc_in_e"].children) + list(Sx["disc_out_e"].children))
    G["sec_drum"] = _meshes([Sx["drum"]])
    G["sec_all"] = _meshes([Sx["hub"], Sx["drum"], Sx["stud"], Sx["nut"]] + G["sec_disc"])
    return G


# ---------------------------------------------------------------- the camera and the shutter

def cam_matrix(c: dict) -> Matrix:
    loc, tgt = Vector(c["loc"]), Vector(c["target"])
    q = (tgt - loc).to_track_quat("-Z", "Y")
    m = q.to_matrix().to_4x4()
    if c.get("roll"):
        m = m @ Matrix.Rotation(math.radians(c["roll"]), 4, "Z")
    m.translation = loc
    return m


def apply_cam(ctx, c: dict, setname: str) -> dict:
    cam = ctx["cam"]
    d = cam.data
    d.sensor_fit, d.sensor_width, d.lens = "AUTO", 36.0, c["lens"]
    d.clip_start, d.clip_end = (0.002, 300.0) if setname == "sec" else (0.05, 20000.0)
    fstop = c.get("fstop", 0.0) or (11.0 if setname == "sec" else 0.0)
    d.dof.use_dof = fstop > 0
    if d.dof.use_dof:
        d.dof.focus_distance = (Vector(c["target"]) - Vector(c["loc"])).length
        d.dof.aperture_fstop = fstop
    return {"fstop": fstop}


def key_shutter(ctx, samples: list, objs: list) -> None:
    """Key each object's loc / rotation / scale at a quarter of a frame either side of KEY_FRAME and on it (samples: the three
    matrix_basis dicts, early, centre, late), linear between, so Cycles' motion blur follows the motion through the shutter."""
    F = KEY_FRAME
    for o in objs:
        o.animation_data_clear()
        prev = None
        for fr, mats in zip((F - 0.25, F, F + 0.25), samples):
            loc, q, scl = mats[o.name].decompose()
            if prev is not None and prev.dot(q) < 0.0:
                q.negate()
            prev = q
            o.location, o.rotation_quaternion, o.scale = loc, q, scl
            o.keyframe_insert("location", frame=fr)
            o.keyframe_insert("rotation_quaternion", frame=fr)
            o.keyframe_insert("scale", frame=fr)


def clear_keys(objs) -> None:
    for o in objs:
        if o.animation_data:
            o.animation_data_clear()


# ---------------------------------------------------------------- one frame per set

def _show_set(ctx, setname: str) -> None:
    sc = ctx["sc"]
    studio = setname == "sec"
    ctx["studio_col"].hide_render = not studio
    for o in ctx["outdoor"]:
        o.hide_render = studio
    ctx["sun"].hide_render = studio
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.025 if studio else ctx["world_strength"]
    sc.compositing_node_group.nodes["Haze amount"].inputs[1].default_value = 0.0 if studio else 0.26


def place_road(ctx, st) -> dict:
    r = ctx["rig"]
    taus = [st["tau_sh"][0], st["tau"], st["tau_sh"][1]]
    cams = [st["cam_sh"][0], st["cam"], st["cam_sh"][1]]
    samples = []
    for tau, c in zip(taus[:1] + taus[2:] + taus[1:2], cams[:1] + cams[2:] + cams[1:2]):    # early, late, then the centre last
        WP.place(r, tau, world_y=tl.V * tau, indicators=False, intact=st["intact"])
        m = {o.name: o.matrix_basis.copy() for o in ctx["movers"]}
        m[ctx["cam"].name] = cam_matrix(c)
        samples.append(m)
    samples = [samples[0], samples[2], samples[1]]
    ctx["sc"].render.use_motion_blur = True
    key_shutter(ctx, samples, ctx["movers"] + [ctx["cam"]])
    ctx["Wr"]["root"].hide_render = True
    for o in ctx["Wr"]["parts"]:
        o.hide_render = True
    return {}


def place_yard(ctx, st) -> dict:
    r = ctx["rig"]
    y = st["yard"]
    clear_keys(ctx["movers"] + [ctx["cam"]])
    ctx["sc"].render.use_motion_blur = False
    ind = y.get("ind", 0.0)
    WP.place(r, -5.0, world_x=tl.YARD[0], world_y=tl.YARD[1], indicators=ind > 0.01, intact=True, roll=0.0,
             ind_scale=_pop(ind), crook=y.get("crook", 0.0))
    place_wrench(ctx["Wr"], r["ends"][ws.SUBJECT], y.get("wrench", 0.0), y.get("wrench_turn", 0.0))
    m = cam_matrix(st["cam"])
    ctx["cam"].location, ctx["cam"].rotation_quaternion = m.translation, m.to_quaternion()
    return {}


def _pop(u: float) -> float:
    """An arrow popping on: it overshoots a little and settles (a back-out ease)."""
    u = min(1.0, max(0.0, u))
    c = 1.70158
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def place_sec(ctx, st) -> dict:
    clear_keys(ctx["movers"] + [ctx["cam"]])
    ctx["sc"].render.use_motion_blur = False
    pts = SX.place(st["sec"], ctx["Sx"])
    m = cam_matrix(st["cam"])
    ctx["cam"].location, ctx["cam"].rotation_quaternion = m.translation, m.to_quaternion()
    return pts


# ---------------------------------------------------------------- projection, points, boxes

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


def rig_points(ctx) -> dict:
    """The overlay's world points on the rig: the subject's ten nuts (their outer faces), its hub, every hub (each wheel end's cap),
    the indicator pairs' pointer tips, the crooked arrow's corners."""
    r = ctx["rig"]
    sub = r["ends"][ws.SUBJECT]
    out = {"nuts": [sub["nuts"][k].matrix_world @ Vector((g.WASHER_T + g.NUT_H, 0.0, 0.0)) for k in range(wm.STUDS)],
           "hub": sub["spin"].matrix_world @ Vector((0.08, 0.0, 0.0)),
           "hubs": [e["spin"].matrix_world @ Vector((0.10, 0.0, 0.0)) for e in r["ends"].values()]}
    tips = []
    for k in range(wm.STUDS):
        if k < len(sub["ptrs"]):
            tips.append(sub["ptrs"][k].matrix_world @ Vector((g.WASHER_T + 0.015, 0.043, 0.0)))
    if tips:
        out["pairs"] = [[tips[2 * j], tips[2 * j + 1]] for j in range(len(tips) // 2)]
        c = WP.CROOK_NUT
        nut_c = sub["nuts"][c].matrix_world @ Vector((g.WASHER_T + g.NUT_H, 0.0, 0.0))
        out["crook_lr"] = [nut_c + (tips[c] - nut_c) * 1.35 + Vector((0, 0, 0.02)), nut_c - (tips[c] - nut_c) * 0.55 - Vector((0, 0, 0.02))]
    out["nut_c"] = sub["nuts"][WP.CROOK_NUT].matrix_world @ Vector((g.WASHER_T + g.NUT_H, 0.0, 0.0))
    return out


def subject_box(ctx, keys) -> list[float]:
    G = ctx["groups"]
    objs = [o for k in keys if k in G for o in G[k]]
    return union_box(ctx, objs)


# ---------------------------------------------------------------- clipping

_BVH_CACHE: dict = {}


def _bvh(o, dg):
    from mathutils.bvhtree import BVHTree
    me = o.evaluated_get(dg).data
    co = np.empty(3 * len(me.vertices), np.float64)
    me.vertices.foreach_get("co", co)
    mw = np.array(o.matrix_world)
    key = hashlib.blake2b(co.tobytes() + mw.tobytes(), digest_size=16).hexdigest()
    hit = _BVH_CACHE.get(o.name)
    if hit and hit[0] == key:
        return hit[1]
    co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    n = len(me.polygons)
    start, total = np.empty(n, np.int64), np.empty(n, np.int64)
    me.polygons.foreach_get("loop_start", start)
    me.polygons.foreach_get("loop_total", total)
    loops = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", loops)
    polys = [loops[a:a + k].tolist() for a, k in zip(start, total)]
    tree = BVHTree.FromPolygons(co.tolist(), polys)
    _BVH_CACHE[o.name] = (key, tree)
    return tree


def _aabb(o):
    bb = np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box])
    return bb.min(0), bb.max(0)


def _seg_box(o, d, L, lo, hi) -> bool:
    """Whether the segment o + d*s (0 <= s <= L) meets the box [lo, hi] (the slab test)."""
    t0, t1 = 0.0, L
    for i in range(3):
        if abs(d[i]) < 1e-12:
            if o[i] < lo[i] or o[i] > hi[i]:
                return False
            continue
        a, b = (lo[i] - o[i]) / d[i], (hi[i] - o[i]) / d[i]
        if a > b:
            a, b = b, a
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return False
    return True


def _seg_boxes(o, D, L, lo, hi) -> np.ndarray:
    """_seg_box for many segments at once (from o along the unit rows of D, lengths L) against many boxes (rows of lo, hi): an
    (M, N) array of whether each segment meets each box."""
    o = np.asarray(o, float)
    t0 = np.zeros((len(D), len(lo)))
    t1 = np.repeat(np.asarray(L, float)[:, None], len(lo), axis=1)
    ok = np.ones_like(t0, dtype=bool)
    for i in range(3):
        di = D[:, i][:, None]
        flat = np.abs(di) < 1e-12
        ok &= ~(flat & ((o[i] < lo[None, :, i]) | (o[i] > hi[None, :, i])))
        safe = np.where(flat, 1.0, di)
        a, b = (lo[None, :, i] - o[i]) / safe, (hi[None, :, i] - o[i]) / safe
        a, b = np.minimum(a, b), np.maximum(a, b)
        t0 = np.where(flat, t0, np.maximum(t0, a))
        t1 = np.where(flat, t1, np.minimum(t1, b))
    return ok & (t0 <= t1)


def visible_share(ctx, objs, n: int = 160, points=None) -> float:
    """The share of points spread over these meshes (those inside the picture) that no other solid hides from the camera (EP.61's
    check): a ray from the camera to each against every other visible solid of the set in view (not the drawn-in-3D graphics, the
    templates or the trees far off). The part may hide its own back."""
    dg = bpy.context.evaluated_depsgraph_get()
    cam, sc = ctx["cam"], ctx["sc"]
    o = cam.matrix_world.translation.copy()
    own = {x.name for x in objs}
    # parts that touch the part by design (ALLOWED: the stud through a nut's bore, the disc under its flange) do not hide it: only
    # what stands between it and the camera does
    own_parts = {x.get("part") for x in objs}
    touching = {q for pair in ALLOWED if pair & own_parts for q in pair} - own_parts
    pool = ctx["studio_mesh"] if not ctx["studio_col"].hide_render else ctx["outdoor_mesh"]
    occl = [x for x in pool if not x.hide_render and x.get("part") not in ("graphic", "template", "tree") and x.name not in own
            and x.get("part") not in touching and len(x.data.polygons)]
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
    vis = []
    for p in pts:
        q = world_to_camera_view(sc, cam, p)
        if q.z > 0 and 0.0 <= q.x <= 1.0 and 0.0 <= q.y <= 1.0:
            vis.append(p)
    if not vis:
        return 0.0
    # every ray against every occluder's box at once (numpy), then the mesh test only where a box is met; each occluder's tree
    # fetched once a call (the same answers as testing box by box, ray by ray: D3 and G1 took a minute a frame that way)
    P = np.array([tuple(p) for p in vis])
    D = P - np.array(tuple(o))
    Ls = np.linalg.norm(D, axis=1)
    D = D / Ls[:, None]
    cand = _seg_boxes(tuple(o), D, Ls, np.array([boxes[x.name][0] for x in occl]).reshape(-1, 3),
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
            hit = trees[x.name].ray_cast(o, d, L - 0.002 * min(1.0, L))
            if hit[0] is not None:
                hidden = True
                break
        seen += not hidden
    return seen / len(vis)


def clip_check(ctx, st) -> list[str]:
    """Pairs of visible meshes of different parts whose surfaces cross, where one can move: on the road the subject's pieces in
    flight (nuts, stud ends, the two wheels) against the rig and the road; in the studio the rebuilt stud and nut against the stack.
    Parts that touch by design are ALLOWED (a tyre on the road, the nut on its stud...)."""
    dg = bpy.context.evaluated_depsgraph_get()
    if st["set"] == "sec":
        moving = _meshes([ctx["Sx"]["stud"], ctx["Sx"]["nut"]] + [p for e in ctx["Sx"]["paint"] for p in e.children])
    elif st["set"] == "road":
        sub = ctx["rig"]["ends"][ws.SUBJECT]
        moving = ctx["groups"]["pair"] + _meshes(sub["nuts"] + list(ctx["rig"]["subject"]["tips"].values()))
    else:
        moving = ctx["groups"]["wrench"]
    moving = [o for o in moving if not o.hide_render and len(o.data.polygons)]
    near = []
    boxes = {}
    for a in moving:
        boxes[a.name] = _aabb(a)
    lo = np.min([b[0] for b in boxes.values()], axis=0) - 0.05 if boxes else None
    hi = np.max([b[1] for b in boxes.values()], axis=0) + 0.05 if boxes else None
    if lo is None:
        return []
    for o in ctx["all"]:
        if o.hide_render or o.type != "MESH" or o.get("part") in (None, "graphic") or not len(o.data.polygons):
            continue
        if o.name in boxes:
            near.append(o)
            continue
        la, ha = _aabb(o)
        if np.any(ha < lo) or np.any(la > hi):
            continue
        boxes[o.name] = (la, ha)
        near.append(o)
    pair_names = {o.name for o in ctx["groups"]["pair"]}
    bad, seen = [], set()
    for a in moving:
        la, ha = boxes[a.name]
        for b in near:
            if a is b or a["part"] == b["part"]:
                continue
            pair_apart = (st["set"] == "road" and (st.get("tau") or 0.0) > 0.0 and not st.get("intact")
                          and a.name in pair_names and b.name in pair_names)     # (the pair's two wheels, once they are free)
            if frozenset((a["part"], b["part"])) in ALLOWED and not pair_apart:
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
    if st["set"] == "road":
        pts3 = place_road(ctx, st)
    elif st["set"] == "yard":
        pts3 = place_yard(ctx, st)
    else:
        pts3 = place_sec(ctx, st)
    lens = apply_cam(ctx, st["cam"], st["set"])
    sc.frame_set(KEY_FRAME)
    bpy.context.view_layer.update()
    if st["set"] != "sec":
        pts3 = {**rig_points(ctx), **pts3}
    out = {"set": st["set"], "segment": st.get("segment"), "fstop": lens["fstop"],
           "subject_box": [round(v, 4) for v in subject_box(ctx, st.get("subject") or ["rig"])],
           "points": {k: proj(ctx, [list(q) for q in v] if isinstance(v, list) and v and not _is_point(v) else list(v))
                      for k, v in pts3.items()},
           "t": st.get("t"), "u": st.get("u"), "card": st.get("card"), "tau": st.get("tau"),
           "cam": {"loc": [round(x, 4) for x in st["cam"]["loc"]], "target": [round(x, 4) for x in st["cam"]["target"]],
                   "lens": round(st["cam"]["lens"], 3), "roll": round(st["cam"]["roll"], 3)}}
    if st.get("part"):
        out["part"] = st["part"]["name"]
        if st["part"].get("box"):
            lo, hi = st["part"]["box"]
            out["part_box"] = [round(v, 4) for v in hook_gate.project_box(sc, ctx["cam"], Matrix.Identity(4), lo, hi)]
            # (the cut joint's regions: points just in front of the cut face, over the box's face toward the camera)
            pts = [Vector((lo[0] + (hi[0] - lo[0]) * a, lo[1] - 0.0003, lo[2] + (hi[2] - lo[2]) * b)) for a in (0.1, 0.3, 0.5, 0.7, 0.9)
                   for b in (0.1, 0.3, 0.5, 0.7, 0.9)]
            out["part_visible"] = round(visible_share(ctx, [], points=pts), 3)
        else:
            objs = [o for key in st["part"].get("groups", []) for o in ctx["groups"].get(key, []) if not o.get("shed")]
            out["part_box"] = [round(v, 4) for v in union_box(ctx, objs)] if objs else [0.0, 0.0, 0.0, 0.0]
            out["part_visible"] = round(visible_share(ctx, objs), 3) if objs else 0.0
    return out


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.samples, trees=not a.no_trees)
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
            print("WHEEL_CLIP " + json.dumps({"frame": f, "segment": st.get("segment"), "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st.get("segment"), "parts": [info]})
            print("WHEEL_TELEMETRY " + json.dumps({"frame": f, "segment": st.get("segment"), "part_box": info.get("part_box"),
                                                   "subject_box": info["subject_box"], "fstop": info["fstop"], "part_visible": info.get("part_visible")}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st.get("segment"), "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("WHEEL_FILM_FRAME " + json.dumps(rec, default=str), flush=True)
    (a.out / f"wheel-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                             indent=1, default=str))


if __name__ == "__main__":
    main()
