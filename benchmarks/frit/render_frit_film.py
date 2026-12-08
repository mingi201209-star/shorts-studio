"""EP.56 the black dots on a windshield: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Three sets (frit_set.py), lit by the HDRI's sky and its sun:
- "wind": a car's windshield and its frit (the band and the dot fade drawn by the shader, crisp at any distance), the urethane bead
  under it (the glass lifts off it), the body round it, the cabin inside (dash, seats, mirror, sun visors); a low sun behind the
  mirror for the third visor.
- "oven": the bending furnace: the flat glass sags over its ring; its frit glows with the heat ("Heat").
- "lens": a pane in front of straight stripes, flat (dot fade) or warped along a hard band edge.
No text in the scene. Each frame's record carries the projected boxes of the subject and of the part its line explains
(hook_gate.part_closeup) and the overlay's points.

  blender -b -P benchmarks/frit/render_frit_film.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]
          [--telemetry-only]"""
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
from benchmarks.frit import frit_set as FS
from benchmarks.frit import frit_timeline as tl
from benchmarks.lf02_moon import common as c
from benchmarks.reentry_shield import film_dress as fd

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM = Vector((0.3, -1.0, 0.0))


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=None, help="unused (kept for the shared CI workflow)")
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
    for f in ("render_frit_film.py", "frit_set.py", "frit_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("doorhandle/door_real.py", "reentry_shield/film_dress.py", "lf02_moon/common.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


def _mesh(objs):
    return [o for o in objs if o.type in ("MESH", "CURVE")]


def build(samples: int):
    sc, cam = c.scene_setup(samples, -0.1)
    ctx = {"sc": sc, "cam": cam}
    R.world(sc, SUN_FROM)
    ctx["ground"] = R.ground([(0.0, 0.0)], size=400.0)
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 10
    sc.cycles.adaptive_threshold = 0.015
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    sc.cycles.blur_glossy = 0.5
    sc.view_settings.look = "AgX - Medium High Contrast"
    fd.grade(sc, bloom=(1.0, 0.18, 0.5), dispersion=0.005)
    S = FS.build()
    ctx["S"] = S
    ctx["wind_objs"] = _mesh([S["wind"]["root"]] + list(S["wind"]["root"].children_recursive)) + _mesh(
        [o for o in bpy.data.objects if o.parent is None and o.type == "MESH" and not o.name.startswith(("Asphalt", "Furnace", "Lens", "Stripe"))
         and o not in S["oven"]["root"].children_recursive and o not in S["lens"]["root"].children_recursive])
    ctx["oven_objs"] = _mesh(S["oven"]["root"].children_recursive)
    ctx["lens_objs"] = _mesh(S["lens"]["root"].children_recursive)
    # the low sun the third visor is for: a bright disc far beyond the patch, seen from the driver's eye
    eye = Vector(tl.EYE)
    patch = FS.on_glass(0.17, FS.H - FS.BAND_TOP - 0.045)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.6, location=eye + 160.0 * (patch - eye).normalized())
    sun = bpy.context.object
    sun.name = "Low sun"
    sun.data.materials.append(R.pbr("Sun disc", (1.0, 0.9, 0.7), 1.0))
    b = R.bsdf(sun.data.materials[0])
    b.inputs["Emission Color"].default_value = (1.0, 0.88, 0.66, 1)
    b.inputs["Emission Strength"].default_value = 400.0
    sun.visible_shadow = False
    ctx["sun"] = sun
    # the oven sheet's flat vertices (it sags from these)
    ctx["flat"] = {o.name: [v.co.copy() for v in o.data.vertices] for o in S["oven"]["glass"] + S["oven"]["frit"]}
    M = S["M"]
    ctx["vals"] = {"frit": FS.node(M["frit"], "Frit"), "dots": FS.node(M["frit"], "Dots"), "heat": FS.node(M["frit"], "Heat"),
                   "paint": FS.node(M["frit"], "Paint"),
                   "age": FS.node(M["urethane"], "Age"), "glow": FS.node(M["brick"], "Glow")}
    for lo, tgt in ((S["lamps"]["oven_key"], FS.OVEN_ORIGIN + Vector((0.0, 0.0, 0.5))), (S["lamps"]["lens_key"], FS.LENS_ORIGIN + Vector((0.0, 0.6, 0.3))),
                    (S["lamps"]["cabin_fill"], FS.on_glass(0.0, 0.6, -0.3))):
        lo.rotation_euler = (tgt - lo.location).to_track_quat("-Z", "Y").to_euler()
    S["lamps"]["lens_key"].location = FS.LENS_ORIGIN + Vector((0.4, -0.9, 0.9))
    S["lamps"]["lens_key"].rotation_euler = (FS.LENS_ORIGIN + Vector((0.0, 0.6, 0.2)) - S["lamps"]["lens_key"].location).to_track_quat("-Z", "Y").to_euler()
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


