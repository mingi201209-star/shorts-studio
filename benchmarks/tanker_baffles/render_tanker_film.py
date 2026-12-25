"""EP.74. Cycles renderer: poses the truck, its walls and its baked fuel from tanker_sim, measures what the camera sees, checks seats
and clearances.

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
from benchmarks.tanker_baffles import tanker_say_show as say  # noqa: E402
from benchmarks.tanker_baffles import tanker_sim as sim  # noqa: E402
from benchmarks.tanker_baffles import tanker_timeline as tl  # noqa: E402

try:
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    from benchmarks.lf02_moon import common as c  # noqa: E402
    from benchmarks.realism import look as RL  # noqa: E402
    from benchmarks.tanker_baffles import tanker_road  # noqa: E402
    from benchmarks.tanker_baffles import tanker_set as TS  # noqa: E402
    from benchmarks.tanker_baffles import tanker_truck as TT  # noqa: E402
    from benchmarks.wheel_off import wheel_set as WS  # noqa: E402
except ModuleNotFoundError as e:
    if e.name not in ("bpy", "bpy_extras", "mathutils", "bmesh"):
        raise
    bpy = None  # (a test run)

# The sky and its own sun light everything. At a truck's scale the module's two lamps would stand three metres off and show in the
# polished tank, so they work only as a small fill in the close-ups of the walls; the bevels grow with the parts.
# No part is kept out of the motion blur by name here: the lens rides with the truck, so a bolt that did not move with it in the shutter
# would be the one thing that smears. What rides along is sharp, the road is not.
DAYLIGHT = replace(RP.QUALITY, bevel_mm=3.0, world_light=1.0, world_seen=0.62, key_w=14.0, rim_w=62.0, exposure=0.35, organic_deg=0.08, sharp_names=())
# The light film profile (--film-light): the 1080 x 1920 film on one rented GPU for a dollar or two (docs/episodes/ep74-plan.md, "The final
# render"). Only that flag turns it on; every other call renders as DAYLIGHT says, and neither goes below the samples asked for.
FILM_LIGHT = replace(DAYLIGHT, noise_threshold=0.03)
LIGHT_MIN = 16  # the samples every pixel gets before it may stop
FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
NOT_PARTS = (None, "graphic", "scenery", "fx")
ANCHORS = sim.ANCHORS
JOINTS = [part_contact.joint(**j) for j in sim.JOINTS]
SEATS = sim.SEATS
# parts with sheared or machined edges; the rolled, turned and cast ones are rounded already
BEVELLED = ("trailer_frame", "tractor_frame", "landing_gear", "valves", "steps", "cab_guard", "walkway", "fifth_wheel")
FILL = {"E1-walls": 35.0, "E2-holes": 23.0, "H1-but": 35.0, "H2-solid": 24.0, "H3-seal": 30.0, "H4-bulkhead": 24.0, "I2-baffle": 26.0, "G1-drain": 6.0, "F1-squeeze": 6.0, "I1-wall": 25.0}  # W at a metre, on the walls alone
DRY_SUN, WET_SUN = 0.25, 1.7  # the bent sun's strength in a dry tank (no fuel to bend it) and through the fuel
SUN = {k: 0.30 for k in ("H1-but", "H2-solid", "H3-seal", "H4-bulkhead")}  # (one full compartment beside dry ones: between the two)
EXPOSE = {}  # (stops over the film's own exposure)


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
    p.add_argument("--film-light", action="store_true", help="the light film profile: a higher noise threshold, on the graphics card if there is one")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha():
    files = ["render_tanker_film", "tanker_set", "tanker_truck", "tanker_road", "tanker_geom", "tanker_tank", "tanker_sim", "tanker_timeline", "tanker_say_show", "tanker_assets", "../cv_boot/cv_boot_road", "../part_contact",
             "../realism/look", "../realism/params"]
    caches = [HERE / "fluid_cache" / f"{m}.npz" for m in sim.MODES]
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in files) + b"".join(p.read_bytes() for p in caches)).hexdigest()


# ---------------------------------------------------------------- build


def build(source=None, samples=16, fx=True, trees=False):
    """The whole scene once, from nothing (source: the CC0 car the workflows pass; this film has no car)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.max_bounces, sc.cycles.transmission_bounces, sc.cycles.glossy_bounces, sc.cycles.diffuse_bounces = 9, 7, 5, 3
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.caustics_refractive = sc.cycles.caustics_reflective = False
    sc.cycles.sample_clamp_indirect = 6.0
    sc.render.fps = tl.FPS
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    light = TS.sky(sc)
    Mt = TS.materials()
    road = tanker_road.build(Mt)
    truck = TT.build_truck(Mt)
    fuel = TT.Fuel(Mt)
    truck["Fuel"] = fuel.obj
    bent = TS.bent_sun(sc, light["sun_elevation"], [o for n, o in truck.items() if n in ("Barrel cut", "Front head cut", "Rear head cut") or o["part"] in ("baffles", "bulkheads")])
    bent.visible_glossy = False  # (its glint on the plate behind the fuel was a bright band lengthwise: a sheet of brass, not a liquid)
    walls = [o for n, o in truck.items() if o["part"] in ("baffles", "bulkheads") and not n.endswith("bores")]
    bpy.context.view_layer.update()
    ctx = dict(sc=sc, cam=cam, truck=truck, fuel=fuel, road=road, light=light, fx=fx, shown=[], groups={}, points={}, pairs={}, arrays={}, bent=bent)
    ctx["realism"] = RL.upgrade(sc, cam, parts=[o for o in truck.values() if o["part"] in BEVELLED], R=DAYLIGHT, world="keep")
    TS.only_on(ctx["realism"].key.obj, "Fill on the walls", walls)  # (the close-ups' fill: the walls stand out in front of the darker shell)
    return ctx


