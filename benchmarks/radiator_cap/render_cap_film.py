"""EP.61 why you never open a hot radiator cap: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Each frame: the timeline's state (cap_timeline.frame_state) names the set ("bay": the summer driveway with the hood up; "winter": the
snowy field, the hood shut; "eng": the engine cut through one cylinder; "capcut": the cap and its filler neck cut in half), the
eruption's time (cap_sim: the cap blown off its neck, the droplets, the jet's unbroken column, the steam), the cutaways' states (the
flame, the hot bore, the coolant's colour, the bubbles, the ice, the crack, the cap lifting, the pressure arrows), the camera and what is
drawn over it. The droplets are rebuilt every frame (one stretched sphere each, as long as its motion over the shutter), the steam is
46 volume puffs moved, swelled and thinned.

Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup), the
overlay's points and, with --clip-check, every pair of parts whose surfaces cross (none may).

  blender -b -P benchmarks/radiator_cap/render_cap_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only] [--clip-check] [--static-check] [--probe states.json]"""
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
from benchmarks.fuel_breakaway import fuel_set as FS
from benchmarks.lf02_moon import common as c
from benchmarks.radiator_cap import cap_geom as g
from benchmarks.radiator_cap import cap_set as S
from benchmarks.radiator_cap import cap_sim as sim

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
ALLOWED = {frozenset(p) for p in (
    ("car", "ground"), ("car", "snow"), ("apron", "car"), ("firewall", "car"), ("support", "car"), ("lampback", "car"), ("splash", "car"),
    ("splash", "apron"), ("splash", "firewall"), ("apron", "firewall"), ("radiator", "support"), ("radiator", "shroud"),
    ("radiator", "hose"), ("engine", "hose"), ("reservoir", "hose"), ("airbox", "engine"), ("hood", "prop"), ("prop", "support"),
    ("cap", "radiator"), ("shroud", "support"), ("lampback", "support"), ("apron", "support"), ("battery", "apron"))}
DYNAMIC = ("cap", "hood", "prop", "jug", "sec_cap", "sec_valve", "sec_seal", "sec_spring", "sec_piston", "eng_pin", "eng_rod",
           "eng_crank", "eng_valve", "eng_vspring", "eng_cam")
SHUTTER = 0.5 / 24.0                 # a 180-degree shutter (s of film time); the droplets' streaks scale with the slow motion
# writing in the summer HDRI (its pixel boxes, u and v from the top left): a parking sign and a parked car's number plate. No bay
# frame may look toward them (rule: no text in the scene but the captions and the cards).
DRIVE = (-12.0, 12.0, -12.0, 14.0)              # the driveway's extent (x0, x1, y0, y1): cap_set.grounds
HDRI_TEXT = {"parking sign": (0.136, 0.158, 0.410, 0.450), "number plate": (0.303, 0.328, 0.543, 0.567)}


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True, help="the pinned CC0 car .blend")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    p.add_argument("--clip-check", action="store_true")
    p.add_argument("--static-check", action="store_true", help="check every pair of the bay's parts at rest, then stop")
    p.add_argument("--probe", type=Path, default=None, help="render hand-made states (a JSON list) instead of the timeline's frames")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_cap_film.py", "cap_set.py", "cap_geom.py", "cap_sim.py", "cap_timeline.py"):
        if (HERE / f).exists():
            h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "reentry_shield/film_dress.py", "lf02_moon/common.py", "brake_vanes/vane_set.py",
              "fuel_breakaway/fuel_set.py", "road_safety/render_jersey_barrier.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- meshes rebuilt every frame

def set_mesh(o, V, F, attr: tuple | None = None) -> None:
    """Replace o's mesh: V (n, 3) and its faces F (vertex indices; any sizes); attr (name, (n, 4) colours) a point colour layer."""
    me = o.data
    me.clear_geometry()
    V = np.asarray(V, np.float32).reshape(-1, 3)
    if isinstance(F, np.ndarray):
        sizes = np.full(len(F), F.shape[1] if F.ndim == 2 else 0, np.int32)
        flat = F.astype(np.int32).ravel()
    else:
        sizes = np.array([len(f) for f in F], np.int32)
        flat = np.fromiter((i for f in F for i in f), np.int32, int(sizes.sum()))
    if len(V) and len(sizes):
        nf = len(sizes)
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.ravel())
        me.loops.add(len(flat))
        me.loops.foreach_set("vertex_index", flat)
        me.polygons.add(nf)
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
        me.polygons.foreach_set("use_smooth", np.ones(nf, dtype=bool))
        if attr is not None:
            name, col = attr
            lay = me.color_attributes.get(name) or me.color_attributes.new(name, "FLOAT_COLOR", "POINT")
            lay.data.foreach_set("color", np.asarray(col, np.float32).ravel())
    me.update()


def _ico():
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    V = np.array([v.co[:] for v in bm.verts])
    F = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    return V, F


ICO_V, ICO_F = None, None


