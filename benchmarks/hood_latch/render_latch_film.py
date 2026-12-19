"""EP.70 why your hood has two latches: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920, with benchmarks/realism (EP.70+:
micro-wear and bevels, the rim lamp, depth of field on the hero, motion blur, the slow drift, the grade).

Three sets (latch_set.py): the blue car on the interstate (outside, or from the driver's seat), the latch in the studio (cut away),
the hood release by the driver's knee. No text in the scene. Nothing passes through anything: the hood stands 3.5 mm inside the body's
cut and stops short of the wipers, the striker's bar keeps to the throat, the fork turns with the bar's centre on its notch's axis,
the pawl swings clear before the fork turns, the hook stops the bar 0.5 mm under its lip (latch_geom; clip_check() measures every
frame in 3D). Each frame's record carries the projected boxes of the subject and of the part its line explains, how much of that
part shows (part_visible: rays from the camera), and the overlay's points (the hook's lip).

  blender -b -P benchmarks/hood_latch/render_latch_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only] [--clip-check] [--no-trees]"""
from __future__ import annotations

import argparse
import dataclasses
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
from benchmarks import hook_gate  # noqa: E402
from benchmarks.brake_vanes import vane_set as VS  # noqa: E402
from benchmarks.hood_latch import latch_geom as L  # noqa: E402
from benchmarks.hood_latch import latch_set as LS  # noqa: E402
from benchmarks.hood_latch import latch_timeline as tl  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.mud_flaps import flap_set as FSET  # noqa: E402
from benchmarks.realism import look as RL  # noqa: E402
from benchmarks.realism import params as RP  # noqa: E402
from benchmarks.wheel_off import wheel_set as WS  # noqa: E402
from benchmarks.wheel_off import wheel_world as WW  # noqa: E402

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM, SUN_ELEV = (-0.62, 0.78), 16.0          # a low sun ahead and to the left of the car: its nose and the hood catch it
LOOK = dataclasses.replace(RP.FAST, world_seen=1.0)   # (the sky is the road's backdrop: seen at its own strength)
NOT_PARTS = (None, "graphic")
WORLD_PARTS = ("road", "line", "verge", "fence", "pole", "tree", "hill", "lot")
TYRE_R = 0.31
ALLOWED = {frozenset(p) for p in (
    ("car_in", "car"), ("car_in", "glass"), ("glass", "car"), ("car_wheel", "car"), ("striker", "hood"), ("cable", "pawl"),
    ("striker", "hoodpiece"), ("apron", "car"), ("firewall", "car"), ("support", "car"), ("lampback", "car"), ("splash", "car"),
    ("splash", "apron"), ("splash", "firewall"), ("apron", "firewall"), ("radiator", "support"), ("radiator", "shroud"),
    ("radiator", "hose"), ("engine", "hose"), ("reservoir", "hose"), ("airbox", "engine"), ("cap", "radiator"), ("shroud", "support"),
    ("lampback", "support"), ("apron", "support"), ("battery", "apron"))}
