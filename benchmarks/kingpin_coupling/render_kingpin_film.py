"""EP.75. Cycles renderer: poses the rig, its coupling and the props from kingpin_rig, measures what the camera sees, checks
seats and clearances.

Importable without Blender (the tests read SEATS and the sources' hash); everything that draws needs bpy."""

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
from benchmarks.kingpin_coupling import kingpin_assets  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_rig as rig  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_say_show as say  # noqa: E402
from benchmarks.kingpin_coupling import kingpin_timeline as tl  # noqa: E402

try:
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    from benchmarks.lf02_moon import common as c  # noqa: E402
    from benchmarks.realism import look as RL  # noqa: E402
    from benchmarks.kingpin_coupling import kingpin_road  # noqa: E402
    from benchmarks.kingpin_coupling import kingpin_set as TS  # noqa: E402
    from benchmarks.kingpin_coupling import kingpin_truck as TT  # noqa: E402
    from benchmarks.wheel_off import wheel_set as WS  # noqa: E402
except ModuleNotFoundError as e:
    if e.name not in ("bpy", "bpy_extras", "mathutils", "bmesh"):
        raise
    bpy = None  # (a test run)

# The sky and its own sun light everything; the module's two lamps work only as a small fill in the close-ups under the trailer. No part
# is kept out of the motion blur by name: the lens rides with the rig, so what rides along is sharp and the road is not.
DAYLIGHT = replace(RP.QUALITY, bevel_mm=3.0, wear=0.4, world_light=1.0, world_seen=0.62, key_w=14.0, rim_w=62.0, exposure=0.35, organic_deg=0.08, sharp_names=())
FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
NOT_PARTS = (None, "graphic", "scenery", "fx")
SEATS = rig.SEATS
# parts with sheared or machined edges; the rolled, turned and cast ones are rounded already
BEVELLED = ("tractor_frame", "landing_gear", "van_bogie", "steps", "cab_guard")
FILL = {"C1-why": 7.0, "C2-weight": 5.0, "C3-plate": 5.0, "C5-work": 8.0, "C6-ring": 9.0, "D1-under": 18.0, "D2-align": 9.0, "D3-snap": 9.0, "D4-clank": 9.0, "D5-plunger": 6.0, "D6-release": 8.0, "D7-nohand": 8.0, "E1-high": 6.0, "E2-skate": 6.0, "E3-air": 9.0, "E7-flash": 10.0, "E8-gap": 8.0, "E8-hidden": 14.0, "F1-pin": 6.0, "F2-pushpull": 6.0}  # W at a metre (D6 takes D7's own 8 W and +0.35 stop so the cut between them holds its brightness)
EXPOSE = {"C1-why": 0.85, "C6-ring": 0.55, "C5-work": 0.3, "D1-under": 0.6, "D2-align": 0.35, "D3-snap": 0.35, "D4-clank": 0.35, "D6-release": 0.35, "D7-nohand": 0.35, "E3-air": 0.35, "E7-flash": 0.95, "E8-gap": 0.35, "E8-hidden": 0.9}  # (stops over the film's own exposure)
SKY = {"E7-flash": 0.25}  # (the world's light over TS.sky's own strength: E7 is cut in the shade under the trailer so the torch beam, not the sky, lights the shut jaws)
# E7: until the torch clicks on at f1054 (the timeline's on_jaws scalar runs 0->1 over the sweep) the lamps that would light the steel are
# held at a fraction, so the click and the torch's sweep are what bring the shut jaws up; the right side fill (the left housing's own lamp) stays.
PRE = {"E7-flash": {"bounce": 0.15, "side0": 0.90, "side1": 0.15, "key": 0.30}}
PRE_CAP = {"bounce": 0.25, "side1": 0.25, "key": 0.35}  # (after the click the held-down lamps rise only to these levels — ~25-35 % of full — so the trailer underside stays within +15 of its pre-click level and the 20 deg torch spot lights the jaws)
# E7: a small disk on the torch's own lens side that lights the torch head only (light-linked to Torch / Torch lens), so the bezel that peeks in at
# the right edge keeps its shape and sheen while the jaws around it are still dark.
KICK = {"E7-flash": (3.0, (0.02, -0.58, -0.24), (0.12, -0.12, -0.091), 0.35)}
# Daylight come back up off the sunlit ground at the rig's side, where no lamp of the look reaches: (W, from, to, metres across), in the coupling's frame.
BOUNCE = {"D1-under": (18.0, (-1.5, 0.9, -0.55), (0.1, 1.35, -0.05), 1.6), "C1-why": (6.0, (-1.3, -0.5, -0.75), (0.0, 0.0, -0.05), 0.9),
          "E7-flash": (12.0, (-0.55, -0.95, -0.40), (0.0, -0.05, -0.06), 1.1), "E8-hidden": (30.0, (-0.55, -0.95, -0.40), (0.0, -0.05, -0.06), 1.1)}  # E7/E8: the right casting flank filled from the left (E7: 12 W so the hand keeps its shape and stays under 60)