def blobs(o, centres, dirs, half_len, radii) -> None:
    """Stretched spheres: centre, unit direction, half length along it and radius across it, one each (the droplets, the bubbles)."""
    global ICO_V, ICO_F
    if ICO_V is None:
        ICO_V, ICO_F = _ico()
    n = len(centres)
    if n == 0:
        set_mesh(o, [], [])
        return
    u = np.asarray(dirs, float)
    ref = np.where(np.abs(u[:, :1]) < 0.9, np.array([[1.0, 0.0, 0.0]]), np.array([[0.0, 1.0, 0.0]]))
    e1 = np.cross(u, ref)
    e1 /= np.linalg.norm(e1, axis=1, keepdims=True)
    e2 = np.cross(u, e1)
    a = np.asarray(half_len, float)[:, None, None]
    r = np.asarray(radii, float)[:, None, None]
    T = ICO_V[None, :, :]
    V = (np.asarray(centres, float)[:, None, :] + u[:, None, :] * (T[:, :, 2:3] * a) + e1[:, None, :] * (T[:, :, 0:1] * r)
         + e2[:, None, :] * (T[:, :, 1:2] * r))
    F = (ICO_F[None, :, :] + (np.arange(n) * len(ICO_V))[:, None, None]).reshape(-1, 3)
    set_mesh(o, V.reshape(-1, 3), F)


def ribbon(o, pts, width: float, normal) -> None:
    """A flat strip along pts (in the plane whose normal is `normal`): the crack on the cut face, the arrows' shafts."""
    pts = np.asarray(pts, float)
    if len(pts) < 2:
        set_mesh(o, [], [])
        return
    nrm = np.asarray(normal, float)
    V, F = [], []
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        side = np.cross(nrm, d)
        side /= np.linalg.norm(side) + 1e-12
        w = width * (1.0 - 0.6 * i / (len(pts) - 1))          # (a crack thins toward its tip)
        V += [p - side * w / 2, p + side * w / 2]
    for i in range(len(pts) - 1):
        F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    set_mesh(o, V, F)


def half_ring(o, ri, ro, z0, z1, n=48) -> None:
    """A half ring's solid (x >= 0, about the local z axis): the coolant or the ice in the cut jacket, rebuilt as its edges move."""
    if ro - ri < 1e-5 or z1 - z0 < 1e-5:
        set_mesh(o, [], [])
        return
    a = np.linspace(-math.pi / 2, math.pi / 2, n + 1)
    V = []
    for r in (ri, ro):
        for z in (z0, z1):
            V += [(r * math.cos(t), r * math.sin(t), z) for t in a]
    V = np.array(V)
    m = n + 1
    blk = {(0, 0): 0, (0, 1): m, (1, 0): 2 * m, (1, 1): 3 * m}     # (outer?, top?) -> the first index of that ring
    F = []
    for i in range(n):
        for (pa, pb) in (((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0))):
            A, B = blk[pa], blk[pb]
            F.append((A + i, A + i + 1, B + i + 1, B + i))
    for end in (0, n):                                              # the two cut faces (x = 0)
        F.append((blk[(0, 0)] + end, blk[(1, 0)] + end, blk[(1, 1)] + end, blk[(0, 1)] + end))
    set_mesh(o, V, F)


# ---------------------------------------------------------------- the scene's groups

def _mesh(objs):
    return [o for o in objs if o is not None and o.type in ("MESH", "CURVE")]


def groups(ctx) -> dict:
    C, H, B, Gy, J, X, K, Gd = (ctx[k] for k in ("C", "H", "B", "Gy", "J", "X", "K", "Gd"))
    car = _mesh(list(C["root"].children_recursive))
    bay = _mesh([o for k, v in B.items() if k not in ("cap", "cap_ears", "prop", "fluid_static", "neck") for o in (v if isinstance(v, list)
                                                                                                              else [v])])
    eng_solid = X["solid"]
    cap_solid = [K[k] for k in ("neck", "seat", "tank", "shell", "valve", "vac", "seal", "spring")]
    return {
        "car": car, "hood": _mesh(H["objs"]), "bay": bay, "neck": _mesh([B["neck"]]), "cap": _mesh([B["cap"]] + B["cap_ears"]),
        "prop": _mesh(B["prop"]), "fluid_static": _mesh(B["fluid_static"]),
        "radiator": _mesh(B["radiator"]), "hose": _mesh(B["hose"]), "engine": _mesh(B["engine"]), "reservoir": _mesh(B["reservoir"]),
        "geyser": _mesh([Gy["drops"], Gy["jet"]] + Gy["puffs"]), "drops": [Gy["drops"], Gy["jet"]], "puffs": Gy["puffs"],
        "pour": [Gy["pour"]], "streaks": [Gy["streaks"]], "jug": _mesh(J[1:]),
        "drive": [Gd["drive"]], "snow": [Gd["snow"]], "card": [ctx["card"]],
        "eng": _mesh(X["objs"]), "eng_solid": _mesh(eng_solid), "liner": _mesh([X["liner"]]), "piston": _mesh([X["piston"]]),
        "jacket": _mesh([X["fill"], X["fill_h"], X["ice"]]),
        "capcut": _mesh(K["objs"]), "cap_solid": _mesh(cap_solid), "seal": _mesh([K["seal"]]),
        "valve": _mesh([K["valve"], K["vac"], K["spring"], K["seal"]]), "capcut_cap": _mesh([K["shell"], K["valve"], K["vac"], K["seal"],
                                                                                               K["spring"]]),
    }


