"""EP.73. Cycles renderer: poses the film's parts from cv_boot_sim, measures what the camera sees, checks seats and clearances.

Importable without Blender (the tests read JOINTS, ANCHORS and the sources' hash); everything that draws needs bpy."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.realism import params as RP  # noqa: E402
from benchmarks import part_contact  # noqa: E402
from benchmarks.cv_boot import cv_boot_say_show as say  # noqa: E402
from benchmarks.cv_boot import cv_boot_sim as sim  # noqa: E402
from benchmarks.cv_boot import cv_boot_timeline as tl  # noqa: E402

try:
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    from benchmarks.cv_boot import cv_boot_car, cv_boot_road  # noqa: E402
    from benchmarks.cv_boot import cv_boot_set as CS  # noqa: E402
    from benchmarks.lf02_moon import common as c  # noqa: E402
    from benchmarks.muffler_drain import muffler_set as MS  # noqa: E402
    from benchmarks.realism import look as RL  # noqa: E402
    from benchmarks.wheel_off import wheel_set as WS  # noqa: E402
except ModuleNotFoundError as e:
    if e.name not in ("bpy", "bpy_extras", "mathutils", "bmesh"):
        raise
    bpy = None  # (a test run)

# In daylight the sky already fills the shadows: the softbox is only a small bounce, the rim a cool edge on black rubber.
DAYLIGHT = replace(RP.QUALITY, key_w=10.0, rim_w=62.0, exposure=-0.55)
FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
NOT_PARTS = (None, "graphic", "scenery", "fx")
ANCHORS = sim.ANCHORS
JOINTS = [part_contact.joint(**j) for j in sim.JOINTS]
SEATS = sim.SEATS
# bevelled where metal has a sawn or machined edge; every other part is rounded already (or measured by its points' numbers)
BEVELLED = ("rig_base", "rig_arm", "u_in", "u_out")
# a card of open sky beside the lens (W at one metre's reach): black rubber and black grease need something to mirror
FILL_W = {"corner": 2.4, "bench": 1.6, "ujoint": 1.6, "car": 0.0}
FILL_SHOT = {"A2-torn": 3.0, "F2-crack": 6.4, "G1-throw": 5.0, "G2-grit": 3.2, "H3-boot": 3.0, "C1-steer": 1.6, "E1-grease": 2.4, "G3-wear": 2.4}
EXPOSE = {"F2-crack": 0.60, "G1-throw": 0.30, "B1-car": 0.18, "I3-nowhere": 0.18, "B2-drive": 0.25, "B3-shaft": 0.25, "I2-dead": 0.25}  # (stops over the film's own exposure)
CAR_SKY = (0.70, 0.76)  # (saturation and brightness of the evening sky over the whole car; 1 elsewhere)
CLOSE = {"A2-torn", "F2-crack", "G2-grit", "H3-boot"}  # focused on the tear itself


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


def sources_sha():
    files = ["render_cv_boot_film", "cv_boot_set", "cv_boot_car", "cv_boot_road", "cv_boot_geom", "cv_boot_sim", "cv_boot_timeline", "cv_boot_say_show", "../muffler_drain/muffler_set",
             "../muffler_drain/muffler_geom", "../part_contact", "../realism/look", "../realism/params"]
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in files)).hexdigest()


# ---------------------------------------------------------------- build


def build(source, samples=16, fx=True, trees=False):
    """The whole scene once: the car's file opens first (it replaces the scene), then the road, the film's parts, the light."""
    car = cv_boot_car.build(MS.sedan(source), CS.car_materials(), CS.car_tyre)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    _, _, plane = MS.road()
    roadside = cv_boot_road.build()
    film = CS.film_parts(CS.materials())
    light = CS.sky(sc)
    fill = bpy.data.objects.new("Open sky card", bpy.data.lights.new("Open sky card", "AREA"))
    sc.collection.objects.link(fill)
    fill.data.shape, fill.data.color = "DISK", (0.80, 0.88, 1.0)
    fill.visible_camera = False
    fill.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update()
    cars = [o for o in car["root"].children_recursive if o.type == "MESH"]
    ctx = dict(sc=sc, cam=cam, C=car, car=cars, film=film, plane=plane, roadside=roadside, sun=light["sun"], sky=CS.sky_turns(sc, light["rot"]), sky_colour=CS.sky_colour(sc), fill=fill, fx=fx, shown=[], groups={})
    ctx["realism"] = RL.upgrade(sc, cam, parts=[o for o in film.values() if o["part"] in BEVELLED], R=DAYLIGHT, world="keep")
    return ctx


# ---------------------------------------------------------------- measuring


def px(ctx, p) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], Vector(p))
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def _local(o, dg) -> np.ndarray:
    me = o.evaluated_get(dg).data
    co = np.empty(3 * len(me.vertices), np.float64)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def _group_verts(ctx, st, name) -> tuple[np.ndarray, list]:
    """A group's world points off the evaluated meshes as they stand now, and its objects."""
    dg = bpy.context.evaluated_depsgraph_get()
    out, objs = [], []
    for mesh, piece in sim.group(st, name):
        o = ctx["film"][mesh]
        if o.hide_render:
            continue
        V = sim.inside(_local(o, dg), piece)
        if len(V):
            m = np.array(o.matrix_world)
            out.append(V @ m[:3, :3].T + m[:3, 3])
            objs.append(o)
    return (np.concatenate(out) if out else np.zeros((0, 3))), objs