# Side fills: (W, from, to, metres across) in the coupling's frame, the second and third lamps. Each flank of the lock's casting faces inward,
# so a lamp to its own side (grazing the jaws' rear lip, not the face) lights it without adding to the jaw face the torch already hits.
SIDEFILL = {"E7-flash": [(105.0, (1.06, -0.34, -0.14), (-0.06, -0.20, -0.05), 0.70), (52.0, (-1.02, -0.30, -0.12), (0.06, -0.22, -0.05), 0.55)],
            "E8-hidden": [(50.0, (1.06, -0.34, -0.14), (-0.06, -0.20, -0.05), 0.70), (60.0, (-1.02, -0.30, -0.12), (0.06, -0.22, -0.05), 0.55)]}  # (each flank faces inward: the right disk lights the left housing, the left one the right housing)
# What the side lights and the ground bounce leave alone: the hand and the torch are held right in front of the right side-fill and
# read as polished chrome once that lamp hits them (R6); they take the sky and the torch's own spill only.
HAND_NAMES = ("Glove", "Sleeve", "Torch", "Torch lens", "Torch beam")
FAR_PARTS = ("cab_guard", "exhaust", "cab", "bumper", "mirrors", "side_tanks", "air_lines", "steps")  # (behind the coupling: the right side fill leaves them out)
STILL = tuple(s["label"] for s in tl.SHOTS if s["fixed"])
TORCH_W = {"E7-flash": (0.62, 0.20, (0.42, -1.05, -0.12)), "E8-gap": (0.55, 0.16, (-0.08, -0.05, -0.03)), "E8-hidden": (0.62, 0.15, (-0.16, -0.72, -0.060))}  # its spot; its light come back off the steel, and from where (the second lens stands closer: that lamp is behind it)
TORCH_SPOT = {"E7-flash": 20.0, "E8-gap": 34.0, "E8-hidden": 34.0}  # the spot's full angle, degrees (E7: a 20 deg pool whose round edge sweeps from the right jaw to the pin; E8-hidden: the beam ends on the jaws, not on the cab guard behind)
TORCH_BLEND = {"E7-flash": 0.30}  # (the spot's edge falls off over the outer 30 %, so its round pool reads on the steel)
XRAY = ("A2-xray", "F1-highway", "F1-pin")  # close x-rays: what is cleared throws no shadow on the coupling either
TRACTOR_WHEELS = tuple(f"Wheel {k} " for k in rig.T.WHEELS)
HIDDEN_XRAY = ()  # (no shot leaves the cleared shell out any more: E6-tug and F2-pushpull stand on the tractor's own cut frame)
# hidden once the x-ray is on: what lies behind the outer skin would only be more layers to look through
INNER = ("Cab inside", "Cab seats", "Cab trim", "Cab lines", "Van beams", "Van deck", "Van rivets", "Van seal", "Van door hardware", "Wipers", "Door handles")
KNOBS = {"Ghost": "ghost", "Load": "load", "Mug": "mug_alpha", "Beam": "beam", "Dust": "dust", "Lens glow": "lens_glow"}  # the materials' value nodes: the timeline's scalars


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
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha():
    files = ["render_kingpin_film", "kingpin_set", "kingpin_truck", "kingpin_road", "kingpin_geom", "kingpin_tractor", "kingpin_pin", "kingpin_fifthwheel", "kingpin_van", "kingpin_marks", "kingpin_rig", "kingpin_timeline", "kingpin_say_show", "kingpin_assets",
             "../cv_boot/cv_boot_road", "../part_contact", "../realism/look", "../realism/params"]
    return hashlib.sha256(b"".join((HERE / (f + ".py")).read_bytes() for f in files)).hexdigest()