def build(source: Path, samples: int) -> dict:
    ctx = S.build(source, samples)
    ctx["G"] = groups(ctx)
    ctx["all"] = list({o.name: o for v in ctx["G"].values() for o in v}.values())
    ctx["drops"] = sim.Drops()
    return ctx


# ---------------------------------------------------------------- projection

def px(ctx, p) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], Vector(p))
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def _is_point(v) -> bool:
    return len(v) == 3 and all(isinstance(x, (int, float, np.floating)) for x in v)


def proj(ctx, v):
    """A world point, or polylines of them (nested lists), in picture pixels (None behind the camera)."""
    return px(ctx, v) if _is_point(v) else [proj(ctx, q) for q in v]


def union_box(ctx, objs, extra=()) -> list[float]:
    boxes = [b for b in extra if b is not None]
    for o in objs:
        if o.hide_render or o.type not in ("MESH", "CURVE") or not len(o.data.vertices):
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


STRAY_PCT = 5.0            # the droplets' box leaves out this share (%) on each side: a few strays, and the drops that fell past the fender
STEAM_CORE = 0.5           # a steam puff's dense core, as a share of its radius (its density is full inside 0.25 r and about 3/4 at 0.5 r)
STEAM_MIN_DENSITY = 0.25   # thinner puffs are fading mist, not the plume


def eruption_box(ctx) -> list[float] | None:
    """The geyser as a viewer reads it, projected like union_box: the neck, the jet's column, the body of the droplet plume (the
    central 90 % of the droplets on screen) and the dense core of each steam puff. The meshes' own bounding boxes are no measure of
    it: the droplets that have fallen past the fender onto the ground right by the camera, and each puff's whole fading sphere,
    stretch them far outside the picture while the eruption itself fills it. None when nothing erupts."""
    gz = ctx.get("geyser_now")
    if not gz:
        return None
    sc, cam, I = ctx["sc"], ctx["cam"], Matrix.Identity(4)
    boxes = [hook_gate.project_box(sc, cam, I, tuple(c - r), tuple(c + r))
             for c, r in [(np.asarray(sim.NECK_TOP, float), 0.0)] + [(np.asarray(c, float), r) for c, r in gz["column"]]]
    if len(gz["drops"]):
        uv = np.array([tuple(world_to_camera_view(sc, cam, Vector(p))) for p in gz["drops"]])
        uv = uv[uv[:, 2] > 0.0]
        if len(uv):
            lo, hi = np.percentile(uv[:, :2], STRAY_PCT, axis=0), np.percentile(uv[:, :2], 100.0 - STRAY_PCT, axis=0)
            boxes.append([float(lo[0]), float(hi[0]), float(lo[1]), float(hi[1])])
    for c, r, dens, _ in gz["puffs"]:
        if dens >= STEAM_MIN_DENSITY:
            h = STEAM_CORE * r
            boxes.append(hook_gate.project_box(sc, cam, I, tuple(np.asarray(c) - h), tuple(np.asarray(c) + h)))
    return [round(min(b[0] for b in boxes), 4), round(max(b[1] for b in boxes), 4), round(min(b[2] for b in boxes), 4),
            round(max(b[3] for b in boxes), 4)]


def _dof(cam: dict) -> dict:
    if cam["fstop"] > 0:
        return cam
    u = (Vector(cam["target"]) - Vector(cam["loc"])).length * 1000.0
    n = 0.3 * cam["lens"] ** 2 / (0.03 * u)
    return dict(cam, fstop=round(min(64.0, max(2.8, n)), 2)) if n < 64.0 else cam


def _show(objs, on=True):
    for o in objs:
        o.hide_render = not on


def _node(mt, name):
    return mt.node_tree.nodes[name].outputs[0]


# ---------------------------------------------------------------- the bay: the cap, the eruption, the pour, the air

