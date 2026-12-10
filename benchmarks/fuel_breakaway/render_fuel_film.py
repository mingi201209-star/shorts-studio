"""EP.60 why a fuel hose snaps in two on purpose: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Each frame: the timeline's state (fuel_timeline.frame_state) names the set (the station or the section studio), the hose line's
scenario and its time (fuel_sim: "main" the drive-off, "tug" small tugs then a hard pull, "whatif" no breakaway, "click" back
together), the camera (with the editor's moves: punch-ins, shake, handheld drift) and what is drawn over it. The hose line is rebuilt
from the sim's nodes every frame (a Catmull-Rom curve through them, kept clear of the island, the cabinet, the car and the ground);
the breakaway's halves follow their nodes (one rigid piece while joined), their poppet noses follow how far apart they are.

Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup), the
overlay's points and, with --clip-check, every pair of parts whose surfaces cross (none may).

  blender -b -P benchmarks/fuel_breakaway/render_fuel_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only] [--clip-check] [--probe states.json]"""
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
from benchmarks.fuel_breakaway import fuel_geom as g
from benchmarks.fuel_breakaway import fuel_set as FS
from benchmarks.fuel_breakaway import fuel_sim as sim
from benchmarks.lf02_moon import common as c

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
CANOPY_W = 320.0                     # each canopy area light (W)
SEC_LIGHT = {"sec_key": 26.0, "sec_rim": 20.0, "sec_fill": 7.0}
ALLOWED = {frozenset(p) for p in (("car", "ground"), ("island", "ground"), ("canopy", "island"), ("bg", "island"), ("bg", "ground"),
                                   ("canopy", "ground"), ("dispenser", "island"), ("pipes", "island"))}   # the fuel lines rise out of the island
DYNAMIC = ("upper", "lower", "nozzle", "car", "dispenser")
CLEAR = g.HOSE_R + 0.002             # a drawn hose keeps this far from the boxes the sim keeps its nodes out of
CAVITY_BACK = 0.0125                 # the cavity's fuel lines its wall (r 0.013): the poppet head and spring stand in front of it
D_LOCK = 0.010                       # once the noses part, the lower half eases from coaxial to its own nodes over this much more gap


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
    p.add_argument("--probe", type=Path, default=None, help="render hand-made states (a JSON list) instead of the timeline's frames")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_fuel_film.py", "fuel_set.py", "fuel_geom.py", "fuel_sim.py", "fuel_timeline.py"):
        if (HERE / f).exists():
            h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "reentry_shield/film_dress.py", "lf02_moon/common.py", "brake_vanes/vane_set.py",
              "road_safety/render_jersey_barrier.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- the scene's groups

def _mesh(objs):
    return [o for o in objs if o.type in ("MESH", "CURVE")]


def groups(ctx) -> dict:
    C, S, P, B, H, X = ctx["C"], ctx["S"], ctx["P"], ctx["B"], ctx["H"], ctx["X"]
    car = _mesh(list(C["root"].children_recursive))
    return {
        "car": [o for o in car if not o.name.startswith(("Nozzle", "Spout", "Fuel pocket", "Filler", "Fuel door", "Fuel cap"))],
        "pocket": _mesh(C["pocket"]),
        "nozzle": _mesh(C["nozzle"]),
        "station": _mesh(S["ground"] + S["island"] + S["pipes"] + S["canopy"] + S["bg"] + S["far"]),
        "pipes": _mesh(S["pipes"]),
        "cabinet": _mesh(P["cabinet"]),
        "hose2": _mesh(P["hose2"]),
        "upper": _mesh(B["upper"]["objs"]),
        "lower": _mesh(B["lower"]["objs"]),
        "whip": [H["whip"], H["sock_whip"]],
        "main": [H["main"], H["sock_main"]],
        "line": [H["line"], H["sock_line_a"], H["sock_line_b"]],
        "section": _mesh([o for k in ("upper", "lower") for o in X[k]["objs"]] + [X["fuel"], X["flow"], X["card"]]),
        "sec_valves": _mesh([X[k][q] for k in ("upper", "lower") for q in ("poppet", "spring")]),
        "sec_valve_u": _mesh([X["upper"]["poppet"], X["upper"]["spring"]]),
    }


