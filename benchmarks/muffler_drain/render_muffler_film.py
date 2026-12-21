"""EP.72. Cycles renderer: poses the film's parts from muffler_sim, measures what the camera sees, checks seats and clearances.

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
from benchmarks.muffler_drain import muffler_say_show as say  # noqa: E402
from benchmarks.muffler_drain import muffler_sim as sim  # noqa: E402
from benchmarks.muffler_drain import muffler_timeline as tl  # noqa: E402

try:
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    from benchmarks.lf02_moon import common as c  # noqa: E402
    from benchmarks.muffler_drain import muffler_set as MS  # noqa: E402
    from benchmarks.realism import look as RL  # noqa: E402
    from benchmarks.wheel_off import wheel_set as WS  # noqa: E402
except ModuleNotFoundError as e:
    if e.name not in ("bpy", "bpy_extras", "mathutils", "bmesh"):
        raise
    bpy = None  # (a test run)

# In daylight the sky already fills the shadows. Keep the overhead softbox as a small bounce.
DAYLIGHT = replace(RP.QUALITY, key_w=10.0, rim_w=62.0, exposure=-0.55)
FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
NOT_PARTS = (None, "graphic", "scenery", "fx")
ANCHORS = sim.ANCHORS
JOINTS = [part_contact.joint(**j) for j in sim.JOINTS]
SEATS = sim.SEATS
# bevelled where metal has a machined or folded edge; the rest is too thin, or rounded already
BEVELLED = ("stand_0", "stand_1", "press", "left_bracket", "right_bracket", "tail_bracket", "left_rubber", "right_rubber", "tail_rubber",
            "left_clamp", "right_clamp", "pencil")
FILL_W = {"A2-inside": 1.6, "C1-under": 2.5, "C2-muffler": 2.0, "F4-through": 4.6, "H3-pipe": 1.0, "G4-drops": 0.65, "G2-lowest": 1.6, "G3-drip": 1.6, "H1-reveal": 5.8, "F2-stays": 0.8, "F3-nights": 0.6, "I2-seal": 5.7}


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
    files = ["render_muffler_film", "muffler_set", "muffler_geom", "muffler_sim", "muffler_timeline", "muffler_say_show", "../part_contact",
             "../realism/look", "../realism/params"]
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in files)).hexdigest()


# ---------------------------------------------------------------- build


def build(source, samples=16, fx=True, trees=False):
    """The whole scene once: the car's file opens first (it replaces the scene), then the road, the film's parts, the light."""
    car = MS.sedan(source)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.transparent_max_bounces = 32
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    world, pavement, plane = MS.road()
    M = MS.materials(world["W"], pavement)
    film = MS.film_parts(M)
    light = MS.sky(sc)
    moon = bpy.data.objects.new("Moon", bpy.data.lights.new("Moon", "SUN"))
    sc.collection.objects.link(moon)
    moon.data.color, moon.data.angle = (0.55, 0.68, 1.0), math.radians(9)
    moon.rotation_euler = Vector((-0.32, 0.86, -0.45)).to_track_quat("-Z", "Y").to_euler()
    bounce = bpy.data.objects.new("Reflected sky", bpy.data.lights.new("Reflected sky", "AREA"))
    sc.collection.objects.link(bounce)
    bounce.visible_camera = False
    bounce.rotation_mode = "QUATERNION"
    under = bpy.data.objects.new("Tube bounce", bpy.data.lights.new("Tube bounce", "AREA"))
    sc.collection.objects.link(under)
    under.rotation_mode = "QUATERNION"
    under.visible_camera = under.visible_glossy = under.visible_transmission = False
    under.data.specular_factor = 0.0
    under.data.shape = "DISK"
    fill = bpy.data.objects.new("Sky bounce", bpy.data.lights.new("Sky bounce", "AREA"))
    sc.collection.objects.link(fill)
    fill.data.shape, fill.data.color = "DISK", (0.80, 0.88, 1.0)
    fill.visible_camera = False
    fill.rotation_mode = "QUATERNION"
    bpy.context.view_layer.update()
    cars = [o for o in car["root"].children_recursive if o.type == "MESH"]
    ctx = dict(sc=sc, cam=cam, C=car, car=cars, film=film, plane=plane, moon=moon, bounce=bounce, under=under, sun=light["sun"], to_sun=light["to_sun"], fill=fill, fx=fx, boxes={},
               shown=[], groups={}, M=M)
    # The small cards reflected in the two tools must not light the can or the pipe.
    ctx["cards"] = {}
    for shot, name, size in (("H3-pipe", "Comparison tab", 0.029), ("I2-seal", "Blade", 0.034)):
        lamp = bpy.data.objects.new(name + " softbox", bpy.data.lights.new(name, "AREA"))
        sc.collection.objects.link(lamp)
        receiver = bpy.data.collections.new(name + " only")
        receiver.objects.link(film[name])
        lamp.light_linking.receiver_collection = receiver
        lamp.rotation_mode = "QUATERNION"
        lamp.visible_camera = lamp.visible_transmission = False
        lamp.data.shape, lamp.data.size = "DISK", size
        lamp.data.color = (0.91, 0.96, 1.0)
        if shot == "H3-pipe":
            lamp.data.shape, lamp.data.size_y = "ELLIPSE", 0.012
        ctx["cards"][shot] = lamp
    # Limit road bounce to the tread. A broad unflagged fill leaves a hot spot on the pavement.
    ctx["tyre_fill"] = []
    for axle, offset, power in (("rear_right", (-0.31, -0.32, -0.20), 3.0),
                                ("front_right", (-0.16, -0.53, -0.21), 0.72)):
        lamp = bpy.data.objects.new("Road bounce " + axle, bpy.data.lights.new("Reflected daylight", "AREA"))
        sc.collection.objects.link(lamp)
        targets = bpy.data.collections.new("Tread " + axle)
        for o in cars:
            if o["part"] == axle and "tire" in o.name:
                targets.objects.link(o)
        lamp.light_linking.receiver_collection = targets
        hub = car["wheels"][axle]["base"]
        lamp.location = hub + Vector(offset)
        aim = hub + Vector((-0.04, -0.16, -0.10))
        lamp.rotation_mode = "QUATERNION"
        lamp.rotation_quaternion = (aim - lamp.location).to_track_quat("-Z", "Y")
        lamp.visible_camera = lamp.visible_glossy = lamp.visible_transmission = False
        lamp.data.specular_factor = 0.0
        lamp.data.shape, lamp.data.size = "DISK", 0.24
        lamp.data.color = (1.0, 0.90, 0.78)
        ctx["tyre_fill"].append((lamp, power))
    bevelled = [o for o in film.values() if o["part"] in BEVELLED]
    ctx["realism"] = RL.upgrade(sc, cam, parts=bevelled, R=DAYLIGHT, world="keep")
    ctx["sky"] = [n for n in sc.world.node_tree.nodes if n.bl_idname == "ShaderNodeBackground"]
    ctx["sky0"] = [n.inputs["Strength"].default_value for n in ctx["sky"]]
    ctx["sky_linked"] = [n.inputs["Strength"].is_linked for n in ctx["sky"]]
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
        if name == "steam":
            V = V.mean(0, keepdims=True)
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
    """Trace small meshes in full. A stride of 64 tests only one spoke of a 64-sided patch."""
    if len(points) <= 4096:
        return points
    return points[:: len(points) // 48]


def visible_share(ctx, P, own) -> float:
    """The share of a subject's points in the picture that nothing else stands in front of (rays from the lens; clear drops and vapour
    hide nothing; the last 1.2 mm is the subject's own seat)."""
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
        if o in own or o["part"] in ("spray", "fx"):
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