def graphics_card(sc) -> list[str]:
    """Hands the path tracing to the machine's graphics cards and returns their names (none found: the CPU keeps it). It has to come after
    build(): that starts from Blender's factory settings, which forget a card switched on before, and the shared setup asks for the CPU."""
    addon = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        found = [d for d in addon.get_devices_for_type(kind) if d.type == kind]
        if found:
            addon.compute_device_type = kind
            for d in addon.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            return [d.name for d in found]
    return []


def film_light(ctx):
    """Turns the light film profile on for a built scene. The bounces stay as they are: fewer of them saved nothing measurable."""
    ctx["realism"].R = FILM_LIGHT  # (render_frame reads the noise threshold from here before every frame)
    ctx["profile"], ctx["cards"] = "light", graphics_card(ctx["sc"])
    print("TANKER_LIGHT " + json.dumps({"cards": ctx["cards"], "device": ctx["sc"].cycles.device}), flush=True)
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


def _local(ctx, name) -> np.ndarray:
    """An object's own mesh points (the fuel's change with the frame; the steel's are read once)."""
    o = ctx["truck"][name]
    if name != "Fuel" and name in ctx.setdefault("local", {}):
        return ctx["local"][name]
    co = np.empty(3 * len(o.data.vertices), np.float32)
    o.data.vertices.foreach_get("co", co)
    out = co.reshape(-1, 3).astype(np.float64)
    if name != "Fuel":
        ctx["local"][name] = out
    return out


def _group_verts(ctx, st, name) -> tuple[np.ndarray, list]:
    """A group's world points off the meshes as they stand now, and its objects."""
    out, objs = [], []
    for mesh, limits in sim.group(st, name):
        o = ctx["truck"][mesh]
        if o.hide_render:
            continue
        V = sim.inside(_local(ctx, mesh), limits)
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
    """The share of a subject's points in the picture that nothing else stands in front of (rays from the lens; the fuel is seen
    through; the last 4 mm is the subject's own seat, 4 cm for the fuel, whose skin lies on the shell and the walls)."""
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
    seen, seat = 0, 0.04 if any(o["part"] == "fx" for o in own) else 0.004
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


def _show(objs, on):
    for o in objs:
        if o.hide_render == on:
            o.hide_render = not on