def to_world(ctx, mode: str, p) -> Vector:
    if mode == "g":
        return FS.on_glass(*p)
    if mode == "o":
        return FS.OVEN_ORIGIN + Vector(p)
    if mode == "l":                                                      # cameras: offsets from the lens set's origin
        return FS.LENS_ORIGIN + Vector(p)
    if mode == "lp":                                                     # parts: the pane's own coordinates
        return ctx["S"]["lens"]["root"].matrix_world @ Vector(p)
    return Vector(p)


def part_box(ctx, pt) -> list[float]:
    """The part's region (its corner points) projected: a box as fractions of the frame (x0, x1, y0, y1), like hook_gate.project_box."""
    mode = "lp" if pt["mode"] == "l" else pt["mode"]
    xs, ys = [], []
    for p in pt["pts"]:
        uv = world_to_camera_view(ctx["sc"], ctx["cam"], to_world(ctx, mode, p))
        xs.append(uv.x)
        ys.append(1.0 - uv.y)
    return [round(min(xs), 4), round(max(xs), 4), round(min(ys), 4), round(max(ys), 4)]


def _dof(cam: dict) -> dict:
    if cam["fstop"] > 0:
        return cam
    u = (Vector(cam["target"]) - Vector(cam["loc"])).length * 1000.0
    n = 0.3 * cam["lens"] ** 2 / (0.03 * u)
    return dict(cam, fstop=round(min(64.0, max(2.8, n)), 2)) if n < 64.0 else cam


def _lamps(ctx, which: dict):
    for k, lo in ctx["S"]["lamps"].items():
        lo.data.energy = which.get(k, 0.0)


