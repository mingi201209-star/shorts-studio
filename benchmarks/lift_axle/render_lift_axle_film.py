"""EP.82. Cycles renderer: poses the truck on its road, the sectioned lift axle and the diagram props from lift_axle_sim, measures what the camera
sees, checks seats and clearances. A frame shows exactly the parts its shot's list names (lift_axle_timeline.MANIFEST, through the pose).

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
from benchmarks import part_contact  # noqa: E402
from benchmarks.detail import gpu_guard as GG  # noqa: E402
from benchmarks.lift_axle import lift_axle_say_show as say  # noqa: E402
from benchmarks.lift_axle import lift_axle_sim as sim  # noqa: E402
from benchmarks.lift_axle import lift_axle_timeline as tl  # noqa: E402
from benchmarks.realism import params as RP  # noqa: E402

try:
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    from benchmarks.detail import look as DL  # noqa: E402
    from benchmarks.lf02_moon import common as c  # noqa: E402
    from benchmarks.lift_axle import lift_axle_set as LS  # noqa: E402
    from benchmarks.realism import look as RL  # noqa: E402
    from benchmarks.wheel_off import wheel_set as WS  # noqa: E402
except ModuleNotFoundError as e:
    if e.name not in ("bpy", "bpy_extras", "mathutils", "bmesh"):
        raise
    bpy = None  # (a test run)

# Two places, two lights: in the garage the sky and its sun come in over the lens's shoulder (EP.79's light); on the road they rake the truck from the
# driver's side (EP.74's). The module's two lamps only fill and draw an edge.
DAYLIGHT = replace(RP.QUALITY, bevel_mm=1.2, world_light=1.0, world_seen=0.92, key_w=14.0, rim_w=61.0, exposure=0.08, organic_deg=0.08, sharp_names=())
ROAD_SEEN, ROAD_EXPOSURE, ROAD_RIM = 0.62, 0.35, 62.0
BODY_BEVEL = 3.0  # mm, on the truck's own plates
# The light film profile (--film-light), as EP.74's: only that flag turns it on, and it never goes below the samples asked for.
FILM_LIGHT = replace(DAYLIGHT, noise_threshold=0.03)
LIGHT_MIN = 16  # the samples every pixel gets before it may stop
FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
NOT_PARTS = (None, "graphic", "scenery", "fx")
ANCHORS = sim.ANCHORS
JOINTS = [part_contact.joint(**j) for j in sim.JOINTS]
SEATS = sim.SEATS
FILL = {}  # W at a metre, over the key's own (by shot)
RIM = {"A2-dive": 0.35, "B1-drop": 0.3, "E2-spread": 0.3, "G2-notire": 0.2, "H2-vent": 0.3, "H3-ridestamp": 0.3}
# (share of the lamp behind the hero, by shot: in full it glares on the garage's floor and far tyre, makes G2's tyre chalk and burns the frame white behind H3's card)
FOCUS = 0.30  # the share of a subject's box the lens is asked to hold pin-sharp: a wide lens opening, so that the garage behind it goes soft
EXPOSE = {"C2-rav4": 0.35}  # stops over the place's own exposure (by shot): the yard lies in the garage's own shadow
BLUR_TURN = 36.0 / (30.58 * 0.375)  # a rolling wheel's ten hand holes are blurred over one whole pitch (36 degrees; the shutter alone gives 11.5): they pass at 0.85 of a pitch a frame and would seem to turn backward
BODY = ("Truck frame", "Container", "Container irons", "Hoist", "Tail", "Bumper", "Cab guard", "Steps", "Drive fenders", "Side tanks", "Mud flaps", "Flap irons", "Cut frame", "Spring cups", "Stand", "Scale deck", "Bridge", "Piers", "Slab")
FINE = ("Hanger", "Beam", "Lift bracket", "Ride top", "Ride seat", "Lift top", "Lift seat", "Valve", "Steer axle", "Drive axles", "Bar frame", "Bar back", "Dial", "Dial post", "Counter", "Counter post", "W case", "Fuel frame", "Tyre stand")
# (the rest has its own edges drawn, is cut by the saw, changes its shape, or is a mark: a bevel would eat it)


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=None)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    p.add_argument("--clip-check", action="store_true")
    p.add_argument("--no-trees", action="store_true")
    p.add_argument("--probe", action="store_true", help="a quick look: exactly the samples asked for, no checks, never for a review")
    p.add_argument("--film-light", action="store_true", help="the light film profile: a higher noise threshold")
    p.add_argument("--require-gpu", action="store_true", help="for a rented card: stop (exit code 1) before the first frame when no graphics card is found, instead of falling back to the CPU")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha():
    files = ["render_lift_axle_film", "lift_axle_set", "lift_axle_geom", "lift_axle_sim", "lift_axle_timeline", "lift_axle_say_show", "lift_axle_assets", "../detail/params", "../detail/geom", "../detail/look", "../detail/props", "../detail/gpu_guard",
             "../tanker_baffles/tanker_geom", "../tanker_baffles/tanker_tank", "../tanker_baffles/tanker_set", "../tanker_baffles/tanker_road", "../tanker_baffles/tanker_assets", "../cv_boot/cv_boot_road", "../synchronizer/sync_set", "../synchronizer/sync_assets", "../turbocharger/turbo_set",
             "../part_contact", "../realism/look", "../realism/params", "../doorhandle/door_real", "../wheel_off/wheel_world", "../wheel_off/wheel_set", "../lf02_moon/common"]  # (what draws a frame; the edit's own layers are not in it)
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in files)).hexdigest()


# ---------------------------------------------------------------- build


def build(source=None, samples=16, fx=True, trees=True):
    """The whole scene once, from nothing (source: a car file the workflows still pass; this film has no such car, and it is not opened).
    trees: the woods beside the road (left out for a quick look and for the still check)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.max_bounces, sc.cycles.transmission_bounces, sc.cycles.glossy_bounces, sc.cycles.diffuse_bounces = 7, 2, 4, 3
    sc.cycles.caustics_refractive = sc.cycles.caustics_reflective = False
    sc.cycles.sample_clamp_indirect = 5.0
    sc.cycles.transparent_max_bounces = 32  # (glass, leaves, and the axle's ghost, many deep)
    sc.render.fps = tl.FPS
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    cam.rotation_mode = "QUATERNION"
    sc.collection.objects.link(cam)
    sc.camera = cam
    worlds = LS.skies(sc)
    RL.separate_background(worlds["road"], ROAD_SEEN)
    sc.world = worlds["garage"]
    Mt = LS.materials()
    objs = LS.build_parts(Mt)
    yards = {"Road scenery": LS.build_road(Mt, trees), "Garage": LS.build_garage()}
    bpy.context.view_layer.update()
    ctx = dict(sc=sc, cam=cam, objs=objs, yards=yards, worlds=worlds, fx=fx, shown=[], groups={}, points={}, pairs={}, arrays={}, cards=[])
    RL.bevel_all([objs[n] for n in BODY], replace(DAYLIGHT, bevel_mm=BODY_BEVEL))
    marks = {n for n, o in objs.items() if o["part"] == "graphic"}
    ctx["realism"] = RL.upgrade(sc, cam, parts=[objs[n] for n in (*BODY, *FINE)], R=DAYLIGHT, world="keep")
    worn = {**ctx["realism"].report["wear"], **RL.wear_all([o for n, o in objs.items() if n not in marks], DAYLIGHT.wear, DAYLIGHT.wear_bump, DAYLIGHT.fine_detail)}  # (a material that has its wear is left as it is)
    LS.spare(ctx["realism"].rim.obj, objs)
    ctx["fades"] = LS.fades(objs)
    ctx["rays"] = LS.rays(objs, ctx["fades"])  # (after the copies that fade are made)
    ctx["steady"] = {mt.name: n for mt in bpy.data.materials if (n := DL.steady(mt))}  # (every metal's roughness held on its own side of a mirror's edge: benchmarks/detail)
    ctx["emitters"] = LS.emitters([*objs.values(), *yards["Garage"]])
    ctx["cards"] = cards = GG.guard_after_reset(sc)  # (the last thing done to the scene: the factory settings above forget the card)
    print("LIFT_BUILD " + json.dumps({"cards": cards, "steady": ctx["steady"], "emitters": ctx["emitters"], "worn": sum(k is not None for k in worn.values())}), flush=True)
    return ctx