POV_FILL_W = 90.0
DYNAMIC = ("hood", "striker", "fork", "pawl", "hook", "cable", "handle", "hoodpiece")
LIGHT = {"road": ({}, 1.0, 5.5), "studio": ({"stu_key": 30.0, "stu_fill": 6.0, "stu_back": 14.0}, 0.03, 0.0),
         "handle": ({"hnd_key": 26.0, "hnd_fill": 5.0}, 0.03, 0.0)}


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
    for f in ("render_latch_film.py", "latch_set.py", "latch_geom.py", "latch_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("radiator_cap/cap_set.py", "mud_flaps/flap_set.py", "doorhandle/door_real.py", "wheel_off/wheel_world.py",
              "realism/look.py", "realism/params.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


def _mesh(objs):
    return [o for o in objs if o.type in ("MESH", "CURVE")]


def _tree(root):
    return _mesh([root] + list(root.children_recursive))


def _lamp(name, size, colour=(1.0, 0.96, 0.92)):
    d = bpy.data.lights.new(name, "AREA")
    d.shape, d.size, d.color, d.energy = "DISK", size, colour, 0.0
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    o.visible_camera = False
    return o


def _aim(o, loc, target):
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def build(source, samples: int = 16, fx: bool = True, trees: bool = True):
    t0 = time.time()
    C = LS.car(source)                                             # (opens the car's file: first)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.transparent_max_bounces = 16
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    M = LS.materials(C)
    H = LS.hood(C, M)
    B = LS.bay(M)
    car_latch = VS.empty("Car latch")
    car_latch.location = L.LATCH_CAR
    bpy.context.view_layer.update()
    XL = LS.latch(M, car_latch, studio=False)
    bay = [o for k, v in B.items() if isinstance(v, list) for o in v] + [B["neck"], B["cap"]] + list(B["cap_ears"])
    bay = list(dict.fromkeys(bay))
    LS.adopt([H["hinge"], car_latch] + [o for o in bay if o.parent is None], C["root"])
    air = FSET.air_obj(C["root"])
    # the studio
    sroot = VS.empty("Latch studio")
    sroot.location = LS.STUDIO
    bpy.context.view_layer.update()
    X = LS.latch(M, sroot, studio=True)
    sgrp = VS.empty("Studio striker", parent=sroot)
    sgrp.location = (0.0, 0.0, L.BAR_V0)
    st_objs = LS.striker(M, sgrp, True)
    hp = LS.studio_hood(M, sgrp)
    Hn = LS.release_handle(M)
    me = bpy.data.meshes.new("Studio backdrop card")
    me.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(M["backdrop"])
    card = bpy.data.objects.new("Studio backdrop card", me)
    bpy.context.collection.objects.link(card)
    card["part"] = "graphic"
    lamps = {}
    s = LS.STUDIO
    for nm, off, size, col in (("stu_key", (-0.22, 0.30, 0.30), 0.30, (1.0, 0.96, 0.92)), ("stu_fill", (0.35, 0.25, -0.05), 0.5, (1.0, 1.0, 1.0)),
                               ("stu_back", (0.10, -0.25, 0.30), 0.25, (0.85, 0.9, 1.0))):
        lamps[nm] = _lamp(nm, size, col)
        _aim(lamps[nm], s + Vector(off), s + Vector((0.01, 0.0, 0.0)))
    h = LS.HANDLE_AT
    for nm, off, size in (("hnd_key", (-0.25, 0.35, 0.25), 0.35), ("hnd_fill", (0.35, 0.30, -0.10), 0.5)):
        lamps[nm] = _lamp(nm, size)
        _aim(lamps[nm], h + Vector(off), h)
    # the driver's view of the flown hood: the paint pressed on the glass gets only the light round its edges; a soft fill from
    # the cab (the dash's bounce) shows it, only while the hood is up (A2)
    lamps["pov_fill"] = _lamp("pov_fill", 0.7, (1.0, 0.97, 0.93))
    _aim(lamps["pov_fill"], Vector((-0.30, 0.15, 1.15)), Vector((-0.25, 0.80, 1.10)))
    bpy.context.view_layer.update()
    LS.adopt([lamps["pov_fill"]], C["root"])
    lit = bpy.data.collections.new("pov_fill receivers")                # (light linking: it lights the hood's skin, not the cab)
    lit.objects.link(H["skin"])
    lamps["pov_fill"].light_linking.receiver_collection = lit
    # the world
    W = WW.build(with_trees=trees)
    wd = WS.world(sc, Vector((SUN_FROM[0], SUN_FROM[1], 0.0)), sun_elev_deg=SUN_ELEV, strength=1.0, sun_strength=5.5)
    for o in [C["root"]] + [w["node"] for w in C["wheels"].values()]:
        o.rotation_mode = "QUATERNION"
    ctx = {"sc": sc, "cam": cam, "M": M, "C": C, "H": H, "B": B, "XL": XL, "X": X, "sgrp": sgrp, "Hn": Hn, "card": card, "lamps": lamps,
           "W": W, "sun": wd["sun"], "bg": sc.world.node_tree.nodes["Background"], "air": air, "fx": fx}
    car_objs = _tree(C["root"])
    studio_objs = _tree(sroot)
    handle_objs = _tree(Hn["root"])
    ctx["objs"] = {"road": car_objs, "studio": studio_objs + [card], "handle": handle_objs + [card]}
    ctx["all"] = [o for v in ctx["objs"].values() for o in v]
    ctx["studio_only"] = studio_objs + handle_objs + [card]
    ctx["groups"] = {}
    # the realism (EP.70+): wear and bevels on the hardware, the rim lamp, colour, the grade, motion blur
    hard = [o for o in car_objs if o.get("part") not in ("car", "glass", "car_in", "car_wheel")] + studio_objs + handle_objs
    ctx["realism"] = RL.upgrade(sc, cam, hard, LOOK, world="keep")
    ctx["build_s"] = round(time.time() - t0, 1)
    print("LATCH_BUILD " + json.dumps({"seconds": ctx["build_s"], "objects": len(bpy.data.objects), "realism": ctx["realism"].report
                                        if hasattr(ctx["realism"], "report") else None}, default=str)[:2000], flush=True)
    return ctx


# ---------------------------------------------------------------- frames of reference

def to_world(ctx, mode: str, p) -> Vector:
    if mode == "c":
        return ctx["C"]["root"].matrix_world @ Vector(p)
    if mode == "s":
        return LS.STUDIO + Vector(p)
    if mode == "k":
        return LS.HANDLE_AT + Vector(p)
    return Vector(p)


def px(ctx, p: Vector) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], p)
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def points_box(ctx, P) -> list[float]:
    xs, ys = [], []
    for p in P:
        uv = world_to_camera_view(ctx["sc"], ctx["cam"], Vector(tuple(p)))
        if uv.z <= 0:
            continue
        xs.append(uv.x)
        ys.append(1.0 - uv.y)
    if not xs:
        return [0.0, 0.0, 0.0, 0.0]
    return [round(min(xs), 4), round(max(xs), 4), round(min(ys), 4), round(max(ys), 4)]