def place_geyser(ctx, t: float | None, blur: float) -> dict:
    """The eruption t s after the pop (None: no eruption). blur: the shutter in sim seconds (the droplets' streak length)."""
    Gy, M = ctx["Gy"], ctx["M"]
    info = {}
    ctx["geyser_now"] = None
    if t is None or t <= 0.0:
        blobs(Gy["drops"], [], [], [], [])
        set_mesh(Gy["jet"], [], [])
        for o in Gy["puffs"]:
            o.hide_render = True
        return info
    a = ctx["drops"].at(t)
    if len(a["p"]):
        sp = np.linalg.norm(a["v"], axis=1)
        d = a["v"] / np.maximum(sp, 1e-6)[:, None]
        half = np.maximum(a["r"], 0.5 * sp * blur)
        blobs(Gy["drops"], a["p"], d, half, a["r"])
        info["drops_top"] = float(a["p"][:, 2].max())
    else:
        blobs(Gy["drops"], [], [], [], [])
    col = sim.column(t)
    if col:
        FS.set_tube(Gy["jet"], [p for p, _ in col], [r for _, r in col], sides=18)
    else:
        set_mesh(Gy["jet"], [], [])
    _node(M["steam"], "Time").default_value = t
    _node(M["froth"], "Time").default_value = t
    pf = sim.puffs(t, len(Gy["puffs"]))
    ctx["geyser_now"] = {"drops": a["p"], "column": col, "puffs": pf}     # (the eruption's subject box: eruption_box)
    for o, q in zip(Gy["puffs"], pf + [None] * (len(Gy["puffs"]) - len(pf))):
        if q is None:
            o.hide_render = True
            continue
        cc, r, dens, rnd = q
        o.hide_render = False
        o.location = Vector(cc)
        o.scale = (r, r, r * 1.15)
        o.rotation_euler = (0.0, 0.0, rnd * 6.0)
        o.color = (min(1.0, dens), 0.0, 0.0, 1.0)
    info["puffs"] = len(pf)
    return info


def place_cap(ctx, mode: str, t: float | None) -> dict:
    cap = ctx["B"]["cap"]
    if mode == "off":
        _show(ctx["G"]["cap"], False)
        return {}
    if mode == "flight" and t is not None and t > 0.0:
        f = g.cap_flight(t)
        cap.location = f["c"]
        cap.rotation_euler = f["rot"]
        return {"cap_c": np.array(f["c"])}
    cap.location = (g.NECK_C[0], g.NECK_C[1], g.SEAT_Z)
    cap.rotation_euler = (0.0, 0.0, 0.35)
    return {"cap_c": np.array((g.NECK_C[0], g.NECK_C[1], g.SEAT_Z + 0.004))}


def place_pour(ctx, u: float | None) -> None:
    Gy, J = ctx["Gy"], ctx["J"]
    if u is None:
        set_mesh(Gy["pour"], [], [])
        _show(ctx["G"]["jug"], False)
        return
    rings = sim.pour(u)
    if rings:
        FS.set_tube(Gy["pour"], [p for p, _ in rings], [r for _, r in rings], sides=16)
    else:
        set_mesh(Gy["pour"], [], [])
    d = Vector(sim.pour_dir())
    frame = FS.axis_frame(Vector((0.0, 0.0, 0.0)), d, ref=(0.0, 0.0, 1.0))
    tip = frame.to_3x3() @ Vector((-0.035, 0.0, 0.322))
    J[0].matrix_world = Matrix.Translation(Vector(sim.JUG_SPOUT) - tip) @ frame
    _show(ctx["G"]["jug"], True)
    _show(ctx["G"]["pour"], True)