def _screen(ctx, P) -> np.ndarray:
    """1080 x 1920 pixels of world points through the camera as posed."""
    cam = ctx["cam"]
    m = np.array(cam.matrix_world.inverted())
    q = P @ m[:3, :3].T + m[:3, 3]
    d = np.maximum(-q[:, 2], 1e-6)
    k = 1080 * cam.data.lens / 36.0
    return np.stack([540 + k * q[:, 0] / d, 960 - k * q[:, 1] / d], 1)


def _box01(P) -> list[float]:
    if not len(P):
        return [0.0] * 4
    lo, hi = P.min(0), P.max(0)
    return [round(float(v), 5) for v in (lo[0] / 1080, hi[0] / 1080, 1 - hi[1] / 1920, 1 - lo[1] / 1920)]


def visibility_points(points):
    """Trace small meshes in full, 600 dice-picked points of a dense one (an even stride falls into step with a mesh's own rows)."""
    if len(points) <= 4096:
        return points
    return points[np.random.default_rng(7).choice(len(points), 600, replace=False)]


def visible_share(ctx, P, own) -> float:
    """The share of a subject's points in the picture that nothing else stands in front of (rays from the lens; flying drops and
    grains hide nothing; the last 1.2 mm is the subject's own seat)."""
    dg = bpy.context.evaluated_depsgraph_get()
    eye = ctx["cam"].matrix_world.translation
    S = _screen(ctx, P)
    P = P[np.all((S >= 0) & (S <= (1080, 1920)), axis=1)]
    if not len(P):
        return 0.0
    P = visibility_points(P)
    others = []
    lo, hi = np.minimum(P.min(0), eye) - 1e-3, np.maximum(P.max(0), eye) + 1e-3
    for o in ctx["shown"]:
        if o in own or o["part"] == "fx":
            continue
        b = np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box])
        if np.all(b.max(0) >= lo) and np.all(b.min(0) <= hi):
            inv = o.matrix_world.inverted()
            others.append((o, inv, inv @ eye))
    seen = 0
    for p in P:
        p = Vector(p)
        reach = 1 - 0.0012 / max(0.0013, (p - eye).length)
        for o, inv, e in others:
            d = (inv @ p - e) * reach
            if o.ray_cast(e, d.normalized(), distance=d.length, depsgraph=dg)[0]:
                break
        else:
            seen += 1
    return round(seen / len(P), 3)


# ---------------------------------------------------------------- one frame


def _lights(ctx, st):
    """One low sun for every shot of a set, the open sky, and a card of that sky beside the lens."""
    d = Vector((*(CS.CAR_SUN if st["set"] == "car" else CS.SUN_FROM), 0.0)).normalized()
    el = math.radians(CS.SUN_ELEV)
    ctx["sun"].rotation_quaternion = (-Vector((d.x * math.cos(el), d.y * math.cos(el), math.sin(el)))).to_track_quat("-Z", "Y")
    ctx["sc"].view_settings.exposure = DAYLIGHT.exposure + EXPOSE.get(st["segment"], 0.0)
    for lamp, watts in ((ctx["realism"].rim, DAYLIGHT.rim_w), (ctx["realism"].key, DAYLIGHT.key_w)):
        # (the edge lights are for close-ups: on a whole car in the open they would burn out the bonnet, so it has the sun and sky alone)
        lamp.R = replace(lamp.R, rim_w=0.0 if st["set"] == "car" else watts)
    turn, by_set = ctx["sky"]
    turn.default_value[2] = by_set["car" if st["set"] == "car" else "bench"]
    for socket, much in zip(ctx["sky_colour"], CAR_SKY):
        socket.default_value = much if st["set"] == "car" else 1.0
    fill, w = ctx["fill"], FILL_SHOT.get(st["segment"], FILL_W[st["set"]])
    loc, aim = Vector(st["cam"]["loc"]), Vector(st["cam"]["target"])
    reach = (aim - loc).length
    fill.data.energy = w * reach**2 * 6.0
    if w:
        side = (aim - loc).cross(Vector((0, 0, 1))).normalized()
        at = loc - side * 0.50 * reach
        at.z = max(0.04, at.z + 0.30 * reach)
        fill.location, fill.data.size = at, 0.6 * reach
        fill.rotation_quaternion = (aim - at).to_track_quat("-Z", "Y")