def build(source: Path, samples: int) -> dict:
    from benchmarks.fuel_breakaway import fuel_timeline as tl
    if max(abs(a - b) for a, b in zip(FS.SEC, tl.SEC)) > 1e-5:
        raise SystemExit(f"the timeline's section studio {tl.SEC} is not the set's {tuple(FS.SEC)}")
    ctx = FS.build(source, samples)
    ctx["G"] = groups(ctx)
    ctx["all"] = [o for v in ctx["G"].values() for o in v]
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


def union_box(ctx, objs) -> list[float]:
    boxes = []
    for o in objs:
        if o.hide_render or o.type not in ("MESH", "CURVE"):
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


def _dof(cam: dict) -> dict:
    if cam["fstop"] > 0:
        return cam
    u = (Vector(cam["target"]) - Vector(cam["loc"])).length * 1000.0
    n = 0.3 * cam["lens"] ** 2 / (0.03 * u)
    return dict(cam, fstop=round(min(64.0, max(2.8, n)), 2)) if n < 64.0 else cam


# ---------------------------------------------------------------- the hose line

def _clear(pts: np.ndarray, boxes: list, r: float) -> np.ndarray:
    """Push every drawn point out of the boxes (and above the ground) by r: the curve between the sim's nodes must not cut a corner
    the nodes went round."""
    pts = pts.copy()
    pts[:, 2] = np.maximum(pts[:, 2], r)
    for lo, hi in boxes:
        lo, hi = np.asarray(lo), np.asarray(hi)
        inside = np.all(pts > lo - r, 1) & np.all(pts < hi + r, 1)
        for i in np.nonzero(inside)[0]:
            p = pts[i]
            d = np.concatenate([p - (lo - r), (hi + r) - p])
            k = int(np.argmin(d))
            ax = k % 3
            pts[i, ax] = (lo[ax] - r) if k < 3 else (hi[ax] + r)
    return pts


def _smooth(pts, n=4) -> np.ndarray:
    return FS.catmull([tuple(p) for p in pts], n)