def _world_verts(objs) -> np.ndarray:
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
    return np.concatenate(P) if P else np.zeros((0, 3))


def union_box(ctx, objs) -> list[float]:
    boxes = []
    for o in objs:
        if o.hide_render or o.type not in ("MESH", "CURVE") or not len(o.data.vertices):
            continue
        bb = [Vector(v) for v in o.bound_box]
        lo = [min(v[i] for v in bb) for i in range(3)]
        hi = [max(v[i] for v in bb) for i in range(3)]
        boxes.append(hook_gate.project_box(ctx["sc"], ctx["cam"], o.matrix_world, lo, hi))
    if not boxes:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)]


def hood_front_pts(ctx) -> list:
    """The hood's front edge, its corners and its middle (the skin, 12 cm deep), where the hood now is."""
    m = ctx["H"]["hinge"].matrix_world
    out = []
    for x in (-0.62, 0.0, 0.62):
        for y in (L.HOOD_Y1 - 0.12, L.HOOD_Y1 - 0.004):
            from benchmarks.radiator_cap import cap_geom as CG
            out.append(m @ (Vector((x, y, CG.hood_skin_z(y))) - Vector(L.HINGE)))
    return out


def lip_point(ctx, st) -> Vector:
    tip = L.rot((L.HOOK_LIP_U - L.HOOK_C[0], L.CATCH_V - L.HOOK_C[1]), st["hook_angle"])
    return LS.STUDIO + Vector((L.HOOK_C[0] + tip[0], 0.5 * sum(L.HOOK_W), L.HOOK_C[1] + tip[1]))


# ---------------------------------------------------------------- the sets, per frame

def _show(objs, on=True):
    for o in objs:
        o.hide_render = not on


def _glow(M, key, v):
    M[key].node_tree.nodes["Glow"].outputs[0].default_value = v


def _quat_x(a):
    return Matrix.Rotation(a, 4, "X").to_quaternion()