def _turning(ctx, st, name) -> dict:
    """A turning subject read off its object's final matrix in this frame and in the one beside it (the pose is put back)."""
    mesh = sim.TURNS[name][0]
    o = ctx["film"][mesh]
    now = o.matrix_world.copy()

    def beside(other):
        o.matrix_world = Matrix(sim.pose(other)[mesh].tolist())
        bpy.context.view_layer.update()
        m = np.array(o.matrix_world)
        o.matrix_world = now
        bpy.context.view_layer.update()
        return m
    return say.turning(st, name, np.array(now), beside)


def _car_points(ctx):
    """The near front wheel's own box, in the world."""
    P = [tuple(o.matrix_world @ Vector(v)) for o in ctx["car"] if o["part"] == "front_left" for v in o.bound_box]
    return np.array(P)


def place(ctx, st):
    """Poses the whole scene at a timeline state (a pure function of it) and measures it."""
    on_car = st["set"] == "car"
    root = ctx["C"]["root"]
    root.location = (0.0, st["car_y"], 0.0)
    turn = Matrix.Rotation(-st["car_y"] / ctx["C"]["geom"]["tyre_radius"], 4, "X").to_quaternion()
    for w in ctx["C"]["wheels"].values():
        w["node"].rotation_quaternion = turn
    P = sim.pose(st)
    shown = list(ctx["car"]) if on_car else []
    for name, o in ctx["film"].items():
        on = name in P and (ctx["fx"] or o["part"] != "fx")
        if o.hide_render == on:
            o.hide_render = not on
        if on:
            o.matrix_world = Matrix(P[name].tolist())
            shown.append(o)
    for o in ctx["car"]:
        if o.hide_render == on_car:
            o.hide_render = not on_car
    for objs, off in ((ctx["roadside"]["show"], not on_car), (ctx["roadside"]["hide"], on_car)):
        for o in objs:
            if o.hide_render != off:
                o.hide_render = off
    CS.update(ctx["film"], st)
    _lights(ctx, st)
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.004, 6000.0))
    ctx["shown"] = shown
    bpy.context.view_layer.update()
    names = dict.fromkeys(say.SUBJECTS[st["segment"]] + st["subject"] + ((st["part"]["name"],) if st["part"] else ()))
    measured = {n: _group_verts(ctx, st, n) for n in names if n in sim.GROUPS}
    if on_car:
        measured["car"] = _car_points(ctx), [o for o in ctx["car"] if o["part"] == "front_left"]
    ctx["groups"] = {n: objs for n, (_, objs) in measured.items()}  # (what the still check's set views look at)
    ctx["points"] = {n: V for n, (V, _) in measured.items()}
    info = {k: st[k] for k in ("t", "cam", "set", "segment", "u", "card", "car_y", "steer", "phase", "roll", "worn_play", "boot", "bell", "core", "tear", "slide", "clamps", "grit",
                               "pack", "fling", "wear", "fallen", "stopped", "splash", "events")}
    info["points"] = {"tear": px(ctx, sim.tear_point(st)) if st["boot"] and not on_car else None}
    boxes = {n: _screen(ctx, V) for n, (V, _) in measured.items() if len(V)}
    info["subject_box"] = _box01(boxes.get(st["subject"][0], np.zeros((0, 2))))
    seen = {n: visible_share(ctx, V, measured[n][1]) for n, (V, _) in measured.items() if len(V)}
    objects = {n: dict(say.measured_box(boxes[n]), visible=seen[n]) for n in say.SUBJECTS[st["segment"]] if n in boxes}
    for n in objects:
        if n in sim.TURNS:
            objects[n].update(_turning(ctx, st, n))
    info["show"] = say.row(st, objects)
    if st["part"]:
        n = st["part"]["name"]
        info.update(part=n, part_box=_box01(boxes.get(n, np.zeros((0, 2)))), part_visible=seen.get(n, 0.0))
    return info