# ---------------------------------------------------------------- build


def build(source=None, samples=16, fx=True, trees=False):
    """The whole scene once, from nothing (source: the CC0 car the workflows pass; this film has no car)."""
    kingpin_assets.fetch()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.max_bounces, sc.cycles.transmission_bounces, sc.cycles.glossy_bounces, sc.cycles.diffuse_bounces = 9, 7, 5, 3
    sc.cycles.transparent_max_bounces = 24
    sc.cycles.caustics_refractive = sc.cycles.caustics_reflective = False
    sc.cycles.sample_clamp_indirect = 6.0
    sc.render.fps = tl.FPS
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Lens"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    light = TS.sky(sc)
    Mt = TS.materials()
    truck = TT.build_truck(Mt)
    road = kingpin_road.build(Mt, truck)
    knobs = {k: [n.outputs[0] for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type == "VALUE" and n.name == k] for k in KNOBS}
    lamp = bpy.data.objects.new("Torch lamp", bpy.data.lights.new("Torch lamp", "SPOT"))
    lamp.data.energy, lamp.data.spot_size, lamp.data.spot_blend, lamp.data.shadow_soft_size, lamp.data.color = TORCH_W["E7-flash"][0], math.radians(24), 0.80, 0.012, (1.0, 0.93, 0.80)
    lamp.rotation_mode = "QUATERNION"
    sc.collection.objects.link(lamp)
    glow = bpy.data.objects.new("Torch bounce", bpy.data.lights.new("Torch bounce", "POINT"))  # the beam's light come back off the plate
    glow.data.energy, glow.data.shadow_soft_size, glow.data.color = TORCH_W["E7-flash"][1], 0.16, (1.0, 0.93, 0.80)
    sc.collection.objects.link(glow)
    bounce = bpy.data.objects.new("Ground bounce", bpy.data.lights.new("Ground bounce", "AREA"))
    bounce.data.shape, bounce.data.color, bounce.visible_camera, bounce.hide_render = "DISK", (1.0, 0.965, 0.91), False, True
    sc.collection.objects.link(bounce)
    extra = []
    for i in range(2):
        b = bpy.data.objects.new(f"Side fill {i + 2}", bpy.data.lights.new(f"Side fill {i + 2}", "AREA"))
        b.data.shape, b.data.color, b.visible_camera, b.hide_render = "DISK", (1.0, 0.965, 0.91), False, True
        sc.collection.objects.link(b)
        extra.append(b)
    kick = bpy.data.objects.new("Torch kicker", bpy.data.lights.new("Torch kicker", "AREA"))
    kick.data.shape, kick.data.color, kick.visible_camera, kick.hide_render = "DISK", (1.0, 0.95, 0.88), False, True
    sc.collection.objects.link(kick)
    torch_receivers = bpy.data.collections.new("Torch light receivers")
    for nm in ("Torch", "Torch lens"):
        torch_receivers.objects.link(truck[nm])
    kick.light_linking.receiver_collection = torch_receivers
    # light linking: both side fills skip the gloved hand and the torch (they stay matte dark; the ground bounce still reaches them,
    # which gives the hand its shape without any glare). The right side fill (extra[0], the one that lights the left housing)
    # also skips the cab guard and the exhaust stack far behind the coupling: their faces caught its disk and glinted past 235.
    receivers = bpy.data.collections.new("Side light receivers")
    far = bpy.data.collections.new("Right side light receivers")
    for name, o in truck.items():
        if name in HAND_NAMES:
            continue
        receivers.objects.link(o)
        if o["part"] not in FAR_PARTS:
            far.objects.link(o)
    for b in extra:
        b.light_linking.receiver_collection = receivers
    extra[0].light_linking.receiver_collection = far
    bpy.context.view_layer.update()
    ctx = dict(sc=sc, bounce=bounce, extra=extra, kick=kick, cam=cam, truck=truck, road=road, light=light, knobs=knobs, lamp=lamp, glow=glow, fx=fx, shown=[], groups={}, points={}, pairs={}, arrays={}, sky0=light["bg"].inputs["Strength"].default_value)
    ctx["ghosts"] = {Mt[k].name for k in TS.GHOSTS}
    plain = {Mt[k].name: Mt[k + " ghost"] for k in TS.GHOSTS}
    ctx["swaps"] = [(o, s) for o, s in ((o, [(i, plain[m.name]) for i, m in enumerate(o.data.materials) if m.name in plain]) for o in truck.values()) if s]
    ctx["clear"] = (False, False)
    ctx["realism"] = RL.upgrade(sc, cam, parts=[o for o in truck.values() if o["part"] in BEVELLED], R=DAYLIGHT, world="keep")
    return ctx