def place(ctx, st) -> dict:
    M = ctx["M"]
    s = st["set"]
    energies, world, sun = LIGHT[s]
    for k, lo in ctx["lamps"].items():
        lo.data.energy = energies.get(k, 0.0)
    ctx["bg"].inputs["Strength"].default_value = world
    ctx["sun"].data.energy = sun
    for k, mk in (("fork", "fork"), ("hook", "hook"), ("striker", "striker"), ("handle", "handle"), ("lever", "lever")):
        _glow(M, mk, st["glow"][k])
    for mk in ("hook", "lever"):
        M[mk].node_tree.nodes["Rust"].outputs[0].default_value = st.get("rust", 0.0) or 0.0
    _show(ctx["studio_only"], False)
    groups, pts3 = {}, {}
    C = ctx["C"]
    if s == "road":
        road = st["road_y"]
        C["root"].location = (0.0, road, 0.0)
        C["root"].rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        for w in C["wheels"].values():
            w["node"].rotation_quaternion = _quat_x(-road / TYRE_R)
        ctx["H"]["hinge"].rotation_euler = (math.radians(st["hood"]), 0.0, 0.0)
        FSET.set_glass_view(C, st["view"] == "pov")
        ctx["lamps"]["pov_fill"].data.energy = POV_FILL_W if st["view"] == "pov" and st["hood"] > 20.0 else 0.0
        if st["air"] and ctx["fx"]:
            FSET.set_air(ctx["air"], LS.air_lines(), phase=st["clock"] * tl.V_HWY * 0.25)
        else:
            ctx["air"].hide_render = True
        bpy.context.view_layer.update()
        hood_objs = [o for o in _mesh(ctx["H"]["objs"]) if o.get("part") == "hood"]
        groups = {"hood": hood_objs, "hood_front": [ctx["H"]["skin"]], "striker": _mesh(ctx["H"]["striker"])}
        pts3["hood_edge"] = hood_front_pts(ctx)[3]
    else:
        C["root"].location = (0.0, -9000.0, -500.0)                  # (out of the way: the studio sees none of it)
        ctx["air"].hide_render = True
        ctx["card"].hide_render = False
        if s == "studio":
            X = ctx["X"]
            _show(_tree(X["root"]))
            _show(X["hook_objs"], st["hook"])
            X["fork"].rotation_euler = (0.0, -st["fork"], 0.0)
            X["pawl"].rotation_euler = (0.0, L.PAWL_OUT * st["pawl"], 0.0)
            X["hook"].rotation_euler = (0.0, -st["hook_angle"], 0.0)
            ctx["sgrp"].location = (0.0, 0.0, L.BAR_V0 + st["h"])
            bpy.context.view_layer.update()
            eye = next(o for o in X["pawl_objs"] if o.name.startswith("Release cable eye"))
            a = eye.matrix_world.translation
            b = X["root"].matrix_world @ X["sheath_top"]
            d = a - b
            q = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
            X["wire"].matrix_world = Matrix.Translation(b) @ q @ Matrix.Diagonal((1.0, 1.0, d.length, 1.0)) @ Matrix.Translation((0, 0, 0.5))
            bpy.context.view_layer.update()
            groups = {"fork": _mesh(X["fork_objs"]), "pawl": _mesh(X["pawl_objs"]), "hook": [o for o in _mesh(X["hook_objs"]) if not o.hide_render],
                      "lever": [o for o in _mesh(X["lever_objs"]) if not o.hide_render], "bar": [o for o in _mesh(ctx["sgrp"].children_recursive) if o.get("part") == "striker"],
                      "hoodpiece": [o for o in _mesh(ctx["sgrp"].children_recursive) if o.get("part") == "hoodpiece"],
                      "plates": _mesh(X["plates"]), "cable": [X["wire"], X["sheath"]]}
            if st["hook"]:
                pts3["lip"] = lip_point(ctx, st)
        else:
            Hn = ctx["Hn"]
            _show(_tree(Hn["root"]))
            Hn["hinge"].rotation_euler = (math.radians(35.0) * st["handle"], 0.0, 0.0)
            bpy.context.view_layer.update()
            groups = {"handle": _mesh(Hn["handle"])}
    ctx["groups"] = groups
    cm = st["cam"]
    camd = {"loc": tuple(to_world(ctx, cm["mode"], cm["loc"])), "target": tuple(to_world(ctx, cm["mode"], cm["target"])), "lens": cm["lens"],
            "fstop": 0.0, "roll": cm["roll"]}
    c.apply_cam(ctx["cam"], camd, clip=(0.004, 6000.0) if s == "road" else (0.004, 30.0))
    if s != "road":
        lo, tg = Vector(camd["loc"]), Vector(camd["target"])
        dv = (tg - lo).normalized()
        ctx["card"].matrix_world = Matrix.Translation(tg + dv * 0.5) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.context.view_layer.update()
    subject = [o for k in st["subject"] for o in groups.get(k, [])]
    info = {"set": s, "segment": st["segment"], "t": st["t"], "u": st["u"], "card": st["card"],
            "cam": {"loc": [round(v, 5) for v in cm["loc"]], "target": [round(v, 5) for v in cm["target"]], "lens": round(cm["lens"], 4)},
            "hood": st.get("hood"), "road_y": st.get("road_y"), "h": st.get("h"), "pawl": st.get("pawl"), "fork": st.get("fork"),
            "hook_angle": st.get("hook_angle"), "handle": st.get("handle"), "rust": st.get("rust"), "glow": st["glow"],
            "subject_box": union_box(ctx, subject) if subject else [0.0, 0.0, 0.0, 0.0],
            "points": {k: px(ctx, v) for k, v in pts3.items()}}
    if st["part"]:
        pt = st["part"]
        objs = [o for k in pt["groups"] for o in groups.get(k, []) if not o.hide_render]
        info["part"] = pt["name"]
        if pt["groups"] == ["hood_front"]:
            P = hood_front_pts(ctx)
            info["part_box"] = points_box(ctx, P)
            info["part_visible"] = round(visible_share(ctx, objs, points=P), 3)
        else:
            info["part_box"] = points_box(ctx, _world_verts(objs))
            info["part_visible"] = round(visible_share(ctx, objs), 3)
    return info


