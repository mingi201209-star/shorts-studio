"""EP.71. Cycles renderer, camera telemetry, mesh contact and occlusion tests."""

from __future__ import annotations

import argparse
import dataclasses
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
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.open_diff import diff_geom as G  # noqa: E402
from benchmarks.open_diff import diff_set as DS  # noqa: E402
from benchmarks.open_diff import diff_timeline as tl  # noqa: E402
from benchmarks.realism import look as RL  # noqa: E402
from benchmarks.realism import params as RP  # noqa: E402
from benchmarks.wheel_off import wheel_set as WS  # noqa: E402

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
from itertools import combinations

from mathutils.bvhtree import BVHTree

from benchmarks import part_contact
from benchmarks.doorhandle import door_real as R

NOT_PARTS = (None, "graphic")
WHEELS = ("front_left", "front_right", "rear_left", "rear_right")
ANCHORS = ("ground", "left", "right", "solid")
JOINTS = [
    part_contact.joint("pin", "cage"),
    *(part_contact.joint(k + "_support", k) for k in WHEELS),
    *(part_contact.joint(k + "_support", "body") for k in WHEELS),
    *(part_contact.joint(k, "ground") for k in WHEELS),
    *(part_contact.joint(k, k + " gear") for k in ("left", "right")),
    *(
        part_contact.joint(k, "cage", G.BUSH, "shaft runs inside the flange bore")
        for k in ("left", "right")
    ),
    *(
        part_contact.joint(p, "pin", G.BUSH, "pinion turns on the hardened pin")
        for p in ("top", "bottom")
    ),
    *(part_contact.joint(p, k + " gear") for p in ("top", "bottom") for k in ("left", "right")),
]
# Coincident surfaces at fixed interfaces. No exemption for meshing teeth.
SEATS = {
    frozenset((j["a"], j["b"]))
    for j in JOINTS
    if j["a"] in WHEELS
    or j["a"].endswith("_support")
    or (j["a"], j["b"]) in (("pin", "cage"), ("left", "left gear"), ("right", "right gear"))
}
# CC0 wheel assemblies include the original embedded hubs.
SEATS.update(frozenset(("body", k)) for k in WHEELS)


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
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha():
    files = [
        "render_diff_film",
        "diff_set",
        "diff_geom",
        "diff_sim",
        "diff_timeline",
        "../part_contact",
        "../realism/look",
        "../realism/params",
    ]
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in files)).hexdigest()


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


def build(source, samples=16, fx=True, trees=False):
    car = DS.sedan(source)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.adaptive_threshold = 0.015
    sc.render.resolution_percentage = 100
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    lot, specks = DS.lot(car)
    lot["car"] = [o for o in car["root"].children_recursive if o.type == "MESH"]
    assembly = DS.hardware()
    hard = [o for o, _, _ in assembly]
    bg = R.pbr("Ink backdrop", (0.009, 0.026, 0.063), 0.83)
    card = DS.surface("Background", bg, -5, 5, -5, 5)
    card["part"] = "graphic"
    lamps = []
    for name, loc, size, power, color in [
        ("Key", (-0.22, -0.25, 0.31), 0.34, 21, (1.0, 0.91, 0.8)),
        ("Fill", (0.25, -0.22, 0.04), 0.27, 9, (0.72, 0.87, 1.0)),
        ("Edge", (0.08, 0.2, 0.24), 0.27, 16, (0.6, 0.82, 1.0)),
    ]:
        o = _lamp(name, size, color)
        _aim(o, loc, (0, 0, 0))
        lamps.append((o, power))
    sky = WS.world(sc, Vector((0.65, 0.73, 0)), sun_elev_deg=19)
    bpy.context.view_layer.update()
    ctx = dict(
        C=car,
        sc=sc,
        cam=cam,
        lot=lot,
        assembly=assembly,
        card=card,
        lamps=lamps,
        sun=sky["sun"],
        specks=specks,
        all=hard + [card] + sum(lot.values(), []),
    )
    ctx["realism"] = RL.upgrade(
        sc,
        cam,
        hard,
        dataclasses.replace(RP.FAST, rim_w=18.0, bevel_mm=0.26, world_seen=1.0),
        world="keep",
    )
    return ctx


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


