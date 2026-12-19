"""EP.69 why brakes squeal: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Three sets (squeal_set.py, on EP.59's: vane_set): the red car's front corner on a lift in a workshop (wheel off, or sliding back on), the
disc and caliper cut through the caliper's middle (seen from above), and the bench with a new pad, a worn pad and a steel rule. No text
in the scene. Nothing passes through anything: the pads stop GAP_APP short of the disc, the tab's finger is ground off with the block
once it reaches the disc (squeal_geom.state), the wheel's spokes stay outboard of the caliper (clip_check() measures every frame; the
sparks are effects, not parts). Each frame's record carries the projected boxes of the subject and of the part its line explains, how
much of that part shows (part_visible: rays from the camera), and the overlay's points (the tab's tip).

  blender -b -P benchmarks/brake_squeal/render_squeal_film.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]
          [--telemetry-only] [--clip-check]"""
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
from benchmarks import hook_gate  # noqa: E402
from benchmarks.brake_squeal import squeal_geom as SG  # noqa: E402
from benchmarks.brake_squeal import squeal_set as SS  # noqa: E402
from benchmarks.brake_squeal import squeal_sim as SIM  # noqa: E402
from benchmarks.brake_squeal import squeal_timeline as tl  # noqa: E402
from benchmarks.brake_vanes import vane_geom as G  # noqa: E402
from benchmarks.brake_vanes import vane_set as VS  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress as fd  # noqa: E402

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
LIGHT = {                    # per set: lamp energies (W) and the HDRI's strength (EP.59's)
    "corner": ({"corner_key": 90.0, "corner_rim": 70.0, "corner_back": 20.0, "corner_fill": 14.0}, 0.45),
    "cut": ({"cut_key": 26.0, "cut_rim": 22.0, "cut_fill": 5.0}, 0.18),
    "tabcut": ({"cut_key": 26.0, "cut_rim": 22.0, "cut_fill": 5.0, "cut_back": 8.0}, 0.18),
    "bench": ({"bench_key": 120.0, "bench_rim": 60.0, "bench_fill": 22.0}, 0.55),
}
NOT_PARTS = (None, "fx", "graphic")
TABCUT_3 = (VS.DISC_TO_WORLD @ Matrix.Rotation(SG.TABCUT_ROT, 4, "Z") @ VS.DISC_TO_WORLD.inverted()).to_3x3()
CORE_OUT = ("hose", "banjo", "bleed", "slide pin", "pin bolt", "boot")   # the caliper's casting, not what hides inside or hangs off it
WHEEL_TRAVEL = 0.42          # m along the axle: where the wheel starts when it slides back on


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=None, help="unused (kept for the shared CI workflow)")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    p.add_argument("--clip-check", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_squeal_film.py", "squeal_set.py", "squeal_geom.py", "squeal_sim.py", "squeal_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("brake_vanes/vane_set.py", "brake_vanes/vane_geom.py", "doorhandle/door_real.py", "reentry_shield/film_dress.py",
              "lf02_moon/common.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


def _mesh(objs):
    return [o for o in objs if o.type in ("MESH", "CURVE")]


def _tree(root):
    return _mesh([root] + list(root.children_recursive))


def build(source=None, samples: int = 16, fx: bool = True):
    sc, cam = c.scene_setup(samples, 0.0)
    ctx = {"sc": sc, "cam": cam, "fx": fx}
    sc.cycles.max_bounces = 8
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.blur_glossy = 0.5
    sc.view_settings.look = "AgX - Medium High Contrast"
    fd.grade(sc, bloom=(1.0, 0.12, 0.4), dispersion=0.003)
    ctx["wbg"] = VS.world(sc)
    S = SS.build()
    ctx["S"] = S
    M = S["M"]
    me = bpy.data.meshes.new("Cut backdrop card")                  # the section's backdrop: a card behind what the camera looks at
    me.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(M["backdrop"])
    card = bpy.data.objects.new("Cut backdrop card", me)
    bpy.context.collection.objects.link(card)
    card["part"] = "graphic"
    ctx["card"] = card
    C, K, T, B = S["corner"], S["cut"], S["tabcut"], S["bench"]
    cutters = set(T["cutters"].values())
    ctx["objs"] = {"corner": _tree(C["root"]) + [C["sparks"]], "cut": _tree(K["root"]) + [card],
                   "tabcut": [o for o in _tree(T["root"]) if o not in cutters] + [card], "bench": _tree(B["root"])}
    ctx["all"] = [o for v in ctx["objs"].values() for o in v]
    ctx["groups"] = {}
    return ctx


# ---------------------------------------------------------------- frames of reference

def to_world(mode: str, p) -> Vector:
    if mode == "c":
        return VS.CORNER + Vector(p)
    if mode == "k":
        return VS.CUT + Vector(p)
    if mode == "t":                  # the tab section: the corner frame's point, turned with the section about the axle
        return VS.CUT + TABCUT_3 @ Vector(p)
    if mode == "b":
        return VS.BENCH + Vector((0.0, 0.0, VS.BENCH_Z)) + Vector(p)
    return Vector(p)


def px(ctx, p: Vector) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], p)
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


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


