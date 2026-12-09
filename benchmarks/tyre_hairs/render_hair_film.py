"""EP.57 the rubber hairs on a new tyre: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Five sets (hair_set.py): the yard (a new tyre on asphalt under the HDRI sky), the curing press (nine tread segments, the side plates,
the platens), the macro cutaway across the tread (mould steel, rubber, bladder, the vent bore and the thread rising in it), the
spring vent cutaway, and the trimming spindle. No text in the scene. Nothing passes through anything: the rubber stops GAP short of
the steel, the hairs grow only as far as the mould has pulled back, the trimmer cuts a hair before it reaches the blade
(clip_check() measures it). Each frame's record carries the projected boxes of the subject and of the part its line explains
(hook_gate.part_closeup) and the overlay's points.

  blender -b -P benchmarks/tyre_hairs/render_hair_film.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]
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
from benchmarks import hook_gate
from benchmarks.doorhandle import door_real as R
from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import film_dress as fd
from benchmarks.tyre_hairs import hair_geom as G
from benchmarks.tyre_hairs import hair_set as HS
from benchmarks.tyre_hairs import hair_timeline as tl

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM = Vector((-0.7, -1.0, 0.0))
LIGHT = {                    # per set: lamp energies (W) and the HDRI's strength (the macro lamps sit 5-15 cm off their subject)
    "yard": ({}, 1.0),
    "press": ({"press_key": 140.0, "press_rim": 120.0, "press_fill": 25.0}, 0.02),
    "trim": ({"trim_key": 90.0, "trim_rim": 70.0}, 0.02),
    "sect": ({"sect_key": 0.35, "sect_fill": 0.25}, 0.0),
    "valve": ({"valve_key": 0.07, "valve_fill": 0.025}, 0.0),
}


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
    for f in ("render_hair_film.py", "hair_set.py", "hair_geom.py", "hair_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "reentry_shield/film_dress.py", "lf02_moon/common.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


def _mesh(objs):
    return [o for o in objs if o.type in ("MESH", "CURVE")]


def _tree(root):
    return _mesh([root] + list(root.children_recursive))


def build(samples: int):
    sc, cam = c.scene_setup(samples, 0.0)
    ctx = {"sc": sc, "cam": cam}
    R.world(sc, SUN_FROM)
    ctx["ground"] = R.ground([(0.0, 0.0)], size=60.0)
    sc.cycles.max_bounces = 8
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.blur_glossy = 0.5
    sc.view_settings.look = "AgX - Medium High Contrast"
    fd.grade(sc, bloom=(1.0, 0.12, 0.4), dispersion=0.003)
    S = HS.build()
    ctx["S"] = S
    back = {k: [o for o in bpy.data.objects if o.name.startswith(f"{k} backdrop")] for k in ("press", "trim", "sect", "valve")}
    ctx["objs"] = {"yard": _tree(S["yard"]["root"]) + list(ctx["ground"]),
                   "press": _tree(S["press"]["root"]) + back["press"], "trim": _tree(S["trim"]["root"]) + back["trim"],
                   "sect": [o for o in _tree(S["sect"]["root"]) if not o.name.startswith("Vent cutter")] + back["sect"],
                   "valve": _tree(S["valve"]["root"]) + back["valve"]}
    ctx["wbg"] = sc.world.node_tree.nodes["Background"]
    ctx["press_vents"] = [o for o in bpy.data.objects if o.name.startswith("Segment") and o.name.endswith("vents")]
    return ctx


# ---------------------------------------------------------------- frames of reference

def to_world(ctx, mode: str, p) -> Vector:
    S = ctx["S"]
    if mode == "t":                                                      # the yard tyre (rides along as it rolls)
        return S["yard"]["root"].matrix_world @ Vector(p)
    if mode == "p":                                                      # the press: world axes centred on the tyre (lying flat)
        return HS.PRESS + Vector((0.0, 0.0, 0.62)) + Vector(p)
    if mode == "m":                                                      # the trimmer: world axes centred on the hub (axle = y)
        return HS.TRIM + Vector((0.0, 0.0, G.R + 0.24)) + Vector(p)
    if mode == "s":
        return HS.SECT + Vector(p)
    if mode == "v":
        return HS.VALVE + Vector(p)
    return Vector(p)


def px(ctx, p: Vector) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], p)
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def union_box(ctx, objs) -> list[float]:
    boxes = []
    for o in objs:
        if o.hide_render or o.type not in ("MESH", "CURVE"):
            continue
        bb = [Vector(v) for v in o.bound_box]
        lo = [min(v[i] for v in bb) for i in range(3)]
        hi = [max(v[i] for v in bb) for i in range(3)]
        boxes.append(hook_gate.project_box(ctx["sc"], ctx["cam"], o.matrix_world, lo, hi))
    if not boxes:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)]


def part_box(ctx, pt) -> list[float]:
    xs, ys = [], []
    for p in pt["pts"]:
        uv = world_to_camera_view(ctx["sc"], ctx["cam"], to_world(ctx, pt["mode"], p))
        xs.append(uv.x)
        ys.append(1.0 - uv.y)
    return [round(min(xs), 4), round(max(xs), 4), round(min(ys), 4), round(max(ys), 4)]


def _dof(cam: dict) -> dict:
    if cam["fstop"] > 0:
        return cam
    u = (Vector(cam["target"]) - Vector(cam["loc"])).length * 1000.0
    n = 0.3 * cam["lens"] ** 2 / (0.03 * u)
    return dict(cam, fstop=round(min(64.0, max(2.8, n)), 2)) if n < 64.0 else cam


# ---------------------------------------------------------------- the sets, per frame

def _hair_scale(n, k):
    return np.full(n, max(0.0, min(1.0, k)))


def place(ctx, st) -> dict:
    S = ctx["S"]
    s = st["set"]
    for k, objs in ctx["objs"].items():
        c.show(objs, k == s)
    energies, world = LIGHT[s]
    for k, lo in S["lamps"].items():
        lo.data.energy = energies.get(k, 0.0) * st.get("dim", 1.0)      # a close look at bright aluminium: the lamps turned down
    ctx["wbg"].inputs["Strength"].default_value = world
    pts = {}
    if s == "yard":
        Y = S["yard"]
        a = st["roll"]
        Y["root"].matrix_basis = (Matrix.Translation(HS.YARD + Vector((0, 0, -HS.GROUND_Z))) @ Matrix.Rotation(math.radians(-28), 4, "Z")
                                  @ Matrix.Translation((a * G.R, 0.0, 0.0)))
        n = len(Y["paths"])
        HS.settle(Y, a, _hair_scale(n, 1.0 - st["wear"]))
        c.show([Y["hairs"]], st["wear"] < 0.999)
        subject = [Y["rubber"]]
    elif s == "press":
        P = S["press"]
        o = st["open"]
        for sg in P["segs"]:
            sg["slide"].location = tuple(0.09 * o * sg["dir"])
        P["top_slide"].location = (0.0, 0.25 * o, 0.0)                  # the axle frame's y is up
        P["top_platen"].location = (0.0, 0.0, 0.25 * o)
        ty = P["tyre"]
        grown = min(1.0, 0.09 * o / 0.0125) * st["hairs"]                 # a hair never longer than the gap the segment has opened
        HS.set_hairs(ty, _hair_scale(len(ty["paths"]), grown))
        c.show([ty["hairs"]], grown > 0.01)
        c.show([ty["rubber"]], st["hairs"] > 0.0 or o < 0.999)            # D1: the cured tyre lifted out, the empty mould
        subject = [ty["rubber"]] + [x for sg in P["segs"] for x in sg["slide"].children]
    elif s == "trim":
        T = S["trim"]
        a = st["spin"]
        T["spin"].matrix_basis = Matrix.Translation((0.0, 0.0, G.R + 0.24)) @ Matrix.Rotation(a, 4, "Y")
        HS.set_hairs(T["tyre"], G.trim_scale(T["tyre"]["paths"], a))
        subject = [T["tyre"]["rubber"], T["blade"]]
    elif s == "sect":
        HS.update_sect(S, st["level"], st["spew"])
        Sc = S["sect"]
        Sc["mould"].location = (0.0, 0.0, 0.02 * st["lift"])
        subject = [Sc["rubber"], Sc["mould"]]
        lvl = st["level"]
        if st["overlay"] == "air":
            pts["air"] = []
            for x0, x1 in G.air_pockets(lvl):                               # each trapped pocket: points along its middle
                xs = np.linspace(x0, x1, max(2, int((x1 - x0) / 0.0015)))
                zs = 0.5 * (G.mould_face(xs) + G.rubber_top(xs, lvl))
                pts["air"] += [to_world(ctx, "s", (float(x), 0.0, float(z))) for x, z in zip(xs, zs)]
        if st["overlay"] == "vent_air":
            z0 = float(G.mould_face(np.array([0.0]))[0])
            pts["vent_air"] = [to_world(ctx, "s", (0.0, 0.0, z0 + 0.001 * i)) for i in range(10)]
    else:
        closed = HS.update_valve(S, st["level"])
        Vv = G.Valve
        subject = [S["valve"]["rubber"]] + _tree(S["valve"]["head"])
        if st["overlay"] == "valve_air":
            hb = Vv.head_bottom(closed)
            ring = [(Vv.HEAD_R + 0.0001, hb + 0.0001), (Vv.HEAD_R + 0.00005, Vv.HEAD_T + 0.0003), (0.0008, Vv.HEAD_T + 0.0012),
                    (0.0007, Vv.SHOULDER_Z - 0.0006), (0.0004, Vv.SHOULDER_Z + 0.0008)]
            pts["valve_air"] = [to_world(ctx, "v", (sgn * x, 0.0, z)) for sgn in (-1, 1) for x, z in ring]
        pts["closed"] = round(closed, 4)
    cm = st["cam"]
    bpy.context.view_layer.update()
    cam = {"loc": tuple(to_world(ctx, cm["mode"], cm["loc"])), "target": tuple(to_world(ctx, cm["mode"], cm["target"])), "lens": cm["lens"],
           "fstop": cm["fstop"]}
    cam = _dof(cam)
    c.apply_cam(ctx["cam"], cam, clip=(0.0005, 200.0))
    bpy.context.view_layer.update()
    pts = {k: [px(ctx, w) for w in v] if isinstance(v, list) else v for k, v in pts.items()}
    info = {"set": s, "t": st["t"], "u": st["u"], "roll": st["roll"], "wear": st["wear"], "open": st["open"], "level": st["level"],
            "spew": st["spew"], "lift": st["lift"], "spin": st["spin"], "overlay": st["overlay"], "card": st["card"], "fstop": cam["fstop"],
            "cam_mode": cm["mode"], "subject_box": union_box(ctx, subject), "points": pts}
    if st["part"]:
        info["part"] = st["part"]["name"]
        info["part_box"] = part_box(ctx, st["part"])
    return info


# ---------------------------------------------------------------- no part passes through another

def clip_check(ctx, s: str) -> list[str]:
    """Pairs of visible meshes in the set whose surfaces cross (BVH overlap), skipping pairs that are meant to touch (a hair rooted in
    its tyre; a bead cone on the bead seat)."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in ctx["objs"][s] if not o.hide_render and o.type == "MESH" and "floor" not in o.name.lower()
            and "backdrop" not in o.name and "Asphalt" not in o.name]
    trees = {}
    for o in objs:
        trees[o.name] = BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.evaluated_get(dg).data.vertices],
                                             [tuple(p.vertices) for p in o.evaluated_get(dg).data.polygons])
    meant = (("hairs", "rubber"), ("Bead cone", "rubber"), ("Bead cone", "Spindle"), ("Segment", "vents"), ("Valve spring", "Vent body"),
             ("Valve spring", "Valve head"), ("Section thread", "Section rubber"), ("Column", "Crosshead"), ("Column", "Press bed"),
             ("Upright", "Trimmer base"), ("Upright", "Spindle"), ("Arm post", "Trimmer base"), ("Blade holder", "Trim blade"),
             ("Blade holder", "Arm beam"), ("Arm post", "Arm beam"))
    bad = []
    for i, a in enumerate(objs):
        for b in objs[i + 1:]:
            if any((x in a.name and y in b.name) or (x in b.name and y in a.name) for x, y in meant):
                continue
            if a.name.split(" ")[0] == b.name.split(" ")[0] == "Segment" and a.parent == b.parent:
                continue
            if trees[a.name].overlap(trees[b.name]):
                bad.append(f"{a.name} x {b.name}")
    return bad


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.samples)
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
            info["clips"] = clip_check(ctx, st["set"])
            print("HAIR_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st["segment"], "parts": [info]})
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("HAIR_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"hair-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1))


if __name__ == "__main__":
    main()
