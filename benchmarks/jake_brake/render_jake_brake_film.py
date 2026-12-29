"""EP.81. Cycles renderer: poses the truck on its road, the brake drum, the sawn engine, the single cylinder, the chart, the driveline and the
switch from jake_brake_sim, measures what the camera sees, checks seats and clearances.

The graphics card is taken, checked and recorded by the shared guard (benchmarks/detail/gpu_guard.py), and every metal in the scene is held on
one side of a mirror's edge after the realism layer has done its work (benchmarks/detail/look.steady).

Importable without Blender (the tests read ANCHORS, SEATS and the sources' hash); everything that draws needs bpy."""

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
from benchmarks.detail import params as DP  # noqa: E402
from benchmarks.jake_brake import jake_brake_say_show as say  # noqa: E402
from benchmarks.jake_brake import jake_brake_sim as sim  # noqa: E402
from benchmarks.jake_brake import jake_brake_timeline as tl  # noqa: E402
from benchmarks.realism import params as RP  # noqa: E402

try:
    import bpy
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    from benchmarks.detail import look as DL  # noqa: E402
    from benchmarks.jake_brake import jake_brake_set as TS  # noqa: E402
    from benchmarks.lf02_moon import common as c  # noqa: E402
    from benchmarks.realism import look as RL  # noqa: E402
    from benchmarks.wheel_off import wheel_set as WS  # noqa: E402
except ModuleNotFoundError as e:
    if e.name not in ("bpy", "bpy_extras", "mathutils", "bmesh"):
        raise
    bpy = None  # (a test run)

# The sky and its own sun light everything; the module's two lamps only fill the sawn faces and draw an edge. The bevel is 0.6 mm of the part's
# own size (a bench part is built SCALE times as large); the truck's stands in ROAD_BEVEL.
DAYLIGHT = replace(RP.QUALITY, bevel_mm=0.6 * DP.SCALE, world_light=1.0, world_seen=0.92, key_w=14.0, rim_w=61.0, exposure=0.08, organic_deg=0.08, sharp_names=("bolt",))
FILM_LIGHT = replace(DAYLIGHT, noise_threshold=0.03)  # the light film profile (--film-light): only that flag turns it on, and it never goes below the samples asked for
LIGHT_MIN = 16  # the samples every pixel gets before it may stop
ROAD_BEVEL = 3.0
ROAD_SEEN = 0.62  # how bright the lens sees the highway's sky, as EP.74
FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
NOT_PARTS = (None, "graphic", "scenery", "fx")
ANCHORS = sim.ANCHORS
JOINTS = [part_contact.joint(**j) for j in sim.JOINTS]
SEATS = sim.SEATS
LAMPS = {"cyl": (9.0, 8.0), "dash": (9.0, 8.0), "road": (0.0, DAYLIGHT.key_w)}  # W at a metre of the rim and the key by set, where they are not DAYLIGHT's: behind the sawn cylinder the rim burnt the head's side white, and the key made its sawn face as bright as the cards over it
ROAD_EXPOSURE = 0.27  # and on the road
FOCUS = 0.28  # the share of a subject's box the lens is asked to hold pin-sharp: a wide lens opening, so that the garage behind it goes soft
WORN = ("Truck trailer frame", "Truck frame", "Truck fifth wheel", "Truck steps", "Truck cab guard")  # the truck's plain steel: bevels and wear from the realism layer (as EP.74); every bench part has the package's own edges and wear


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
    p.add_argument("--sets", default="", help="build these sets only (for a quick look)")
    p.add_argument("--probe", action="store_true", help="a quick look: exactly the samples asked for, no checks, never for a review")
    p.add_argument("--film-light", action="store_true", help="the light film profile: a higher noise threshold")
    p.add_argument("--require-gpu", action="store_true", help="for a rented card: stop (exit code 1) before the first frame when no graphics card is found, instead of falling back to the CPU")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