def _dof(cm: dict) -> dict:
    if cm["fstop"] > 0:
        return cm
    u = (Vector(cm["target"]) - Vector(cm["loc"])).length * 1000.0
    n = 0.3 * cm["lens"] ** 2 / (0.03 * u)
    return dict(cm, fstop=round(min(64.0, max(2.8, n)), 2)) if n < 64.0 else cm


# ---------------------------------------------------------------- the sets, per frame

def _show(objs, on=True):
    for o in objs:
        o.hide_render = not on


def _heat(M, key: str, heat: float):
    k, s_ = G.heat_glow(heat)
    nt = M[key].node_tree
    nt.nodes["Heat K"].outputs[0].default_value = k
    nt.nodes["Heat S"].outputs[0].default_value = s_


def _flat(x):
    return _mesh(VS._parts_of([x]))


def part_meshes(ctx, keys) -> list:
    """(object, None) for every shown mesh of the named groups (the still check's interface)."""
    G_ = ctx["groups"]
    return [(o, None) for k in keys for o in G_.get(k, []) if not o.hide_render]


def place(ctx, st) -> dict:
    S = ctx["S"]
    M = S["M"]
    s = st["set"]
    for objs in ctx["objs"].values():
        _show(objs, False)
    energies, world = LIGHT[s]
    dim = G.light_dim(st["heat"])
    for k, lo in S["lamps"].items():
        lo.data.energy = energies.get(k, 0.0) * dim
    ctx["wbg"].inputs["Strength"].default_value = world * dim
    _heat(M, "friction", st["heat"] if not st["scored"] else 0.0)
    _heat(M, "friction_scored", st["heat"] if st["scored"] else 0.0)
    M["tab"].node_tree.nodes["Tab glow"].outputs[0].default_value = st["glow"]
    groups, pts3, extra = {}, {}, {}
    if s == "tabcut":
        T = S["tabcut"]
        T["spin"].matrix_basis = Matrix.Rotation(st["spin"], 4, "Z")
        disc = _flat(T["discs"]["clean"])
        cal = T["caliper"]
        _show(disc + _flat(cal["objs"]) + _flat(T["bracket"]) + [ctx["card"]])
        SS.place_caliper(cal, st["t_block"], st["squeeze"])
        bpy.context.view_layer.update()
        groups = {"disc": disc, "caliper": _flat(cal["objs"]["body"]) + _flat(cal["objs"]["piston"]),
                  "pad_in": _flat(cal["objs"]["pad_in"]), "pad_out": _flat(cal["objs"]["pad_out"]),
                  "tab": [o for o in _flat(cal["objs"]["pad_in"]) if o.name.endswith(" tab")], "bracket": _flat(T["bracket"])}
        x, y, z = SG.tab_tip_disc(st["t_block"], st["squeeze"])
        pts3["tab"] = T["root"].matrix_world @ Vector((x, y, z))
    elif s == "corner":
        C = S["corner"]
        C["spin"].matrix_basis = Matrix.Rotation(st["spin"], 4, "Z")
        disc = _flat(C["discs"]["scored" if st["scored"] else "clean"])
        cal = C["caliper"]
        shown = disc + _flat(C["hub"]) + _flat(cal["objs"]) + _flat(C["knuckle"]) + _flat(C["body"]) + _flat(C["bracket"])
        wheel = _flat(C["wheel"])
        if st.get("wheel_shown"):
            C["wheel_root"].location = (0.0, 0.0, WHEEL_TRAVEL * st["wheel"])
            shown += wheel
        _show(shown)
        SS.place_caliper(cal, st["t_block"], st["squeeze"])            # (after _show: it hides a block worn to nothing)
        if ctx["fx"] and st["sparks"] > 0:
            P, col = SIM.sparks(st["sclock"], st["sparks"])
            SS.spark_mesh(C["sparks"], P, col)
            C["sparks"].hide_render = False
            extra["sparks"] = len(P)
        else:
            SS.spark_mesh(C["sparks"], np.zeros((0, 4, 3)), np.zeros((0, 3)))
            extra["sparks"] = 0
        bpy.context.view_layer.update()
        groups = {"disc": disc, "caliper": _flat(cal["objs"]["body"]) + _flat(cal["objs"]["piston"]),
                  "caliper_core": [o for o in _flat(cal["objs"]["body"]) if not any(k in o.name for k in CORE_OUT)],
                  "pad_in": _flat(cal["objs"]["pad_in"]), "pad_out": _flat(cal["objs"]["pad_out"]),
                  "tab": [o for o in _flat(cal["objs"]["pad_in"]) if o.name.endswith(" tab")], "wheel": wheel if st.get("wheel_shown") else []}
        root = C["root"].matrix_world
        x, y, z = SG.tab_tip_disc(st["t_block"], st["squeeze"])
        pts3["tab"] = root @ Vector((x, y, z))
    elif s == "cut":
        K = S["cut"]
        VS.section_vanes(K["vanes"], G.FRONT, st["spin"])
        cal = K["caliper"]
        shown = K["pieces"] + [K["vanes"]] + _flat(cal["objs"]) + _flat(K["bracket"]) + [ctx["card"]]
        _show(shown)
        SS.place_caliper(cal, st["t_block"], st["squeeze"])
        groups = {"disc": K["pieces"] + [K["vanes"]], "sec_pads": _flat(cal["objs"]["pad_in"]) + _flat(cal["objs"]["pad_out"]),
                  "sec_pad_in": _flat(cal["objs"]["pad_in"]), "caliper": _flat(cal["objs"]["body"]),
                  "sec_plates": [o for o in _flat(cal["objs"]["pad_in"]) + _flat(cal["objs"]["pad_out"]) if o.name.endswith(" backing")]}
    else:
        B = S["bench"]
        shown = list(B["objs"])
        for key in ("new", "worn"):
            if key in st["bench"]:
                shown += B["pads"][key]["objs"]
                groups[f"bench_{key}"] = list(B["pads"][key]["objs"])
                groups[f"bench_{key}_tab"] = [o for o in B["pads"][key]["objs"] if o.name.endswith(" tab")]
        if "rule" in st["bench"]:
            shown += B["rule"]
            groups["rule"] = list(B["rule"])
        _show(shown)
    ctx["groups"] = groups
    cm = st["cam"]
    bpy.context.view_layer.update()
    camd = {"loc": tuple(to_world(cm["mode"], cm["loc"])), "target": tuple(to_world(cm["mode"], cm["target"])), "lens": cm["lens"],
            "fstop": cm["fstop"], "roll": cm["roll"]}
    camd = _dof(camd)
    c.apply_cam(ctx["cam"], camd, clip=(0.002, 200.0))
    if s in ("cut", "tabcut"):
        lo, tg = Vector(camd["loc"]), Vector(camd["target"])
        dv = (tg - lo).normalized()
        ctx["card"].matrix_world = Matrix.Translation(tg + dv * 0.6) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.context.view_layer.update()
    subject = [o for k in st["subject"] for o in groups.get(k, [])]
    info = {"set": s, "segment": st["segment"], "t": st["t"], "u": st["u"], "card": st["card"], "fstop": camd["fstop"],
            "cam": {"loc": [round(v, 5) for v in cm["loc"]], "target": [round(v, 5) for v in cm["target"]], "lens": round(cm["lens"], 4)},
            "t_block": st["t_block"], "squeeze": st["squeeze"], "spin": st["spin"], "sclock": st["sclock"], "scored": st["scored"],
            "wheel": st["wheel"], "glow": st["glow"], "heat": st["heat"], "fx_counts": extra,
            "subject_box": union_box(ctx, subject) if subject else [0.0, 0.0, 0.0, 0.0],
            "points": {k: px(ctx, v) for k, v in pts3.items()}}
    if st["part"]:
        pt = st["part"]
        objs = [o for k in pt["groups"] for o in groups.get(k, []) if not o.hide_render]
        info["part"] = pt["name"]
        if pt.get("pts"):
            P = [to_world(cm["mode"], q) for q in pt["pts"]]
            info["part_box"] = points_box(ctx, P)
            info["part_visible"] = round(visible_share(ctx, objs, points=P), 3)
        else:
            info["part_box"] = points_box(ctx, _world_verts(objs))
            info["part_visible"] = round(visible_share(ctx, objs), 3)
    return info