def film_light(ctx):
    """Turns the light film profile on for a built scene. The bounces stay as they are."""
    ctx["realism"].R = FILM_LIGHT  # (render_frame reads the noise threshold from here before every frame)
    ctx["profile"] = "light"
    print("LIFT_LIGHT " + json.dumps({"cards": ctx["cards"], "device": ctx["sc"].cycles.device}), flush=True)
    return ctx


# ---------------------------------------------------------------- measuring


def px(ctx, p) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], Vector(p))
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def _local(ctx, name) -> np.ndarray:
    """An object's own mesh points (metres, in its own frame), read once until it changes its shape (pose_only)."""
    known = ctx.setdefault("local", {})
    if name not in known:
        o = ctx["objs"][name]
        co = np.empty(3 * len(o.data.vertices), np.float32)
        o.data.vertices.foreach_get("co", co)
        known[name] = co.reshape(-1, 3).astype(np.float64)
    return known[name]


def _group_verts(ctx, st, name) -> tuple[np.ndarray, list]:
    """A group's world points off the meshes as they stand now, and its objects."""
    out, objs = [], []
    for mesh, keep in sim.group(st, name):
        o = ctx["objs"][mesh]
        if o.hide_render:
            continue
        V = _local(ctx, mesh)
        V = V[keep(V)]
        if len(V):
            m = np.array(o.matrix_world)
            out.append(V @ m[:3, :3].T + m[:3, 3])
            objs.append(o)
    objs += [ctx["objs"][n] for n in sim.OWN.get(name, ()) if n in ctx["objs"] and ctx["objs"][n] not in objs]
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
    """600 dice-picked points of a dense mesh (an even stride falls into step with a mesh's own rows), all of a small one."""
    if len(points) <= 900:
        return points
    return points[np.random.default_rng(7).choice(len(points), 600, replace=False)]