SOURCES = (
    "render_jake_brake_film", "jake_brake_set", "jake_brake_geom", "jake_brake_mesh", "jake_brake_motion", "jake_brake_road", "jake_brake_sim", "jake_brake_timeline", "jake_brake_say_show", "jake_brake_assets",
    "../detail/params", "../detail/geom", "../detail/look", "../detail/props", "../detail/gpu_guard", "../part_contact", "../realism/look", "../realism/params",
    "../synchronizer/sync_set", "../synchronizer/sync_geom", "../synchronizer/sync_sim", "../turbocharger/turbo_set", "../turbocharger/turbo_geom",
    "../tanker_baffles/tanker_geom", "../tanker_baffles/tanker_tank", "../tanker_baffles/tanker_set", "../tanker_baffles/tanker_road", "../doorhandle/door_real", "../wheel_off/wheel_world", "../wheel_off/wheel_set", "../lf02_moon/common",
)  # what draws a frame; the edit's own layers are not in it


def sources_sha():
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in SOURCES)).hexdigest()


# ---------------------------------------------------------------- build


def build(source=None, samples=16, fx=True, trees=False, sets=sim.SETS):
    """The whole scene once, from nothing. (source: a car file the workflows still pass; trees: a switch they still set. Neither is used: there is
    no car, and the road's firs always stand.) sets: only these, for a quick look."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.max_bounces, sc.cycles.transmission_bounces, sc.cycles.glossy_bounces, sc.cycles.diffuse_bounces = 7, 4, 4, 3
    sc.cycles.caustics_refractive = sc.cycles.caustics_reflective = False
    sc.cycles.sample_clamp_indirect = 5.0
    sc.cycles.transparent_max_bounces = 24
    sc.render.fps = tl.FPS
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    cam.rotation_mode = "QUATERNION"
    sc.collection.objects.link(cam)
    sc.camera = cam
    worlds = TS.skies(sc, sets)
    for scene, w in worlds.items():
        RL.separate_background(w, ROAD_SEEN if scene == "road" else DAYLIGHT.world_seen)
    made = TS.build(sets)
    objs = made["objs"]
    bpy.context.view_layer.update()
    worn = [objs[n] for n in WORN if n in objs]
    RL.bevel_all(worn, replace(DAYLIGHT, bevel_mm=ROAD_BEVEL))
    ctx = dict(sc=sc, cam=cam, objs=objs, yard=made["yard"], worlds=worlds, fx=fx, shown=[], groups={}, points={}, pairs={}, arrays={}, local={}, cards=[])
    ctx["realism"] = RL.upgrade(sc, cam, parts=worn, R=DAYLIGHT, world="keep")
    ctx["steady"] = {mt.name: n for mt in bpy.data.materials for n in [DL.steady(mt)] if n}  # (every metal, whoever made it: the realism layer's wear has just touched their roughness)
    ctx["emitters"] = TS.emitters()
    if TS.stray_emitters() or TS.lit_text():
        raise SystemExit(f"This film's picture may not have: lights {TS.stray_emitters()}, words {TS.lit_text()}")
    ctx["cards"] = GG.guard_after_reset(sc)
    return ctx


def film_light(ctx):
    """Turns the light film profile on for a built scene. The bounces stay as they are."""
    ctx["realism"].R = FILM_LIGHT  # (render_frame reads the noise threshold from here before every frame)
    ctx["profile"], ctx["cards"] = "light", GG.force_gpu(ctx["sc"])
    print("JAKE_LIGHT " + json.dumps({"cards": ctx["cards"], "device": ctx["sc"].cycles.device}), flush=True)
    return ctx


# ---------------------------------------------------------------- measuring


def _local(ctx, name) -> np.ndarray:
    """An object's own mesh points (metres, in its own frame), read once."""
    known = ctx["local"]
    if name not in known:
        o = ctx["objs"][name]
        co = np.empty(3 * len(o.data.vertices), np.float32)
        o.data.vertices.foreach_get("co", co)
        known[name] = co.reshape(-1, 3).astype(np.float64)
    return known[name]


def _group_verts(ctx, st, name) -> tuple[np.ndarray, list]:
    """A group's world points off the meshes as they stand now, and its objects."""
    out, objs = [], []
    for mesh, *limits in sim.group(st, name):
        o = ctx["objs"].get(mesh)
        if o is None or o.hide_render:
            continue
        V = sim.cut_away(st, mesh, sim.inside(_local(ctx, mesh), limits))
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
    if len(points) <= 2000:
        return points
    return points[np.random.default_rng(7).choice(len(points), 600, replace=False)]


