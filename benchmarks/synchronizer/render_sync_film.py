"""EP.79. Cycles renderer: poses the sectioned synchronizer, the test rig, the plate clutch and the single rings from sync_sim,
measures what the camera sees, checks seats and clearances.

Importable without Blender (the tests read JOINTS, ANCHORS, force_gpu and the sources' hash); everything that draws needs bpy."""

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
from benchmarks.realism import params as RP  # noqa: E402
from benchmarks.synchronizer import sync_geom as G  # noqa: E402
from benchmarks.synchronizer import sync_say_show as say  # noqa: E402
from benchmarks.synchronizer import sync_sim as sim  # noqa: E402
from benchmarks.synchronizer import sync_timeline as tl  # noqa: E402

try:
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    from benchmarks.lf02_moon import common as c  # noqa: E402
    from benchmarks.realism import look as RL  # noqa: E402
    from benchmarks.synchronizer import sync_set as TS  # noqa: E402
    from benchmarks.wheel_off import wheel_set as WS  # noqa: E402
except ModuleNotFoundError as e:
    if e.name not in ("bpy", "bpy_extras", "mathutils", "bmesh"):
        raise
    bpy = None  # (a test run)

# The sky and its own sun light everything; the module's two lamps only fill the sawn faces and draw an edge. The bevel is 0.6 mm of the
# part's own size (the bench is built SCALE times as large).
DAYLIGHT = replace(RP.QUALITY, bevel_mm=0.6 * G.SCALE, world_light=1.0, world_seen=0.92, key_w=14.0, rim_w=61.0, exposure=0.08, organic_deg=0.08, sharp_names=("bolt",))
# The light film profile (--film-light), as EP.74's: only that flag turns it on, and it never goes below the samples asked for.
FILM_LIGHT = replace(DAYLIGHT, noise_threshold=0.03)
LIGHT_MIN = 16  # the samples every pixel gets before it may stop
FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
NOT_PARTS = (None, "graphic", "scenery", "fx")
ANCHORS = sim.ANCHORS
JOINTS = [part_contact.joint(**j) for j in sim.JOINTS]
SEATS = sim.SEATS
RIM_OFF = ("Gear", "Cone", "Clutch cover", "Flywheel")  # what the lamp behind the subject does not light (see unlit_by_rim)
RIM_OFF_IN = {"D3-push": ("Hub cut", "Sleeve cut", "Sleeve teeth", "Sleeve"), "E5-intermediate": ("Mid ring",)}  # nor, in these shots, these: it lay on them like a mirror's flash
FILL = {}  # W at a metre, over the key's own (by shot)
FOCUS = 0.28  # the share of a subject's box the lens is asked to hold pin-sharp: a wide lens opening, so that the garage behind it goes soft
EXPOSE = {}  # stops over the film's own exposure (by shot)
NO_BEVEL = ("Hub", "Sleeve", "Ring", "Wide ring", "Mid ring", "Gear", "Cone", "Needles", "Spring", "Pivot", "Bearing nose", *sim.CHIPS, "Friction disc", "Disc marks", "Gear mark", "Bench", "Gap band", "Sweep", "Dial face", "Timer face", "Dial post", "Timer post", "Dial arm", "Timer arm", "Sleeve teeth",
            "Needle gear", "Needle shaft", "Timer hand", *(n for n in G.parts() if n.endswith(" cut")))
# (toothed rings whose edges are drawn in the mesh, sawn faces a fifth of a millimetre thick, thin or stretched things: a bevel would eat them)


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
    files = ["render_sync_film", "sync_set", "sync_geom", "sync_sim", "sync_timeline", "sync_say_show", "sync_assets", "../turbocharger/turbo_set", "../turbocharger/turbo_geom", "../part_contact", "../muffler_drain/muffler_geom", "../realism/look", "../realism/params",
             "../doorhandle/door_real", "../wheel_off/wheel_world", "../wheel_off/wheel_set", "../lf02_moon/common"]  # (what draws a frame; the edit's own layers are not in it)
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in files)).hexdigest()


# ---------------------------------------------------------------- build


