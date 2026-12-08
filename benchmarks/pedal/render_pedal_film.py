"""EP.55 the accelerator pad that soap let slide off: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Four sets in one scene (pedal_set.py), lit by the HDRI's sky and its sun:
- "truck": the whole truck, closed (body, glass, wheels, light bars, the drive units under it) parked on real asphalt; the lot's rows of
  the same truck (instances). Road shots keep the truck still and slide the asphalt under it (pedal_model.drive), the wheels turning to
  match; the brake light glows when the brake is down.
- "foot": the driver's footwell: the accelerator with its long pad (pedal_model at the frame's model time: travel, the pad's slide up
  its arm, wedged), the trim's lip, the brake pedal, a sneaker and the jeans' leg (no face, no hands).
- "bench": the factory bench: a pedal arm, its pad, a pump bottle of soap and its foam; the rivet and the riveter.
No text in the scene. Each frame's record carries the projected boxes of the subject and of the part the line explains
(hook_gate.part_closeup) and the overlay's points.

  blender -b -P benchmarks/pedal/render_pedal_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate
from benchmarks.doorhandle import door_real as R
from benchmarks.lf02_moon import common as c
from benchmarks.pedal import pedal_geom as g
from benchmarks.pedal import pedal_model as pm
from benchmarks.pedal import pedal_set as PS
from benchmarks.pedal import pedal_timeline as tl
from benchmarks.reentry_shield import film_dress as fd
from benchmarks.rollover import render_rollover_3d as rr

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
PAINT = (0.42, 0.43, 0.44)                 # the truck's bare stainless (its own material; this only feeds R.materials)
SUN_FROM = Vector((0.6, -1.0, 0.0))        # the sun over the camera's shoulder at the truck's front quarter


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_pedal_film.py", "pedal_model.py", "pedal_geom.py", "pedal_timeline.py", "pedal_set.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "rollover/render_rollover_3d.py", "reentry_shield/film_dress.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- build

def build(source: Path, samples: int):
    ctx = rr.build(source, samples)
    sc = ctx["sc"]
    ctx["dirt"].outputs[0].default_value = 0.0
    for o in bpy.data.objects:                          # the source car and the rural set: all hidden; this film builds its own
        if o.type in ("MESH", "CURVE"):
            o.hide_render = True
            o.hide_viewport = True
        if o.type == "LIGHT":
            o.data.energy = 0.0
    ctx["hdri_rot"] = R.world(sc, SUN_FROM)
    ctx["ground"] = R.ground([(g.TRUCK_ORIGIN[0], g.TRUCK_ORIGIN[1])], size=400.0)
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.blur_glossy = 0.5
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.1
    fd.grade(sc, bloom=(1.0, 0.18, 0.5), dispersion=0.005)
    M = R.materials(PAINT)
    ctx["M"] = M
    ctx["S"] = PS.build(M)
    S = ctx["S"]
    ctx["truck_objs"] = [o for o in S["truck"]["root"].children_recursive if o.type in ("MESH", "CURVE")]
    ctx["foot_objs"] = [o for o in S["foot"]["root"].children_recursive if o.type in ("MESH", "CURVE")]
    ctx["bench_objs"] = [o for o in S["bench"]["root"].children_recursive if o.type in ("MESH", "CURVE")]
    ctx["ground_mat"] = ctx["ground"][0].data.materials[0]
    # v2's opening (the thumbnail's picture): a copy of the soap bottle on the footwell's floor mat, and a red warning glow under
    # the dash aimed at the jam; both off except in the shots that ask for them
    F = S["foot"]
    holder = PS.empty("Footwell bottle", F["root"], Matrix.Translation((0.1, 0.06, 0.012)) @ Matrix.Diagonal((1.1, 1.1, 1.1, 1.0)) @
                      Matrix.Rotation(0.5, 4, "Z") @ Matrix.Translation((-0.22, -0.2, 0.0)))
    ctx["foot_bottle"] = []
    for o in S["bench"]["bottle"]:
        cp = o.copy()
        bpy.context.collection.objects.link(cp)
        cp.parent = holder
        cp.matrix_parent_inverse = Matrix.Identity(4)
        cp.matrix_basis = o.matrix_basis.copy()
        ctx["foot_bottle"].append(cp)
    bpy.ops.object.light_add(type="AREA", location=g.world(g.FOOT_ORIGIN, (0.45, -0.25, 0.42)))
    red = bpy.context.object
    red.name = "Lamp warning glow"
    red.data.size, red.data.energy, red.data.color = 0.15, 0.0, (1.0, 0.08, 0.03)
    red.visible_camera = red.visible_glossy = red.visible_transmission = False
    red.rotation_euler = (Vector(g.world(g.FOOT_ORIGIN, g.along(g.LIP_S))) - red.location).to_track_quat("-Z", "Y").to_euler()
    ctx["red"] = red
    return ctx


# ---------------------------------------------------------------- per frame

def px(ctx, p: Vector) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], p)
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def union_box(ctx, objs) -> list[float]:
    boxes = []
    for o in objs:
        if o.hide_render or o.type not in ("MESH", "CURVE"):
            continue
        bb = [Vector(v) for v in o.bound_box]
        lo = [min(v[i] for v in bb) for i in range(3)]
        hi = [max(v[i] for v in bb) for i in range(3)]
        boxes.append(hook_gate.project_box(ctx["sc"], ctx["cam"], o.matrix_world, lo, hi))
    if not boxes:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(b[0] for b in boxes), max(b[1] for b in boxes), min(b[2] for b in boxes), max(b[3] for b in boxes)]


def _dof(cam: dict) -> dict:
    """Depth of field like a real lens: the subject sharp, a depth of field about a third of the focus distance (closer = shallower)."""
    if cam["fstop"] > 0:
        return cam
    u = (Vector(cam["target"]) - Vector(cam["loc"])).length * 1000.0
    n = 0.3 * cam["lens"] ** 2 / (0.03 * u)
    return dict(cam, fstop=round(min(64.0, max(2.8, n)), 2)) if n < 64.0 else cam


def _lamps(ctx, which: str):
    L = ctx["S"]["lamps"]
    for k, lo in L.items():
        lo.data.energy = 0.0
    if which == "foot":
        L["foot_key"].data.energy, L["foot_fill"].data.energy = 45.0, 10.0
    elif which == "under":
        L["under"].data.energy = 40.0
    elif which == "bench":
        L["bench_key"].data.energy, L["bench_rim"].data.energy = 55.0, 30.0


def place_truck(ctx, st) -> dict:
    S, M = ctx["S"], ctx["M"]
    T = S["truck"]
    run = st["run"]
    x = run["x"]
    for gd in ctx["ground"]:
        gd.location.x = g.TRUCK_ORIGIN[0] - (x % 400.0)                 # the road slides under the still truck
    for wf in T["wheels"]:
        loc = wf.matrix_basis.to_translation()
        wf.matrix_basis = Matrix.Translation(loc) @ Matrix.Rotation(x / g.WHEEL_R, 4, "Y")
    R.bsdf(M["tail"]).inputs["Emission Strength"].default_value = 14.0 if run["brake"] else 2.0
    power = st.get("power", 0.0)
    cam = _dof(st["cam"])
    shake = c.jitter(st["film_t"], 0.004 if run["v"] > 0.1 else 0.0)
    c.apply_cam(ctx["cam"], cam, clip=(0.02, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    Tw = T["root"].matrix_world
    info = {"set": "truck", "t": st["t"], "v": round(run["v"], 3), "x": round(x, 3), "brake": run["brake"], "torque": round(run["torque"], 3),
            "power": power, "lot": st["lot"], "subject_box": union_box(ctx, [T["body"]]), "card": st["card"], "overlay": st["overlay"],
            "fstop": cam["fstop"],
            "points": {"hv": [px(ctx, Tw @ Vector(p)) for p in T["hv_pts"]], "motor": px(ctx, Tw @ Vector(g.DRIVE_UNIT)),
                       "tail": px(ctx, Tw @ Vector((g.REAR_X, 0.0, g.TAIL[1] - 0.05)))}}
    if st["part"] == "motor":
        info["part"] = "motor"
        info["part_box"] = union_box(ctx, T["drive_unit"])
    return info


def _shoe_pose(sh, ball: Vector, lift: float, y: float):
    """The sneaker with the ball of its foot on `ball` (heel down toward the floor), lifted back and up by `lift` (0..1)."""
    b = ball + Vector((-0.11 * lift, 0.0, 0.05 * lift))
    sin_t = max(0.05, min(0.95, (b.z - 0.015) / 0.19))
    th = math.asin(sin_t)
    h = b - 0.19 * Vector((math.cos(th), 0.0, math.sin(th)))
    sh["sf"].matrix_basis = Matrix.Translation((h.x, y, h.z)) @ Matrix.Rotation(-th, 4, "Y")
    ankle = sh["sf"].matrix_basis @ Vector((-0.015, 0.0, 0.11))
    knee = Vector((-0.42, y + 0.02, 0.56))
    d = knee - ankle
    q = d.to_track_quat("Z", "X").to_matrix().to_4x4()
    sh["leg_f"].matrix_basis = Matrix.Translation(ankle) @ q @ Matrix.Diagonal((1.0, 1.0, d.length + 0.25, 1.0))


def place_foot(ctx, st) -> dict:
    S = ctx["S"]
    F = S["foot"]
    A, B, sh = F["acc"], F["brake"], F["shoe"]
    d = st["foot"]
    travel = d["travel"]
    A["af"].matrix_basis = Matrix.Translation(g.PIVOT) @ Matrix.Rotation(A["alpha"] - math.radians(g.RENDER_TRAVEL_DEG * travel), 4, "Y")
    slide = d["slide_m"] + st["wiggle"]
    A["pf"].matrix_basis = Matrix.Translation((0.0, 0.0, slide))
    bk = st["brake"]
    B["bf"].matrix_basis = Matrix.Translation(g.BRAKE_PIVOT) @ Matrix.Rotation(B["alpha"] - math.radians(g.BRAKE_TRAVEL_DEG * bk), 4, "Y")
    soapy = st["soap"] and d["case"] == "soapy"
    c.show(A["soap"], soapy)
    c.show(A["rivet"], d["case"] == "riveted")
    pose = st["foot_pose"]
    c.show(sh["parts"], pose != "off")
    bpy.context.view_layer.update()
    root = F["root"].matrix_world
    inv = root.inverted()
    if pose == "accel":
        ball = inv @ (A["pf"].matrix_world @ Vector((-0.022, 0.0, -g.CONTACT_S)))
        lift = 0.0
        if d["lifted"]:
            lift = tl._ease((d["t"] - pm.LIFT_T) / 0.3)
        _shoe_pose(sh, ball, lift, 0.0)
    elif pose == "brake":
        ball = inv @ (B["bf"].matrix_world @ Vector((-0.028, 0.0, -B["len"] + 0.045)))
        _shoe_pose(sh, ball, 1.0 - min(1.0, bk / 0.3) if isinstance(bk, float) and bk < 0.3 else 0.0, g.BRAKE_Y)
    _lamps(ctx, "foot")
    c.show(ctx["foot_bottle"], bool(st.get("bottle")))
    ctx["red"].data.energy = 6.0 if st.get("glow") else 0.0
    cam = _dof(st["cam"])
    c.apply_cam(ctx["cam"], cam, clip=(0.003, 50.0))
    bpy.context.view_layer.update()
    P = A["pf"].matrix_world
    s0, s1 = g.PAD_S
    face = lambda s: px(ctx, P @ Vector((-0.02, 0.0, -s)))
    parts = {"pedal": A["arm"] + A["pad"], "pad": A["pad"][:1], "lip": F["trim"][1:], "brake": B["parts"],
             "pedals": A["pad"][:1] + B["parts"], "bottle": ctx["foot_bottle"][:1]}
    info = {"set": "foot", "case": d["case"], "t": round(d["t"], 5), "travel": travel, "pedal_deg": d["pedal_deg"], "slide_m": round(slide, 5),
            "wedged": d["wedged"], "pressed": d["pressed"], "lifted": d["lifted"], "force_n": d["force_n"], "brake": bk, "foot_pose": pose,
            "soap": soapy, "bottle": bool(st.get("bottle")), "glow": bool(st.get("glow")), "subject_box": union_box(ctx, A["pad"][:1] + A["arm"][:1]), "card": st["card"], "overlay": st["overlay"],
            "fstop": cam["fstop"],
            "points": {"pad_top": face(s0), "pad_mid": face((s0 + s1) / 2), "pad_bottom": face(s1), "contact": face(g.CONTACT_S),
                       "push_from": px(ctx, P @ Vector((-0.22, 0.0, -g.CONTACT_S - 0.05))),
                       "lip": px(ctx, F["tf"].matrix_world @ Vector((-0.01, 0.0, -g.LIP_S))),
                       "brake": px(ctx, B["bf"].matrix_world @ Vector((-0.03, 0.0, -B["len"] + 0.045))),
                       "brake_from": px(ctx, B["bf"].matrix_world @ Vector((-0.2, 0.0, -B["len"] + 0.06)))}}
    if st["part"]:
        info["part"] = st["part"]
        info["part_box"] = union_box(ctx, parts[st["part"]])
    return info


def place_bench(ctx, st) -> dict:
    S = ctx["S"]
    Bn = S["bench"]
    k = st["slide_on"]
    Bn["pf"].matrix_basis = Matrix.Translation((0.0, 0.0, -0.30 * (1.0 - k)))        # the pad slides on along the arm
    c.show(Bn["foam"], st["foam"])
    r = st["rivet"]
    pad_c = Bn["pf"].matrix_world @ Vector((-0.0195, 0.0, -sum(g.PAD_S) / 2))
    bench_inv = Bn["root"].matrix_world.inverted()
    pc = bench_inv @ pad_c
    shown = r > 0.0 or st["segment"] == "F2-rivet"
    c.show(Bn["rivet"], shown and r > 0.55)
    c.show(Bn["nose"], shown)
    Bn["rf"].matrix_basis = Matrix.Translation((pc.x, pc.y, pc.z + 0.0012))
    drop = 0.06 * (1.0 - min(1.0, r / 0.55)) + 0.05 * max(0.0, (r - 0.7) / 0.3)
    Bn["tool"].matrix_basis = Matrix.Translation((pc.x, pc.y, pc.z + 0.004 + drop))
    _lamps(ctx, "bench")
    cam = _dof(st["cam"])
    c.apply_cam(ctx["cam"], cam, clip=(0.003, 50.0))
    bpy.context.view_layer.update()
    parts = {"soap": Bn["bottle"], "pad": Bn["pad"][:1], "rivet": Bn["rivet"] + Bn["nose"][:1]}
    info = {"set": "bench", "t": st["t"], "slide_on": k, "foam": st["foam"], "rivet": r, "subject_box": union_box(ctx, Bn["pad"][:1] + Bn["bottle"][:1]),
            "card": st["card"], "overlay": st["overlay"], "fstop": cam["fstop"],
            "points": {"bottle": px(ctx, Bn["root"].matrix_world @ Vector((0.22, 0.2, 0.12))), "pad": px(ctx, pad_c)}}
    if st["part"]:
        info["part"] = st["part"]
        info["part_box"] = union_box(ctx, parts[st["part"]])
    return info


def place(ctx, st) -> dict:
    s = st["set"]
    c.show(ctx["truck_objs"], s == "truck")
    c.show(ctx["ground"], s == "truck")
    c.show(ctx["S"]["lot"], s == "truck" and st["lot"])
    c.show(ctx["foot_objs"], s == "foot")
    c.show(ctx["foot_bottle"], s == "foot" and bool(st.get("bottle")))
    c.show(ctx["bench_objs"], s == "bench")
    if s == "truck":
        _lamps(ctx, "under" if st["part"] == "motor" else "none")
        return place_truck(ctx, st)
    if s == "foot":
        return place_foot(ctx, st)
    return place_bench(ctx, st)


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        info = place(ctx, st)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st["segment"], "parts": [info]})
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("PEDAL_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"pedal-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                             indent=1))


if __name__ == "__main__":
    main()