def part_meshes(ctx, keys) -> list:
    """(object, None) for every shown mesh of the named groups (the still check's interface)."""
    G_ = ctx["groups"]
    return [(o, None) for k in keys for o in G_.get(k, []) if not o.hide_render]


def hero(ctx, st) -> list:
    """The realism's focus and rim: the shot's subject."""
    return [o for k in st["subject"] for o in ctx["groups"].get(k, []) if not o.hide_render]


def no_blur(ctx, st) -> list:
    """Kept sharp under the motion blur: the studio's pins and the striker's bar (small round parts that would smear in a fast pop)."""
    if st["set"] != "studio":
        return []
    return [o for o in ctx["groups"].get("bar", [])]


# ---------------------------------------------------------------- what hides what

_BVH_CACHE: dict = {}


def _frame_of(ctx, o) -> Matrix:
    """The frame an object's BVH is kept in: the car's own for what rides with the car (so a moving car reuses its trees)."""
    root = ctx["C"]["root"]
    p = o
    while p is not None:
        if p == root:
            return root.matrix_world.inverted()
        p = p.parent
    return Matrix.Identity(4)


def _bvh(ctx, o, dg):
    from mathutils.bvhtree import BVHTree
    me = o.evaluated_get(dg).data
    co = np.empty(3 * len(me.vertices), np.float64)
    me.vertices.foreach_get("co", co)
    mw = np.array(_frame_of(ctx, o) @ o.matrix_world)
    key = hashlib.blake2b(co.tobytes() + np.round(mw, 9).tobytes(), digest_size=16).hexdigest()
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
    if n and (total == total[0]).all():
        polys = loops[start[:, None] + np.arange(total[0])[None, :]].tolist()
    else:
        polys = [loops[a:a + k].tolist() for a, k in zip(start, total)]
    tree = BVHTree.FromPolygons(co.tolist(), polys)
    _BVH_CACHE[o.name] = (key, tree)
    return tree


def _aabb(ctx, o):
    m = _frame_of(ctx, o) @ o.matrix_world
    P = np.array([tuple(m @ Vector(v)) for v in o.bound_box])
    return P.min(0), P.max(0)