# ---------------------------------------------------------------- what hides what

_BVH_CACHE: dict = {}


def _bvh(o, dg):
    """The object's surface in world space as a BVH tree; reused while the object has not moved and its points have not changed."""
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
    P = np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box])
    return P.min(0), P.max(0)


def visible_share(ctx, objs, n: int = 160, points=None) -> float:
    """The share of points (spread over these meshes, or the given points) inside the picture that no other solid hides from the
    camera: a ray from the camera to each against every other shown solid (not the effects, not the part itself)."""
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
    occl = [x for x in ctx["all"] if not x.hide_render and x.type == "MESH" and x.get("part") not in NOT_PARTS and x.name not in own
            and len(x.data.polygons)]
    boxes = {x.name: _aabb(x) for x in occl}
    seen = 0
    for p in vis:
        d = p - o
        L = d.length
        dn = d / L
        lo_s = np.minimum(np.array(tuple(o)), np.array(tuple(p))) - 1e-4
        hi_s = np.maximum(np.array(tuple(o)), np.array(tuple(p))) + 1e-4
        hidden = False
        for x in occl:
            lb, hb = boxes[x.name]
            if np.any(hb < lo_s) or np.any(lb > hi_s):
                continue
            hit = _bvh(x, dg).ray_cast(o, dn, L - 2e-4)
            if hit[0] is not None:
                hidden = True
                break
        seen += not hidden
    return seen / len(vis)