# ---------------------------------------------------------------- measuring


def px(ctx, p) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], Vector(p))
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def _group_verts(ctx, st, name) -> tuple[np.ndarray, list]:
    """A group's world points off the meshes as they stand now, and its objects."""
    out, objs = [], []
    for mesh, limits in rig.group(st, name):
        o = ctx["truck"][mesh]
        if o.hide_render:
            continue
        V = rig.inside(rig.points(mesh), limits)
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
    """Trace small meshes in full, 420 dice-picked points of a dense one (an even stride falls into step with a mesh's own rows)."""
    if len(points) <= 600:
        return points
    return points[np.random.default_rng(7).choice(len(points), 420, replace=False)]


def visible_share(ctx, P, own) -> float:
    """The share of a subject's points in the picture that nothing else stands in front of (rays from the lens; marks, dust and
    whatever the x-ray has cleared are seen through; the last 4 mm is the subject's own seat)."""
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
        if o in own or o["part"] in ("fx", "graphic") or (ctx["ghost"] > 0.5 and any(m.name in ctx["ghosts"] for m in o.data.materials)):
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


def _show(objs, on):
    for o in objs:
        if o.hide_render == on:
            o.hide_render = not on


def pose_only(ctx, st, keep=None):
    """The scene at a timeline state, a pure function of it: matrices, what is shown, the x-ray, the lamp, the camera. keep: the state
    the shutter opens on (a part that is not there yet at a neighbouring frame waits where it will appear)."""
    P = rig.pose(st)
    if keep is not None:
        Q = rig.pose(keep)
        P = {n: P.get(n, m) for n, m in Q.items()}
    shown = []
    for name, o in ctx["truck"].items():
        on = name in P
        _show([o], on)
        if on:
            o.matrix_world = Matrix(P[name].tolist())
            shown.append(o)
    for place_ in ("highway", "yard", "studio"):
        _show(ctx["road"][place_], st["place"] == place_)
    _show(ctx["road"]["dust"], st.get("dust", 0.0) > 0.0)
    for o in ctx["road"]["dust"]:
        q = 0.35 + 0.65 * st.get("dust", 0.0)
        o.scale = (q, q, q)
    for k, key in KNOBS.items():
        for sock in ctx["knobs"][k]:
            sock.default_value = float(st.get(key, 0.0))
    ctx["ghost"] = st["ghost"]
    xray = st["segment"] == "A2-xray" or st["ghost"] > 0.5  # (A2's shell throws no shadow from its first frame: the switch sits at the cut, not inside the shot)
    clear = (st["ghost"] > 0.5, xray and st["segment"] in XRAY)
    if clear != ctx["clear"]:
        for o, slots in ctx["swaps"]:
            o.visible_shadow = not clear[1]
            for i, plain in slots:
                o.material_slots[i].link = "OBJECT" if clear[0] else "DATA"
                if clear[0]:
                    o.material_slots[i].material = plain
        ctx["clear"] = clear
    # (the x-ray frames keep their inner parts: cleared to a ghost they are seen through, and a hidden floor could not hold the box it carries)
    if clear[0] and st["segment"] in HIDDEN_XRAY:
        _show([o for o, _ in ctx["swaps"]], False)  # (the cleared shell is simply not there: no see-through wheels or trailer wall)
    shown = [o for o in shown if not o.hide_render]  # only what stands in the picture holds anything: a hidden shell cannot support the coupling
    ctx["lamp"].hide_render = ctx["glow"].hide_render = not st["beam"]
    if st["beam"]:
        ctx["glow"].matrix_world = Matrix((rig.frames(st)["M"] @ rig.tr(*TORCH_W[st["segment"]][2])).tolist())
        ctx["lamp"].data.energy, ctx["glow"].data.energy = TORCH_W[st["segment"]][:2]
        ctx["lamp"].data.spot_size = math.radians(TORCH_SPOT[st["segment"]])
        ctx["lamp"].data.spot_blend = TORCH_BLEND.get(st["segment"], 0.80)
        ctx["lamp"].matrix_world = Matrix((P["Torch"] @ rig.tr(0, -0.050, 0, rig.rot("x", -math.pi / 2))).tolist())
    spec = BOUNCE.get(st["segment"])
    k_torch = float(st.get("on_jaws", 0.0)) if st["segment"] == "E7-flash" else 1.0
    pre = PRE.get(st["segment"], {})

    def pre_f(name):
        v = pre.get(name)
        if v is None:
            return 1.0
        if name == "side0":  # (the left housing's own fill holds its pre level through the shot: left housing stays >= 35)
            return v
        return v + (max(v, PRE_CAP.get(name, 1.0)) - v) * k_torch

    ctx["bounce"].hide_render = spec is None
    if spec:
        watts, at, to, size = spec
        m = rig.frames(st)["M"] if st["place"] == "highway" else rig.tr(*rig.KP)
        at, to = (Vector((m @ (*p, 1.0))[:3]) for p in (at, to))
        ctx["bounce"].matrix_world = Matrix.LocRotScale(at, (to - at).to_track_quat("-Z", "Y"), None)
        ctx["bounce"].data.energy, ctx["bounce"].data.size = watts * pre_f("bounce"), size
    kick = KICK.get(st["segment"])
    ctx["kick"].hide_render = kick is None
    if kick:
        watts, at, to, size = kick
        m = rig.tr(*rig.KP)
        at, to = (Vector((m @ (*p, 1.0))[:3]) for p in (at, to))
        ctx["kick"].matrix_world = Matrix.LocRotScale(at, (to - at).to_track_quat("-Z", "Y"), None)
        ctx["kick"].data.energy, ctx["kick"].data.size = watts, size
    sides = SIDEFILL.get(st["segment"], ())
    for i, (lamp, spec2) in enumerate(zip(ctx["extra"], list(sides) + [None] * len(ctx["extra"]))):
        lamp.hide_render = spec2 is None
        if spec2:
            watts, at, to, size = spec2
            m = rig.frames(st)["M"] if st["place"] == "highway" else rig.tr(*rig.KP)
            at, to = (Vector((m @ (*p, 1.0))[:3]) for p in (at, to))
            lamp.matrix_world = Matrix.LocRotScale(at, (to - at).to_track_quat("-Z", "Y"), None)
            lamp.data.energy, lamp.data.size = watts * pre_f(f"side{i}"), size
    ctx["sc"].view_settings.exposure = DAYLIGHT.exposure + EXPOSE.get(st["segment"], 0.0)
    ctx["light"]["bg"].inputs["Strength"].default_value = ctx["sky0"] * SKY.get(st["segment"], 1.0)
    w = FILL.get(st["segment"], 0.0)
    if st["segment"] == "F1-pin" and st.get("ghost", 0.0) < 0.5:  # (the wide hold is still F1-highway's daylight: the close-up's fill switches on at the cut, not at the shot line)
        w = 0.0
    ctx["realism"].rim.R = replace(ctx["realism"].rim.R, rim_w=0.0)
    ctx["realism"].key.R = replace(ctx["realism"].key.R, rim_w=w * pre_f("key"))
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.05, 9000.0))
    ctx["shown"] = shown
    bpy.context.view_layer.update()


