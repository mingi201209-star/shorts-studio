"""EP.63 why a quarter cup of water can kill an engine: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Each frame: the timeline's state (hydro_timeline.frame_state) names the set ("road": the cherry sedan on the flooded road on one of
hydro_sim's runs (fast into the water, wading, parked), the water's surface and the thrown water on its clock; "sec": EP.61's engine
cut in half in its own dark studio with the intake's runner, the water, the air's dots and the rod that bends; "straw": the drinking
straw in its press, same studio), the camera and what is drawn over it. On the road the shutter is real for the car and the camera
(keyed a quarter of a frame either side on the run's own clock); the water's surface and the thrown water are posed at the frame's
middle (the shots that show them run in slow motion).

Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup), the
overlay's points and, with --clip-check, every pair of parts whose surfaces cross where they must not.

  blender -b -P benchmarks/hydrolock/render_hydro_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only] [--clip-check] [--no-trees]"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate
from benchmarks.hydrolock import hydro_geom as g
from benchmarks.hydrolock import hydro_set as HS
from benchmarks.hydrolock import hydro_sim as hs
from benchmarks.hydrolock import hydro_timeline as tl
from benchmarks.hydrolock import hydro_world as HW
from benchmarks.wheel_off import wheel_set as WS
from benchmarks.wheel_off.render_wheel_film import _aabb, _bvh, _seg_boxes, cam_matrix, clear_keys, key_shutter

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM, SUN_ELEV = (-0.75, 0.45), 14.0          # low, from ahead on the left: the car's left side and the thrown water lit
KEY_FRAME = 10
# parts that touch by design: the car stands on the road and in the water, the water covers the road and the verges; the straw
# between the press's plates; the engine's parts as EP.61 built them (each in its own clearance) and the runner on the head's port
ALLOWED = {frozenset(p) for p in (
    ("car", "water"), ("car", "road"), ("car", "verge"), ("water", "road"), ("water", "verge"), ("water", "line"),
    ("intake", "water"), ("snorkel", "water"), ("straw", "press"), ("runner", "sec_head"))}
NOT_PARTS = (None, "fluid", "air", "spray", "graphic", "backdrop", "tree")
SPRAY_PCT = 5.0                                    # the thrown water's box leaves out this share (%) of its points on each side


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
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_hydro_film.py", "hydro_set.py", "hydro_geom.py", "hydro_sim.py", "hydro_world.py", "hydro_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "brake_vanes/vane_set.py", "radiator_cap/cap_set.py", "radiator_cap/cap_geom.py",
              "wheel_off/wheel_set.py", "wheel_off/wheel_world.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- build

def build(source: Path, samples: int, trees: bool = True) -> dict:
    t0 = time.time()
    C, M = HS.load(source)                                 # (opens the car's file: first)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.motion_blur_position = "CENTER"
    wd = WS.world(sc, Vector((SUN_FROM[0], SUN_FROM[1], 0.0)), sun_elev_deg=SUN_ELEV, strength=0.8, sun_strength=5.5)
    W = HW.build(M["flood"], with_trees=trees)
    HW.grade(sc)
    Sp = HS.spray_objects(M)
    outdoor = [o for o in bpy.data.objects if o.type != "LIGHT"]
    X = HS.studio(M)
    studio = list(X["studio_objs"]) + list(X["lamps"].values())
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
    movers = [C["root"]] + [w["node"] for w in C["wheels"].values()]
    for o in movers:
        o.rotation_mode = "QUATERNION"
    wo = W["water"]
    nv = len(wo.data.vertices)
    co = np.empty(nv * 3, np.float32)
    wo.data.vertices.foreach_get("co", co)
    ctx = {"sc": sc, "cam": cam, "C": C, "M": M, "W": W, "X": X, "Sp": Sp, "sun": wd["sun"], "studio_col": col, "movers": movers,
           "water_co": co.reshape(-1, 3), "world_strength": sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value,
           "outdoor": [o for o in outdoor if o.name in bpy.data.objects], "build_s": round(time.time() - t0, 1)}
    ctx["groups"] = groups(ctx)
    ctx["all"] = [o for o in sc.objects if o.type == "MESH"]
    ctx["studio_mesh"] = [o for o in X["studio_objs"] if o.type == "MESH"]
    ctx["outdoor_mesh"] = [o for o in ctx["outdoor"] if o.type == "MESH" and o.name in sc.objects]
    print("HYDRO_BUILD " + json.dumps({"seconds": ctx["build_s"], "objects": len(bpy.data.objects)}), flush=True)
    return ctx


def _meshes(objs):
    """The meshes among objs, an empty standing for the meshes under it (the section's crank, piston...)."""
    out = []
    for o in objs:
        if o is None:
            continue
        if o.type == "MESH":
            out.append(o)
        elif o.type == "EMPTY":
            out += [c for c in o.children_recursive if c.type == "MESH"]
    return out


def groups(ctx) -> dict:
    C, X = ctx["C"], ctx["X"]
    G = {"car": _meshes(list(C["root"].children_recursive)), "slot": [C["slot"]], "snorkel": _meshes(C["snorkel"]["parts"]),
         "rod": [X["rod"]], "crank": _meshes([X["crank"]]), "piston": _meshes([X["piston"]]),
         "straw": _meshes([X["straw"]]), "press": _meshes([X["press_base"], X["press_top"]])}
    G["car"] = [o for o in G["car"] if o.get("part") == "car"]
    G["sec_all"] = [o for o in ctx_studio_solids(X)]
    return G


def ctx_studio_solids(X) -> list:
    return [o for o in X["studio_objs"] if o.type == "MESH" and o.get("part") not in NOT_PARTS and o.get("part") not in
            ("straw", "press")]


# ---------------------------------------------------------------- the sets

def _show_set(ctx, setname: str) -> None:
    sc = ctx["sc"]
    studio = setname in ("sec", "straw")
    ctx["studio_col"].hide_render = not studio
    for o in ctx["outdoor"]:
        o.hide_render = studio
    ctx["sun"].hide_render = studio
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.025 if studio else ctx["world_strength"]
    sc.compositing_node_group.nodes["Haze amount"].inputs[1].default_value = 0.0 if studio else 0.26
    if studio:
        HS.show_studio(ctx["X"], setname == "sec", setname == "straw")


def pose_car(C, c: dict) -> None:
    C["root"].location = (0.0, c["y"], c["z"])
    C["root"].rotation_quaternion = Matrix.Rotation(c["pitch"], 4, "X").to_quaternion()
    for w in C["wheels"].values():
        w["node"].rotation_quaternion = Matrix.Rotation(-c["spin"], 4, "X").to_quaternion()


def place_road(ctx, st) -> dict:
    C, run = ctx["C"], st["run"]
    clocks = [st["clock_sh"][0], st["clock_sh"][1], st["clock"]]
    cams = [st["cam_sh"][0], st["cam_sh"][1], st["cam"]]
    samples = []
    for t, c in zip(clocks, cams):                                    # early, late, then the centre last (left posed)
        pose_car(C, hs.car(run, t))
        m = {o.name: o.matrix_basis.copy() for o in ctx["movers"]}
        m[ctx["cam"].name] = cam_matrix(c)
        samples.append(m)
    ctx["sc"].render.use_motion_blur = True
    key_shutter(ctx, [samples[0], samples[2], samples[1]], ctx["movers"] + [ctx["cam"]])
    t = st["clock"]
    co = ctx["water_co"]
    co[:, 2] = hs.surface(run, t, co[:, 0], co[:, 1])
    wo = ctx["W"]["water"]
    wo.data.vertices.foreach_set("co", co.ravel())
    wo.data.update()
    HS.show_snorkel(C, st.get("snorkel", False))
    info = {}
    if run == "fast" and t > 0.0:
        info = HS.place_spray(ctx["Sp"], t, st["shutter"])
    else:
        HS.set_mesh(ctx["Sp"]["sheet"], [], [])
        HS.set_mesh(ctx["Sp"]["drops"], [], [])
    ctx["spray_info"] = info
    return {}


def road_points(ctx, st) -> dict:
    """The overlay's world points on the road: the intake's slot (its centre and corners), the snorkel's line and its mouth, the
    water's depth beside the front wheel (its surface and the road under it), the wave's crest ahead and the still level along the
    side with the trough's bottom under the slot."""
    C, run, t = ctx["C"], st["run"], st["clock"]
    c = hs.car(run, t)
    body = C["body"].matrix_world
    I = g.INTAKE
    out = {"slot": tuple(body @ Vector((I["x"], I["y"] + 0.002, I["z"]))),
           "slot_box": [tuple(body @ Vector((I["x"] + a * I["w"] / 2, I["y"] + 0.002, I["z"] + b * I["h"] / 2)))
                        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]}
    sn = C["snorkel"]
    rm = sn["root"].matrix_world
    out["pipe"] = [tuple(rm @ Vector(tuple(p))) for p in sn["path"][:: max(1, len(sn["path"]) // 24)]]
    out["head"] = tuple(rm @ Vector(tuple(sn["mouth"])))
    yw = c["y"] + g.FRONT_AXLE
    xw = -(g.HALF_W + 0.12)
    out["depth"] = [(xw, yw, g.WATER_Z), (xw, yw, float(g.road_z(yw)))]
    out["crest"] = (0.0, c["y"] + g.NOSE + 0.30, hs.crest_z(run, t))
    xc = np.linspace(-(g.HALF_W - 0.05), g.HALF_W - 0.05, 9)            # the swell's crest line across the bumper's face, on the water
    yc = np.full(xc.shape, c["y"] + g.NOSE + 0.10)
    out["crest_line"] = [(float(x), float(y), float(z)) for x, y, z in zip(xc, yc, hs.surface(run, t, xc, yc))]
    xs = -(g.HALF_W + 0.04)
    out["level"] = [(xs, c["y"] + g.NOSE + 0.45, g.WATER_Z), (xs, c["y"] + g.NOSE - 1.65, g.WATER_Z)]
    out["dip"] = (xs, c["y"] + g.NOSE - 0.80, hs.bay_z(run, t))
    return out


def place_sec(ctx, st) -> dict:
    clear_keys(ctx["movers"] + [ctx["cam"]])
    ctx["sc"].render.use_motion_blur = False
    v = st["sec"]
    e = hs.engine(v["cycle"], v.get("water", 0.0), v.get("locked", False))
    e["stream"], e["air"] = v.get("stream", 0.0), v.get("air", 0.0)
    pts = HS.place_engine(ctx["X"], e)
    root = ctx["X"]["root"].matrix_world
    E = g.cg.ENG
    pts["gas"] = [pts["water_top"], pts["roof"]]
    pts["water"] = [pts["crown"], pts["water_top"]]
    pts["crank"] = [tuple(root @ Vector((0.0, 0.0, E["crank_zc"]))), tuple(root @ Vector((0.0, E["crank_r"] + 0.012, E["crank_zc"])))]
    pts["rod"] = pts["rod_mid"]
    ctx["engine"] = {k: round(float(e[k]), 6) for k in ("delta", "bow", "piston_dz", "water_h")}
    m = cam_matrix(st["cam"])
    ctx["cam"].location, ctx["cam"].rotation_quaternion = m.translation, m.to_quaternion()
    return pts


def place_straw(ctx, st) -> dict:
    clear_keys(ctx["movers"] + [ctx["cam"]])
    ctx["sc"].render.use_motion_blur = False
    d = HS.place_straw(ctx["X"], st["straw"]["push"])
    m = cam_matrix(st["cam"])
    ctx["cam"].location, ctx["cam"].rotation_quaternion = m.translation, m.to_quaternion()
    ctx["engine"] = {"straw_drop": round(float(d["drop"]), 5)}
    return {}


def apply_cam(ctx, c: dict, setname: str) -> dict:
    d = ctx["cam"].data
    d.sensor_fit, d.sensor_width, d.lens = "AUTO", 36.0, c["lens"]
    studio = setname in ("sec", "straw")
    d.clip_start, d.clip_end = (0.002, 300.0) if studio else (0.05, 20000.0)
    fstop = c.get("fstop", 0.0) or (11.0 if studio else 0.0)
    d.dof.use_dof = fstop > 0
    if d.dof.use_dof:
        d.dof.focus_distance = (Vector(c["target"]) - Vector(c["loc"])).length
        d.dof.aperture_fstop = fstop
    return {"fstop": fstop}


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


def spray_box(ctx) -> list[float] | None:
    """The thrown water as a viewer reads it: the central 90 % of its points on screen (a few strays far out do not count)."""
    pts = []
    for o in (ctx["Sp"]["sheet"], ctx["Sp"]["drops"]):
        n = len(o.data.vertices)
        if n:
            co = np.empty(3 * n, np.float32)
            o.data.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            pts.append(co[np.random.default_rng(5).choice(n, min(n, 3000), replace=False)])
    if not pts:
        return None
    sc, cam = ctx["sc"], ctx["cam"]
    uv = np.array([tuple(world_to_camera_view(sc, cam, Vector(tuple(p)))) for p in np.concatenate(pts)])
    uv = uv[uv[:, 2] > 0.0]
    if not len(uv):
        return None
    lo, hi = np.percentile(uv[:, :2], SPRAY_PCT, axis=0), np.percentile(uv[:, :2], 100.0 - SPRAY_PCT, axis=0)
    return [float(lo[0]), float(hi[0]), float(lo[1]), float(hi[1])]


def subject_box(ctx, keys) -> list[float]:
    G = ctx["groups"]
    boxes = []
    objs = [o for k in keys if k in G for o in G[k]]
    if objs:
        boxes.append(union_box(ctx, objs))
    if "spray" in keys:
        b = spray_box(ctx)
        if b:
            boxes.append(b)
    boxes = [b for b in boxes if b[1] > b[0]]
    if not boxes:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)]


def visible_share(ctx, objs, n: int = 160, points=None, through=()) -> float:
    """The share of points spread over these meshes (those inside the picture) that no other solid hides from the camera: a ray
    from the camera to each against every other visible solid of the set in view (not the trees far off, nor the thrown water's
    points). `through`: parts the shot looks through on purpose (the water over the intake's slot is the action)."""
    dg = bpy.context.evaluated_depsgraph_get()
    cam, sc = ctx["cam"], ctx["sc"]
    o = cam.matrix_world.translation.copy()
    own = {x.name for x in objs}
    own_parts = {x.get("part") for x in objs}
    touching = {q for pair in ALLOWED if pair & own_parts for q in pair} - own_parts - {"water"}
    pool = ctx["studio_mesh"] if not ctx["studio_col"].hide_render else ctx["outdoor_mesh"]
    occl = [x for x in pool if not x.hide_render and x.get("part") not in ("graphic", "tree", "spray") and x.name not in own
            and x.get("part") not in touching and x.get("part") not in through and len(x.data.polygons)]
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


# ---------------------------------------------------------------- clipping

def clip_check(ctx, st) -> list[str]:
    """Pairs of visible meshes of different parts whose surfaces cross where they must not: on the road the snorkel and the
    intake's slot against the car and the car against the world (the water and the road it stands on ALLOWED); in the studio
    every moving part of the engine (piston, rod, crank, valves, springs, cams) against the rest, and the straw against its
    press (touching by design). The water, the air's dots and the thrown water are not parts."""
    dg = bpy.context.evaluated_depsgraph_get()
    if st["set"] == "road":
        moving = _meshes(ctx["C"]["snorkel"]["parts"] + [ctx["C"]["slot"]]) + ctx["groups"]["car"]
        pool = ctx["outdoor_mesh"]
    else:
        X = ctx["X"]
        moving = _meshes([X["piston"], X["rod"], X["crank"]] + list(X["valves"]) + list(X["springs"]) + list(X["cams"]) +
                         [X["straw"], X["press_top"]])
        pool = ctx["studio_mesh"]
    moving = [o for o in moving if not o.hide_render and len(o.data.polygons)]
    if not moving:
        return []
    boxes = {a.name: _aabb(a) for a in moving}
    lo = np.min([b[0] for b in boxes.values()], axis=0) - 0.05
    hi = np.max([b[1] for b in boxes.values()], axis=0) + 0.05
    near = []
    for o in pool:
        if o.hide_render or o.get("part") in NOT_PARTS or not len(o.data.polygons):
            continue
        if o.name not in boxes:
            la, ha = _aabb(o)
            if np.any(ha < lo) or np.any(la > hi):
                continue
            boxes[o.name] = (la, ha)
        near.append(o)
    bad, seen = [], set()
    car_names = {o.name for o in ctx["groups"]["car"]}
    for a in moving:
        la, ha = boxes[a.name]
        for b in near:
            if a is b or a.get("part") == b.get("part") or frozenset((a.get("part"), b.get("part"))) in ALLOWED:
                continue
            if a.name in car_names and b.name in car_names:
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
    ctx["engine"], ctx["spray_info"] = {}, {}
    if st["set"] == "road":
        pts3 = place_road(ctx, st)
    elif st["set"] == "sec":
        pts3 = place_sec(ctx, st)
    else:
        pts3 = place_straw(ctx, st)
    lens = apply_cam(ctx, st["cam"], st["set"])
    sc.frame_set(KEY_FRAME)
    bpy.context.view_layer.update()
    if st["set"] == "road":
        pts3 = road_points(ctx, st)                     # (the car's matrices as posed: after the frame is set)
    out = {"set": st["set"], "segment": st.get("segment"), "fstop": lens["fstop"],
           "subject_box": [round(v, 4) for v in subject_box(ctx, st.get("subject") or ["car"])],
           "points": {k: proj(ctx, v) for k, v in pts3.items()},
           "t": st.get("t"), "u": st.get("u"), "card": st.get("card"), "clock": st.get("clock"),
           "engine": ctx["engine"], "spray": ctx["spray_info"],
           "cam": {"loc": [round(x, 4) for x in st["cam"]["loc"]], "target": [round(x, 4) for x in st["cam"]["target"]],
                   "lens": round(st["cam"]["lens"], 3), "roll": round(st["cam"]["roll"], 3)}}
    if st.get("part"):
        part = st["part"]
        out["part"] = part["name"]
        if part.get("box"):
            lo, hi = part["box"]
            out["part_box"] = [round(v, 4) for v in hook_gate.project_box(sc, ctx["cam"], Matrix.Identity(4), lo, hi)]
            # (the cut engine's regions: points just in front of the cut face (x < 0), over the box)
            pts = [Vector((-0.0004 + 0.0 * lo[0], lo[1] + (hi[1] - lo[1]) * a, lo[2] + (hi[2] - lo[2]) * b))
                   for a in (0.1, 0.3, 0.5, 0.7, 0.9) for b in (0.1, 0.3, 0.5, 0.7, 0.9)]
            pts = [Vector((lo[0] - 0.0004, p.y, p.z)) for p in pts]
            out["part_visible"] = round(visible_share(ctx, [], points=pts), 3)
        else:
            objs = [o for key in part.get("groups", []) for o in ctx["groups"].get(key, [])]
            out["part_box"] = [round(v, 4) for v in union_box(ctx, objs)] if objs else [0.0, 0.0, 0.0, 0.0]
            out["part_visible"] = round(visible_share(ctx, objs, through=part.get("through", ())), 3) if objs else 0.0
    return out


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
        info = place(ctx, st)
        if a.clip_check:
            info["clips"] = clip_check(ctx, st)
            print("HYDRO_CLIP " + json.dumps({"frame": f, "segment": st.get("segment"), "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st.get("segment"), "parts": [info]})
            print("HYDRO_TELEMETRY " + json.dumps({"frame": f, "segment": st.get("segment"), "part_box": info.get("part_box"),
                                                   "subject_box": info["subject_box"], "part_visible": info.get("part_visible"),
                                                   "seconds": round(time.time() - t0, 1)}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st.get("segment"), "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("HYDRO_FILM_FRAME " + json.dumps(rec, default=str), flush=True)
    (a.out / f"hydro-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                             indent=1, default=str))


if __name__ == "__main__":
    main()