def place(ctx, st) -> dict:
    S = ctx["S"]
    s = st["set"]
    c.show(ctx["wind_objs"], s == "wind")
    c.show(ctx["ground"], s == "wind")
    c.show(ctx["oven_objs"], s == "oven")
    c.show(ctx["lens_objs"], s == "lens")
    c.show([ctx["sun"]], s == "wind" and st["sun"])
    V = ctx["vals"]
    V["frit"].default_value = float(st["frit"])
    V["dots"].default_value = float(st["dots"])
    V["heat"].default_value = st["heat"] if s == "oven" else 0.0
    V["age"].default_value = st["age"]
    V["paint"].default_value = st["paint"]
    cm = st["cam"]
    cam = {"loc": tuple(to_world(ctx, cm["mode"], cm["loc"])), "target": tuple(to_world(ctx, cm["mode"], cm["target"])), "lens": cm["lens"],
           "fstop": cm["fstop"]}
    cam = _dof(cam)
    pts = {}
    if s == "wind":
        Wd = S["wind"]
        k = st["lift"]
        Wd["lift"].matrix_basis = Matrix.Translation((0.0, 0.03 * k, 0.24 * k)) @ Matrix.Rotation(-0.1 * k, 4, "X")
        c.show(_mesh(Wd["lift"].children_recursive), not st["off"])     # "off": the glass set aside, the whole bead in view
        inside = cm["mode"] == "w"
        for v in Wd["visors"]:
            v.matrix_basis = Matrix(v["up"]).lerp(Matrix(v["down"]), st["visors"])
        laid = Wd["laid"]
        laying = 0.0 < st["bead"] < 1.0
        laid.data.bevel_factor_end = max(0.002, st["bead"])
        c.show(Wd["bead"], not laying)                                   # while it is being laid, the open copy grows instead
        c.show([laid] + Wd["nozzle_parts"], laying)
        if laying:                                                      # the nozzle rides the growing end of the bead
            pts = [Vector(p) for p in laid["pts"]]                     # the bead's end, by length along its path (as Blender cuts it)
            segs = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
            left = st["bead"] * sum(segs)
            i = 0
            while i < len(segs) - 1 and left > segs[i]:
                left -= segs[i]
                i += 1
            a, b2 = pts[i], pts[i + 1]
            pos = a.lerp(b2, min(1.0, left / segs[i]))
            along = (b2 - a).normalized()
            tilt = Matrix.Rotation(0.45, 4, along.cross(Vector((0, 0, 1))).normalized()) if along.length > 0 else Matrix.Identity(4)
            Wd["nozzle"].matrix_basis = Matrix.Translation(pos + Vector((0, 0, 0.004))) @ tilt
        c.show(Wd["beams"], st["beam"])
        Wd["uv_lamp"].data.energy = 60.0 if st["beam"] else 0.0
        _lamps(ctx, {"cabin_fill": 3.0 if inside else 0.0})
        subject = Wd["glass"]
    elif s == "oven":
        O = S["oven"]
        sag = st["sag"]
        for o in O["glass"] + O["frit"]:
            for v, base in zip(o.data.vertices, ctx["flat"][o.name]):
                x, y = base.x / (FS.W / 2), (base.y - FS.H / 2) / (FS.H / 2)
                v.co = Vector((base.x, base.y, base.z - 0.11 * sag * (1.0 - 0.85 * x * x) * (1.0 - 0.3 * y * y)))
            o.data.update()
        V["glow"].default_value = 0.15 + 0.35 * st["heat"]
        printing = st["paint"] < 1.0
        c.show(O["squeegee_parts"] + O["table"], printing)
        c.show(O["ring"], not printing)                                  # printed flat on a table, before it goes on the bending ring
        if printing:
            O["squeegee"].location = (-FS.W / 2 + st["paint"] * FS.W * 1.02, 0.0, 0.004)
        _lamps(ctx, {"oven_key": 6.0})
        subject = O["glass"]
    else:
        L = S["lens"]
        c.show(L["pane"], not st["warped"])
        c.show(L["warped"], st["warped"])
        _lamps(ctx, {"lens_key": 60.0})
        subject = L["warped"] if st["warped"] else L["pane"]
    c.apply_cam(ctx["cam"], cam, clip=(0.003, 600.0))
    bpy.context.view_layer.update()
    if s == "wind":
        us = [-0.66 + 0.04 * i for i in range(7)]
        lift_m = S["wind"]["lift"].matrix_world @ FS.glass_frame().inverted()
        pts = {"bead": [px(ctx, FS.on_glass(u, FS.BEAD_IN, -0.011)) for u in us],
               "band": [px(ctx, lift_m @ FS.on_glass(u, FS.BEAD_IN, 0.0)) for u in us],
               "patch": px(ctx, FS.on_glass(0.0, FS.H - FS.BAND_TOP - 0.075, 0.0)),
               "rim_band": [px(ctx, lift_m @ FS.on_glass(u, v, 0.0)) for u, v in FS.rim(FS.BEAD_IN)],
               "rim_bead": [px(ctx, FS.on_glass(u, v, -0.011)) for u, v in FS.rim(FS.BEAD_IN)]}
    info = {"set": s, "t": st["t"], "u": st["u"], "lift": st["lift"], "frit": st["frit"], "dots": st["dots"], "age": st["age"], "heat": st["heat"],
            "sag": st["sag"], "warped": st["warped"], "sun": st["sun"], "visors": st["visors"], "off": st["off"], "paint": st["paint"], "bead": st["bead"], "beam": st["beam"], "overlay": st["overlay"], "card": st["card"], "fstop": cam["fstop"],
            "cam_mode": cm["mode"], "subject_box": union_box(ctx, subject), "points": pts}
    if st["part"]:
        info["part"] = st["part"]["name"]
        info["part_box"] = part_box(ctx, st["part"])
        if s == "wind":                                                  # on the car the subject is the part the shot is about, not the
            info["subject_box"] = info["part_box"]                       # whole glass (which always overfills a close shot)
    return info


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.samples)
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
        print("FRIT_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"frit-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                            indent=1))


if __name__ == "__main__":
    main()