def force_gpu(sc, preferences=None) -> list[str]:
    """Hands the path tracing to the machine's graphics cards and returns their names (none found: the CPU keeps it).

    EP.74's lesson: build() starts from Blender's factory settings, which forget a card switched on before, and the shared setup asks for
    the CPU. So build() ends with this, main() calls it again, and every frame's record says what it was rendered on."""
    addon = (preferences or bpy.context.preferences).addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            found = [d for d in addon.get_devices_for_type(kind) if d.type == kind]
        except (TypeError, ValueError):  # (a Blender built without this kind)
            found = []
        if found:
            addon.compute_device_type = kind
            for d in addon.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            return [d.name for d in found]
    return []


def build(source=None, samples=16, fx=True, trees=False):
    """The whole scene once, from nothing (source: a car file the workflows still pass; the garage has no car, and it is not opened)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.max_bounces, sc.cycles.transmission_bounces, sc.cycles.glossy_bounces, sc.cycles.diffuse_bounces = 7, 2, 4, 3
    sc.cycles.caustics_refractive = sc.cycles.caustics_reflective = False
    sc.cycles.sample_clamp_indirect = 5.0
    sc.cycles.transparent_max_bounces = 32  # (the wheels' left-out quarters, many deep)
    sc.render.fps = tl.FPS
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    cam.rotation_mode = "QUATERNION"
    sc.collection.objects.link(cam)
    sc.camera = cam
    light = TS.sky(sc)
    Mt = TS.materials()
    objs = TS.build_parts(Mt)
    yard = TS.build_yard(Mt, source)
    gap_lamp = TS.gap_lamp(sc)
    bpy.context.view_layer.update()
    ctx = dict(sc=sc, cam=cam, objs=objs, yard=yard, light=light, gap_lamp=gap_lamp, fx=fx, shown=[], groups={}, points={}, pairs={}, arrays={}, cards=[])
    ctx["realism"] = RL.upgrade(sc, cam, parts=[o for n, o in objs.items() if n not in NO_BEVEL], R=DAYLIGHT, world="keep")
    ctx["unlit"] = {shot: unlit_by_rim([objs[n] for n in (*RIM_OFF, *more)]) for shot, more in {None: (), **RIM_OFF_IN}.items()}
    ctx["emitters"] = TS.emitters()
    ctx["cards"] = force_gpu(sc)
    return ctx


def unlit_by_rim(targets):
    """What the lamp behind the subject leaves alone (its receivers): it stands a hand's width from them and burnt their teeth to white paper."""
    rest = bpy.data.collections.new("Rim leaves alone")
    for o in targets:
        rest.objects.link(o)
    for link in rest.collection_objects:
        link.light_linking.link_state = "EXCLUDE"
    return rest


def film_light(ctx):
    """Turns the light film profile on for a built scene. The bounces stay as they are."""
    ctx["realism"].R = FILM_LIGHT  # (render_frame reads the noise threshold from here before every frame)
    ctx["profile"], ctx["cards"] = "light", force_gpu(ctx["sc"])
    print("SYNC_LIGHT " + json.dumps({"cards": ctx["cards"], "device": ctx["sc"].cycles.device}), flush=True)
    return ctx


def require_gpu(cards) -> list[str]:
    """--require-gpu: the cards force_gpu found, or the end of the run. On a rented machine a silent fall back to the CPU costs ten times the
    money and gives a film of the wrong device. (Blender ends with exit code 1 on it, with or without --python-exit-code.)"""
    if not cards:
        raise SystemExit("--require-gpu: no graphics card found (would fall back to CPU)")
    return cards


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
    for mesh, limits in sim.group(st, name):
        o = ctx["objs"][mesh]
        if o.hide_render:
            continue
        V = sim.inside(_local(ctx, mesh), limits)
        if len(V):
            m = np.array(o.matrix_world)
            out.append(sim.followed(st, name, sim.cut_away(st, mesh, V @ m[:3, :3].T + m[:3, 3])))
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