def pose_only(ctx, st):
    """The scene at a timeline state, a pure function of it: matrices, what is shown, the fuel's surface, the camera."""
    P = sim.pose(st)
    shown = []
    for name, o in ctx["truck"].items():
        on = name in P  # (the fuel too when the still check asks for no effects: it is the film's subject)
        _show([o], on)
        if on:
            o.matrix_world = Matrix(P[name].tolist())
            shown.append(o)
    _show(ctx["road"]["highway"], not st["cross"])
    _show(ctx["road"]["cross"], st["cross"])
    for o in ctx["road"]["marks"]:
        on = st["skid"] > 0.05
        _show([o], on)
        if on:
            o.location.y, o.scale.y = st["truck_y"] + o["from_y"], st["skid"]
    for o in ctx["road"]["smoke"]:
        _show([o], st["skid"] > 0.05)
        o.location.y = st["truck_y"] + o["from_y"]
    ctx["road"]["smoke_clock"].default_value = st["skid"]
    ctx["sc"].view_settings.exposure = DAYLIGHT.exposure + EXPOSE.get(st["segment"], 0.0)
    ctx["bent"].data.energy = SUN.get(st["segment"], WET_SUN) if st["fuel"] else DRY_SUN
    w = FILL.get(st["segment"], 0.0)
    ctx["realism"].rim.R = replace(ctx["realism"].rim.R, rim_w=0.0)
    ctx["realism"].key.R = replace(ctx["realism"].key.R, rim_w=w)
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.05, 9000.0))
    ctx["shown"] = shown
    bpy.context.view_layer.update()


def place(ctx, st):
    """Poses the whole scene and measures it."""
    if st["fuel"]:
        ctx["fuel"].set(st["fuel"], sim.fuel_mesh(st["fuel"]))
    pose_only(ctx, st)
    names = dict.fromkeys(say.SUBJECTS[st["segment"]] + st["subject"] + ((st["part"]["name"],) if st["part"] else ()))
    measured = {n: _group_verts(ctx, st, n) for n in names}
    ctx["groups"] = {n: objs for n, (_, objs) in measured.items()}  # (what the still check's set views look at)
    ctx["points"] = {n: V for n, (V, _) in measured.items()}
    info = {k: st[k] for k in ("t", "cam", "set", "segment", "u", "card", "shell", "walls", "bake", "bake_f", "truck_y", "pitch", "roll", "spin", "skid", "level", "events")}
    info["fuel_f"] = tl.fuel_f(st)  # (the baked frame of the fuel that is drawn; bake_f is the truck's clock)
    info["points"] = {"gap": px(ctx, sim.gap_centre(st)) if "gap" in measured else None}
    boxes = {n: _screen(ctx, V) for n, (V, _) in measured.items() if len(V)}
    info["subject_box"] = _box01(boxes.get(st["subject"][0], np.zeros((0, 2))))
    seen = {n: visible_share(ctx, V, measured[n][1]) for n, (V, _) in measured.items() if len(V)}
    info["show"] = say.row(st, {n: dict(say.measured_box(boxes[n]), visible=seen[n]) for n in say.SUBJECTS[st["segment"]] if n in boxes})
    if st["part"]:
        n = st["part"]["name"]
        info.update(part=n, part_box=_box01(boxes.get(n, np.zeros((0, 2)))), part_visible=seen.get(n, 0.0))
    return info


def hero(ctx, st):
    """What the lens focuses on: the box of the shot's own subject (not of the whole object it is a part of)."""
    V = ctx["points"][st["subject"][0]]
    lo, hi = V.min(0), V.max(0)
    bounds = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [SimpleNamespace(type="MESH", name="focus box", matrix_world=Matrix.Identity(4), bound_box=bounds, hide_render=False)]


def no_blur(ctx, st):
    """Nothing: the lens rides with the truck (see DAYLIGHT)."""
    return []


# ---------------------------------------------------------------- the checks


