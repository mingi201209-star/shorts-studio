"""EP.72. Cycles renderer, camera telemetry, mesh contact and occlusion tests."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.blade_fuse import fuse_finish as F
from benchmarks.blade_fuse import fuse_geom as G
from benchmarks.blade_fuse import fuse_look as FL
from benchmarks.blade_fuse import fuse_set as DS
from benchmarks.blade_fuse import fuse_timeline as tl
from benchmarks.realism import look as RL
from benchmarks.realism import params as RP
from benchmarks.wheel_off import wheel_set as WS

LOOK = replace(RP.QUALITY, **F.LOOK)
FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
from itertools import combinations

from mathutils.bvhtree import BVHTree

from benchmarks import part_contact
from benchmarks.blade_fuse import fuse_say_show as sync

NOT_PARTS = (None, "graphic")


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    p.add_argument("--clip-check", action="store_true")
    p.add_argument("--no-trees", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha():
    files = [
        "render_fuse_film",
        "fuse_set",
        "fuse_finish",
        "fuse_look",
        "fuse_geom",
        "fuse_sim",
        "fuse_say_show",
        "fuse_timeline",
        "../part_contact",
        "../realism/look",
        "../realism/params",
    ]
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in files)).hexdigest()


def _aim(o, loc, target):
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


# Each mesh gets a unique part ID. The physical seats come from the builder,
# including hardware on the backplate and both sides of the ruptured stamping.
JOINTS = []
ANCHORS = G.ANCHORS


def build(source, samples=32, fx=True, trees=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.render.resolution_x, sc.render.resolution_y = FRAME
    sc.render.resolution_percentage = 100
    sc.render.image_settings.color_mode = "RGB"
    sc.cycles.max_bounces = 5
    cam = bpy.data.objects.new("Harness camera", bpy.data.cameras.new("Macro"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.clip_start = 0.0002
    cam.data.clip_end = 25.0
    assembly = DS.Parts().build()
    worn = FL.dress(assembly)
    JOINTS[:] = [part_contact.joint(a, b) for a, b in assembly.seats]
    if not set(ANCHORS).issubset(assembly.items):
        raise ValueError("missing structural support")
    parts = list(assembly.items.values())
    bpy.context.view_layer.update()
    ctx = {"sc": sc, "cam": cam, "assembly": assembly, "groups": assembly.groups}
    ctx["realism"] = RL.upgrade(sc, cam, parts, R=LOOK, world="workshop")
    ctx["realism"].report["wear"].update(worn)
    return ctx


def hero(ctx, st):
    group = ctx["groups"][st["part"]["name"]]
    result = [o for o in group if not o.hide_render]
    if not result:
        raise ValueError("missing hero " + st["segment"])
    return result


def no_blur(ctx, st):
    return [o for o in ctx["shown"] if o.name.startswith(("index", "bolt", "link", "tab"))]


def contact_check(ctx, st=None):
    st = st or ctx["state"]
    seats = G.loaded_seats(st)
    objs = ctx["shown"]
    names = {ob.name for ob in objs}
    problems = [f"{a} ~ {b}: missing support" for a, b in seats if a not in names or b not in names]
    if not names.intersection(ANCHORS):
        problems.append("no structural fixture in this set")
    dynamic = [part_contact.joint(a, b) for a, b in seats]
    return problems + part_contact.check(
        objs, JOINTS + dynamic, ANCHORS, tol=G.SEAT_TOL, search=0.00065
    )


def _arrays(objs, dg):
    verts, tris = [], []
    offset = 0
    for o in objs:
        v, t = part_contact._mesh_arrays(o, dg)
        verts.append(v)
        tris.append(t + offset)
        offset += len(v)
    return np.concatenate(verts), np.concatenate(tris)


def _tree(data):
    v, t = data
    return BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)


def _box(cam, vertices):
    m = np.array(cam.matrix_world.inverted())
    xyz = vertices @ m[:3, :3].T + m[:3, 3]
    if xyz[:, 2].max() >= 0:
        raise ValueError("subject behind camera")
    xy = 0.5 - xyz[:, :2] / xyz[:, 2:] * cam.data.lens / cam.data.sensor_width * np.array(
        [1, 9 / 16]
    )
    return [float(x) for x in (xy[:, 0].min(), xy[:, 0].max(), xy[:, 1].min(), xy[:, 1].max())]


def _visibility(cam, box, target, scene):
    # Uniform picture samples that actually hit the isolated part. Compare the
    # nearest surface to the complete dressed set, including the other props.
    eye = cam.matrix_world.translation
    m = cam.matrix_world.to_3x3()
    x0, x1, y0, y1 = box
    k = cam.data.sensor_width / cam.data.lens
    total = seen = 0
    for i in range(25):
        x = max(0, x0) + (min(1, x1) - max(0, x0)) * (i + 0.5) / 25
        for j in range(23):
            y = max(0, y0) + (min(1, y1) - max(0, y0)) * (j + 0.5) / 23
            if not (0 <= x <= 1 and 0 <= y <= 1):
                continue
            d = m @ Vector(((x - 0.5) * k, (y - 0.5) * k * 16 / 9, -1))
            hit = target.ray_cast(eye, d)[3]
            if hit is None:
                continue
            first = scene.ray_cast(eye, d)[3]
            total += 1
            if first is not None and first >= hit - 0.000002:
                seen += 1
    return seen / max(1, total)


def _signals(p, verts):
    def nodes(m):
        return p.mats[m].node_tree.nodes

    def level(m):
        return nodes(m)["gain"].inputs[1].default_value

    def bounds(n, axis, fn):
        return float(fn(verts[n][:, axis])) / G.MM

    sig = {
        "lamp": DS.emission(p, "projector").default_value / 4.6,
        "link_light": DS.emission(p, "hot").default_value / G.HOT_GAIN,
        "heat": nodes("copper")["heat"].inputs[1].default_value / G.CORE_GAIN,
        "flow": level("copper"),
        "bypass": level("lug"),
        "offset": 0.0,
        "gap": 0.0,
        "clearance": 1.0,
        "wear": 0.0,
        "barrier": nodes("sleeve")["barrier"].inputs[1].default_value / G.BARRIER_GAIN,
        "sag": 0.0,
        "neck": 0.0,
    }
    if "conductor" in verts:
        prefix = "cover" if "cover1" in verts else "cut"
        clearance = bounds("conductor", 2, min) - bounds("tab", 2, max)
        sag = max(
            0.0,
            bounds("conductor", 2, min)
            + G.R
            - G.J
            - min(bounds(prefix + suffix, 2, min) for suffix in ("1", "-1")),
        )
        sig.update(
            offset=(bounds("conductor", 0, min) + bounds("conductor", 0, max)) / 2,
            # Measure how much supporting material has worn through and
            # then the pendent drop below the original outside radius.
            wear=min(1.0, max(0.0, (1 - clearance) / 0.52)) + sag / 3.3,
            clearance=clearance,
            sag=sag,
        )
    if "link1" in verts:
        sig["gap"] = bounds("link1", 0, min) - bounds("link-1", 0, max)
        # Both tips must move down while the metal is still connected.
        lower = max(bounds("link1", 2, min), bounds("link-1", 2, min))
        sig["neck"] = max(0.0, (-lower - 0.37) / 0.429)
    return sig


def place(ctx, st):
    p = ctx["assembly"]
    ctx["state"] = st
    DS.pose(p, st)
    FL.sync_colours(p)
    cam = ctx["cam"]
    c = st["cam"]
    _aim(cam, c["loc"], c["target"])
    cam.data.sensor_width = 9 if st["set"] == "lamp" else 4.5
    cam.data.lens = c["lens"] * cam.data.sensor_width / 36
    bpy.context.view_layer.update()
    # render_frame adds this transform after place. Measure its exact result
    # here, then restore the base matrix to avoid applying the drift twice.
    base = cam.matrix_world.copy()
    centre, _ = RL.hero_box(hero(ctx, st))
    if st["segment"] == "I4-loop":
        # The shared still renderer adds drift at absolute film time. Pre-aim
        # for its offset so the last shot carries phase -1/FPS into frame 0.
        RL.organic(cam, st["phase"], LOOK, target=centre)
        goal = cam.matrix_world.copy()
        for _ in range(2):
            cam.matrix_world = base
            RL.organic(cam, st["t"], LOOK, target=centre)
            base = goal @ cam.matrix_world.inverted() @ base
        cam.matrix_world = base
    RL.organic(cam, st["t"], LOOK, target=centre)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    active = [o for o in p.sets[st["set"]] if not o.hide_render]
    ctx["shown"] = [o for o in active if "plasma" not in o.name]
    scene = _tree(_arrays(active, dg))
    boxes, objects, points, verts = {}, {}, {}, {}
    for name in G.bounds(st):
        group = [o for o in p.groups[name] if not o.hide_render]
        if not group:
            continue
        v, t = _arrays(group, dg)
        for o in group:
            if name in ("wire", "jacket", "link", "edge"):
                verts[o.name] = part_contact._mesh_arrays(o, dg)[0]
        box = boxes[name] = _box(cam, v)
        share = _visibility(cam, box, _tree((v, t)), scene)
        objects[name] = G.metric(box, share)
        points[name] = objects[name]["centre"]
    # Same final camera, including the frame's drift, as the ray tests.
    for key, target in G.marker_targets(verts).items():
        points[key] = G.metric(_box(cam, target[None, :]), None)["centre"]
    signals = _signals(p, verts)
    show = sync.evidence(st["frame"], st["t"], st["segment"], objects, signals)
    show["signals"] = signals
    show["camera"] = [list(row) for row in cam.matrix_world]
    cam.matrix_world = base
    bpy.context.view_layer.update()
    part = st["part"]["name"]
    subject = boxes[part]
    if st["segment"] == "A1-arc" and "arc" in boxes:
        subject = [fn(a, b) for a, b, fn in zip(subject, boxes["arc"], (min, max, min, max))]
    info = {k: st[k] for k in ("cam", "card", "mode", "t", "gap", "wear", "heat", "lamp", "sparks")}
    info.update(
        part=part,
        part_box=boxes[part],
        subject_box=subject,
        part_visible=objects[part]["visible"],
        points=points,
    )
    info["show"] = show
    return info


def _seat(a, b):
    # Coaxial fits have overlapping bounding boxes. Verify the radii of
    # mating surfaces separately rather than treating a tangent as a cut.
    fits = [
        ("conductor", "cut", 0, G.R),
        ("conductor", "cover", 0, G.R),
        ("feed", "boot", 0, G.R),
        ("boot", "rib", 0, G.J),
    ]
    fits.extend(
        ("optic" if i == 0 else "bezel" + str(i - 1), "bezel" + str(i), 1, r)
        for i, r in enumerate((24, 25.3, 27, 30))
    )
    for inner, outer, axis, r in fits:
        if a.startswith(inner) and b.startswith(outer):
            return axis, r
    return None


def clip_check(ctx, st=None):
    dg = bpy.context.evaluated_depsgraph_get()
    data = {o.name: part_contact._mesh_arrays(o, dg) for o in ctx["shown"]}
    boxes = {n: (v.min(axis=0), v.max(axis=0)) for n, (v, _) in data.items()}
    bad, trees = [], {}
    for a, b in combinations(data, 2):
        lo, hi = boxes[a]
        low, high = boxes[b]
        if np.any(np.minimum(hi, high) - np.maximum(lo, low) < 1e-7):
            continue
        if _seat(b, a):
            a, b = b, a
        fit = _seat(a, b)
        if fit:
            axis, r = fit

            def radius(n, axis=axis, a=a):
                q = np.delete(data[n][0] / G.MM, axis, axis=1)
                q[:, 1] -= G.LAMP_Z if axis else (boxes[a][1][2] + boxes[a][0][2]) / (2 * G.MM)
                return np.linalg.norm(q, axis=1)

            if radius(a).max() <= r + 0.001 and radius(b).min() >= r - 0.001:
                continue
        for name in (a, b):
            if name not in trees:
                trees[name] = _tree(data[name])
        if trees[a].overlap(trees[b]):
            bad.append(f"{a} x {b}")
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
    sc = ctx["sc"]
    report = RP.quality_report(
        S.R,
        sc.cycles.samples,
        (sc.render.resolution_x, sc.render.resolution_y),
        sc.cycles.adaptive_threshold,
    )
    report.update(hero=[o.name for o in hero(ctx, st)])
    return holder[f], {
        **report,
        **{k: rec.get(k) for k in ("dof", "keyed", "kept_sharp", "blur_from", "render_seconds")},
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
    sc.cycles.samples = RP.sample_budget(
        LOOK, a.samples, (sc.render.resolution_x, sc.render.resolution_y)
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
                "FUSE_TELEMETRY "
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
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip check)
        info["gaps"] = contact_check(ctx, st)
        print(
            "FUSE_CLIP "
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
        print("FUSE_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"fuse-film-frames-{frames[0]:05d}.json").write_text(
        json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1)
    )


if __name__ == "__main__":
    main()
