"""EP.84. Cycles renderer: poses the blue hatchback in its street and the sawn-open rain sensor on its bench from rain_sensor_sim, measures what
the camera sees, checks seats and clearances.

What a picture shows is its shot's own list and nothing else (rain_sensor_timeline.MANIFEST, through rain_sensor_sim.pose): pose_only
switches every object of the scene on or off by that list, so a part of another shot cannot stick into this one.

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
from benchmarks.realism import params as RP  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_car as C  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_marks as MK  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_say_show as say  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_sim as sim  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_timeline as tl  # noqa: E402

try:
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    from benchmarks.detail import look as DL  # noqa: E402
    from benchmarks.lf02_moon import common as c  # noqa: E402
    from benchmarks.realism import look as RL  # noqa: E402
    from benchmarks.rain_sensor import rain_sensor_set as TS  # noqa: E402
    from benchmarks.wheel_off import wheel_set as WS  # noqa: E402
except ModuleNotFoundError as e:
    if e.name not in ("bpy", "bpy_extras", "mathutils", "bmesh"):
        raise
    bpy = None  # (a test run)

# In the street the sky lights everything (grey, or blue with its own sun); the bench stands in a dark room under its own lamps (rain_sensor_set.LAMPS).
# The module's two lamps that go with the lens only fill a little and draw an edge. The bevel is 0.12 mm of the cutaway's own millimetres.
DAYLIGHT = replace(RP.QUALITY, bevel_mm=0.12 * 1000.0 * MK.G.K, world_light=1.0, world_seen=0.92, key_w=14.0, rim_w=61.0, exposure=0.08, organic_deg=0.08, sharp_names=("screw",))
# The light film profile (--film-light), as EP.74's: only that flag turns it on, and it never goes below the samples asked for.
FILM_LIGHT = replace(DAYLIGHT, noise_threshold=0.03)
LIGHT_MIN = 16  # the samples every pixel gets before it may stop
FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
NOT_PARTS = (None, "graphic", "scenery", "fx")
ANCHORS = sim.ANCHORS
JOINTS = [part_contact.joint(**j) for j in sim.JOINTS]
SEATS = sim.SEATS
KEY = {"street": 0.01, "bench": 5.0}  # W at a metre of the lamp beside the lens, by set: in the open the sky does it
EDGE = {"street": 0.01, "bench": 24.0}  # and of the one behind the subject
EXPOSE = {"street/wet": 0.36, "street/dry": 0.0, "bench": 0.10}  # stops over the film's own exposure, by light
FOCUS = 0.28  # the share of a subject's box the lens is asked to hold pin-sharp: a wide lens opening, so that the workshop behind it goes soft
LEAST = 0.02  # m: no box counts as less than this from its middle to its farthest side (the drop, grown): a lens opens wide on a thing that has only begun to be there, and shuts again as it grows
# What gets a rounded edge from the realism layer: thick moulded and painted bodies. What is clear, sawn, sprung or stretched keeps the edges of its mesh,
# and the detail package's parts bring their own.
BEVEL = ("Chart case", "Counter bar", "Glass stand")
BENCH_SHUTTER = 0.2  # of a frame, at the bench (the street: the realism layer's own)
STILL = (*C.RAIN, *(n for n, (_, part, _) in MK.parts().items() if part == "graphic"), "Counter beads", "Chart face", "Sign slash")  # they are read, or drawn out already (a rain card is as long as its exposure): no motion blur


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
    p.add_argument("--no-trees", action="store_true", help="(the workflows pass it; this set has none)")
    p.add_argument("--probe", action="store_true", help="a quick look: exactly the samples asked for, no checks, never for a review")
    p.add_argument("--film-light", action="store_true", help="the light film profile: a higher noise threshold")
    p.add_argument("--require-gpu", action="store_true", help="for a rented card: stop (exit code 1) before the first frame when no graphics card is found, instead of falling back to the CPU")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha():
    """The hash of everything that draws a frame (the edit's own layers are not in it)."""
    files = [*(f"rain_sensor_{n}" for n in ("set", "geom", "marks", "cut", "car", "body", "cabin", "yard", "sim", "timeline", "say_show", "assets")), "render_rain_sensor_film", *(f"../detail/{n}" for n in ("params", "geom", "look", "props", "gpu_guard")),
             "../turbocharger/turbo_set", "../turbocharger/turbo_geom", "../turbocharger/turbo_assets", "../part_contact", "../muffler_drain/muffler_geom", "../realism/look", "../realism/params", "../doorhandle/door_real", "../wheel_off/wheel_world", "../wheel_off/wheel_set", "../lf02_moon/common"]
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in files)).hexdigest()