def place_streaks(ctx, t: float | None) -> None:
    o = ctx["Gy"]["streaks"]
    if t is None:
        set_mesh(o, [], [])
        return
    V, F, col = [], [], []
    for tail, head, warm in sim.air_streaks(t):
        d = head - tail
        L = float(np.linalg.norm(d))
        if L < 1e-4:
            continue
        u = d / L
        e1 = np.cross(u, (0.0, 0.0, 1.0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(u, e1)
        b = len(V)
        for s, w in ((0.0, 0.0006), (0.5, 0.0016), (1.0, 0.0011)):
            p = tail + d * s
            for k in range(6):
                a = 2 * math.pi * k / 6
                V.append(p + w * (math.cos(a) * e1 + math.sin(a) * e2))
                cw = (1.0 - warm) * np.array((0.25, 0.75, 1.0)) + warm * np.array((1.0, 0.45, 0.12))
                col.append((*cw, 1.0))
        for ring in range(2):
            for k in range(6):
                a0, a1 = b + ring * 6 + k, b + ring * 6 + (k + 1) % 6
                F.append((a0, a1, a1 + 6, a0 + 6))
    set_mesh(o, V, F, attr=("air_col", col))
    o.hide_render = False


def place_bay(ctx, st) -> dict:
    G = ctx["G"]
    winter = st["set"] == "winter"
    S.set_mode(ctx, "winter" if winter else "bay")
    hood = st.get("hood", 0.0 if winter else g.HOOD_OPEN)
    S.hood_open(ctx["H"], hood)
    ctx["hood_angle"] = hood
    show = G["car"] + G["hood"]
    if hood > 0.05:
        show += G["bay"] + G["neck"] + G["fluid_static"] + G["prop"]
        for o in G["prop"]:
            S.place_prop(o, ctx["H"], hood)
    _show(show)
    _show(G["drive"] if not winter else G["snow"])
    info = {}
    if hood > 0.05:
        _show(G["cap"], True)
        info.update(place_cap(ctx, st.get("cap", "neck"), st.get("erupt")))
    erupt = st.get("erupt")
    _show(G["geyser"], erupt is not None)
    info.update(place_geyser(ctx, erupt, st.get("blur", SHUTTER)))
    place_pour(ctx, st.get("pour"))
    place_streaks(ctx, st.get("streaks"))
    pts = {"neck": np.array((g.NECK_C[0], g.NECK_C[1], g.SEAT_Z)), "jet_top": np.array((g.NECK_C[0], g.NECK_C[1], info.get("drops_top", g.SEAT_Z)))}
    pts["flow"] = [np.array(p) for p in g.UPPER_HOSE[::-1]] + [np.array((-0.36, g.RAD_Y - 0.03, 0.52)), np.array((0.0, g.RAD_Y - 0.03, 0.46)),
                                                             np.array((0.36, g.RAD_Y - 0.03, 0.38))] + [np.array(p) for p in g.LOWER_HOSE]
    if "cap_c" in info:
        pts["cap"] = info.pop("cap_c")
    return {"info": info, "pts": pts}


# ---------------------------------------------------------------- the studio: the engine cut through a cylinder

def place_eng(ctx, st) -> dict:
    G, X, M = ctx["G"], ctx["X"], ctx["M"]
    e = st.get("eng", {})
    S.set_mode(ctx, "studio")
    _show(G["eng"])
    o = Vector(g.STUDIO)
    # the engine turning: "piston" is the point of the four-stroke cycle (0..1, 0 = top dead centre as it fires)
    cyc = e.get("piston", 0.0)
    pose = g.engine_pose(cyc)
    E = g.ENG
    X["piston"].location = (0.0, 0.0, pose["piston_dz"])
    X["rod"].location = (0.0, 0.0, pose["pin_z"])
    X["rod"].rotation_euler = (pose["rod_tilt"], 0.0, 0.0)
    X["crank"].rotation_euler = (-pose["theta"], 0.0, 0.0)
    for k, (v, y) in enumerate((("exhaust", -E["valve_y"]), ("intake", E["valve_y"]))):
        lift = pose[v]["lift"]
        X["valves"][k].location = (0.0, 0.0, E["zr"] - lift)
        X["cams"][k].location = (0.0, y, E["cam_z"])
        X["cams"][k].rotation_euler = (pose[v]["cam"], 0.0, 0.0)
        w = E["spring_wire"]
        z0, z1 = g.HEAD_Z1 + 0.5 * w + 0.0003, E["zr"] + E["ret_z"][0] - lift - 0.5 * w - 0.0002
        FS.set_tube(X["springs"][k], [(a, b + y, c) for a, b, c in S.spring_pts(z0, z1, E["spring_r"], E["spring_coils"])], 0.5 * w,
                    sides=10)
    cw = (cyc + 0.5) % 1.0 - 0.5                                # the burn: just after top dead centre on the firing stroke
    flame = e.get("flame", 0.0) * math.exp(-((cw - 0.014) / 0.03) ** 2)
    X["flame"].hide_render = flame < 0.02
    X["flame"].location = X["piston"].location
    M["flame"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 26.0 * flame
    hot = e.get("hot", 0.0)
    X["glow"].hide_render = hot < 0.02
    M["heat"].node_tree.nodes["Emission"].inputs["Strength"].default_value = 7.0 * hot
    # the coolant: its colour and glow; the ice from the outer wall in
    tint = e.get("tint", (0.10, 0.42, 1.0))
    for key in ("fill", "fill_head"):
        _node(M[key], "Tint").default_value = (*tint, 1.0)
        _node(M[key], "Glow").default_value = e.get("glow", 1.2)
    ice = e.get("ice", 0.0)
    front = sim.ice_front(ice)
    eps = 0.0002
    half_ring(X["fill"], g.LINER_RO + eps, front - eps, g.JACKET_Z[0] + eps, g.JACKET_Z[1] - eps)
    half_ring(X["ice"], front, g.JACKET_RO - eps, g.JACKET_Z[0] + eps, g.JACKET_Z[1] - eps)
    X["ice"].hide_render = ice < 0.01
    HJ = g.HEAD_JACKET
    X["fill_h"].hide_render = ice > 0.6                      # (the head's jacket freezes too: drawn as ice in the block's ring only)
    # the bubbles on the cut plane, the crack across the block's wall
    bb = sim.bubbles(e.get("t", 0.0), e.get("boil", 0.0), e.get("flash", 0.0)) if ice < 0.01 else []
    if bb:
        # each bubble on the cut face, bulging out of the liquid by a little under half to almost all of it (the way a cutaway
        # drawing shows them: white pearls on the coloured water), so none hides behind the liquid's face
        # (the mesh is a child of the section's root at STUDIO: its vertices are in the section's frame, not the world's)
        cen = [Vector((r * (0.05 + 0.5 * ((k * 0.6180339887) % 1.0)), y, z)) for k, (y, z, r) in enumerate(bb)]
        blobs(X["bubbles"], [tuple(v) for v in cen], [(1.0, 0.0, 0.0)] * len(bb), [r for _, _, r in bb], [r for _, _, r in bb])
    else:
        blobs(X["bubbles"], [], [], [], [])
    cr = e.get("crack", 0.0)
    if cr > 0.0:
        pts = [Vector((-0.0004, y, z)) for y, z in sim.crack(cr)]              # (the section's frame, as the bubbles)
        ribbon(X["crack"], [tuple(v) for v in pts], 0.0016, (1.0, 0.0, 0.0))
    else:
        set_mesh(X["crack"], [], [])
    pts = {"liner": [o + Vector((-0.001, g.LINER_RO, z)) for z in np.linspace(g.JACKET_Z[0], g.JACKET_Z[1], 8)],
           "jacket_l": o + Vector((-0.001, -(g.LINER_RO + g.JACKET_RO) / 2, (g.JACKET_Z[0] + g.JACKET_Z[1]) / 2)),
           "jacket_r": o + Vector((-0.001, (g.LINER_RO + g.JACKET_RO) / 2, (g.JACKET_Z[0] + g.JACKET_Z[1]) / 2)),
           "chamber": o + Vector((-0.001, 0.0, g.DECK_Z + 0.008)),
           "crack_tip": o + Vector((-0.001, *g.CRACK[-1])), "wall": o + Vector((-0.001, g.BLOCK_W, 0.17))}
    return {"info": {"bubbles": len(bb), "ice": round(ice, 4), "crack": round(cr, 4)}, "pts": {k: (np.array(v) if isinstance(v, Vector) else
                                                                                               [np.array(q) for q in v]) for k, v in pts.items()}}


# ---------------------------------------------------------------- the studio: the cap and its neck cut in half

def spring_mesh(o, z0: float, z1: float) -> None:
    sp = g.SPRING
    pts = S.spring_pts(z0, z1, sp["r"], sp["coils"])
    FS.set_tube(o, pts, sp["wire"] * 0.5, sides=10)


def arrows_mesh(o, base: Vector, strength: float) -> None:
    """Pressure arrows under the valve, pointing up (flat, on the cut plane): their length and number grow with the pressure."""
    if strength < 0.02:
        set_mesh(o, [], [])
        return
    V, F = [], []
    xs = (-0.006, 0.0, 0.006)
    for k, y in enumerate(xs):
        L = 0.006 + 0.009 * strength
        z0 = -0.034 + 0.002 * (k % 2)
        z1 = z0 + L
        w, hw, hl = 0.0011, 0.0028, 0.0035
        b = len(V)
        q = [(y - w, z0), (y + w, z0), (y + w, z1 - hl), (y + hw, z1 - hl), (y, z1), (y - hw, z1 - hl), (y - w, z1 - hl)]
        V += [(-0.0007, a, z) for a, z in q]                 # (the arrows are a child of the cap section's root: its frame)
        F += [(b, b + 1, b + 2, b + 6), (b + 6, b + 2, b + 3, b + 4, b + 5)]
    set_mesh(o, V, F)


def place_capcut(ctx, st) -> dict:
    G, K, M = ctx["G"], ctx["K"], ctx["M"]
    q = st.get("capcut", {})
    S.set_mode(ctx, "studio")
    _show(G["capcut"])
    base = Vector(g.CAPCUT)
    lift = q.get("lift", 0.0)
    K["cap"].location = (0.0, 0.0, lift)
    sp = g.SPRING
    spring_mesh(K["spring"], sp["z_seat"], sp["z_top"])
    arrows_mesh(K["arrows"], base, q.get("pressure", 0.0))
    tint = q.get("tint", (0.15, 0.85, 0.25))
    _node(M["fill"], "Tint").default_value = (*tint, 1.0)
    _node(M["fill"], "Glow").default_value = q.get("glow", 1.2)
    # the coolant in the neck: the half of it behind the cut (a clear, glowing body like the jacket's), up to the seal (pressure) or
    # boiling over (gone)
    top = -0.0192 if lift < 0.002 else -0.0192 + min(0.012, lift)
    K["coolant"].location = (0.0, 0.0, 0.0)                  # (a child of the cap section's root at CAPCUT: its own frame)
    half_ring(K["coolant"], 0.0002, g.NECK_RI - 0.0003, -0.0395, top)
    seal_c = base + Vector((-0.001, 0.0, -0.0150 + lift))
    pts = {"seal_l": np.array(base + Vector((-0.001, -0.0115, -0.0150 + lift))), "seal_r": np.array(base + Vector((-0.001, 0.0115, -0.0150 + lift))),
           "seal": np.array(seal_c), "spring": np.array(base + Vector((-0.001, 0.0, -0.004 + lift))),
           "valve": np.array(base + Vector((-0.001, 0.0, -0.013 + lift))), "coolant": np.array(base + Vector((-0.001, 0.0, -0.03)))}
    return {"info": {"lift": round(lift, 5), "pressure": round(q.get("pressure", 0.0), 4)}, "pts": pts}


# ---------------------------------------------------------------- one frame

def place(ctx, st) -> dict:
    G = ctx["G"]
    _show(ctx["all"], False)
    ctx["geyser_now"] = None
    erupting = False
    if st["set"] in ("bay", "winter"):
        r = place_bay(ctx, st)
        keys = st.get("subject", ["geyser", "cap"] if st.get("erupt") else ["cap", "neck"])
        erupting = "geyser" in keys
        subject = [o for k in keys if k != "geyser" for o in G[k]]
    elif st["set"] == "eng":
        r = place_eng(ctx, st)
        subject = G["eng_solid"]
    else:
        r = place_capcut(ctx, st)
        subject = G["cap_solid"]
    info, pts3 = r["info"], r["pts"]
    cm = st["cam"]
    cam = {"loc": tuple(cm["loc"]), "target": tuple(cm["target"]), "lens": cm["lens"], "fstop": cm.get("fstop", 0.0), "roll": cm.get("roll", 0.0)}
    cam = _dof(cam)
    c.apply_cam(ctx["cam"], cam, clip=(0.003, 400.0))
    if st["set"] in ("eng", "capcut"):
        lo, tg = Vector(cam["loc"]), Vector(cam["target"])
        dv = (tg - lo).normalized()
        ctx["card"].matrix_world = Matrix.Translation(tg + dv * (1.0 if st["set"] == "eng" else 0.12)) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4()
        ctx["card"].hide_render = False
    bpy.context.view_layer.update()
    for k, v in st.get("points3", {}).items():
        pts3[k] = v
    out = {"set": st["set"], "segment": st.get("segment"), "fstop": cam["fstop"], "subject_box": union_box(ctx, subject, [eruption_box(ctx)] if erupting else []),
           "points": {k: proj(ctx, list(v) if isinstance(v, np.ndarray) else ([list(q) for q in v] if isinstance(v, list) else v))
                      for k, v in pts3.items()},
           "t": st.get("t"), "u": st.get("u"), "card": st.get("card"),
           "cam": {"loc": [round(x, 5) for x in cam["loc"]], "target": [round(x, 5) for x in cam["target"]], "lens": round(cam["lens"], 4),
                   "roll": round(cam["roll"], 4)}}
    out.update({k: (round(v, 6) if isinstance(v, float) else v) for k, v in info.items()})
    if st["set"] == "bay":
        out["hdri_text"] = hdri_text(ctx)
    if st.get("part"):
        out["part"] = st["part"]["name"]
        objs = [o for key in st["part"].get("groups", []) for o in G[key]]
        objs += [o for o in ctx["all"] if o.name in st["part"].get("objects", ())]      # (a part named by its objects)
        boxes = st["part"].get("boxes") or ([st["part"]["box"]] if st["part"].get("box") else [])
        if boxes:
            # a part given as boxes (the cut jacket's two sides): their projections' union; its visibility from points on their fronts
            pbs, pts = [], []
            for bx in boxes:
                lo, hi = (tuple(v) for v in bx)
                pbs.append(hook_gate.project_box(ctx["sc"], ctx["cam"], Matrix.Identity(4), lo, hi))
                pts += [Vector((lo[0], lo[1] + (hi[1] - lo[1]) * a, lo[2] + (hi[2] - lo[2]) * b)) for a in (0.1, 0.5, 0.9)
                        for b in (0.1, 0.3, 0.5, 0.7, 0.9)]
            ub = [min(b[0] for b in pbs), max(b[1] for b in pbs), min(b[2] for b in pbs), max(b[3] for b in pbs)]
            out["part_box"] = [round(v, 4) for v in ub]
            out["part_visible"] = round(visible_share(ctx, [], points=pts), 3)
        else:
            out["part_box"] = [round(v, 4) for v in union_box(ctx, objs)] if objs else [0.0, 0.0, 0.0, 0.0]
            out["part_visible"] = round(visible_share(ctx, objs), 3) if objs else 0.0
    return out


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


def visible_share(ctx, objs, n: int = 160, points=None) -> float:
    """The share of points spread over these meshes (those inside the picture) that no other solid hides from the camera: a ray from the
    camera to each against every other visible solid (not the fluids, the steam or the studio's card). The part may hide its own back."""
    dg = bpy.context.evaluated_depsgraph_get()
    cam, sc = ctx["cam"], ctx["sc"]
    o = cam.matrix_world.translation.copy()
    own = {x.name for x in objs}
    occl = [x for x in ctx["all"] if not x.hide_render and x.type == "MESH" and x.get("part") not in ("fluid", "graphic")
            and x.name not in own and len(x.data.polygons)]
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
        # a seeded spread of vertices, not an even stride: a stride can fall in step with a swept tube's rings and sample one side only
        co = co.reshape(-1, 3)[np.sort(np.random.default_rng(len(x.name)).choice(nv, min(nv, n), replace=False))]
        mw = np.array(x.matrix_world)
        pts += [Vector(q) for q in co @ mw[:3, :3].T + mw[:3, 3]]
    seen = tot = 0
    for p in pts:
        q = world_to_camera_view(sc, cam, p)
        if q.z <= 0 or not (0.0 <= q.x <= 1.0 and 0.0 <= q.y <= 1.0):
            continue
        tot += 1
        d = p - o
        L = d.length
        d.normalize()
        hidden = False
        for x in occl:
            lo, hi = boxes[x.name]
            if not _seg_box(o, d, L, lo, hi):
                continue
            hit = _bvh(x, dg).ray_cast(o, d, L - 0.002)
            if hit[0] is not None:
                hidden = True
                break
        seen += not hidden
    return seen / tot if tot else 0.0


def hdri_text(ctx) -> list[str]:
    """The HDRI's writing that falls inside the picture (its box's corners and middle, seen from the camera, at infinity)."""
    from benchmarks.doorhandle import door_real as R
    cam = ctx["cam"]
    loc = cam.matrix_world.translation
    hits = []
    for name, (u0, u1, v0, v1) in HDRI_TEXT.items():
        for u in (u0, 0.5 * (u0 + u1), u1):
            for v in (v0, 0.5 * (v0 + v1), v1):
                d = R.plate_dir(ctx["W"]["rot"], u, v)
                if d.z < 0.0:                                  # below the horizon: the driveway hides it if the ray lands on it
                    hit = loc + d * (-loc.z / d.z)
                    if DRIVE[0] <= hit.x <= DRIVE[1] and DRIVE[2] <= hit.y <= DRIVE[3]:
                        continue
                q = world_to_camera_view(ctx["sc"], cam, loc + d * 5000.0)
                if q.z > 0 and -0.02 <= q.x <= 1.02 and -0.02 <= q.y <= 1.02:
                    hits.append(name)
                    break
            if hits and hits[-1] == name:
                break
    return hits


# ---------------------------------------------------------------- no part passes through another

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
    if n and (total == total[0]).all():
        polys = loops[start[:, None] + np.arange(total[0])[None, :]].tolist()
    else:
        polys = [loops[a:a + k].tolist() for a, k in zip(start, total)]
    tree = BVHTree.FromPolygons(co.tolist(), polys)
    _BVH_CACHE[o.name] = (key, tree)
    return tree


def _aabb(o):
    bb = np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box])
    return bb.min(0), bb.max(0)


def clip_check(ctx, everything: bool = False) -> list[str]:
    """Pairs of visible meshes of different parts whose surfaces cross (BVH overlap), where at least one of them can move (static
    pieces are placed once, apart: --static-check tests every pair of them). Parts that touch by design are ALLOWED; the fluids, the
    steam and the studio's card are not parts."""
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in ctx["all"] if not o.hide_render and o.type == "MESH" and o.get("part") not in (None, "fluid", "graphic")
            and len(o.data.polygons)]
    boxes = {o.name: _aabb(o) for o in objs}
    moving = objs if everything else [o for o in objs if o["part"] in DYNAMIC]
    # the shut hood's skin was cut out of the body: its edges lie on the body's cut, touching it along the seam by design
    shut = ctx.get("hood_angle", 1.0) < math.radians(0.5)
    bad = []
    seen = set()
    for a in moving:
        la, ha = boxes[a.name]
        for b in objs:
            if a is b or a["part"] == b["part"] or frozenset((a["part"], b["part"])) in ALLOWED:
                continue
            if shut and {a.name, b.name} == {"Hood skin", "Coachwork lower body"}:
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


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
    if a.static_check:
        out = {}
        for st in ({"set": "bay", "cam": {"loc": (2, 3, 2), "target": (0, 1.4, 0.6), "lens": 30}},
                   {"set": "eng", "cam": {"loc": (29, -0.5, 1.3), "target": g.STUDIO, "lens": 50}},
                   {"set": "capcut", "cam": {"loc": (29.8, 1.3, 1.3), "target": g.CAPCUT, "lens": 60}}):
            place(ctx, st)
            out[st["set"]] = clip_check(ctx, everything=True)
            print("CAP_STATIC " + json.dumps({"set": st["set"], "clips": out[st["set"]]}), flush=True)
        (a.out / "cap-static-check.json").write_text(json.dumps(out, indent=1))
        return
    if a.probe:
        states = json.loads(a.probe.read_text())
        frames = list(range(len(states)))
        get = lambda f: states[f]
    else:
        from benchmarks.radiator_cap import cap_timeline as tl
        segs = tl.segments()
        a0, b0 = (int(v) for v in a.frames.split("-"))
        frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
        get = lambda f: tl.frame_state(f, segs)
    out = []
    for f in frames:
        t0 = time.time()
        st = get(f)
        info = place(ctx, st)
        if a.clip_check:
            info["clips"] = clip_check(ctx)
            print("CAP_CLIP " + json.dumps({"frame": f, "segment": st.get("segment"), "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st.get("segment"), "parts": [info]})
            print("CAP_TELEMETRY " + json.dumps({"frame": f, "segment": st.get("segment"), "name": st.get("name"),
                                                 "part_box": info.get("part_box"), "part_visible": info.get("part_visible"),
                                                 "subject_box": info["subject_box"], "hdri_text": info.get("hdri_text"),
                                                 "fstop": info["fstop"]}), flush=True)
            continue
        path = a.out / (st.get("name") or f"frame_{f:05d}") if a.probe else a.out / f"frame_{f:05d}"
        sc.render.filepath = str(path) + ".png"
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(Path(str(path) + ".png").read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st.get("segment"), "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("CAP_FILM_FRAME " + json.dumps(rec, default=str), flush=True)
    (a.out / f"cap-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                           indent=1, default=str))


if __name__ == "__main__":
    main()
