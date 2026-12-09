"""EP.59 why a brake disc is hollow: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Three sets (vane_set.py): the car's front corner in a real workshop (wheel off: the vented disc on its hub, the floating caliper and
its bracket, the knuckle, the strut, the wheel arch), the cutaway studio (the disc with a quarter cut out, or with its outboard plate
opened over a window that stays put while the disc turns under it; a solid rear disc beside it), and the bench with the curved-vane
left and right discs. No text in the scene. Nothing passes through anything: the pads stop GAP_APP short of the disc, the piston and
the fingers PUSH_GAP short of the pads, the window's lid lifts away from the hat it sits beside (clip_check() measures every frame).
Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup) and the
overlay's points.

  blender -b -P benchmarks/brake_vanes/render_vane_film.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]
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
from benchmarks.brake_vanes import vane_geom as G
from benchmarks.brake_vanes import vane_set as VS
from benchmarks.brake_vanes import vane_timeline as tl
from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import film_dress as fd

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
LIGHT = {                    # per set: lamp energies (W) and the HDRI's strength
    "corner": ({"corner_key": 90.0, "corner_rim": 70.0, "corner_back": 20.0, "corner_fill": 14.0}, 0.45),
    "cut": ({"cut_key": 55.0, "cut_rim": 45.0, "cut_fill": 10.0}, 0.18),
    "bench": ({"bench_key": 120.0, "bench_rim": 60.0, "bench_fill": 22.0}, 0.55),
}
AIR_COOL = np.array((0.30, 0.85, 1.0))
AIR_HOT = np.array((1.0, 0.42, 0.10))
GOLDEN = 0.6180339887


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
    for f in ("render_vane_film.py", "vane_set.py", "vane_geom.py", "vane_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "reentry_shield/film_dress.py", "lf02_moon/common.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


def _mesh(objs):
    return [o for o in objs if o.type in ("MESH", "CURVE")]


def _tree(root):
    return _mesh([root] + list(root.children_recursive))


def _flat(x):
    return _mesh(VS._parts_of([x]))


def build(samples: int):
    sc, cam = c.scene_setup(samples, 0.0)
    ctx = {"sc": sc, "cam": cam}
    sc.cycles.max_bounces = 8
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.blur_glossy = 0.5
    sc.view_settings.look = "AgX - Medium High Contrast"
    fd.grade(sc, bloom=(1.0, 0.12, 0.4), dispersion=0.003)
    ctx["wbg"] = VS.world(sc)
    S = VS.build()
    ctx["S"] = S
    M = S["M"]
    # the studio's backdrop: a card that always faces the camera from 0.6 m behind what it looks at
    me = bpy.data.meshes.new("Cut backdrop card")
    me.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(M["backdrop"])
    card = bpy.data.objects.new("Cut backdrop card", me)
    bpy.context.collection.objects.link(card)
    ctx["card"] = card
    S["cut"]["backdrop"].hide_render = True
    C, K, B = S["corner"], S["cut"], S["bench"]
    ctx["objs"] = {"corner": _tree(C["root"]), "cut": _tree(K["root"]) + _tree(K["rear_root"]) + [card], "bench": _tree(B["root"])}
    ctx["painted"] = [o for o in _flat(C["caliper"]["whole"]["objs"]["body"]) if o.data.materials and o.data.materials[0] == M["caliper"]]
    ctx["air_paths"] = {}
    return ctx


# ---------------------------------------------------------------- frames of reference

def to_world(ctx, mode: str, p) -> Vector:
    if mode == "c":
        return VS.CORNER + Vector(p)
    if mode == "k":
        return VS.CUT + Vector(p)
    if mode == "b":
        return VS.BENCH + Vector((0.0, 0.0, VS.BENCH_Z)) + Vector(p)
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


# ---------------------------------------------------------------- the air through the channels

def _path(ctx, d: G.Disc, i: int) -> np.ndarray:
    key = (d.name, i)
    if key not in ctx["air_paths"]:
        ctx["air_paths"][key] = G.air_path(d, i)
    return ctx["air_paths"][key]


def air_dashes(ctx, d: G.Disc, t: float, warm: bool, per_channel: int = 1, cull_spin: float | None = None) -> list:
    """Glowing dashes riding each channel's path (disc frame: they turn with the disc). Each channel carries `per_channel` dashes a
    fifth of the path long, moving 0.9 of the path a second, staggered by the golden ratio. With cull_spin (the disc's angle, at the
    car's corner) no dash is drawn where the caliper and its bracket sit."""
    out = []
    L = 0.2
    for i in range(d.vanes):
        P = _path(ctx, d, i)
        s = P[:, 3]
        for j in range(per_channel):
            head = (0.9 * t + GOLDEN * i + j / per_channel) % 1.0
            s0, s1 = max(0.0, head - L), head
            if s1 - s0 < 0.04:
                continue
            ss = np.linspace(s0, s1, 14)
            xyz = np.stack([np.interp(ss, s, P[:, q]) for q in range(3)], 1)
            if cull_spin is not None:
                ang = (np.arctan2(xyz[:, 1], xyz[:, 0]) + cull_spin - G.PHI_C + math.pi) % (2 * math.pi) - math.pi
                rr = np.hypot(xyz[:, 0], xyz[:, 1])
                keep = ~((np.abs(ang) < 0.48) & (rr > 0.094))
                runs, cur = [], []
                for q in range(len(ss)):
                    if keep[q]:
                        cur.append(q)
                    elif cur:
                        runs.append(cur)
                        cur = []
                if cur:
                    runs.append(cur)
            else:
                runs = [list(range(len(ss)))]
            for run in runs:
                if len(run) < 3:
                    continue
                k = ss[run][:, None]
                col = AIR_COOL + (AIR_HOT - AIR_COOL) * np.clip((k - 0.45) / 0.5, 0.0, 1.0) if warm else np.tile(AIR_COOL, (len(run), 1))
                out.append((xyz[run], col))
    return out


# ---------------------------------------------------------------- the sets, per frame

def _show(objs, on=True):
    for o in objs:
        o.hide_render = not on


def _heat(M, key: str, heat: float):
    k, S_ = G.heat_glow(heat)
    nt = M[key].node_tree
    nt.nodes["Heat K"].outputs[0].default_value = k
    nt.nodes["Heat S"].outputs[0].default_value = S_


def _lid(u: float) -> Matrix:
    """The window's lid: out along the axle 35 mm (clear of the hat's top), then up and away; it only ever moves away from the hat."""
    k1 = tl._ease(u / 0.35)
    k2 = tl._ease((u - 0.25) / 0.75)
    return Matrix.Translation((0.0, -0.35 * k2, 0.035 * k1)) @ Matrix.Rotation(-0.5 * k2, 4, "X")


def place(ctx, st) -> dict:
    S = ctx["S"]
    M = S["M"]
    s = st["set"]
    for k, objs in ctx["objs"].items():
        _show(objs, False)
    energies, world = LIGHT[s]
    energies = dict(energies, **st.get("light", {}))
    dim = G.light_dim(max(st["heat"], st["heat_rear"]))
    for k, lo in S["lamps"].items():
        lo.data.energy = energies.get(k, 0.0) * dim
    ctx["wbg"].inputs["Strength"].default_value = world * dim
    _heat(M, "friction", st["heat"])
    _heat(M, "friction_rear", st["heat_rear"])
    pts = {}
    if s == "corner":
        C = S["corner"]
        d = G.FRONT if st["disc"] == "front" else G.CURVED_L
        C["spin"].matrix_basis = Matrix.Rotation(st["spin"], 4, "Z")
        grp = C["caliper"]["whole"]
        shown = (_flat(C["discs"][st["disc"]]) + _flat(C["hub"]) + _flat(grp["objs"]) + _flat(C["knuckle"]) + _flat(C["body"])
                 + _flat(C["bracket"]))
        if st["arrow"]:
            shown += _flat(C["arrow"])
        cs = G.caliper_state(G.FRONT, st["squeeze"])
        for key in ("body", "piston", "pad_in", "pad_out"):
            grp["parents"][key].location = (0.0, 0.0, cs[key])
        paint = M["caliper_red"] if st["paint"] == "red" else M["caliper"]
        for o in ctx["painted"]:
            o.data.materials[0] = paint
        if st["air"] > 0:
            VS.air_mesh(C["air"], air_dashes(ctx, d, st["film_t"], st["warm"], cull_spin=st["spin"]))
            shown.append(C["air"])
        _show(shown)
        bpy.context.view_layer.update()                                  # the moved parents' matrices, for the drawn points
        subject = _flat(C["discs"][st["disc"]])
        root = C["root"].matrix_world
        if st["overlay"] == "pressure":
            body = grp["parents"]["body"].matrix_world
            pts["hose"] = [body @ Vector(tuple(p)) for p in VS.hose_path()[::-1]]
        if st["overlay"] == "force":
            pc = -G.PISTON_RC
            zin = G.pad_z(G.FRONT, cs["gap"])["in_bp"][0]
            zout = G.pad_z(G.FRONT, cs["gap"])["out_bp"][1]
            pts["force"] = [root @ Vector((pc, 0.0, zin - 0.045)), root @ Vector((pc, 0.0, zin - 0.012)),
                            root @ Vector((pc, 0.0, zout + 0.045)), root @ Vector((pc, 0.0, zout + 0.012))]
        if st["overlay"] == "grip":
            g = st["grip"]
            z = G.FRONT.thick + 0.016
            pts["grip"] = [root @ Vector((-0.168, -0.075 * g, z)), root @ Vector((-0.168, 0.075 * g, z))]
    elif s == "cut":
        K = S["cut"]
        K["spin"].matrix_basis = Matrix.Rotation(st["spin"], 4, "Z")
        rear = {"rear_wedge": ["rear_wedge"]}
        which = {"window": ["window"], "curved": ["curved"], "wedge": ["wedge"], "rear": ["rear"], "pair": ["full", "rear"],
                 "section": [], **rear}[st["disc"]]
        shown = []
        if st["disc"] == "section":
            X = K["section"]
            VS.section_vanes(X["vanes"], G.FRONT, st["spin"])
            cs = G.caliper_state(G.FRONT, st["squeeze"])
            for key in ("body", "piston", "pad_in", "pad_out"):
                X["parents"][key].location = (0.0, 0.0, cs[key])
            shown += X["pieces"] + [X["vanes"]] + _flat(X["caliper"]) + _flat(X["bracket"])
            if st["overlay"] == "force":
                root = K["root"].matrix_world
                pc = -G.PISTON_RC
                zin = G.pad_z(G.FRONT, cs["gap"])["in_bp"][0]
                zout = G.pad_z(G.FRONT, cs["gap"])["out_bp"][1]
                pts["force"] = [root @ Vector((pc, 0.0, zin - 0.045)), root @ Vector((pc, 0.0, zin - 0.012)),
                                root @ Vector((pc, 0.0, zout + 0.045)), root @ Vector((pc, 0.0, zout + 0.012))]
        for w in which:
            shown += [o for o in _flat(K["discs"][w]) if not o.name.endswith(" lid") or st["lid_on"]]
        for w in ("window", "curved"):
            for o in _flat(K["discs"][w]):
                if o.name.endswith(" lid"):
                    o.matrix_basis = _lid(st["lid"])
        if st["air"] > 0 and st["disc"] in ("window", "curved"):
            d = G.FRONT if st["disc"] == "window" else G.CURVED_L
            VS.air_mesh(K["air"], air_dashes(ctx, d, st["film_t"], st["warm"], per_channel=2 if st["warm"] and d.sweep else 1))
            shown.append(K["air"])
        shown.append(ctx["card"])
        _show(shown)
        subject = [o for o in shown if o is not ctx["card"] and o is not K["air"] and not o.name.endswith(" lid")]
        if st["overlay"] == "plates":
            d = G.FRONT
            a = tl.WEDGE_FACE
            ca, sa = math.cos(a), math.sin(a)
            bpy.context.view_layer.update()                              # the spin's matrix for this frame, not the last one drawn
            root = K["spin"].matrix_world
            ring = lambda z0, z1: [root @ Vector((r * ca, r * sa, z)) for r, z in ((d.r_in, z0), (d.r_out, z0), (d.r_out, z1), (d.r_in, z1),
                                                                                   (d.r_in, z0))]
            pts["plate_in"] = ring(0.0004, d.t_in - 0.0004)
            pts["plate_out"] = ring(d.z_vent1 + 0.0004, d.thick - 0.0004)
        if st["overlay"] == "solid":                                     # the rear disc's one slab, traced the same way
            d = G.SOLID
            a = tl.WEDGE_FACE
            ca, sa = math.cos(a), math.sin(a)
            root = K["rear_root"].matrix_world
            pts["solid"] = [root @ Vector((r * ca, r * sa, z)) for r, z in ((d.r_in, 0.0004), (d.r_out, 0.0004), (d.r_out, d.t_in - 0.0004),
                                                                            (d.r_in, d.t_in - 0.0004), (d.r_in, 0.0004))]
    else:
        B = S["bench"]
        shown = _flat(B["objs"])
        for key, D in B["discs"].items():
            D["spin"].matrix_basis = Matrix.Rotation(D["turn"] + D["sign"] * st["spin"], 4, "Z")
            shown += [o for o in _flat(D["objs"]) if not o.name.endswith(" lid")]
            if st["arrows"]:
                shown += _flat(D["arrow"])
        m = st["mirror"]
        B["mirror"].scale = (1.0, max(0.001, m), 1.0)
        if m > 0.01:
            shown.append(B["mirror"])
        _show(shown)
        subject = [o for D in B["discs"].values() for o in _flat(D["objs"]) if not o.hide_render]
    cm = st["cam"]
    bpy.context.view_layer.update()
    cam = {"loc": tuple(to_world(ctx, cm["mode"], cm["loc"])), "target": tuple(to_world(ctx, cm["mode"], cm["target"])), "lens": cm["lens"],
           "fstop": cm["fstop"], "roll": cm["roll"]}
    cam = _dof(cam)
    c.apply_cam(ctx["cam"], cam, clip=(0.002, 200.0))
    if s == "cut":                                                       # the backdrop card squarely behind the subject
        lo, tg = Vector(cam["loc"]), Vector(cam["target"])
        dv = (tg - lo).normalized()
        ctx["card"].matrix_world = Matrix.Translation(tg + dv * 0.6) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bpy.context.view_layer.update()
    pts = {k: [px(ctx, w) for w in v] for k, v in pts.items()}
    info = {"set": s, "disc": st["disc"], "caliper": st["caliper"], "paint": st["paint"], "t": st["t"], "u": st["u"], "spin": st["spin"], "squeeze": st["squeeze"], "heat": st["heat"],
            "heat_rear": st["heat_rear"], "lid": st["lid"], "mirror": st["mirror"], "grip": st["grip"], "air": st["air"], "warm": st["warm"],
            "arrow": st["arrow"], "arrows": st["arrows"], "overlay": st["overlay"], "card": st["card"], "fstop": cam["fstop"],
            "cam_mode": cm["mode"], "subject_box": union_box(ctx, subject), "points": pts}
    if st["part"]:
        info["part"] = st["part"]["name"]
        info["part_box"] = part_box(ctx, st["part"])
    return info


# ---------------------------------------------------------------- no part passes through another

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


def clip_check(ctx, s: str) -> list[str]:
    """Pairs of visible meshes of different parts whose surfaces cross (BVH overlap). Pieces of one part (one casting: the plates, the
    vanes and the hat; the caliper body; a pad and its shim) may overlap; the air streaks and the drawn arrows are not parts."""
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in ctx["objs"][s] if not o.hide_render and o.type == "MESH" and o.get("part") not in (None, "air", "graphic")]
    trees = {o.name: _bvh(o, dg) for o in objs}
    bad = []
    for i, a in enumerate(objs):
        for b in objs[i + 1:]:
            if a["part"] == b["part"]:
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
            print("VANE_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st["segment"], "parts": [info]})
            print("VANE_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], "part_box": info.get("part_box"),
                                                  "subject_box": info["subject_box"], "fstop": info["fstop"]}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("VANE_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"vane-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1))


if __name__ == "__main__":
    main()