INFO = ("t", "cam", "place", "segment", "u", "card", "mark", "truck", "fw", "van", "s", "gap", "surge", "dz", "yaw", "tilt", "flex", "rock", "vlift", "jaw", "draw", "out", "latch", "spin", "coupled", "locked", "ghost", "load", "grease", "beam", "mug_alpha", "pin_in_mug", "events")


def place(ctx, st):
    """Poses the whole scene and measures it."""
    pose_only(ctx, st)
    names = dict.fromkeys(say.SUBJECTS[st["segment"]] + st["subject"] + ((st["part"]["name"],) if st["part"] else ()))
    measured = {n: _group_verts(ctx, st, n) for n in names}
    ctx["groups"] = {n: objs for n, (_, objs) in measured.items()}  # (what the still check's set views look at)
    ctx["points"] = {n: V for n, (V, _) in measured.items()}
    info = {k: st[k] for k in INFO}
    W = {**rig.frames(st), "W": np.eye(4)} if st["place"] != "studio" else {"W": np.eye(4)}
    info["points"] = {k: px(ctx, (W[frame] @ (*p, 1.0))[:3]) for k, (frame, p) in st["points"].items()}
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
    ground = [o for k in ("highway", "yard", "studio") for o in ctx["road"][k]]
    return [o for o in ctx["shown"] if o["part"] not in NOT_PARTS] + [o for o in ground if o["part"] == "road" and not o.hide_render]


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