ROAD_RIM_W = {"B1-burn": 10.0, "B2-water": 10.0, "G4-drops": 8.0, "I1-drips": 8.0,
              "I2-seal": 0.0, "C3-trip": 10.0, "D1-vapour": 10.0, "F2-stays": 9.5, "A2-inside": 8.0}


def _lights(ctx, st):
    sun, k = ctx["sun"], st["sun"]
    label = st["segment"]
    # Flag the moving rim over bare pavement. Leave the fall and its matching end frame at their original setting.
    rim = ctx["realism"].rim
    rim.R = replace(DAYLIGHT, rim_w=DAYLIGHT.rim_w if ctx.get("rim_control") else ROAD_RIM_W.get(label, DAYLIGHT.rim_w))
    ctx["sc"].view_settings.exposure = DAYLIGHT.exposure + math.log2(0.55 + 0.45 * k)
    if label == "I2-seal":
        ctx["sc"].view_settings.exposure += 0.7
    ctx["moon"].data.energy = MS.SUN * 0.11 * (1 - k)
    bounce = ctx["bounce"]
    under = ctx["under"]
    under.data.size = 0.035 if label == "F4-through" else 0.067
    under.data.energy = bounce.data.energy = 0
    bounce.visible_glossy = bounce.visible_transmission = label == "A2-inside"
    for shot, lamp in ctx["cards"].items():
        lamp.data.energy = 0
        if shot == label:
            if shot == "H3-pipe":
                aim = Vector((0.328, -2.086, 0.222))
                offset, watts = (0.018, -0.035, 0.005), 0.0065
            else:
                aim = Vector((0.021, -1.76, 0.151))
                offset, watts = (-0.009, -0.042, -0.012), 0.046
            lamp.location = aim + Vector(offset)
            lamp.rotation_quaternion = (-Vector(offset)).to_track_quat("-Z", "Y")
            lamp.data.energy = watts
    for lamp, power in ctx["tyre_fill"]:
        lamp.data.energy = power if label in ("A1-fall", "I3-loop", "C1-under") else 0
    if label in ("A2-inside", "F4-through", "F2-stays", "F3-nights", "D4-pool", "E1-dirty", "E3-steel"):
        aim = Vector(st["cam"]["target"])
        if label == "A2-inside":
            pos, size, watts = (-0.056, tl.CY - 0.096, 0.065), 0.042, 0.31
            aim = Vector((-0.010, tl.CY + 0.044, 0.045))
        elif label == "F4-through":
            pos, size, watts = (0.052, -0.017, tl.LOW + 0.099), 0.026, 0.024
            aim = Vector((0.025, -0.042, tl.LOW + 0.084))
            # Weak scatter from the lower wall reveals the underside of the bend.
            under.location = (0.035, -0.013, tl.LOW + 0.047)
            under.rotation_quaternion = Vector((-0.004, -0.038, 0.031)).to_track_quat("-Z", "Y")
            under.data.color = (0.79, 0.80, 0.83)
            under.data.energy = 0.012
        else:
            # Light the surfaces above the pool. Neither emitter should be imaged in its surface.
            under.location = (aim.x - 0.012, 0.012, tl.LOW + 0.018)
            under.rotation_quaternion = Vector((0.01, 0.04, 0.026)).to_track_quat("-Z", "Y")
            under.data.color = (0.52, 0.69, 1.0) if label.startswith("F") else (0.90, 0.94, 1.0)
            under.data.energy = 0.135 if label.startswith("F") else 0.035
            # Keep the entire emitter above the free surface. An angled panel cuts a line across the wet wall.
            pos, size, watts = (aim.x, 0.022, tl.LOW + 0.031), 0.26, (0.085 if label.startswith("F") else 0.004)
            # At this angle the small inclined source draws a hard diagonal on the reflection.
            if label == "F2-stays":
                under.data.energy = 0
                watts = 0.318
            aim = Vector((aim.x, 0.022, tl.LOW + 0.011))
        bounce.location = pos
        bounce.rotation_quaternion = (aim - Vector(pos)).to_track_quat("-Z", "Y")
        aspect = 0.12 if label in ("A2-inside", "F4-through") else 0.46
        bounce.data.shape, bounce.data.size, bounce.data.size_y = "ELLIPSE", size, aspect * size
        bounce.data.color = (0.55, 0.68, 1.0) if label.startswith(("F2", "F3", "F4")) else (1.0, 0.86, 0.72)
        if label == "F4-through":
            bounce.data.color = (0.82, 0.78, 0.72)
        bounce.data.energy = watts
    # Keep the low sun, flag the direct glare on the two open metal rims.
    sun.data.energy = MS.SUN * k * (0.68 if st["set"] == "pails" else 1.0)
    el = math.radians(MS.SUN_ELEV * (0.35 + 0.65 * k))  # it sinks as it fades
    d = Vector((*MS.SUN_FROM, 0.0)).normalized()
    sun.rotation_quaternion = (-Vector((d.x * math.cos(el), d.y * math.cos(el), math.sin(el)))).to_track_quat("-Z", "Y")
    for n, s, linked in zip(ctx["sky"], ctx["sky0"], ctx["sky_linked"]):
        if not linked:
            n.inputs["Strength"].default_value = s * (0.10 + 0.90 * k)
    fill, w = ctx["fill"], FILL_W.get(st["segment"], 0.0)
    fill.visible_glossy = label != "I2-seal"
    loc, aim = Vector(st["cam"]["loc"]), Vector(st["cam"]["target"])
    reach = (aim - loc).length
    fill.data.energy = w * reach**2 * 6.0
    if w:
        side = (aim - loc).cross(Vector((0, 0, 1))).normalized()
        at = loc + side * 0.45 * reach
        at.z = max(0.02, at.z - 0.05 * reach)
        fill.location, fill.data.size = at, 0.7 * reach
        fill.rotation_quaternion = (aim - at).to_track_quat("-Z", "Y")