def _blocks(ctx, o, e, d, dg) -> bool:
    """Whether an object stands in a ray's way (its own frame: from e along d). What the panel's lower edge leaves out of a rod lets it through."""
    clipped = o.name in sim.CLIPPED and ctx["st"]["set"] == "road"
    way, left, start = d.normalized(), d.length, e.copy()
    for _ in range(12):
        hit, at, _, _ = o.ray_cast(start, way, distance=left, depsgraph=dg)
        if not hit:
            return False
        if not clipped or not sim.left_out(ctx["st"], o.name, np.array([tuple(at)]), ctx["pose"])[0]:
            return True
        step = (at - start).length + 1e-5
        start, left = start + way * step, left - step
        if left <= 0:
            return False
    return True


def _bounds(o) -> tuple:
    b = np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box])
    return b.min(0), b.max(0)


def visible_share(ctx, P, own) -> float:
    """The share of a subject's points in the picture that nothing else stands in front of (rays from the lens; the last 2 mm are the
    subject's own seat). The air's arrows hide nothing: they are marks."""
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
        if o in own or o["part"] in ("fx", "graphic"):
            continue
        a, b = _bounds(o)
        if np.all(b >= lo) and np.all(a <= hi):
            inv = o.matrix_world.inverted()
            others.append((o, inv, inv @ eye))
    seen, seat = 0, 0.002
    for p in P:
        p = Vector(p)
        reach = 1 - seat / max(seat + 1e-4, (p - eye).length)
        for o, inv, e in others:
            if _blocks(ctx, o, e, (inv @ p - e) * reach, dg):
                break
        else:
            seen += 1
    return round(seen / len(P), 3)


# ---------------------------------------------------------------- one frame


def _show(o, on):
    if o.hide_render == on:
        o.hide_render = not on


def pose_only(ctx, st):
    """The scene at a timeline state, a pure function of it: matrices, what is shown, what the materials read, the sky, the camera."""
    P = sim.pose(st)
    if "Dash cable" in P:
        P["Dash cable ends"] = P["Dash cable"]
    colour, road = sim.tints(st), st["set"] == "road"
    shown = []
    for name, o in ctx["objs"].items():
        on = name in P
        _show(o, on)
        if on:
            o.matrix_world = Matrix(P[name].tolist())
            r, g, b, a = colour.get(name, sim.WHITE if name not in sim.CLIPPED else (1.0, 1.0, 1.0, 0.0 if road else 1.0))
            o.color = (r, g, b, a)
            shown.append(o)
    scene = "road" if road else "garage"
    if ctx.get("scene") != scene:
        for k, objs in ctx["yard"].items():
            for o in objs:
                _show(o, k == scene)
        ctx["sc"].world, ctx["scene"] = ctx["worlds"][scene], scene
    ctx["sc"].view_settings.exposure = DAYLIGHT.exposure + (ROAD_EXPOSURE if road else 0.0)
    rim, key = LAMPS.get(st["set"], (DAYLIGHT.rim_w, DAYLIGHT.key_w))
    ctx["realism"].rim.R = replace(ctx["realism"].rim.R, rim_w=rim)
    ctx["realism"].key.R = replace(ctx["realism"].key.R, rim_w=key)
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.05, 9000.0) if road else (0.02, 400.0))
    ctx["cam"].rotation_quaternion = _aim(st["cam"])
    ctx.update(shown=shown, st=st, pose=P)
    bpy.context.view_layer.update()


def _aim(cam):
    """The lens on its target, then rolled about its own axis."""
    from mathutils import Quaternion

    d = Vector(cam["target"]) - Vector(cam["loc"])
    return d.to_track_quat("-Z", "Y") @ Quaternion((0.0, 0.0, 1.0), math.radians(cam.get("roll", 0.0)))