def _unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def _bezier(a, ta, b, tb, n=8, k=0.42):
    """A cubic from a (leaving along ta) to b (arriving along tb): the hose's bend out of a ferrule onto the sim's line, so the drawn
    hose never folds where the sim's coarse nodes turn sharply next to the coupling."""
    a, b, ta, tb = (np.asarray(v, float) for v in (a, b, ta, tb))
    L = float(np.linalg.norm(b - a))
    p1, p2 = a + ta * L * k, b - tb * L * k
    u = np.linspace(0.0, 1.0, n)[:, None]
    return (1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u ** 2 * p2 + u ** 3 * b


def _socket(o, ball_c, direction):
    """A hose end's crimped socket: its narrow end SOCKET from the ball's centre, along the hose."""
    o.matrix_world = FS.axis_frame(Vector(ball_c) + Vector(direction) * FS.SOCKET, Vector(direction))


def _ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def coupling_frames(P, r, separated: bool):
    """(origin, axis) of each half: one rigid piece through the outer nodes while joined; once parted the upper half rides its
    nodes and the lower half stays coaxial with it while their noses still touch (tilted noses would cut into each other), then
    eases onto its own nodes."""
    c0, c1u, c1l, c2 = (P[i] for i in r["c"])
    if not separated:
        a = _unit(c0 - c2)
        o = 0.5 * (c1u + c1l)
        return (o, a), (o, -a)
    au = _unit(c0 - c1u)
    d = float(np.dot(c1u - c1l, au))
    w = _ease((d - 2 * g.POPPET_STROKE) / D_LOCK)
    o = (c1u - au * d) * (1 - w) + c1l * w
    a = _unit(-au * (1 - w) + _unit(c2 - c1l) * w)
    return (c1u, au), (o, a)


def place_hoses(ctx, kind: str, S: dict) -> dict:
    """Rebuild the hose tubes and pose the halves for the sim state S; returns the points the overlays and the boxes need."""
    H, B = ctx["H"], ctx["B"]
    r = sim.run(kind)
    P = S["P"]
    boxes = sim.static_boxes()
    if kind == "whatif" and S["tilt"] > 0:
        boxes = boxes[:1]
    if kind in ("main", "whatif"):
        boxes = boxes + sim.car_boxes(S["car_y"])
    info = {}
    w = r["whip"]
    ball_out = P[0]
    d0 = _unit(P[1] - P[0])
    dn = np.array(FS.NOZZLE_EXIT)                     # the hose leaves the nozzle's swivel along the handle, a little down
    if kind == "whatif":
        seq = r["whip"] + r["mid"][1:] + r["main"][1:]
        end = P[r["end"]]
        de = dn
        pts = [ball_out + d0 * 0.04] + [P[i] for i in seq[2:-4]] + [end + dn * 0.12, end + dn * 0.07, end + dn * 0.04]
        pts = _clear(_smooth(pts), boxes, CLEAR)
        pts[0], pts[-1] = ball_out + d0 * 0.04, end + de * 0.04
        FS.set_tube(H["line"], pts, g.HOSE_R)
        _socket(H["sock_line_a"], ball_out, d0)
        _socket(H["sock_line_b"], end, de)
        info["line"] = pts
        info["nozzle_ball"] = end
        return info
    sep = S["separated"] or kind == "click"            # in the click the halves come back together from apart
    (ou, au), (ol, al) = coupling_frames(P, r, sep)
    for key, o_, a_ in (("upper", ou, au), ("lower", ol, al)):
        B[key]["empty"].matrix_world = FS.axis_frame(Vector(o_), Vector(a_))
    d = 0.0 if not sep else float(np.dot(ou - ol, au))
    if kind == "click":
        d = max(0.0, d - g.STEM_GAP)
    opened = g.poppet_open(max(0.0, d))
    for key in ("upper", "lower"):
        B[key]["poppet"].location = (0.0, 0.0, FS.nose_z(opened))
    # the whip hose: the outlet's socket, the nodes, then a smooth bend into the upper half's ferrule along its axis
    UL, LL = g.UPPER_L, g.LOWER_L
    k = len(w) - 4                                                   # the last node the drawn whip follows (3 segments above c0)
    ta = _unit(P[w[k + 1]] - P[w[k - 1]])
    into = ou + au * (UL + 0.025)
    bend = _bezier(P[w[k]], ta, into, -au, n=7)
    pts = [ball_out + d0 * 0.04] + [P[i] for i in w[2:k]] + list(bend) + [ou + au * (UL + 0.004)]
    sm = _smooth(pts)
    keep = len(sm) - 4 * 3 - 1
    sm[:keep] = _clear(sm[:keep], boxes, CLEAR)
    FS.set_tube(H["whip"], sm, g.HOSE_R)
    _socket(H["sock_whip"], ball_out, d0)
    info["whip"] = sm
    # the main hose: out of the lower half's ferrule along its axis, a smooth bend onto the nodes, to the nozzle's socket (or the end)
    m = r["main"]
    out_of = ol + al * (LL + 0.025)
    j = 3                                                            # the first node the drawn main hose follows
    tb = _unit(P[m[j + 1]] - P[m[j - 1]])
    head = [ol + al * (LL + 0.004)] + list(_bezier(out_of, al, P[m[j]], tb, n=7))
    if kind == "main":
        end = P[r["end"]]
        de = dn
        tail = [P[i] for i in m[j + 1:-4]] + [end + dn * 0.12, end + dn * 0.07, end + dn * 0.04]
        _socket(H["sock_main"], end, de)
        info["nozzle_ball"] = end
    else:
        tail = [P[i] for i in m[j + 1:]]
    pts = head + tail
    sm = _smooth(pts)
    sm[13:] = _clear(sm[13:], boxes, CLEAR)
    if kind == "main":
        sm[-1] = end + dn * 0.04
    FS.set_tube(H["main"], sm, g.HOSE_R)
    info["main"] = sm
    info["joint"] = 0.5 * (ou + ol)
    info["upper_c"] = ou + au * 0.04
    info["lower_c"] = ol + al * 0.04
    info["cpl_top"] = ou + au * (UL + 0.03)                         # the coupling's ends, its ferrules included (the drawn circle)
    info["cpl_bot"] = ol + al * (LL + 0.03)
    pull = _unit(P[m[5]] - P[m[1]])                                  # along the main hose, away from the coupling (the tugs, the pull)
    info["tug_a"] = ol + al * (LL + 0.03)
    info["tug_b"] = info["tug_a"] + pull * 0.14
    info["axis"] = au
    info["d"] = d
    info["open"] = opened
    return info


# ---------------------------------------------------------------- the section studio

def place_section(ctx, d: float, flow_t: float, flowing: bool, fuel: bool) -> dict:
    X = ctx["X"]
    opened = g.poppet_open(max(0.0, d))
    zc = Vector(FS.SEC)
    X["upper"]["empty"].matrix_world = Matrix.Translation(zc + Vector((0, 0, d / 2)))
    X["lower"]["empty"].matrix_world = Matrix.Translation(zc - Vector((0, 0, d / 2))) @ Matrix.Rotation(math.pi, 4, "Y")
    zh = FS.HEAD_Z0 + g.POPPET_STROKE * opened
    for key in ("upper", "lower"):
        X[key]["poppet"].location = (0.0, 0.0, zh)
        FS.set_spring(X[key]["spring"], zh + 0.003 + 0.0003 + FS.SPRING_WIRE, FS.SPRING_TOP)
    # the fuel: glowing fill seen through the hollows. In the cavity (poppet head, spring, spider) it sits at the cavity's back so
    # those parts stand in front of it; in the hose and the bore above the spider it sits just behind the cut. Shut, each half's fuel
    # stops at its poppet's seat; open, it also runs through the throats and across the joint.
    me = X["fuel"].data
    me.clear_geometry()
    V, F = [], []

    def quad(x0, x1, z0, z1, y=0.0012):
        b = len(V)
        V.extend([(zc.x + x0, zc.y + y, zc.z + z0), (zc.x + x1, zc.y + y, zc.z + z0), (zc.x + x1, zc.y + y, zc.z + z1),
                  (zc.x + x0, zc.y + y, zc.z + z1)])
        F.append((b, b + 1, b + 2, b + 3))
    def shell(r, z0, z1, n=24):
        """A half cylinder just inside the cavity's wall: looking into the cut cavity, the fuel is behind everything in it."""
        b = len(V)
        for i in range(n + 1):
            a = math.pi * i / n
            x, y = zc.x + r * math.cos(a), zc.y + r * math.sin(a)
            V.extend([(x, y, zc.z + z0), (x, y, zc.z + z1)])
        for i in range(n):
            F.append((b + 2 * i, b + 2 * i + 2, b + 2 * i + 3, b + 2 * i + 1))
    if fuel:
        h = d / 2
        for sgn in (1.0, -1.0):
            def span(a, b):
                return (h + a, h + b) if sgn > 0 else (-h - b, -h - a)
            quad(-0.0128, 0.0128, *span(0.0498, 0.42))                   # above the spider: the bore and the hose
            shell(CAVITY_BACK, *span(0.0085, 0.0502))                    # the cavity, behind the poppet head and the spring
            if opened > 0.02:
                quad(-0.0084, 0.0084, *span(0.0002, 0.0088))             # the throat round the nose
        if opened > 0.02 and d < 0.002:
            quad(-0.0084, 0.0084, -h - 0.0004, h + 0.0004)                # across the joint
    me.from_pydata(V, [], F)
    me.update()
    me = X["flow"].data
    me.clear_geometry()
    V, F = [], []
    if fuel and flowing and opened > 0.02:
        for x in (-0.0072, 0.0072):
            for k in range(30):
                z = 0.30 - ((flow_t * 0.07 + k * 0.024) % 0.72)
                if abs(z) < d / 2 + 0.0005:
                    continue
                b = len(V)
                V.extend([(zc.x + x - 0.0007, zc.y + 0.0008, zc.z + z), (zc.x + x + 0.0007, zc.y + 0.0008, zc.z + z),
                          (zc.x + x + 0.0007, zc.y + 0.0008, zc.z + z + 0.007), (zc.x + x - 0.0007, zc.y + 0.0008, zc.z + z + 0.007)])
                F.append((b, b + 1, b + 2, b + 3))
    me.from_pydata(V, [], F)
    me.update()
    return {"open": opened, "d": d, "seat_u": zc + Vector((0, 0, d / 2 + 0.0085)), "seat_l": zc - Vector((0, 0, d / 2 + 0.0085)),
            "joint": zc}


# ---------------------------------------------------------------- one frame

def _show(objs, on=True):
    for o in objs:
        o.hide_render = not on


def place(ctx, st) -> dict:
    G = ctx["G"]
    _show(ctx["all"], False)
    for k, lo in ctx["L"].items():
        lo.data.energy = 0.0
    pts3 = {}
    info = {}
    if st["set"] == "station":
        kind = st["kind"]
        S = sim.state(kind, st["sim_t"])
        C = ctx["C"]
        show = G["station"] + G["cabinet"]
        car_on = st.get("car", kind in ("main", "whatif"))
        if car_on:
            show += G["car"] + G["pocket"] + G["nozzle"]
        if not (kind == "whatif" and S["tilt"] > 0.001):
            show += G["hose2"]
        show += G["line"] if kind == "whatif" else G["whip"] + G["main"] + G["upper"] + G["lower"]
        if kind != "main":
            show = [o for o in show if o is not ctx["H"]["sock_main"]]
        _show(show)
        cy = S["car_y"] if kind in ("main", "whatif") else 0.0
        C["root"].location = (0.0, cy, 0.0)
        for w in C["wheels"].values():
            w["node"].rotation_euler.x = -cy / g.TYRE_R
        r = sim.run(kind)
        braking = (kind == "main" and r["brake_t"] is not None and st["sim_t"] >= r["brake_t"]) or \
                  (kind == "whatif" and r["tilt_t"] is not None and st["sim_t"] >= r["tilt_t"] + 0.05)
        if C.get("tail") is not None:
            C["tail"].inputs["Emission Strength"].default_value = 9.0 if braking and car_on else 0.0
        ctx["P"]["pivot"].rotation_euler = (-S["tilt"], 0.0, 0.0)
        bpy.context.view_layer.update()
        info.update(place_hoses(ctx, kind, S))
        for k, lo in ctx["L"].items():
            if k.startswith("canopy"):
                lo.data.energy = CANOPY_W
        ctx["W"]["sun"].hide_render = False
        ctx["W"]["bg"].inputs["Strength"].default_value = st.get("world", 1.0)
        info.update(kind=kind, sim_t=round(st["sim_t"], 5), separated=bool(S["separated"]), tilt=round(S["tilt"], 5),
                    car_y=round(cy, 5), braking=bool(braking))
        subject = G["upper"] + G["lower"] + G["whip"] + G["main"] if kind != "whatif" else G["line"] + G["cabinet"]
    else:
        X = ctx["X"]
        _show(G["section"])
        sec = place_section(ctx, st["sep"], st["film_t"], st.get("flow", True), st.get("fuel", True))
        for k, v in SEC_LIGHT.items():
            ctx["L"][k].data.energy = v
        ctx["W"]["sun"].hide_render = True
        ctx["W"]["bg"].inputs["Strength"].default_value = 0.12
        info.update(sep=round(st["sep"], 6), open=round(sec["open"], 5))
        pts3.update({"seat_u": sec["seat_u"], "seat_l": sec["seat_l"], "joint_s": sec["joint"]})
        subject = [o for o in G["section"] if o not in (X["fuel"], X["flow"], X["card"])]
    cm = st["cam"]
    cam = {"loc": tuple(cm["loc"]), "target": tuple(cm["target"]), "lens": cm["lens"], "fstop": cm.get("fstop", 0.0), "roll": cm.get("roll", 0.0)}
    cam = _dof(cam)
    c.apply_cam(ctx["cam"], cam, clip=(0.005, 400.0))
    if st["set"] == "sec":
        lo, tg = Vector(cam["loc"]), Vector(cam["target"])
        dv = (tg - lo).normalized()
        ctx["X"]["card"].matrix_world = Matrix.Translation(tg + dv * 0.5) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.context.view_layer.update()
    for k in ("joint", "upper_c", "lower_c", "nozzle_ball", "cpl_top", "cpl_bot", "tug_a", "tug_b"):
        if k in info:
            pts3[k] = info.pop(k)
    for k in ("whip", "main", "line"):
        info.pop(k, None)
    for k in ("axis",):
        info.pop(k, None)
    for k, v in st.get("points3", {}).items():
        pts3[k] = v
    out = {"set": st["set"], "segment": st.get("segment"), "fstop": cam["fstop"], "subject_box": union_box(ctx, subject),
           "points": {k: proj(ctx, list(v) if isinstance(v, np.ndarray) else v) for k, v in pts3.items()},
           "t": st.get("t"), "u": st.get("u"), "card": st.get("card"),
           "cam": {"loc": [round(x, 5) for x in cam["loc"]], "target": [round(x, 5) for x in cam["target"]], "lens": round(cam["lens"], 4),
                   "roll": round(cam["roll"], 4)}}
    out.update({k: (round(v, 6) if isinstance(v, float) else v) for k, v in info.items()})
    if st.get("part"):
        out["part"] = st["part"]["name"]
        objs = [o for key in st["part"].get("groups", []) for o in G[key]]
        out["part_box"] = [round(v, 4) for v in union_box(ctx, objs)] if objs else [0.0, 0.0, 0.0, 0.0]   # already 0..1
    return out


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


def clip_check(ctx, st) -> list[str]:
    """Pairs of visible meshes of different parts whose surfaces cross (BVH overlap), where at least one of them can move (static
    pieces are placed once, apart). A tyre on the ground, the curb on the pad, the columns and the plinth on the island touch by
    design; the drawn fuel and the studio's card are not parts."""
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in ctx["all"] if not o.hide_render and o.type == "MESH" and o.get("part") not in (None, "fluid", "graphic")
            and len(o.data.polygons)]
    boxes = {o.name: _aabb(o) for o in objs}
    moving = [o for o in objs if o["part"] in DYNAMIC or o["part"].startswith("sec_")]
    bad = []
    seen = set()
    for a in moving:
        la, ha = boxes[a.name]
        for b in objs:
            if a is b or a["part"] == b["part"] or frozenset((a["part"], b["part"])) in ALLOWED:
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
    if a.probe:
        states = json.loads(a.probe.read_text())
        frames = list(range(len(states)))
        get = lambda f: states[f]
    else:
        from benchmarks.fuel_breakaway import fuel_timeline as tl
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
            info["clips"] = clip_check(ctx, st)
            print("FUEL_CLIP " + json.dumps({"frame": f, "segment": st.get("segment"), "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st.get("segment"), "parts": [info]})
            print("FUEL_TELEMETRY " + json.dumps({"frame": f, "segment": st.get("segment"), "part_box": info.get("part_box"),
                                                  "subject_box": info["subject_box"], "fstop": info["fstop"]}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st.get("segment"), "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("FUEL_FILM_FRAME " + json.dumps(rec, default=str), flush=True)
    (a.out / f"fuel-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1, default=str))


if __name__ == "__main__":
    main()