def place(ctx, st):
    """Poses the whole scene at a timeline state (a pure function of it) and measures it."""
    on_car = st["set"] == "car"
    root = ctx["C"]["root"]
    root.location = (0.0, st["car_y"], 0.0)
    turn = Matrix.Rotation(-st["car_y"] / ctx["C"]["geom"]["tyre_radius"], 4, "X").to_quaternion()
    for w in ctx["C"]["wheels"].values():
        w["node"].rotation_quaternion = turn
    # Inner pipe seen through the late breach has accumulated scale over many wet cycles.
    if st["can"] == "cut":
        exterior = st["segment"] == "F4-through"
        shell = ctx["film"][f"cut shell {st['shell']}"]
        shell.data.materials[0] = ctx["M"]["flaking" if exterior else "inner"]
        if exterior:
            ctx["film"]["Opposite wall"].data.materials[0] = ctx["M"]["flaking"]
        tube = ctx["film"]["Perforated tubes"]
        tube.data.materials[0] = ctx["M"]["soot" if exterior else "tube"]
    P = sim.pose(st)
    ride = Matrix.Translation((0.0, st["car_y"], 0.0)) if on_car else Matrix.Identity(4)
    shown = list(ctx["car"]) if on_car else []
    for name, o in ctx["film"].items():
        on = name in P and (ctx["fx"] or o["part"] != "fx")
        if o.hide_render == on:
            o.hide_render = not on
        if on:
            o.matrix_world = ride @ Matrix(P[name].tolist())
            shown.append(o)
    for o in ctx["car"]:
        if o.hide_render == on_car:
            o.hide_render = not on_car
    for name, V in sim.morph(st).items():
        me = ctx["film"][name].data
        me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
        me.update()
    MS.tint([o for o in shown if o["part"] in ("muffler", "water", "ph_strip")], st)
    _lights(ctx, st)
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.004, 6000.0))
    ctx["shown"] = shown
    bpy.context.view_layer.update()
    names = dict.fromkeys(say.SUBJECTS[st["segment"]] + st["subject"] + ((st["part"]["name"],) if st["part"] else ()))
    measured = {n: _group_verts(ctx, st, n) for n in names if n in sim.GROUPS or n == "rust hole"}
    ctx["groups"] = {n: objs for n, (_, objs) in measured.items()}
    info = {k: st[k] for k in ("t", "cam", "set", "segment", "u", "card", "can", "car_y", "tau", "depth", "dirt", "rust", "grow", "run", "shell", "ph",
                               "drill", "drip_t", "putty", "sun", "needle", "water_z", "events")}
    info["points"] = {"hole": px(ctx, (0, 0, tl.LOW) if st["set"] == "bench" else (tl.CX, tl.CY, sim.HUNG))}
    boxes = {n: _screen(ctx, V) for n, (V, _) in measured.items() if len(V)}
    info["subject_box"] = _box01(boxes.get(st["subject"][0], np.zeros((0, 2))))
    seen = {n: visible_share(ctx, V, measured[n][1]) for n, (V, _) in measured.items() if len(V)}
    info["show"] = say.row(st, {n: dict(say.measured_box(boxes[n]), visible=seen[n]) for n in say.SUBJECTS[st["segment"]] if n in boxes})
    if st["part"]:
        n = st["part"]["name"]
        info.update(part=n, part_box=_box01(boxes.get(n, np.zeros((0, 2)))), part_visible=seen.get(n, 0.0))
    return info