def place(ctx, st):
    """Poses the whole scene and measures it."""
    pose_only(ctx, st)
    names = dict.fromkeys(say.SUBJECTS[st["segment"]] + tuple(st["subject"]) + ((st["part"]["name"],) if st["part"] else ()))
    measured = {n: _group_verts(ctx, st, n) for n in names}
    ctx["groups"] = {n: objs for n, (_, objs) in measured.items()}  # (what the still check's set views look at)
    ctx["points"] = {n: V for n, (V, _) in measured.items()}
    info = {k: st[k] for k in ("t", "cam", "set", "segment", "u", "card", "card_sub", "events", "clock", *tl.ACTS)}
    boxes = {n: _screen(ctx, V) for n, (V, _) in measured.items() if len(V)}
    info["subject_box"] = _box01(boxes.get(st["subject"][0], np.zeros((0, 2))))
    seen = {n: visible_share(ctx, V, measured[n][1]) for n, (V, _) in measured.items() if len(V)}
    rows = {}
    turning = [n for n in say.SUBJECTS[st["segment"]] if sim.turns(st, n)]
    other, first = say.neighbour(st) if turning else (None, False)
    Q = sim.pose(other) if turning else {}
    for n in say.SUBJECTS[st["segment"]]:
        if n in boxes:
            rows[n] = dict(say.measured_box(boxes[n]), visible=seen[n])
            if n in turning:
                mesh = sim.turns(st, n)[0]
                rows[n].update(say.turning(st, n, np.array(ctx["objs"][mesh].matrix_world), Q[mesh], other, first))
    info["show"] = say.row(st, rows)
    if st["part"]:
        n = st["part"]["name"]
        info.update(part=n, part_box=_box01(boxes.get(n, np.zeros((0, 2)))), part_visible=seen.get(n, 0.0))
    return info


def hero(ctx, st):
    """What the lens focuses on: the box of the shot's own subject (not of the whole object it is a part of)."""
    V = ctx["points"][st["subject"][0]]
    lo, hi = V.min(0), V.max(0)
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    half = half * min(1.0, max(FOCUS, 0.032 * float(np.linalg.norm(mid - np.asarray(st["cam"]["loc"]))) / half.max()))
    lo, hi = mid - half, mid + half
    bounds = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [SimpleNamespace(type="MESH", name="focus box", matrix_world=Matrix.Identity(4), bound_box=bounds, hide_render=False)]


def no_blur(ctx, st):
    """The dials' needles and the chart's bead: they are read."""
    return [o for n, o in ctx["objs"].items() if n.endswith(" needle") or n == "Chart bead"]


# ---------------------------------------------------------------- the checks


def _solid(ctx):
    return [o for o in ctx["shown"] if o["part"] not in NOT_PARTS]


def _triangles(ctx, objs):
    """(vertices in the world, triangles) of a part's objects, without what the panel's edge leaves out; the meshes themselves are read once."""
    dg, V, T, n = bpy.context.evaluated_depsgraph_get(), [], [], 0
    for o in objs:
        at = o.data.name if not o.modifiers or o.get("detail") else o.name
        if at not in ctx["arrays"]:
            v, t = part_contact._mesh_arrays(o, dg)
            inv = np.array(o.matrix_world.inverted())
            ctx["arrays"][at] = v @ inv[:3, :3].T + inv[:3, 3], np.asarray(t)
        v, t = ctx["arrays"][at]
        m = np.array(o.matrix_world)
        if ctx["st"]["set"] == "road" and o.name in sim.CLIPPED:
            t = t[~sim.left_out(ctx["st"], o.name, v, ctx["pose"])[t].any(1)]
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
        for own in (0, 1):
            (V, F), (Q, H) = ((Va, Ta), (Vb, Tb)) if own == 0 else ((Vb, Tb), (Va, Ta))
            if not len(F) or not len(H):
                return None
            lo, hi = Q[H].min((0, 1)) - far, Q[H].max((0, 1)) + far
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
    for (V, F), t, (Q, H) in (((Va, Ta), tree[1], (Vb, Tb)), ((Vb, Tb), tree[0], (Va, Ta))):
        P = np.concatenate([V[np.unique(F)], V[F].mean(1)])
        lo, hi = Q[H].min((0, 1)) - far, Q[H].max((0, 1)) + far
        for x in P[np.all(P >= lo, 1) & np.all(P <= hi, 1)]:
            hit = t.find_nearest(Vector(x), far)
            if hit[0] is not None and hit[3] < best:
                best = hit[3]
    return float(best) if math.isfinite(best) else None