def _blocks(o, e, d, dg, st) -> bool:
    """Whether an object stands in a ray's way (its own frame: from e along d); a cut-away wheel's left-out quarter lets it through."""
    clipped = o.name in sim.CLIPPED and st["set"] != "show"
    way, left, start = d.normalized(), d.length, e.copy()
    for _ in range(24):
        hit, at, _, _ = o.ray_cast(start, way, distance=left, depsgraph=dg)
        if not hit:
            return False
        if not clipped or not sim.is_open(*(o.matrix_world @ at), o.name, st["window"]):
            return True
        step = (at - start).length + 1e-5
        start, left = start + way * step, left - step
        if left <= 0:
            return False
    return True


def visible_share(ctx, st, P, own) -> float:
    """The share of a subject's points in the picture that nothing else stands in front of (rays from the lens; the last 2 mm are
    the subject's own seat). A wheel in the section hides things only with what the saw left of it."""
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
            if _blocks(o, e, d, dg, st):
                break
        else:
            seen += 1
    return round(seen / len(P), 3)


# ---------------------------------------------------------------- one frame


STATED = ("Gear cut", "Cone", "Ring", "Ring cut", "Wide ring", "Wide ring cut", "Mid ring", "Sleeve")  # every object whose material reads the object's colour (left at Blender's own white, a ring is drawn worn out: review 1)


def _show(o, on):
    if o.hide_render == on:
        o.hide_render = not on


def pose_only(ctx, st):
    """The scene at a timeline state, a pure function of it: matrices, what is shown, the marks in the air, the camera."""
    P = sim.pose(st)
    shown = []
    for name, o in ctx["objs"].items():
        on = name in P
        _show(o, on)
        if on:
            o.matrix_world = Matrix(P[name].tolist())
            shown.append(o)
    for name in TS.reshape(ctx["objs"], st):
        ctx["arrays"].pop(name, None)
        ctx.setdefault("local", {}).pop(name, None)
    for o in shown:
        if o.name in STATED:  # (what a material reads: the cone's warmth, the ring's wear, whether the sleeve's window is shut)
            o.color = (st["heat"], st["wear"], 0.0, 0.0 if st["window"] else 1.0)
    TS.aim_gap_lamp(ctx["gap_lamp"], st)
    ctx["realism"].rim.obj.light_linking.receiver_collection = ctx["unlit"].get(st["segment"], ctx["unlit"][None])
    ctx["sc"].view_settings.exposure = DAYLIGHT.exposure + EXPOSE.get(st["segment"], 0.0)
    ctx["realism"].key.R = replace(ctx["realism"].key.R, rim_w=DAYLIGHT.key_w + FILL.get(st["segment"], 0.0))
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.02, 400.0))
    ctx["cam"].rotation_quaternion = _aim(st["cam"])
    ctx["shown"], ctx["whole"] = shown, st["set"] == "show"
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
    info = {k: st[k] for k in ("t", "cam", "set", "segment", "u", "card", "spin", "events", "hide", "props", "ring", "window", "engraved", "thrown", *tl.ACTS)}
    info["points"] = {}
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


def hero(ctx, st):
    """What the lens focuses on: the box of the shot's own subject (not of the whole object it is a part of)."""
    V = ctx["points"][st["subject"][0]]
    lo, hi = V.min(0), V.max(0)
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    half = half * min(1.0, max(FOCUS, 0.032 * float(np.linalg.norm(mid - np.asarray(st["cam"]["loc"]))) / half.max()))  # (a flat dial keeps its depth: what turns beside it must read too)
    lo, hi = mid - half, mid + half
    bounds = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [SimpleNamespace(type="MESH", name="focus box", matrix_world=Matrix.Identity(4), bound_box=bounds, hide_render=False)]


def no_blur(ctx, st):
    """The needles: they are read, and they cross a third of the dial in a quarter of a second."""
    return [ctx["objs"][n] for n in ("Needle gear", "Needle shaft", "Timer hand", "Gap band", "Sweep")]


# ---------------------------------------------------------------- the checks


def _solid(ctx):
    return [o for o in ctx["shown"] if o["part"] not in NOT_PARTS]