def visible_share(ctx, st, P, own) -> float:
    """The share of a subject's points in the picture that nothing else stands in front of (rays from the lens; the last 2 mm are the
    subject's own seat). The arrows and lines of the diagram count too: they must not cover what they point at."""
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
    seen, seat = 0, 0.002
    for p in P:
        p = Vector(p)
        reach = 1 - seat / max(seat + 1e-4, (p - eye).length)
        for o, inv, e in others:
            d = (inv @ p - e) * reach
            if o.ray_cast(e, d.normalized(), distance=d.length, depsgraph=dg)[0]:
                break
        else:
            seen += 1
    return round(seen / len(P), 3)


# ---------------------------------------------------------------- one frame


def _show(o, on):
    if o.hide_render == on:
        o.hide_render = not on


def show_only(ctx, names) -> list:
    """Every object of the film is in the picture when its name is in the shot's list, and hidden when it is not: the parts one by one, the road and
    the garage each as a whole. The one place where anything is shown or hidden; returns the parts shown."""
    for name, o in ctx["objs"].items():
        _show(o, name in names)
    for name, things in ctx["yards"].items():
        for o in things:
            _show(o, name in names)
    return [o for name, o in ctx["objs"].items() if name in names]


def shown_names(ctx) -> list[str]:
    """What is in the picture, read back off the scene's own switches."""
    return sorted([name for name, o in ctx["objs"].items() if not o.hide_render] + [name for name, things in ctx["yards"].items() if any(not o.hide_render for o in things)])


def pose_only(ctx, st):
    """The scene at a timeline state, a pure function of it: its place and its light, matrices, what is shown (the pose's own names, which come
    from the shot's list in lift_axle_timeline.MANIFEST, and nothing else), what fades, the camera."""
    P = sim.pose(st)
    shown = show_only(ctx, P)
    for name in P:
        if name in ctx["objs"]:
            ctx["objs"][name].matrix_world = Matrix(P[name].tolist())
    for name in LS.reshape(ctx["objs"], st):
        ctx["arrays"].pop(name, None)
        ctx.setdefault("local", {}).pop(name, None)
    LS.fade(ctx["objs"], ctx["fades"], st)
    LS.to_size(ctx["rays"], st)
    road = st["set"] == "road"
    ctx["sc"].world = ctx["worlds"]["road" if road else "garage"]
    ctx["sc"].view_settings.exposure = (ROAD_EXPOSURE if road else DAYLIGHT.exposure) + EXPOSE.get(st["segment"], 0.0)
    ctx["realism"].rim.R = replace(ctx["realism"].rim.R, rim_w=ROAD_RIM if road else DAYLIGHT.rim_w * RIM.get(st["segment"], 1.0))
    ctx["realism"].key.R = replace(ctx["realism"].key.R, rim_w=DAYLIGHT.key_w + FILL.get(st["segment"], 0.0))
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.02, 6000.0 if road else 60.0))
    ctx["cam"].rotation_quaternion = _aim(st["cam"])
    if st["cam"].get("roll"):
        ctx["cam"].rotation_quaternion = ctx["cam"].rotation_quaternion @ Matrix.Rotation(math.radians(st["cam"]["roll"]), 4, "Z").to_quaternion()
    ctx["shown"], ctx["place"] = shown, "Road scenery" if road else "Garage"
    bpy.context.view_layer.update()