# ---------------------------------------------------------------- no part passes through another

def clip_check(ctx, st=None) -> list[str]:
    """Pairs of shown meshes of different parts whose surfaces cross (BVH overlap). Pieces of one part (one casting; a pad's plate,
    shim, block and tab) may overlap; the sparks and the backdrop are not parts."""
    dg = bpy.context.evaluated_depsgraph_get()
    s = st["set"] if st else next(k for k, v in ctx["objs"].items() if any(not o.hide_render for o in v))
    objs = [o for o in ctx["objs"][s] if not o.hide_render and o.type == "MESH" and o.get("part") not in NOT_PARTS
            and len(o.data.polygons)]
    boxes = {o.name: _aabb(o) for o in objs}
    bad = []
    for i, a in enumerate(objs):
        la, ha = boxes[a.name]
        for b_ in objs[i + 1:]:
            if a["part"] == b_["part"]:
                continue
            lb, hb = boxes[b_.name]
            if np.any(ha < lb - 1e-4) or np.any(hb < la - 1e-4):
                continue
            if _bvh(a, dg).overlap(_bvh(b_, dg)):
                bad.append(f"{a.name} x {b_.name}")
    return bad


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
        if a.clip_check or not a.telemetry_only:                       # every rendered frame carries its clip check (no_clipping)
            info["clips"] = clip_check(ctx, st)
            print("SQUEAL_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st["segment"], "parts": [info]})
            print("SQUEAL_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], "part_box": info.get("part_box"),
                                                    "part_visible": info.get("part_visible"), "subject_box": info["subject_box"],
                                                    "fstop": info["fstop"]}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("SQUEAL_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"squeal-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                              indent=1))


if __name__ == "__main__":
    main()