def hero(ctx, st):
    """What the lens focuses on and the rim light follows: the shot's part, or its subject."""
    if st["segment"] == "H3-pipe":
        return ctx["groups"]["sample"]  # coplanar with the mouth, unlike the full exhaust run
    if st["segment"] == "I1-drips":
        # Cover the drop's whole path without jumping focus between release and splash.
        bounds = [(x, y, z) for x in (-0.003, 0.003) for y in (-0.003, 0.003) for z in (0.0, sim.HUNG)]
        return [SimpleNamespace(type="MESH", matrix_world=Matrix.Translation((tl.CX, tl.CY, 0)), bound_box=bounds, hide_render=False)]
    if st["segment"] in ("F4-through", "G4-drops"):
        # Focus on the local surface. The shell's bounding box centres on air several cm behind
        # the breach. The landing site must stay in focus before the first drop makes it wet.
        breach = st["segment"] == "F4-through"
        centre = Vector(st["cam"]["target"] if breach else (0, 0, 0.0001))
        half = 0.016 if breach else 0.038
        bounds = [(x, y, z) for x in (-half, half) for y in (-half, half) for z in (-0.001, 0.001)]
        return [SimpleNamespace(type="MESH", matrix_world=Matrix.Translation(centre), bound_box=bounds, hide_render=False)]
    name = st["part"]["name"] if st["part"] else st["subject"][0]
    return ctx["groups"].get(name) or [o for o in ctx["shown"] if o["part"] in ("muffler", "old_muffler")]