def _aim(cam):
    d = Vector(cam["target"]) - Vector(cam["loc"])
    return d.to_track_quat("-Z", "Y")


def place(ctx, st):
    """Poses the whole scene and measures it."""
    pose_only(ctx, st)
    names = dict.fromkeys(say.SUBJECTS[st["segment"]] + st["subject"] + ((st["part"]["name"],) if st["part"] else ()))
    measured = {n: _group_verts(ctx, st, n) for n in names}
    ctx["groups"] = {n: objs for n, (_, objs) in measured.items()}  # (what the still check's set views look at)
    ctx["points"] = {n: V for n, (V, _) in measured.items()}
    info = {k: st[k] for k in ("t", "cam", "set", "segment", "u", "card", "events", "measure", "flow", *tl.ACTS)}
    info["points"] = {}
    info["shown"] = shown_names(ctx)  # (the shot's list of parts is checked against it: assemble_lift_axle_film.parts_declared)
    boxes = {n: _screen(ctx, V) for n, (V, _) in measured.items() if len(V)}
    info["subject_box"] = _box01(boxes.get(st["subject"][0], np.zeros((0, 2))))
    seen = {n: visible_share(ctx, st, V, measured[n][1]) for n, (V, _) in measured.items() if len(V)}
    rows = {}
    other, first = say.neighbour(st)
    Q = sim.pose(other) if any(sim.turns(st, n) for n in say.SUBJECTS[st["segment"]]) else {}
    for n in say.SUBJECTS[st["segment"]]:
        if n in boxes:
            rows[n] = dict(say.measured_box(boxes[n]), visible=seen[n])
            if sim.turns(st, n):
                mesh = sim.turns(st, n)[0]
                rows[n].update(say.turning(st, n, np.array(ctx["objs"][mesh].matrix_world), Q[mesh], other, first))
    info["show"] = say.row(st, rows)
    if st["part"]:
        n = st["part"]["name"]
        info.update(part=n, part_box=_box01(boxes.get(n, np.zeros((0, 2)))), part_visible=seen.get(n, 0.0))
    return info


def focused(ctx, st):
    """The points the lens focuses on: the shot's own subject, not the whole object it is a part of; on the road the raised wheel (the truck's
    far end may go a little soft). A subject that comes in piece by piece is looked for where all of it will stand: before its first piece
    there is nothing there (C2, 262 to 267: a full render would have stopped), and every new one would pull the focus."""
    name = "wheel" if st["set"] == "road" else st["subject"][0]
    if st["segment"] in tl.ARRIVES:
        return sim.group_points(tl.settled(st["segment"]), name)
    return ctx["points"][name] if name in ctx["points"] else _group_verts(ctx, st, name)[0]


def focus_box(ctx, st):
    """Its box, no larger than the lens is asked to hold sharp: (lowest corner, highest corner)."""
    V = focused(ctx, st)
    lo, hi = V.min(0), V.max(0)
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    half = half * min(1.0, max(FOCUS, 0.032 * float(np.linalg.norm(mid - np.asarray(st["cam"]["loc"]))) / half.max()))
    if st["set"] == "road":
        half = np.maximum(half, 0.45)
    return mid - half, mid + half


def hero(ctx, st):
    """What the lens focuses on, as the realism module takes it."""
    lo, hi = focus_box(ctx, st)
    bounds = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [SimpleNamespace(type="MESH", name="focus box", matrix_world=Matrix.Identity(4), bound_box=bounds, hide_render=False)]


def no_blur(ctx, st):
    """What is read: the needles, the bars' fills and the dimension line."""
    return [ctx["objs"][n] for n in ("Dial needle", "Dial band", "Bar needle", "Bar fill", "Bar over", "W fill", "Fuel fill", *sim.GAP_LINE)]