def visible_share(ctx, objs, n: int = 160, points=None) -> float:
    """The share of points (spread over these meshes, or the given points) inside the picture that no other solid of the set hides
    from the camera."""
    dg = bpy.context.evaluated_depsgraph_get()
    cam, sc = ctx["cam"], ctx["sc"]
    o = cam.matrix_world.translation.copy()
    own = {x.name for x in objs}
    pts = [Vector(tuple(p)) for p in points] if points is not None else []
    if points is None:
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
    s = next(k for k, v in ctx["objs"].items() if any(not x.hide_render for x in v if x.get("part") not in NOT_PARTS))
    occl = [x for x in ctx["objs"][s] if not x.hide_render and x.type == "MESH" and x.get("part") not in NOT_PARTS + ("glass",)
            and x.name not in own and len(x.data.polygons)]
    seen = 0
    for p in vis:
        hidden = False
        for x in occl:
            inv = (_frame_of(ctx, x)).inverted()
            tree = _bvh(ctx, x, dg)
            fo = _frame_of(ctx, x) @ o
            fp = _frame_of(ctx, x) @ p
            d = fp - fo
            L_ = d.length
            hit = tree.ray_cast(fo, d / L_, L_ - 2e-4)
            if hit[0] is not None:
                hidden = True
                break
            del inv
        seen += not hidden
    return seen / len(vis)


# ---------------------------------------------------------------- no part passes through another

def clip_check(ctx, st=None) -> list[str]:
    """Pairs of shown meshes of different parts whose surfaces cross (BVH overlap), at least one of them a moving part. Parts that
    touch by design are ALLOWED; the road and its world, the air's streaks and the backdrop are not parts of the set."""
    dg = bpy.context.evaluated_depsgraph_get()
    s = st["set"] if st else "road"
    objs = [o for o in ctx["objs"][s] if not o.hide_render and o.type == "MESH" and o.get("part") not in NOT_PARTS
            and len(o.data.polygons)]
    boxes = {o.name: _aabb(ctx, o) for o in objs}
    moving = [o for o in objs if o["part"] in DYNAMIC]
    bad, seen = [], set()
    for a in moving:
        la, ha = boxes[a.name]
        for b_ in objs:
            if a is b_ or a["part"] == b_["part"] or frozenset((a["part"], b_["part"])) in ALLOWED:
                continue
            key = frozenset((a.name, b_.name))
            if key in seen:
                continue
            seen.add(key)
            lb, hb = boxes[b_.name]
            if np.any(ha < lb - 1e-4) or np.any(hb < la - 1e-4):
                continue
            if _bvh(ctx, a, dg).overlap(_bvh(ctx, b_, dg)):
                bad.append(f"{a.name} x {b_.name}")
    return bad


def render_one(ctx, f: int, segs, path: Path | None) -> tuple[dict, dict]:
    """Frame f the film's way (benchmarks/realism: motion blur from f-1/f+1 inside the shot, the drift, focus and rim on the hero)."""
    n = tl.frame_count()
    st = tl.frame_state(f, segs)
    S = ctx["realism"]
    holder = {}

    def pose_at(g):
        sg = st if g == f else tl.frame_state(max(0, min(n - 1, g)), segs)
        holder[g] = place(ctx, sg)
        return holder[g]
    place(ctx, st)
    rec = RL.render_frame(S, pose_at, f, tl.FPS, segment_of=lambda g: tl.frame_state(max(0, min(n - 1, g)), segs)["segment"],
                          hero=hero(ctx, st), path=path, last=n - 1, no_blur=no_blur(ctx, st))
    return holder.get(f) or place(ctx, st), {k: rec.get(k) for k in ("dof", "keyed", "kept_sharp", "blur_from", "render_seconds")}


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples, trees=not a.no_trees)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        if a.telemetry_only:
            info = place(ctx, st)
            if a.clip_check:
                info["clips"] = clip_check(ctx, st)
            out.append({"frame": f, "segment": st["segment"], "parts": [info]})
            print("LATCH_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], "part_box": info.get("part_box"),
                                                   "part_visible": info.get("part_visible"), "subject_box": info["subject_box"],
                                                   "clips": info.get("clips")}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        place(ctx, st)
        info["clips"] = clip_check(ctx, st)                           # (every rendered frame carries its clip check)
        print("LATCH_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"]}), flush=True)
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("LATCH_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"latch-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                             indent=1))


if __name__ == "__main__":
    main()