# ---------------------------------------------------------------- build


def build(source=None, samples=16, fx=True, trees=False):
    """The whole scene once, from nothing (source: a car file the workflows still pass; this film draws its own car, and it is not opened).

    It starts from Blender's factory settings, which forget a graphics card switched on before, and the shared setup asks for the CPU: so its
    last step hands the path tracing back to whatever card there is (detail/gpu_guard), and main() does it once more."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.max_bounces, sc.cycles.transmission_bounces, sc.cycles.glossy_bounces, sc.cycles.diffuse_bounces = 9, 6, 4, 3  # (six through glass: the slab, the gel, the block and a drop, in and out)
    sc.cycles.caustics_refractive = sc.cycles.caustics_reflective = False
    sc.cycles.sample_clamp_indirect = 5.0
    sc.cycles.transparent_max_bounces = 48  # (rain in three depths, and the marks over what is clear)
    sc.render.fps = tl.FPS
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    cam.rotation_mode = "QUATERNION"
    sc.collection.objects.link(cam)
    sc.camera = cam
    light = TS.skies(sc)
    objs = {**TS.build_street(TS.street_materials()), **TS.build_bench(TS.bench_materials())}
    lamps, cabin = TS.bench_lamps(sc, objs), TS.cabin_light(sc)
    bpy.context.view_layer.update()
    ctx = dict(sc=sc, cam=cam, objs=objs, lamps=lamps, cabin=cabin, light=light, fx=fx, shown=[], clear=set(), groups={}, points={}, pairs={}, arrays={}, local={})
    ctx["realism"] = RL.upgrade(sc, cam, parts=[objs[n] for n in BEVEL], R=DAYLIGHT, world="keep")
    ctx["steadied"] = [mt.name for mt in bpy.data.materials if DL.steady(mt)]  # (every material in the film is asked: a metal's roughness is kept on the side it was made with, whatever the wear layer did to it)
    ctx["emitters"] = TS.emitters()
    ctx["cards"] = GG.guard_after_reset(sc)
    return ctx


def film_light(ctx):
    """Turns the light film profile on for a built scene. The bounces stay as they are."""
    ctx["realism"].R = FILM_LIGHT  # (render_frame reads the noise threshold from here before every frame)
    ctx["profile"], ctx["cards"] = "light", GG.force_gpu(ctx["sc"])
    print("RAIN_LIGHT " + json.dumps({"cards": ctx["cards"], "device": ctx["sc"].cycles.device}), flush=True)
    return ctx


# ---------------------------------------------------------------- measuring


def px(ctx, p) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], Vector(p))
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def _local(ctx, name) -> np.ndarray:
    """An object's own mesh points (metres, in its own frame), read once until it changes its shape (pose_only)."""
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
    for mesh, limits in sim.group(st, name):
        o = ctx["objs"][mesh]
        if o.hide_render:
            continue
        V = sim.inside(sim.dense(_local(ctx, mesh), mesh, st), limits, st["set"])
        if len(V):
            m = np.array(o.matrix_world)
            out.append(sim.followed(st, name, V @ m[:3, :3].T + m[:3, 3]))
            objs.append(o)
    objs += [ctx["objs"][n] for n in sim.OWN.get(name, ()) if ctx["objs"][n] not in objs]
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


def visible_share(ctx, st, P, own) -> float:
    """The share of a subject's points in the picture that nothing else stands in front of (rays from the lens; the last 2 mm are
    the subject's own seat). What the picture lets one look through (panes, gel, water) and what is only light hides nothing."""
    dg = bpy.context.evaluated_depsgraph_get()
    eye = ctx["cam"].matrix_world.translation
    S = _screen(ctx, P)
    P = P[np.all((S >= 0) & (S <= (1080, 1920)), axis=1)]
    if not len(P):
        return 0.0
    P = visibility_points(P)
    others, clear = [], TS.seen_through(st)
    lo, hi = np.minimum(P.min(0), eye) - 1e-3, np.maximum(P.max(0), eye) + 1e-3
    for o in ctx["shown"]:
        if o in own or o["part"] in ("fx", "graphic") or o.name in clear:
            continue
        b = np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box])
        if np.all(b.max(0) >= lo) and np.all(b.min(0) <= hi):
            inv = o.matrix_world.inverted()
            others.append((o, inv, inv @ eye))
    seen, seat = 0, 0.004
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