def _triangles(ctx, objs):
    """(vertices in the world, triangles) of a part's objects, without what the saw took off them; the meshes themselves are read once."""
    dg, V, T, n = bpy.context.evaluated_depsgraph_get(), [], [], 0
    for o in objs:
        if o.name not in ctx["arrays"]:
            v, t = part_contact._mesh_arrays(o, dg)
            inv = np.array(o.matrix_world.inverted())
            ctx["arrays"][o.name] = v @ inv[:3, :3].T + inv[:3, 3], np.asarray(t)
        v, t = ctx["arrays"][o.name]
        m = np.array(o.matrix_world)
        V.append(v @ m[:3, :3].T + m[:3, 3])
        if o.name in sim.CLIPPED and not ctx["whole"]:
            t = t[~sim.left_out(V[-1][t].mean(1))]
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
        first = by[a][0].matrix_world.inverted()
        key = (a, b, tuple((o.name, o.get("shape", ""), tuple(round(v, 6) for row in first @ o.matrix_world for v in row)) for o in by[a] + by[b]))
        if key not in ctx["pairs"]:
            ctx["pairs"][key] = least(ctx, by[a], by[b])
        if ctx["pairs"][key] is not None:
            out[(a, b)] = ctx["pairs"][key]
    return list(by), out


def contact_check(ctx, st=None):
    """Every part on its seat (benchmarks/part_contact.py); only a chip that has broken off the ring may be in the air."""
    parts, near = gaps(ctx)
    return part_contact.judge(parts, near, JOINTS if st is None else [part_contact.joint(**j) for j in sim.joints(st)], ANCHORS, free=() if st is None else sim.free(st))


def clip_check(ctx, st=None):
    """Pairs of shown parts whose surfaces cross, except the declared seats (welded, bolted, strapped or pressed)."""
    return [f"{a} x {b}" for (a, b), g in gaps(ctx)[1].items() if g == 0.0 and frozenset((a, b)) not in SEATS]


# ---------------------------------------------------------------- frames


def still_setup(ctx, out_dir):
    """Nothing of its own: the still check poses with place() and lights with the film's own sky."""
    return ctx


def device_record(ctx) -> dict:
    """What a frame was really rendered on, for its record (always): a film on the wrong device costs ten times the money."""
    cy = ctx["sc"].cycles
    return dict(profile=ctx.get("profile", "quality"), device=cy.device, cards=ctx["cards"], denoiser=cy.denoiser, noise_threshold=round(cy.adaptive_threshold, 5), adaptive_min_samples=cy.adaptive_min_samples)


def render_one(ctx, f: int, segs, path: Path | None) -> tuple[dict, dict]:
    """Frame f the film's way: motion blur from both sides of it (at a cut the shot's own motion runs on, at the loop's seam the first and
    last frames are neighbours: sync_timeline.beside), the drift, focus on the shot's subject."""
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
    details.update(samples=ctx["sc"].cycles.samples, **device_record(ctx))
    return info, details


def still_camera_picture(ctx, f, segs, path):
    """The still check's camera picture is the film's own frame: the same drift, focus and blur."""
    return render_one(ctx, f, segs, path)


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples, trees=not a.no_trees)
    ctx["cards"] = force_gpu(ctx["sc"])  # (again, whatever the profile: see force_gpu)
    if a.film_light:
        film_light(ctx)
    sc = ctx["sc"]
    print("SYNC_DEVICE " + json.dumps({"device": sc.cycles.device, "cards": ctx["cards"]}), flush=True)
    if a.require_gpu:
        require_gpu(ctx["cards"])  # (what the last force_gpu found: main()'s own, or the light profile's)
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
            print("SYNC_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], **{k: info.get(k) for k in (
                "part_box", "part_visible", "subject_box", "clips", "gaps")}}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        if a.probe:
            print("SYNC_PROBE " + json.dumps({"frame": f, "segment": st["segment"], "s": round(time.time() - t0, 1), "part_visible": info.get("part_visible"), "box": info["subject_box"], "dof": real["dof"]}), flush=True)
            continue
        pose_only(ctx, st)  # (back from the blur's last neighbour; what was measured before the render still stands)
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip and contact checks)
        info["gaps"] = contact_check(ctx, st)
        print("SYNC_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"], "gaps": info["gaps"]}), flush=True)
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("SYNC_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"sync-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