def blurred(st, other):
    """A neighbouring frame's state as the shutter sees it: rolling wheels turn on far enough to blur their ten hand holes into one even ring,
    and an arrow of air that starts over at the hose's other end is not drawn across the picture between the two. The frame's own pose, and
    every record, keep the true turn."""
    if st["set"] != "road":
        return dict(other, lap_at=st["flow"])
    return dict(other, **{k: st[k] + (other[k] - st[k]) * BLUR_TURN for k in ("roll", "spin")})


# ---------------------------------------------------------------- the checks


def _solid(ctx):
    floor = ctx["yards"][ctx["place"]][0]  # (the road or the garage's floor: what holds everything)
    return [o for o in ctx["shown"] if o["part"] not in NOT_PARTS] + [floor]


def _triangles(ctx, objs):
    """(vertices in the world, triangles) of a part's objects; the meshes themselves are read once."""
    dg, V, T, n = bpy.context.evaluated_depsgraph_get(), [], [], 0
    for o in objs:
        if o.name not in ctx["arrays"]:
            v, t = part_contact._mesh_arrays(o, dg)
            inv = np.array(o.matrix_world.inverted())
            ctx["arrays"][o.name] = v @ inv[:3, :3].T + inv[:3, 3], np.asarray(t)
        v, t = ctx["arrays"][o.name]
        m = np.array(o.matrix_world)
        V.append(v @ m[:3, :3].T + m[:3, 3])
        T.append(t + n)
        n += len(v)
    return np.concatenate(V), np.concatenate(T)


def least(ctx, a, b) -> float | None:
    """part_contact.measure's distance between two parts, on the triangles near each other only (forty parts' pairs would take minutes a
    frame otherwise): 0.0 where the surfaces cross, None beyond its search."""
    far = part_contact.SEARCH
    (Va, Ta), (Vb, Tb) = _triangles(ctx, a), _triangles(ctx, b)
    for _ in range(2):
        for own, other in ((0, 1), (1, 0)):
            V, F = ((Va, Ta), (Vb, Tb))[own]
            W, Q = ((Va, Ta), (Vb, Tb))[other]
            if not len(F) or not len(Q):
                return None
            lo, hi = W[Q].min((0, 1)) - far, W[Q].max((0, 1)) + far
            P = V[F]
            near = F[np.all(P.max(1) >= lo, 1) & np.all(P.min(1) <= hi, 1)]
            if own == 0:
                Ta = near
            else:
                Tb = near
    if not len(Ta) or not len(Tb):
        return None
    tree = [BVHTree.FromPolygons(V.tolist(), F.tolist()) for V, F in ((Va, Ta), (Vb, Tb))]
    if tree[0].overlap(tree[1]):
        return 0.0
    best = math.inf
    for (V, F), t, (W, Q) in (((Va, Ta), tree[1], (Vb, Tb)), ((Vb, Tb), tree[0], (Va, Ta))):
        P = np.concatenate([V[np.unique(F)], V[F].mean(1)])
        lo, hi = W[Q].min((0, 1)) - far, W[Q].max((0, 1)) + far
        for x in P[np.all(P >= lo, 1) & np.all(P <= hi, 1)]:
            hit = t.find_nearest(Vector(x), far)
            if hit[0] is not None and hit[3] < best:
                best = hit[3]
    return float(best) if math.isfinite(best) else None


def gaps(ctx) -> tuple[list, dict]:
    """The parts shown and every near pair's least distance (0.0: their surfaces cross). A pair is measured again only when one of
    the two has moved against the other or changed its meshes."""
    by = {}
    for o in _solid(ctx):
        by.setdefault(o["part"], []).append(o)
    box = {}
    for part, objs in by.items():
        P = [np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box]) for o in objs]
        box[part] = [(p.min(0) - part_contact.SEARCH, p.max(0) + part_contact.SEARCH) for p in P]
    out = {}
    for a, b in combinations(sorted(by), 2):
        if not any(np.all(la <= hb) and np.all(lb <= ha) for la, ha in box[a] for lb, hb in box[b]):
            continue
        first = by[a][0].matrix_world.inverted()
        key = (a, b, tuple((o.name, o.get("shape", ""), tuple(round(v, 6) for row in first @ o.matrix_world for v in row)) for o in by[a] + by[b]))
        if key not in ctx["pairs"]:
            ctx["pairs"][key] = least(ctx, by[a], by[b])
        if ctx["pairs"][key] is not None:
            out[(a, b)] = ctx["pairs"][key]
    return list(by), out