def pose_only(ctx, st):
    """The scene at a timeline state, a pure function of it: the shot's own parts and no others, their matrices and shapes, the camera."""
    P = sim.pose(st)
    shown = []
    for name, o in ctx["objs"].items():
        on = name in P
        if o.hide_render == on:
            o.hide_render = not on
        if on:
            o.matrix_world = Matrix(P[name].tolist())
            shown.append(o)
    bench = st["set"] == "bench"
    ctx["sc"].render.motion_blur_shutter = BENCH_SHUTTER if bench else DAYLIGHT.shutter
    for name in TS.reshape(ctx["objs"], st, sim):
        ctx["arrays"].pop(name, None)
        ctx["local"].pop(name, None)
    TS.say(ctx["objs"], st, sim)
    TS.set_sky(ctx["light"], st)
    TS.set_weather(1.0 if st["wet_day"] else 0.0, st["wipe"], st["rain"] % 1.0, st["flag"])
    TS.set_lamps(ctx["lamps"], ctx["cabin"], st)
    ctx["sc"].view_settings.exposure = DAYLIGHT.exposure + EXPOSE["bench" if bench else "street/wet" if st["wet_day"] else "street/dry"] + st["stops"]
    ctx["realism"].key.R = replace(ctx["realism"].key.R, rim_w=KEY[st["set"]])
    ctx["realism"].rim.R = replace(ctx["realism"].rim.R, rim_w=EDGE[st["set"]])
    for lamp in (ctx["realism"].key.obj, ctx["realism"].rim.obj):
        lamp.visible_glossy = lamp.visible_transmission = not bench  # (round lamps: their discs would stand in the slab's faces)
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.02, 400.0))
    ctx["cam"].rotation_quaternion = _aim(st["cam"])
    ctx["shown"], ctx["clear"], ctx["gone"], ctx["at"] = shown, TS.seen_through(st), TS.gone(st), P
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
    info = {k: st[k] for k in ("t", "cam", "set", "segment", "list", "u", "card", "events", "props", "wipe", "rain", "wet_day", *tl.ACTS)}
    info["shows"] = sorted(o.name for o in ctx["shown"])  # (what the picture really has in it: the assembly compares it with the shot's list)
    info["points"] = {}
    boxes = {n: _screen(ctx, V) for n, (V, _) in measured.items() if len(V)}
    info["subject_box"] = _box01(boxes.get(st["subject"][0], np.zeros((0, 2))))
    seen = {n: visible_share(ctx, st, V, measured[n][1]) for n, (V, _) in measured.items() if len(V)}
    rows = {n: dict(say.measured_box(boxes[n]), visible=seen[n]) for n in say.SUBJECTS[st["segment"]] if n in boxes}
    info["show"] = say.row(st, rows)
    if st["part"]:
        n = st["part"]["name"]
        info.update(part=n, part_box=_box01(boxes.get(n, np.zeros((0, 2)))), part_visible=seen.get(n, 0.0))
    return info


def focus_box(V, eye) -> tuple:
    """(middle, half its size on each axis) of the box the lens focuses on, from a subject's own points (metres)."""
    lo, hi = V.min(0), V.max(0)
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    half = half * max(1.0, LEAST / max(float(half.max()), 1e-9))  # (its proportions kept)
    return mid, half * min(1.0, max(FOCUS, 0.032 * float(np.linalg.norm(mid - np.asarray(eye))) / half.max()))  # (a flat chart keeps its depth)


def aperture(st, V=None) -> dict:
    """What benchmarks/realism/look.focus makes of that box, worked out without Blender (the drift, a few hundredths of a degree, left out)."""
    eye, at = (np.asarray(st["cam"][k], float) for k in ("loc", "target"))
    mid, half = focus_box(sim.group_points(st, st["subject"][0]) if V is None else V, eye)
    ahead = (at - eye) / np.linalg.norm(at - eye)
    dist = max(0.01, float((mid - eye) @ ahead))
    depth = RP.focus_depth(2 * float(half @ np.abs(ahead)), 2 * float(half.max()))
    return {"focus_m": round(dist, 4), "depth_m": round(depth, 4), "fstop": RP.auto_fstop(st["cam"]["lens"], dist, depth, k=DAYLIGHT.dof_depth_k)}


def hero(ctx, st):
    """What the lens focuses on: the box of the shot's own subject (not of the whole object it is a part of)."""
    mid, half = focus_box(ctx["points"][st["subject"][0]], st["cam"]["loc"])
    lo, hi = mid - half, mid + half
    bounds = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [SimpleNamespace(type="MESH", name="focus box", matrix_world=Matrix.Identity(4), bound_box=bounds, hide_render=False)]


def no_blur(ctx, st):
    """The marks, what is counted or read, and the rain's cards."""
    return [ctx["objs"][n] for n in STILL]


# ---------------------------------------------------------------- the checks