def contact_check(ctx, st):
    """Every part on its seat (benchmarks/part_contact.py); free is only what a hand holds or a shot has thrown."""
    parts, near = gaps(ctx)
    return part_contact.judge(parts, near, [part_contact.joint(**j) for j in rig.joints(st)], rig.anchors(st), free=rig.free(st))


def clip_check(ctx, st=None):
    """Pairs of shown parts whose surfaces cross, except the declared seats (welded, bolted, strapped or pressed)."""
    return [f"{a} x {b}" for (a, b), g in gaps(ctx)[1].items() if g == 0.0 and frozenset((a, b)) not in SEATS]


# ---------------------------------------------------------------- frames


def still_setup(ctx, out_dir):
    """Nothing of its own: the still check poses with place() and lights with the film's own sky."""
    return ctx


def render_one(ctx, f: int, segs, path: Path | None) -> tuple[dict, dict]:
    """Frame f the film's way (motion blur from f-1/f+1 inside the shot, the drift, focus on the shot's subject)."""
    n = tl.frame_count()
    st = tl.frame_state(f, segs)
    info = place(ctx, st)
    seen = hero(ctx, st)

    def pose_at(g):
        # a neighbour across a cut is this shot's own move carried a frame past its edge (no frame is its own blur neighbour)
        state = st if g == f else tl.carried_state(f, g, segs)
        pose_only(ctx, state, st)
        if state["segment"] not in STILL:  # (the two ends of the loop meet on a steady lens)
            centre, _ = RL.hero_box(seen)
            at = tl._base(state, state["ride"]) @ np.linalg.inv(tl._base(st, st["ride"])) @ (*centre, 1.0)
            RL.organic(ctx["cam"], tl.drift_time(g, state["segment"]), DAYLIGHT, target=Vector(at[:3]))
        return info

    rec = RL.render_frame(ctx["realism"], pose_at, f, tl.FPS, segment_of=lambda g: st["segment"],
                          hero=seen, path=path, last=n, drift=False, no_blur=no_blur(ctx, st))
    details = {k: rec.get(k) for k in ("dof", "keyed", "kept_sharp", "blur_from", "render_seconds")}
    details.update(samples=ctx["sc"].cycles.samples)
    return info, details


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
            print("KINGPIN_TELEMETRY " + json.dumps({"frame": f, "segment": st["segment"], **{k: info.get(k) for k in (
                "part_box", "part_visible", "subject_box", "clips", "gaps")}}), flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        info, real = render_one(ctx, f, segs, path)
        place(ctx, st)
        info["clips"] = clip_check(ctx, st)  # (every rendered frame carries its clip and contact checks)
        info["gaps"] = contact_check(ctx, st)
        print("KINGPIN_CLIP " + json.dumps({"frame": f, "segment": st["segment"], "clips": info["clips"], "gaps": info["gaps"]}), flush=True)
        info["realism"] = real
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("KINGPIN_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"kingpin-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