def hero(ctx, st):
    """What the lens focuses on and the rim light follows: the box of the shot's own piece (not of the whole shaft it belongs to), or
    the tear itself where the lens is close to it."""
    if st["segment"] in CLOSE:
        p, r = sim.tear_point(st), 0.014
        lo, hi = p - r, p + r
    else:
        V = ctx["points"][st["subject"][0]]
        lo, hi = V.min(0), V.max(0)
    bounds = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [SimpleNamespace(type="MESH", name="focus box", matrix_world=Matrix.Identity(4), bound_box=bounds, hide_render=False)]


def no_blur(ctx, st):
    """What flies has no steady points from frame to frame (a drop's mesh is lent to the next drop once it has landed)."""
    return [o for o in ctx["shown"] if o["part"] == "fx"]


# ---------------------------------------------------------------- the checks


def _solid(ctx):
    return [o for o in ctx["shown"] if o["part"] not in NOT_PARTS] + [ctx["plane"]]


def contact_check(ctx, st=None):
    """Every part on its seat (benchmarks/part_contact.py). Only the two balls that fall out of the failed joint are free."""
    return part_contact.check(_solid(ctx), JOINTS if st is None else [part_contact.joint(**j) for j in sim.joints(st)], ANCHORS, free=sim.free_parts(st) if st else ())


def _tree(o, dg):
    me, mw = o.evaluated_get(dg).data, o.matrix_world
    return BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


def clip_check(ctx, st=None):
    """Pairs of shown parts whose surfaces cross, except the declared seats (pressed, bolted or greased)."""
    dg = bpy.context.evaluated_depsgraph_get()
    objects, bounds = _solid(ctx), {}
    for o in objects:
        b = np.array([tuple(o.matrix_world @ Vector(p)) for p in o.bound_box])
        bounds[o] = b.min(axis=0), b.max(axis=0)
    bad, trees = [], {}
    for a, b in combinations(objects, 2):
        if a["part"] == b["part"] or frozenset((a["part"], b["part"])) in SEATS:
            continue
        (lo, hi), (l, h) = bounds[a], bounds[b]
        if np.any(hi < l) or np.any(h < lo):
            continue
        for o in (a, b):
            if o not in trees:
                trees[o] = _tree(o, dg)
        if trees[a].overlap(trees[b]):
            bad.append(f"{a.name} x {b.name}")
    return bad


# ---------------------------------------------------------------- frames


def still_setup(ctx, out_dir):
    """Nothing of its own: the still check poses with place() and lights with the film's own lamps."""
    return ctx


def render_one(ctx, f: int, segs, path: Path | None) -> tuple[dict, dict]:
    """Frame f the film's way (motion blur from f-1/f+1 inside the shot, the drift, focus and rim on the hero)."""
    n = tl.frame_count()
    st = tl.frame_state(f, segs)
    holder = {}

    def pose_at(g):
        state = st if g == f else tl.frame_state(max(0, min(n - 1, g)), segs)
        holder[g] = place(ctx, state)
        centre, _ = RL.hero_box(hero(ctx, state))
        RL.organic(ctx["cam"], tl.drift_time(g, state["segment"]), DAYLIGHT, target=centre)
        return holder[g]

    place(ctx, st)
    rec = RL.render_frame(ctx["realism"], pose_at, f, tl.FPS, segment_of=lambda g: tl.frame_state(max(0, min(n - 1, g)), segs)["segment"],
                          hero=hero(ctx, st), path=path, last=n - 1, drift=False, no_blur=no_blur(ctx, st))
    details = {k: rec.get(k) for k in ("dof", "keyed", "kept_sharp", "blur_from", "render_seconds")}
    details.update(rim_w=ctx["realism"].rim.R.rim_w, samples=ctx["sc"].cycles.samples)
    return holder.get(f) or place(ctx, st), details


def still_camera_picture(ctx, f, segs, path):
    """The still check's camera picture is the film's own frame: the same drift, focus and blur."""
    return render_one(ctx, f, segs, path)


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples, trees=not a.no_trees)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
    sc.render.resolution_percentage = 100
    # Recompute the QUALITY floor after resizing the source scene to the requested frame size.
    sc.cycles.samples = RP.sample_budget(DAYLIGHT, a.samples, (sc.render.resolution_x, sc.render.resolution_y))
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
            print("CV_BOOT_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], **{k: info.get(k) for k in (
                "part_box", "part_visible", "subject_box", "clips", "gaps")}}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        place(ctx, st)
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip and contact checks)
        info["gaps"] = contact_check(ctx, st)
        print("CV_BOOT_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"], "gaps": info["gaps"]}), flush=True)
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("CV_BOOT_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"cv-boot-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