def _solid(ctx):
    """What has a body in this picture: not the marks, nor the housing's near half once the cut has run over it, nor a drop that has not come yet."""
    flat = lambda o: o.matrix_world.to_scale().z < 0.02  # noqa: E731
    return [o for o in ctx["shown"] if o["part"] not in NOT_PARTS and o.name not in ctx["gone"] and not (o["part"] in ("drops", "bubble") and flat(o))]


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
            W, G = ((Va, Ta), (Vb, Tb))[other]
            if not len(F) or not len(G):
                return None
            lo, hi = W[G].min((0, 1)) - far, W[G].max((0, 1)) + far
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
    for (V, F), t, (W, G) in (((Va, Ta), tree[1], (Vb, Tb)), ((Vb, Tb), tree[0], (Va, Ta))):
        P = np.concatenate([V[np.unique(F)], V[F].mean(1)])
        lo, hi = W[G].min((0, 1)) - far, W[G].max((0, 1)) + far
        for x in P[np.all(P >= lo, 1) & np.all(P <= hi, 1)]:
            hit = t.find_nearest(Vector(x), far)
            if hit[0] is not None and hit[3] < best:
                best = hit[3]
    return float(best) if math.isfinite(best) else None


def gaps(ctx) -> tuple[list, dict]:
    """The parts shown and every near pair's least distance (0.0: their surfaces cross). A pair is measured again only when one of
    the two has moved against the other or changed its meshes: most of the bench never moves."""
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
        first = np.linalg.inv(ctx["at"][by[a][0].name])  # (off the pose's own numbers: Blender's are only good to some micrometres out in the street)
        key = (a, b, tuple((o.name, o.get("shape", ""), ((first @ ctx["at"][o.name]).round(6) + 0.0).tobytes()) for o in by[a] + by[b]))
        if key not in ctx["pairs"]:
            ctx["pairs"][key] = least(ctx, by[a], by[b])
        if ctx["pairs"][key] is not None:
            out[(a, b)] = ctx["pairs"][key]
    return list(by), out


def contact_check(ctx, st=None):
    """Every part on its seat (benchmarks/part_contact.py); nothing may be in the air."""
    parts, near = gaps(ctx)
    return part_contact.judge(parts, near, JOINTS if st is None else [part_contact.joint(**j) for j in sim.joints(st)], ANCHORS, free=() if st is None else sim.free(st))


def clip_check(ctx, st=None):
    """Pairs of shown parts whose surfaces cross, except the declared seats (welded, bolted, strapped or pressed)."""
    return [f"{a} x {b}" for (a, b), g in gaps(ctx)[1].items() if g == 0.0 and frozenset((a, b)) not in SEATS]


# ---------------------------------------------------------------- frames


def still_setup(ctx, out_dir):
    """Nothing of its own: the still check poses with place() and lights with the film's own sky."""
    return ctx


def render_one(ctx, f: int, segs, path: Path | None) -> tuple[dict, dict]:
    """Frame f the film's way: motion blur from both sides of it (at a cut the shot's own motion runs on, at the loop's seam the first and
    last frames are neighbours: rain_sensor_timeline.beside), the drift, focus on the shot's subject."""
    st = tl.frame_state(f, segs)
    info = place(ctx, st)
    seen = hero(ctx, st)

    def pose_at(k):  # (render_frame counts from f + 1 here, so that frame 0 has a frame before it)
        g, shot, stage = tl.beside(f, k - 1, segs)
        state = st if k - 1 == f else tl.frame_state(g, segs, shot, stage)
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
    ctx["cards"] = GG.force_gpu(ctx["sc"])  # (again, whatever the profile: see build)
    if a.film_light:
        film_light(ctx)
    sc = ctx["sc"]
    print("RAIN_DEVICE " + json.dumps({"device": sc.cycles.device, "cards": ctx["cards"], "steadied": ctx["steadied"], "lights": ctx["emitters"]}), flush=True)
    if a.require_gpu:
        GG.require_gpu(ctx["cards"])  # (what the last force_gpu found: main()'s own, or the light profile's)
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
            print("RAIN_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], **{k: info.get(k) for k in (
                "part_box", "part_visible", "subject_box", "clips", "gaps")}}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        if a.probe:
            print("RAIN_PROBE " + json.dumps({"frame": f, "segment": st["segment"], "s": round(time.time() - t0, 1), "part_visible": info.get("part_visible"), "box": info["subject_box"], "dof": real["dof"]}), flush=True)
            continue
        pose_only(ctx, st)  # (back from the blur's last neighbour; what was measured before the render still stands)
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip and contact checks)
        info["gaps"] = contact_check(ctx, st)
        print("RAIN_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"], "gaps": info["gaps"]}), flush=True)
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("RAIN_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"rain-sensor-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