def contact_check(ctx, st=None):
    """Every part on its seat (benchmarks/part_contact.py), in every frame: nothing in this film may be in the air."""
    parts, near = gaps(ctx)
    return part_contact.judge(parts, near, JOINTS if st is None else [part_contact.joint(**j) for j in sim.joints(st)], ANCHORS)


def clip_check(ctx, st=None):
    """Pairs of shown parts whose surfaces cross, except the declared seats (welded, bolted, strapped or pressed)."""
    return [f"{a} x {b}" for (a, b), g in gaps(ctx)[1].items() if g == 0.0 and frozenset((a, b)) not in SEATS]


# ---------------------------------------------------------------- frames


def still_setup(ctx, out_dir):
    """Nothing of its own: the still check poses with place() and lights with the film's own sky."""
    return ctx


def render_one(ctx, f: int, segs, path: Path | None) -> tuple[dict, dict]:
    """Frame f the film's way: motion blur from both sides of it (at a cut the shot's own motion runs on, at the loop's seam the first and
    last frames are neighbours: lift_axle_timeline.beside), the drift, focus on the shot's subject."""
    st = tl.frame_state(f, segs)
    info = place(ctx, st)
    seen = hero(ctx, st)

    def pose_at(k):  # (render_frame counts from f + 1 here, so that frame 0 has a frame before it)
        g, shot = tl.beside(f, k - 1, segs)
        state = st if k - 1 == f else blurred(st, tl.frame_state(g, segs, shot))
        pose_only(ctx, state)
        if ctx.get("profile") == "light":
            ctx["sc"].cycles.adaptive_min_samples = min(LIGHT_MIN, ctx["sc"].cycles.samples)
        centre, _ = RL.hero_box(seen)
        RL.organic(ctx["cam"], tl.drift_time(g, state["segment"]), DAYLIGHT, target=centre)
        return info

    rec = RL.render_frame(ctx["realism"], pose_at, f + 1, tl.FPS, segment_of=lambda k: st["segment"], hero=seen, path=path, last=None, drift=False, no_blur=no_blur(ctx, st))
    rec["blur_from"] = [tl.beside(f, k - 1, segs)[0] for k in rec["blur_from"]]
    details = {k: rec.get(k) for k in ("dof", "keyed", "kept_sharp", "blur_from", "render_seconds")}
    details.update(samples=ctx["sc"].cycles.samples, **GG.device_record(ctx))
    return info, details


def still_camera_picture(ctx, f, segs, path):
    """The still check's camera picture is the film's own frame: the same drift, focus and blur."""
    return render_one(ctx, f, segs, path)


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples, trees=not a.no_trees)
    if a.film_light:
        film_light(ctx)
    sc = ctx["sc"]
    ctx["cards"] = cards = GG.force_gpu(sc)  # (again, whatever the profile: benchmarks/detail/gpu_guard says why)
    print("LIFT_DEVICE " + json.dumps({"device": sc.cycles.device, "cards": cards}), flush=True)
    if a.require_gpu:
        GG.require_gpu(cards)
    sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
    sc.render.resolution_percentage = 100
    # Recompute the QUALITY floor after resizing the source scene to the requested frame size.
    sc.cycles.samples = RP.sample_budget(DAYLIGHT, a.samples, (sc.render.resolution_x, sc.render.resolution_y))
    if a.probe:
        ctx["realism"].R = replace(DAYLIGHT, samples=0, still_samples=0)
        sc.cycles.samples = a.samples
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
            print("LIFT_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], "s": round(time.time() - t0, 1), **{k: info.get(k) for k in ("part_box", "part_visible", "subject_box", "clips", "gaps")}}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        if a.probe:
            print("LIFT_PROBE " + json.dumps({"frame": f, "segment": st["segment"], "s": round(time.time() - t0, 1), "part_visible": info.get("part_visible"), "box": info["subject_box"], "dof": real["dof"]}), flush=True)
            continue
        pose_only(ctx, st)  # (back from the blur's last neighbour; what was measured before the render still stands)
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip and contact checks)
        info["gaps"] = contact_check(ctx, st)
        print("LIFT_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"], "gaps": info["gaps"]}), flush=True)
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("LIFT_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"lift-axle-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "device": GG.device_record(ctx), "steady": ctx["steady"], "frames": out}, indent=1))


if __name__ == "__main__":
    main()