def no_blur(ctx, st):
    """The drill's flutes stay readable, and what is born in mid-shot (a drop, a chip, a puff) has no pose before it to blur from."""
    return [o for o in ctx["shown"] if o["part"] in ("drill", "spray", "fx")]


# ---------------------------------------------------------------- the checks


def _solid(ctx):
    return [o for o in ctx["shown"] if o["part"] not in NOT_PARTS] + [ctx["plane"]]


def contact_check(ctx, st=None):
    """Every part on its seat (benchmarks/part_contact.py). Drops and chips in the air are free; so is the rotted can until it settles."""
    return part_contact.check(_solid(ctx), JOINTS, ANCHORS, free=sim.free_parts(st) if st else ("spray",))


def _tree(o, dg):
    me, mw = o.evaluated_get(dg).data, o.matrix_world
    return BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


def clip_check(ctx, st=None):
    """Pairs of shown parts whose surfaces cross, except the declared seats (pressed, welded or wet)."""
    dg = bpy.context.evaluated_depsgraph_get()
    objects, bounds = _solid(ctx), {}
    for o in objects:
        b = np.array([tuple(o.matrix_world @ Vector(p)) for p in o.bound_box])
        bounds[o] = b.min(axis=0), b.max(axis=0)
    bad, trees = [], {}
    for a, b in combinations(objects, 2):
        if a["part"] == b["part"] or frozenset((a["part"], b["part"])) in SEATS or {a["part"], b["part"]} == {"spray", "road"}:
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
    """Keep the same camera motion at the seam. Compare road lighting with the original unflagged rim."""
    if f in (369, 430):
        ctx["rim_control"] = True
        try:
            render_one(ctx, f, segs, path.with_name(f"{f:05d}_rim62.png"))
        finally:
            del ctx["rim_control"]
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
            print("MUFFLER_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], **{k: info.get(k) for k in (
                "part_box", "part_visible", "subject_box", "clips", "gaps")}}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        place(ctx, st)
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip and contact checks)
        info["gaps"] = contact_check(ctx, st)
        print("MUFFLER_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"], "gaps": info["gaps"]}), flush=True)
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("MUFFLER_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"muffler-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