def screen_box(ctx, objects):
    cam = ctx["cam"]
    p = _world_verts(objects)
    if not len(p):
        return [0.0] * 4
    m = np.array(cam.matrix_world.inverted())
    xyz = p @ m[:3, :3].T + m[:3, 3]
    if xyz[:, 2].max() >= 0:
        return [-1, 2, -1, 2]
    xy = 0.5 - xyz[:, :2] / xyz[:, 2:] * cam.data.lens / 36.0 * np.array([1, 9 / 16])
    return [
        round(float(x), 5) for x in (xy[:, 0].min(), xy[:, 0].max(), xy[:, 1].min(), xy[:, 1].max())
    ]


def tree(o, dg):
    ev = o.evaluated_get(dg)
    me = ev.data
    mw = o.matrix_world
    return BVHTree.FromPolygons(
        [mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]
    )


def visible_share(ctx, objects):
    # Raycast only against the other solids in the cutaway. Deterministic samples.
    dg = bpy.context.evaluated_depsgraph_get()
    cam = ctx["cam"]
    eye = cam.matrix_world.translation
    others = [tree(o, dg) for o in ctx["shown"] if o not in objects]
    pts = _world_verts(objects)
    seen = total = 0
    for p in pts[:: max(1, len(pts) // 180)]:
        v = Vector(p)
        q = world_to_camera_view(ctx["sc"], cam, v)
        if not (0 <= q.x <= 1 and 0 <= q.y <= 1 and q.z > 0):
            continue
        total += 1
        d = v - eye
        seen += not any(
            b.ray_cast(eye, d.normalized(), d.length - 0.0001)[0] is not None for b in others
        )
    return seen / max(1, total)


def place(ctx, st):
    stage = st["set"]
    studio = stage not in ("track", "lot")
    lot, sc, cam = ctx["lot"], ctx["sc"], ctx["cam"]
    cm = st["cam"]
    points = {}
    if studio:
        parts = {"solid"} if stage == "solid" else {"left", "right"}
        if stage in ("sides", "cross", "unit"):
            parts.update(("left gear", "right gear"))
        if stage in ("cross", "unit"):
            parts.update(("pin", "top", "bottom"))
        if stage == "unit" and st["segment"] != "G1-pin":
            parts.add("cage")
        DS.orient(ctx["assembly"], st)
        shown = [o for o, _, _ in ctx["assembly"] if o["part"] in parts]
        groups = {
            "hardware": shown,
            "side gear": [o for o in shown if o["part"] == "left gear"],
            "spider gear": [o for o in shown if o["part"] == "top"],
            "carrier": [o for o in shown if o["part"] == "cage"],
            "open differential": [o for o in shown if o["part"] not in ("left", "right")],
        }
        dv = (Vector(cm["target"]) - Vector(cm["loc"])).normalized()
        ctx["card"].matrix_world = (
            Matrix.Translation(dv * 0.42) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4()
        )
        points["mesh"] = Vector((0.038, 0, 0.038))
        for sign, key in ((1, "right"), (-1, "left")):
            points[key] = Vector((sign * 0.106, 0, 0))
    elif stage == "track":
        shown = lot["track"] + lot["paths"]
        groups = {"lanes": lot["paths"]}
    else:
        transform = DS.drive(ctx, st)
        shown = lot["car"] + lot["ground"]
        if st["mode"] == "ice":
            shown += lot["frozen"] + lot["spray"]
        elif st["mode"] != "straight":
            shown += lot["paths"] + lot["frozen"][1:]
        groups = {"car": lot["car"]}
        cm = dict(cm, **{k: tuple(transform @ Vector(cm[k])) for k in ("loc", "target")})
        for k in WHEELS:
            points[k] = transform @ ctx["C"]["wheels"][k]["base"]
    ctx["groups"], ctx["shown"] = groups, shown
    visible = set(shown)
    if studio:
        visible.add(ctx["card"])
    for o in ctx["all"]:
        if o.hide_render == (o in visible):
            o.hide_render = o not in visible
    for lamp, power in ctx["lamps"]:
        lamp.data.energy = power * 0.20 if studio else 0.0
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = (
        0.16 if studio else 0.9
    )
    ctx["sun"].data.energy = 0 if studio else 4.8
    c.apply_cam(cam, cm, clip=(0.002, 250.0))
    bpy.context.view_layer.update()
    info = {
        k: st[k]
        for k in (
            "t",
            "cam",
            "set",
            "mode",
            "segment",
            "u",
            "card",
            "left",
            "right",
            "carrier",
            "spider",
        )
    }
    info["points"] = {k: px(ctx, v) for k, v in points.items()}
    info["subject_box"] = screen_box(ctx, groups[st["subject"][0]])
    if st["part"]:
        name = st["part"]["name"]
        objs = groups[name]
        info.update(
            part=name,
            part_box=screen_box(ctx, objs),
            part_visible=round(visible_share(ctx, objs), 3),
        )
    return info


def hero(ctx, st):
    if st["part"]:
        return ctx["groups"][st["part"]["name"]]
    if st["set"] == "lot":
        return [o for o in ctx["shown"] if o["part"] == "rear_left"]
    return ctx["groups"][st["subject"][0]]


def no_blur(ctx, st):
    return [o for o in ctx["shown"] if o["part"] == "pin"]


def contact_check(ctx, st=None):
    return part_contact.check(
        ctx["shown"], JOINTS, ANCHORS, free=("spray",) if st and st["mode"] == "ice" else ()
    )


def clip_check(ctx, st=None):
    dg = bpy.context.evaluated_depsgraph_get()
    objects = ctx["shown"]
    bounds = {}
    for o in objects:
        box = np.array([tuple(o.matrix_world @ Vector(p)) for p in o.bound_box])
        bounds[o] = box.min(axis=0), box.max(axis=0)
    bad, trees = [], {}
    for a, b in combinations(objects, 2):
        if a["part"] == b["part"] or frozenset((a["part"], b["part"])) in SEATS:
            continue
        lo, hi = bounds[a]
        l, h = bounds[b]
        if np.any(hi < l) or np.any(h < lo):
            continue
        for o in (a, b):
            if o not in trees:
                trees[o] = tree(o, dg)
        if trees[a].overlap(trees[b]):
            bad.append(f"{a.name} x {b.name}")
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
    rec = RL.render_frame(
        S,
        pose_at,
        f,
        tl.FPS,
        segment_of=lambda g: tl.frame_state(max(0, min(n - 1, g)), segs)["segment"],
        hero=hero(ctx, st),
        path=path,
        last=n - 1,
        no_blur=no_blur(ctx, st),
    )
    return holder.get(f) or place(ctx, st), {
        k: rec.get(k) for k in ("dof", "keyed", "kept_sharp", "blur_from", "render_seconds")
    }


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples, trees=not a.no_trees)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = (
        round(FRAME[0] * a.res_scale),
        round(FRAME[1] * a.res_scale),
    )
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        if a.telemetry_only:
            info = place(ctx, st)
            info["gaps"] = contact_check(ctx, st)
            if a.clip_check:
                info["clips"] = clip_check(ctx, st)
            out.append({"frame": f, "segment": st["segment"], "parts": [info]})
            print(
                "DIFF_TELEMETRY "
                + json.dumps(
                    {
                        "frame": f,
                        "segment": st["segment"],
                        "part_box": info.get("part_box"),
                        "part_visible": info.get("part_visible"),
                        "subject_box": info["subject_box"],
                        "clips": info.get("clips"),
                    }
                ),
                flush=True,
            )
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        place(ctx, st)
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip check)
        info["gaps"] = contact_check(ctx, st)
        print(
            "DIFF_CLIP "
            + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"]}),
            flush=True,
        )
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {
            "frame": f,
            "segment": st["segment"],
            "split": False,
            "parts": [info],
            "render_seconds": round(time.time() - t0, 1),
        }
        out.append(rec)
        print("DIFF_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"diff-film-frames-{frames[0]:05d}.json").write_text(
        json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1)
    )


if __name__ == "__main__":
    main()
