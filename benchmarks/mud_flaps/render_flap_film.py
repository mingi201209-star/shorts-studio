"""EP.66 why trucks have mud flaps: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Each frame: the timeline's state (flap_timeline.frame_state) names the set ("road": the rig on the interstate, its rear tyres
throwing stones, the blue car following; "yard": the rig parked in the lot), the scenario (flap_sim.SCENARIOS: the rig without
flaps and the hero stone that meets the car's windshield; the slower rig whose hanging flap catches its stone; the flap blown back
like a sail; the anti-sail bracket; the slotted flap), the clock, the camera (already in the world's frame) and what is drawn over
it. On the road the shutter is real (each mover and the camera keyed a quarter of a frame either side, their own clock's values).

Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup), the
overlay's points and, with --clip-check, every pair of parts whose surfaces cross where they must not.

  blender -b -P benchmarks/mud_flaps/render_flap_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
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
from benchmarks import hook_gate
from benchmarks.mud_flaps import flap_geom as fg
from benchmarks.mud_flaps import flap_set as FSET
from benchmarks.mud_flaps import flap_sim as fs
from benchmarks.mud_flaps import flap_timeline as tl
from benchmarks.wheel_off import render_wheel_film as RW
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_world as WW

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM, SUN_ELEV = (-0.95, -0.15), 14.0          # low from the left and a little behind (EP.62's afternoon)
SUN_COLOUR = (1.0, 0.74, 0.50)
KEY_FRAME = RW.KEY_FRAME
CAR_TYRE_R = 0.281
HERO_END = "trailer2L"                              # the rear axle's left end (rig.trailer: trailer1 is the front axle)
ALLOWED = {frozenset(p) for p in (
    ("wheel_out", "road"), ("wheel_in", "road"), ("wheel_out", "line"), ("wheel_in", "line"), ("wheel_out", "lot"), ("wheel_in", "lot"),
    ("wheel_in", "wheel_out"), ("car_wheel", "road"), ("car_wheel", "line"), ("car_wheel", "lot"), ("car_wheel", "car"),
    ("glass", "car"), ("car_in", "car"), ("car_in", "glass"), ("crack", "glass"), ("hanger", "susp"), ("bracket", "hanger"),
    ("hero", "road"), ("hero", "line"), ("stone", "road"), ("stone", "line"), ("gravel", "road"), ("gravel", "line"),
    ("hero", "gravel"), ("stone", "gravel"), ("stub", "hanger"))}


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
    for f in ("render_flap_film.py", "flap_set.py", "flap_geom.py", "flap_sim.py", "flap_timeline.py"):
        if (HERE / f).exists():
            h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("wheel_off/rig.py", "wheel_off/wheel_set.py", "wheel_off/wheel_geom.py", "wheel_off/wheel_world.py",
              "doorhandle/door_real.py", "brake_vanes/vane_set.py", "fuel_breakaway/fuel_set.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- build

def build(source: Path, samples: int, trees: bool = True) -> dict:
    t0 = time.time()
    C = FSET.car(source)                                   # (opens the car's file: first)
    sc = bpy.context.scene
    S.render_setup(sc, samples)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.motion_blur_position = "CENTER"
    wd = S.world(sc, Vector((SUN_FROM[0], SUN_FROM[1], 0.0)), sun_elev_deg=SUN_ELEV, strength=0.75, sun_strength=6.0)
    wd["sun"].data.color = SUN_COLOUR
    env_map = next(n for n in sc.world.node_tree.nodes if n.bl_idname == "ShaderNodeMapping")
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA"))
    sc.collection.objects.link(fill)
    fill.data.shape, fill.data.size = "DISK", 0.6
    fill.data.color = (1.0, 0.93, 0.85)
    fill.data.energy = 0.0
    fill.visible_camera = False
    fill.rotation_mode = "QUATERNION"
    M = S.materials()
    RG.rig_materials(M)
    r = RG.rig(M, indicators=False)
    FSET.strip_stock_flaps()
    F = FSET.flaps(M, r)
    W = WW.build(with_trees=trees)
    WW.grade(sc)
    ST = FSET.stones()
    grav = FSET.gravel()
    crack = FSET.crack_obj(C)
    powder = FSET.powder_obj(C)
    air = FSET.air_obj(r["trailer"]["root"])
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    # the hero's outer tyre: a mesh of its own (bent to its flat while it carries the stone)
    hero = r["ends"][HERO_END]
    tyre = next(o for o in hero["outer"]["root"].children if o.name.endswith("tyre"))
    tyre.data = tyre.data.copy()
    co = np.empty(3 * len(tyre.data.vertices))
    tyre.data.vertices.foreach_get("co", co)
    spins = [e["spin"] for e in r["ends"].values()]
    movers = [r["root"], C["root"]] + spins + [w["node"] for w in C["wheels"].values()] + [ST["hero"]] + ST["pool"]
    for o in movers:
        o.rotation_mode = "QUATERNION"
    for e in r["ends"].values():
        for o in [e["spin"]] + [w["root"] for w in (e["outer"], e["inner"]) if w]:
            o.cycles.motion_steps = 3
    sc.cycles.transparent_max_bounces = 24
    bpy.context.view_layer.update()
    ctx = {"sc": sc, "cam": cam, "M": M, "rig": r, "car": C, "F": F, "W": W, "ST": ST, "gravel": grav, "crack": crack,
           "powder": powder, "air": air, "sun": wd["sun"], "env_map": env_map, "env_rot0": wd["rot"], "fill": fill,
           "ev0": sc.view_settings.exposure, "movers": movers, "tyre": tyre, "tyre_co": co.reshape(-1, 3).copy(),
           "spray": {}, "world_strength": sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value,
           "build_s": round(time.time() - t0, 1)}
    ctx["all"] = [o for o in sc.objects if o.type == "MESH"]
    ctx["groups"] = groups(ctx)
    print("FLAP_BUILD " + json.dumps({"seconds": ctx["build_s"], "objects": len(bpy.data.objects), "cab_faces_cut": C["cut"]}),
          flush=True)
    return ctx


def _meshes(objs):
    return [o for o in objs if o is not None and o.type == "MESH"]


def groups(ctx) -> dict:
    r, C, F = ctx["rig"], ctx["car"], ctx["F"]
    G = {}
    hero = r["ends"][HERO_END]
    G["hero_tyre"] = [ctx["tyre"]]
    G["duals"] = _meshes([o for e in (r["ends"]["trailer2L"],) for w in (e["outer"], e["inner"]) if w
                          for o in w["root"].children_recursive])
    G["rear_tyres"] = _meshes([o for k in ("trailer2L", "trailer2R", "trailer1L", "trailer1R") for e in (r["ends"][k],)
                               for w in (e["outer"], e["inner"]) if w for o in w["root"].children_recursive])
    G["rig"] = _meshes(list(r["root"].children_recursive))
    G["trailer_rear"] = _meshes([o for o in r["trailer"]["root"].children_recursive])
    G["car"] = _meshes(list(C["root"].children_recursive))
    G["glass"] = [C["glass"]]
    G["hero"] = [ctx["ST"]["hero"]]
    G["crack"] = [ctx["crack"]]
    for s, key in ((-1, "L"), (1, "R")):
        d = F[s]
        G[f"flap_{key}"] = [d["solid"].obj]
        G[f"slots_{key}"] = [d["slots"].obj]
        G[f"bracket_{key}"] = [d["bracket"].obj]
        G[f"hanger_{key}"] = _meshes(d["hanger"])
        if "stub" in d:
            G[f"stub_{key}"] = [d["stub"].obj]
            G[f"torn_{key}"] = [d["torn"].obj]
    G["flaps"] = G["flap_L"] + G["flap_R"]
    G["hangers"] = G["hanger_L"] + G["hanger_R"] + G.get("stub_L", [])
    return G


# ---------------------------------------------------------------- the camera and the shutter

cam_matrix = RW.cam_matrix
key_shutter = RW.key_shutter
clear_keys = RW.clear_keys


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


# ---------------------------------------------------------------- the road

def _rx(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "X")


def _np_mat(M) -> Matrix:
    return Matrix([list(map(float, row)) for row in np.asarray(M)])


def _spray_for(ctx, scen: str) -> list:
    if scen not in ctx["spray"]:
        v = fs.SCENARIOS[scen]["v"]
        ctx["spray"][scen] = fs.spray(v=v, car=(scen == "hero")) if scen == "hero" else []
    return ctx["spray"][scen]


def _stone_matrix(scen: str, tau: float) -> tuple[Matrix, str]:
    r = fs.hero(tau) if scen in ("hero", "sail") else fs.flap_stone(scen, tau)
    return _np_mat(r["M"]), r["phase"]


def _spray_matrix(stn: dict, tau: float, k: int):
    p, alive = fs.spray_pos(stn, tau)
    if not alive or tau - stn["t"] < 0.002:                  # (clear of the tread before it shows)
        return None
    d = tau - stn["t"]
    rng = np.random.default_rng(stn["seed"])
    ax = rng.normal(0, 1, 3)
    rate = rng.uniform(10, 30) * 2 * math.pi
    spin_t = min(d, stn["tl"]) + 0.3 * max(0.0, d - stn["tl"])
    R = Matrix(fs._axis_angle(ax, rate * spin_t)[:3, :3].tolist()).to_4x4()
    s = stn["size"]
    return Matrix.Translation(Vector(tuple(p))) @ R @ Matrix.Diagonal((s, s, s, 1.0))


def place_road(ctx, st) -> dict:
    r, C, ST = ctx["rig"], ctx["car"], ctx["ST"]
    scen = st["scen"]
    v = fs.SCENARIOS[scen]["v"]
    car_on = st.get("car", scen in ("hero", "sail"))
    sfx = st.get("scene_fx", {})
    spray = _spray_for(ctx, scen) if sfx.get("spray") else []
    pool = ST["pool"]
    taus = [st["tau_sh"][0], st["tau_sh"][1], st["tau"]]
    cams = [st["cam_sh"][0], st["cam_sh"][1], st["cam"]]
    samples = []
    phase = None
    shown = set()
    for tau, c in zip(taus, cams):
        m = {}
        r["root"].matrix_basis = Matrix.Translation((0.0, v * tau, 0.0))
        roll = fs.roll(tau, v)
        for name, e in r["ends"].items():
            e["spin"].matrix_basis = _rx(roll if name.endswith("L") else -roll)
        m[r["root"].name] = r["root"].matrix_basis.copy()
        for e in r["ends"].values():
            m[e["spin"].name] = e["spin"].matrix_basis.copy()
        cy = fg.car_y(tau) if car_on else -500.0
        m[C["root"].name] = Matrix.Translation((fg.CAR_X, cy, 0.0))
        for w in C["wheels"].values():
            m[w["node"].name] = Matrix.Translation(w["node"].matrix_basis.translation) @ _rx(-(v * tau) / CAR_TYRE_R)
        Mh, phase = _stone_matrix(scen, tau)
        m[ST["hero"].name] = Mh
        for k, o in enumerate(pool):
            Ms = _spray_matrix(spray[k], tau, k) if k < len(spray) else None
            if Ms is None:
                m[o.name] = Matrix.Translation((0.0, -900.0, -50.0))
            else:
                m[o.name] = Ms
                shown.add(o.name)
        m[ctx["cam"].name] = cam_matrix(c)
        samples.append(m)
    samples = [samples[0], samples[2], samples[1]]           # (early, centre, late)
    ctx["sc"].render.use_motion_blur = True
    ctx["sc"].render.motion_blur_shutter = st.get("shutter", 0.5)     # (a fast shutter for the slowed hit: the keys stay at +-1/4)
    key_shutter(ctx, samples, ctx["movers"] + [ctx["cam"]])
    for o in pool:
        o.hide_render = o.name not in shown
    ST["hero"].hide_render = not st.get("hero", True)
    tau = st["tau"]
    # the hero's tyre: always bent to its loaded flat on the road (a rigid one stands 26 mm into it: the stone let go at the patch's
    # back edge would sit inside its tread for the first frame of its flight, and a close-up of the patch would see the flat pop)
    _bend_tyre(ctx, roll=fs.roll(tau, v), on=True)
    # flaps
    state = st.get("flaps")
    FSET.show_flaps(ctx["F"], "sail" if state == "fall" else state)
    if state in ("hang", "sail", "bracket", "slots"):
        k = st.get("flap_k", 1.0)
        for s_, d in ctx["F"].items():
            c = fs.flap_curve(state, tau, s_, v, k)
            if st.get("swing") is not None:
                c = fs.flap_swing(c, st["swing"])
            d["solid"].pose(c)
            d["bracket"].pose(c)
            d["slots"].pose(c)
    elif state == "fall":                                   # line 9: the left flap tears off, the right one sails on
        dt = st["tear_dt"]
        for s_, d in ctx["F"].items():
            d["solid"].pose(fs.flap_curve("sail", tau, s_, v))
        dl = ctx["F"][-1]
        if dt >= 0.0:
            dl["solid"].obj.hide_render = True
            dl["stub"].obj.hide_render = False
            dl["stub"].pose(fs.flap_curve("sail", tau, -1, v))
            dl["torn"].obj.hide_render = False
            dl["torn"].place_rigid(fs.torn_motion(dt, -1), fs.flap_curve("sail", fs.TEAR_TAU, -1, v), floor=0.004)
    # the car (or not), its glass and what shows through it
    for o in C["root"].children_recursive:
        if o.type == "MESH" and o not in C["inside"] and o is not ctx["crack"] and o is not ctx["powder"]:
            o.hide_render = not car_on
    FSET.set_glass_view(C, st.get("glass") == "pov" and car_on)
    fx = sfx
    if car_on and fx.get("crack", True):
        FSET.set_crack(ctx["crack"], tau)
    else:
        ctx["crack"].hide_render = True
    if car_on and fx.get("powder", True):
        FSET.set_powder(ctx["powder"], tau)
    else:
        ctx["powder"].hide_render = True
    ctx["gravel"].hide_render = not fx.get("gravel")
    air = fx.get("air")
    if air:
        kind, sides = ("slots", (-1, 1)) if air == "slots2" else (air, (-1,))
        FSET.set_air(ctx["air"], fs.air_lines(kind, tau, sides), st.get("air_phase", 0.0))
    else:
        ctx["air"].hide_render = True
    torn = state == "fall" and st["tear_dt"] >= 0.0
    return {"phase": phase, "flaps": state, "torn": torn, "torn_obj": ctx["F"][-1]["torn"].obj if torn else None}


def _bend_tyre(ctx, roll: float, on: bool) -> None:
    me = ctx["tyre"].data
    co = ctx["tyre_co"]
    if on:
        P = fs.tyre_bend(co, "L", roll, flipped=False, u0=0.0)
    else:
        P = co
    me.vertices.foreach_set("co", np.ascontiguousarray(P, dtype=np.float32).ravel())
    me.update()


def place_yard(ctx, st) -> dict:
    r, C = ctx["rig"], ctx["car"]
    clear_keys(ctx["movers"] + [ctx["cam"]])
    ctx["sc"].render.use_motion_blur = False
    y = tl.YARD
    r["root"].matrix_basis = Matrix.Translation(y) @ Matrix.Rotation(math.radians(tl.YARD_YAW), 4, "Z")
    for name, e in r["ends"].items():
        e["spin"].matrix_basis = _rx(0.6 if name.endswith("L") else -0.6)
    C["root"].matrix_basis = Matrix.Translation((0.0, -800.0, 0.0))
    for o in C["root"].children_recursive:
        if o.type == "MESH":
            o.hide_render = True
    ctx["ST"]["hero"].hide_render = True
    for o in ctx["ST"]["pool"]:
        o.hide_render = True
    ctx["crack"].hide_render = ctx["powder"].hide_render = ctx["air"].hide_render = True
    ctx["gravel"].hide_render = True
    _bend_tyre(ctx, 0.6, on=True)                          # (its flat on the lot: rigid, it would stand 26 mm into it)
    FSET.show_flaps(ctx["F"], "hang")
    for s_, d in ctx["F"].items():
        d["solid"].pose(fs.flap_curve("hang", 0.0, s_, 0.0, 0.0))
    m = cam_matrix(st["cam"])
    ctx["cam"].location, ctx["cam"].rotation_quaternion = m.translation, m.to_quaternion()
    return {}


# ---------------------------------------------------------------- projection, boxes, visibility, clipping

px = RW.px
proj = RW.proj
union_box = RW.union_box
_is_point = RW._is_point
_bvh = RW._bvh
_aabb = RW._aabb


def subject_box(ctx, keys) -> list[float]:
    G = ctx["groups"]
    return union_box(ctx, [o for k in keys if k in G for o in G[k]])


def points_box(ctx, P) -> list[float]:
    """World points' box in the picture, [x0, x1, y0, y1] in 0..1 as world_to_camera_view gives them (vectorised); a point behind the
    camera: the part runs out of the picture (project_box's rule)."""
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
    """A part's box in the picture from its evaluated vertices: its true outline's bounds. (union_box projects each mesh's 3D bounding
    box, whose near corners run far wider than the part when the camera is close, and wider still round a curved part, the blown-back
    flap: hook_gate.silhouette_box's note.)"""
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
    """The share of points spread over these meshes (those in the picture) that no other visible solid hides (EP.62's check)."""
    dg = bpy.context.evaluated_depsgraph_get()
    cam, sc = ctx["cam"], ctx["sc"]
    o = cam.matrix_world.translation.copy()
    own = {x.name for x in objs}
    own_parts = {x.get("part") for x in objs}
    touching = {q for pair in ALLOWED if pair & own_parts for q in pair} - own_parts
    occl = [x for x in ctx["all"] if not x.hide_render and x.get("part") not in ("graphic", "tree", "crack", "powder")
            and x.name not in own and x.get("part") not in touching and len(x.data.polygons)
            and not (x.get("part") == "glass" and x.data.materials[0] is ctx["car"]["glass_pov"])]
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
    P = np.array([tuple(p) for p in vis])
    D = P - np.array(tuple(o))
    Ls = np.linalg.norm(D, axis=1)
    D = D / Ls[:, None]
    if not occl:
        return 1.0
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


def clip_check(ctx, st) -> list[str]:
    """Pairs of visible meshes of different parts whose surfaces cross where one of them moves on its own: the stones, the flaps
    and their brackets, the bent tyre, the crack and the powder against everything near them. ALLOWED pairs touch by design."""
    dg = bpy.context.evaluated_depsgraph_get()
    G = ctx["groups"]
    moving = G["hero"] + [o for o in ctx["ST"]["pool"]] + G["flaps"] + G["bracket_L"] + G["bracket_R"] + G["slots_L"] + \
        G["slots_R"] + G.get("stub_L", []) + G.get("torn_L", []) + G["hero_tyre"] + [ctx["crack"], ctx["powder"]]
    moving = [o for o in moving if not o.hide_render and len(o.data.polygons)]
    if not moving:
        return []
    boxes = {a.name: _aabb(a) for a in moving}
    lo = np.min([b[0] for b in boxes.values()], axis=0) - 0.05
    hi = np.max([b[1] for b in boxes.values()], axis=0) + 0.05
    near = []
    for o in ctx["all"]:
        if o.hide_render or o.type != "MESH" or o.get("part") in (None, "graphic", "tree") or not len(o.data.polygons):
            continue
        if o.name not in boxes:
            la, ha = _aabb(o)
            if np.any(ha < lo) or np.any(la > hi):
                continue
            boxes[o.name] = (la, ha)
        near.append(o)
    bad, seen = [], set()
    for a in moving:
        la, ha = boxes[a.name]
        for b in near:
            if a is b or a.get("part") == b.get("part"):
                continue
            if frozenset((a["part"], b["part"])) in ALLOWED:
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


def static_clips(ctx) -> list[str]:
    """Once: the parts this film adds to the car and the rig (the dash, the frit, the hangers, the flaps hanging) against the rest of
    their own vehicle (at the build pose the car and the rig stand in each other: they are never seen so), and the flap kinds never
    hung together (the anti-sail bracket goes with the plain flap, not the slotted one) are not checked against each other."""
    dg = bpy.context.evaluated_depsgraph_get()
    G = ctx["groups"]
    inside = _meshes(ctx["car"]["inside"])
    car_objs = {o.name for o in ctx["car"]["root"].children_recursive} | {o.name for o in inside}
    brackets = {o.name for o in G["bracket_L"] + G["bracket_R"]}
    slotted = {o.name for o in G["slots_L"] + G["slots_R"]}
    added = inside + G["hangers"] + G["flaps"] + G["bracket_L"] + G["bracket_R"]
    out = []
    for a in added:
        if not len(a.data.polygons):
            continue
        la, ha = _aabb(a)
        on_car = a.name in car_objs
        for b in ctx["all"]:
            if a is b or b.get("part") in (None, "graphic", "tree", a.get("part")) or not len(b.data.polygons):
                continue
            if on_car != (b.name in car_objs):
                continue
            if (a.name in brackets and b.name in slotted) or (a.name in slotted and b.name in brackets):
                continue
            if frozenset((a["part"], b["part"])) in ALLOWED:
                continue
            lb, hb = _aabb(b)
            if np.any(ha < lb - 1e-4) or np.any(hb < la - 1e-4):
                continue
            if _bvh(a, dg).overlap(_bvh(b, dg)):
                out.append(f"{a.name} x {b.name}")
    return out


# ---------------------------------------------------------------- the light

def _sun_dir(yaw_deg: float) -> tuple[Vector, float]:
    """The sun's direction (to it) turned yaw_deg about the vertical from the film's, and the sky's matching turn (radians)."""
    d = Vector((SUN_FROM[0], SUN_FROM[1], 0.0)).normalized()
    d = Matrix.Rotation(math.radians(yaw_deg), 3, "Z") @ d
    el = math.radians(SUN_ELEV)
    return Vector((d.x * math.cos(el), d.y * math.cos(el), math.sin(el))), math.atan2(d.y, -d.x)


def light(ctx, st) -> dict:
    """The shot's exposure (stops over the film's: a camera under the trailer opens up, as a real one would), the sun cheated round
    for a close-up (its sky turned with it) and, where a shot asks, a soft fill from beside the lens (a bounce board)."""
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

def place(ctx, st) -> dict:
    sc = ctx["sc"]
    extra = place_road(ctx, st) if st["set"] == "road" else place_yard(ctx, st)
    lit = light(ctx, st)
    lens = apply_cam(ctx, st["cam"])
    sc.frame_set(KEY_FRAME)
    bpy.context.view_layer.update()
    pts3 = tl.points(st, ctx) if hasattr(tl, "points") else {}
    out = {"set": st["set"], "scen": st.get("scen"), "segment": st.get("segment"), "fstop": lens["fstop"],
           "subject_box": [round(v, 4) for v in subject_box(ctx, st.get("subject") or ["rig"])],
           "points": {k: proj(ctx, [list(q) for q in v] if isinstance(v, list) and v and not _is_point(v) else list(v))
                      for k, v in pts3.items()},
           "t": st.get("t"), "u": st.get("u"), "card": st.get("card"), "tau": st.get("tau"), "phase": extra.get("phase"), "light": lit,
           "cam": {"loc": [round(x, 4) for x in st["cam"]["loc"]], "target": [round(x, 4) for x in st["cam"]["target"]],
                   "lens": round(st["cam"]["lens"], 3), "roll": round(st["cam"].get("roll", 0.0), 3)}}
    if st["set"] == "road":
        out["flaps"] = extra.get("flaps")
        out["torn"] = bool(extra.get("torn"))
        if extra.get("torn_obj") is not None:
            out["torn_box"] = [round(v, 4) for v in union_box(ctx, [extra["torn_obj"]])]
    if st.get("part"):
        out["part"] = st["part"]["name"]
        objs = [o for key in st["part"].get("groups", []) for o in ctx["groups"].get(key, []) if not o.hide_render]
        if st["part"].get("region"):                    # a region of a mesh (the tyre's patch, its tread round the stone, the gap)
            out["part_box"] = points_box(ctx, tl.part_region(st))
        else:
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
        print("FLAP_STATIC_CLIPS " + json.dumps(static_clips(ctx)), flush=True)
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
            print("FLAP_CLIP " + json.dumps({"frame": f, "segment": st.get("segment"), "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st.get("segment"), "parts": [info]})
            print("FLAP_TELEMETRY " + json.dumps({"frame": f, "segment": st.get("segment"), "part_box": info.get("part_box"),
                                                  "subject_box": info["subject_box"], "part_visible": info.get("part_visible")}),
                  flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st.get("segment"), "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("FLAP_FILM_FRAME " + json.dumps(rec, default=str), flush=True)
    (a.out / f"flap-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1, default=str))


if __name__ == "__main__":
    main()