def gaps(ctx) -> tuple[list, dict]:
    """The parts shown and every near pair's least distance (0.0: their surfaces cross). A pair is measured again only when one of the two has
    moved against the other; of each part only the objects near the other one are read (the truck is a hundred objects)."""
    by = {}
    for o in _solid(ctx):
        by.setdefault(o["part"], []).append(o)
    far = part_contact.SEARCH
    box = {part: [(a - far, b + far) for a, b in map(_bounds, objs)] for part, objs in by.items()}
    out = {}
    for a, b in combinations(sorted(by), 2):
        near = [(i, j) for i, (la, ha) in enumerate(box[a]) for j, (lb, hb) in enumerate(box[b]) if np.all(la <= hb) and np.all(lb <= ha)]
        if not near:
            continue
        A, B = [by[a][i] for i in sorted({i for i, _ in near})], [by[b][j] for j in sorted({j for _, j in near})]
        first = A[0].matrix_world.inverted()
        key = (a, b, tuple((o.name, tuple(round(v, 6) for row in first @ o.matrix_world for v in row)) for o in A + B))
        if key not in ctx["pairs"]:
            ctx["pairs"][key] = least(ctx, A, B)
        if ctx["pairs"][key] is not None:
            out[(a, b)] = ctx["pairs"][key]
    return list(by), out


def contact_check(ctx, st=None):
    """Every part on its seat (benchmarks/part_contact.py); only the lobe on its way along the shaft may be in the air."""
    parts, near = gaps(ctx)
    return part_contact.judge(parts, near, JOINTS if st is None else [part_contact.joint(**j) for j in sim.joints(st)], ANCHORS, free=() if st is None else sim.free(st))


def clip_check(ctx, st=None):
    """Pairs of shown parts whose surfaces cross, except the declared seats (bolted, hooked, pressed, or painted on)."""
    return [f"{a} x {b}" for (a, b), g in gaps(ctx)[1].items() if g == 0.0 and frozenset((a, b)) not in SEATS]


# ---------------------------------------------------------------- frames


def still_setup(ctx, out_dir):
    """Nothing of its own: the still check poses with place() and lights with the film's own sky."""
    return ctx


def render_one(ctx, f: int, segs, path: Path | None) -> tuple[dict, dict]:
    """Frame f the film's way: motion blur from both sides of it (at a cut the shot's own motion runs on, at the loop's seam the first and
    last frames are neighbours: jake_brake_timeline.beside), the drift, focus on the shot's subject."""
    st = tl.frame_state(f, segs)
    info = place(ctx, st)
    seen = hero(ctx, st)

    def pose_at(k):  # (render_frame counts from f + 1 here, so that frame 0 has a frame before it)
        g, shot = tl.beside(f, k - 1, segs)
        state = st if k - 1 == f else tl.frame_state(g, segs, shot)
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
    sources = sources_sha()  # (before the first frame: a file changed while it renders is not what drew them)
    ctx = build(a.source, a.samples, trees=not a.no_trees, sets=tuple(a.sets.split(",")) if a.sets else sim.SETS)
    ctx["cards"] = GG.force_gpu(ctx["sc"])  # (again, whatever the profile: Blender's factory settings forget a card, and the shared setup asks for the CPU)
    if a.film_light:
        film_light(ctx)
    sc = ctx["sc"]
    print("JAKE_DEVICE " + json.dumps({"device": sc.cycles.device, "cards": ctx["cards"], "steadied": sorted(ctx["steady"]), "emitters": ctx["emitters"]}), flush=True)
    if a.require_gpu:
        GG.require_gpu(ctx["cards"])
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
            print("JAKE_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], "s": round(time.time() - t0, 1), **{k: info.get(k) for k in (
                "part_box", "part_visible", "subject_box", "clips", "gaps")}, "seen": {k: v["visible"] for k, v in info["show"]["objects"].items()}}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        if a.probe:
            print("JAKE_PROBE " + json.dumps({"frame": f, "segment": st["segment"], "s": round(time.time() - t0, 1), "part_visible": info.get("part_visible"), "box": info["subject_box"], "dof": real["dof"]}), flush=True)
            continue
        pose_only(ctx, st)  # (back from the blur's last neighbour; what was measured before the render still stands)
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip and contact checks)
        info["gaps"] = contact_check(ctx, st)
        print("JAKE_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"], "gaps": info["gaps"]}), flush=True)
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("JAKE_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"jake-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources, "frames": out}, indent=1))


if __name__ == "__main__":
    main()