def _solid(ctx):
    road = ctx["road"]["highway"] + ctx["road"]["cross"]
    return [o for o in ctx["shown"] if o["part"] not in NOT_PARTS] + [o for o in road if o["part"] == "road" and not o.hide_render]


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
    """part_contact.measure's distance between two parts, on the triangles near each other only (a truck's pairs would take minutes a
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
    the two has moved against the other or changed its meshes: most of a truck is one rigid piece."""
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
        if a == "road" or b == "road":  # (the road is the same everywhere along itself)
            wheel = by[b if a == "road" else a]
            key = (a, b, tuple(o.name for o in wheel), tuple(round(o.matrix_world[i][j], 5) for o in wheel for i in range(3) for j in range(4) if (i, j) != (1, 3)))
        else:
            key = (a, b, tuple((o.name, tuple(round(v, 5) for row in first @ o.matrix_world for v in row)) for o in by[a] + by[b]))
        if key not in ctx["pairs"]:
            ctx["pairs"][key] = least(ctx, by[a], by[b])
        if ctx["pairs"][key] is not None:
            out[(a, b)] = ctx["pairs"][key]
    return list(by), out


def contact_check(ctx, st=None):
    """Every part on its seat (benchmarks/part_contact.py); nothing on this truck is free."""
    parts, near = gaps(ctx)
    return part_contact.judge(parts, near, JOINTS if st is None else [part_contact.joint(**j) for j in sim.joints(st)], ANCHORS)


def clip_check(ctx, st=None):
    """Pairs of shown parts whose surfaces cross, except the declared seats (welded, bolted, strapped or pressed)."""
    return [f"{a} x {b}" for (a, b), g in gaps(ctx)[1].items() if g == 0.0 and frozenset((a, b)) not in SEATS]


# ---------------------------------------------------------------- frames


def still_setup(ctx, out_dir):
    """Nothing of its own: the still check poses with place() and lights with the film's own sky."""
    return ctx


def light_record(ctx) -> dict:
    """What the light profile really rendered a frame with, for its record: a film on the wrong device costs ten times the money."""
    if ctx.get("profile") != "light":
        return {}
    cy = ctx["sc"].cycles
    return dict(profile="light", device=cy.device, cards=ctx["cards"], denoiser=cy.denoiser, noise_threshold=round(cy.adaptive_threshold, 5), adaptive_min_samples=cy.adaptive_min_samples)


def render_one(ctx, f: int, segs, path: Path | None) -> tuple[dict, dict]:
    """Frame f the film's way: motion blur from both sides of it (at a cut the shot's own motion runs on, at the loop's seam the first and
    last frames are neighbours: tanker_timeline.beside), the drift, focus on the shot's subject."""
    st = tl.frame_state(f, segs)
    info = place(ctx, st)
    seen = hero(ctx, st)

    def pose_at(k):  # (render_frame counts from f + 1 here, so that frame 0 has a frame before it)
        g, shot = tl.beside(f, k - 1, segs)
        state = st if k - 1 == f else tl.frame_state(g, segs, shot)
        pose_only(ctx, state)
        if ctx.get("profile") == "light":
            ctx["sc"].cycles.adaptive_min_samples = min(LIGHT_MIN, ctx["sc"].cycles.samples)
        at = Vector((0, state["truck_y"] - st["truck_y"], 0))
        centre, _ = RL.hero_box(seen)
        RL.organic(ctx["cam"], tl.drift_time(g, state["segment"]), DAYLIGHT, target=centre + at)
        return info

    rec = RL.render_frame(ctx["realism"], pose_at, f + 1, tl.FPS, segment_of=lambda k: st["segment"], hero=seen, path=path, last=None, drift=False, no_blur=no_blur(ctx, st))
    rec["blur_from"] = [tl.beside(f, k - 1, segs)[0] for k in rec["blur_from"]]
    details = {k: rec.get(k) for k in ("dof", "keyed", "kept_sharp", "blur_from", "render_seconds")}
    details.update(samples=ctx["sc"].cycles.samples, **light_record(ctx))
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
            print("TANKER_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], **{k: info.get(k) for k in (
                "part_box", "part_visible", "subject_box", "clips", "gaps")}}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        place(ctx, st)
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip and contact checks)
        info["gaps"] = contact_check(ctx, st)
        print("TANKER_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"], "gaps": info["gaps"]}), flush=True)
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("TANKER_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"tanker-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
