"""EP.47 film after the frozen opening: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The same street, pole and car as the
opening (render_pole_3d.build), with this film's own additions: the same pole hit nose first (the front's crumple zone folding, by
crumple_motion's crush map), the car parked whole with its body see-through and its steel cage shown (pillars, sills, roof rails, and
the beams inside the doors, the hardened ones lit orange), the passenger side opened up to look in at Bumper in the driver's seat as
the curtain airbag drops between his head and the folding door, and Bumper standing by the car at the end. Every hit is placed from
the model (pole_motion.py) at the frame's time.

  blender -b -P benchmarks/side_pole/render_pole_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.attenuator_truck.render_tma_3d import Deformable  # noqa: E402
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield.film_dress import _bump_mat as fd_bump  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.side_pole import pole_film_timeline as tl  # noqa: E402
from benchmarks.side_pole import pole_motion as m  # noqa: E402
from benchmarks.side_pole import render_pole_3d as rp  # noqa: E402
from benchmarks.side_pole import street  # noqa: E402

HERE = Path(__file__).resolve().parent
SEAT_X, SEAT_Z, SEAT_SCALE = -0.30, 0.48, 0.7      # the driver's hip in the car's frame (left-hand drive), scaled dummy
REST_T = 1.0                                       # after the side hit: at rest
GHOST = {"blue": 0.1, "black": 0.3}                # body materials made see-through for the cage shot (alpha)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_pole_film.py", "render_pole_3d.py", "street.py", "pole_motion.py", "pole_timeline.py", "pole_film_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    return h.hexdigest()


def _tube(name, a, b, r, mat, parent):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, vertices=16)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    o.parent = parent
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    o.hide_render = True
    return o


def cage(root):
    """The car's safety cage in its own frame: sills, roof rails, A-, B- and C-pillars, roof bows, a floor cross member, and the
    beams inside the four doors. The B-pillars and door beams are the hot-stamped, hardened ones (orange); the rest steel."""
    steel = base.material("Cage steel", (0.55, 0.6, 0.66), metal=0.85, rough=0.3)
    hard = base.material("Hardened steel", (1.0, 0.35, 0.05), metal=0.6, rough=0.3, emission=1.5)
    P = []
    for sx in (-1, 1):
        x0, x1 = sx * 0.74, sx * 0.64
        P += [_tube("Cage sill", (x0, -1.25, 0.38), (x0, 1.05, 0.38), 0.045, steel, root),
              _tube("Cage roof rail", (x1, -0.95, 1.2), (x1, 0.72, 1.2), 0.035, steel, root),
              _tube("Cage A-pillar", (sx * 0.7, 0.98, 0.82), (x1, 0.72, 1.2), 0.035, steel, root),
              _tube("Cage C-pillar", (x1, -0.95, 1.2), (sx * 0.7, -1.2, 0.86), 0.035, steel, root),
              _tube("Cage B-pillar", (x0, 0.0, 0.38), (x1, 0.0, 1.2), 0.05, hard, root),
              _tube("Cage front door beam", (sx * 0.76, 0.9, 0.5), (sx * 0.76, 0.06, 0.62), 0.03, hard, root),
              _tube("Cage rear door beam", (sx * 0.76, -0.06, 0.62), (sx * 0.76, -0.9, 0.5), 0.03, hard, root)]
    for y in (0.72, -0.1, -0.95):
        P.append(_tube("Cage roof bow", (-0.64, y, 1.2), (0.64, y, 1.2), 0.03, steel, root))
    P.append(_tube("Cage floor cross member", (-0.74, 0.0, 0.36), (0.74, 0.0, 0.36), 0.04, hard, root))
    return P


def cabin(root, y_c: float):
    """What the cut-away shows inside: two front seats, the rear bench, the dash and the steering wheel (car frame)."""
    cloth = fd_bump("Seat cloth", (0.05, 0.05, 0.055), 0.9, 60.0, 0.3)
    dash = fd_bump("Dash plastic", (0.03, 0.03, 0.035), 0.6, 30.0, 0.1)
    P = []

    def box(name, loc, dims, mat, tilt=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        o = bpy.context.object
        o.name = name
        o.data.materials.append(mat)
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.location, o.scale, o.rotation_euler = loc, dims, (tilt, 0.0, 0.0)
        bev = o.modifiers.new("Soft", "BEVEL")
        bev.width, bev.segments = 0.03, 3
        o.hide_render = True
        P.append(o)
    for x in (SEAT_X, -SEAT_X):
        box("Seat cushion", (x, y_c - 0.02, 0.42), (0.46, 0.5, 0.12), cloth)
        box("Seat back", (x, y_c - 0.32, 0.78), (0.46, 0.11, 0.66), cloth, tilt=-0.2)
        box("Head rest", (x, y_c - 0.39, 1.16), (0.24, 0.09, 0.16), cloth, tilt=-0.2)
    box("Rear bench", (0.0, -0.75, 0.45), (1.25, 0.5, 0.14), cloth)
    box("Rear bench back", (0.0, -1.0, 0.75), (1.25, 0.11, 0.55), cloth, tilt=-0.25)
    box("Dash", (0.0, 0.72, 0.78), (1.3, 0.3, 0.16), dash)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.018, location=(SEAT_X, y_c + 0.42, 0.86),
                                     rotation=(math.radians(65), 0.0, 0.0))
    w = bpy.context.object
    w.name = "Steering wheel"
    w.data.materials.append(dash)
    w.parent = root
    w.matrix_parent_inverse = Matrix.Identity(4)
    w.hide_render = True
    P.append(w)
    return P


def build(source: Path, samples: int):
    ctx = rp.build(source, samples)
    root, geom = ctx["root"], ctx["geom"]
    root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    ctx["front"] = [Deformable(o, geom["nose"]) for o in [w for w in bpy.data.objects if w.type == "MESH" and w.data in
                                                            {wr.mesh for wr in ctx["wraps"]}]]
    ctx["cage"] = cage(root)
    ctx["cabin"] = cabin(root, ctx["y_c"])
    drv = dummy.build("Bumper driver")
    drv["root"].parent = root
    drv["root"].matrix_parent_inverse = Matrix.Identity(4)
    c.show(drv["parts"], False)
    b = dummy.build("Bumper")
    c.show(b["parts"], False)
    ctx["driver"], ctx["bumper"] = drv, b
    # a cut-away for the interior shots: the passenger side's windows, its doors above the belt line and that half of the roof taken
    # away (a mask on the cab's and body's vertices inside a box in the car's frame; the car's panels are closed shells)
    import numpy as np
    yc = ctx["y_c"]
    mods = []
    for wr in ctx["wraps"]:
        ob = next((o for o in bpy.data.objects if o.type == "MESH" and o.data is wr.mesh), None)
        if ob is None or ob.name not in ("Cab and roof", "Coachwork lower body"):
            continue
        p = wr.p0
        inside = (p[:, 0] > -0.15) & (p[:, 2] > 0.8) & (np.abs(p[:, 1] - (yc - 0.1)) < 0.9)
        vg = ob.vertex_groups.new(name="Outside the cutaway")
        vg.add([int(i) for i in np.where(~inside)[0]], 1.0, "REPLACE")
        md = ob.modifiers.new("Seat cutaway", "MASK")
        md.mode, md.vertex_group = "VERTEX_GROUP", vg.name
        md.show_render = md.show_viewport = False
        mods.append(md)
    ctx["cutaway"] = mods
    ctx["right_glass"] = [bpy.data.objects[n] for n in ("Front side glass", "Front side glass.001", "Rear side glass", "Rear side glass.001")
                          if n in bpy.data.objects]
    drv["root"].matrix_basis = Matrix.Translation((SEAT_X, ctx["y_c"], SEAT_Z)) @ Matrix.Scale(SEAT_SCALE, 4)
    ctx["ghost"] = {}
    for name in GHOST:
        mt = bpy.data.materials.get(name)
        if mt is not None:
            ctx["ghost"][name] = mt.node_tree.nodes.get("Principled BSDF")
    return ctx


def _ghost(ctx, on: bool):
    for name, bsdf in ctx["ghost"].items():
        bsdf.inputs["Alpha"].default_value = GHOST[name] if on else 1.0
    for o in ctx["cage"]:
        o.hide_render = not on


def _front_matrix(t: float, geom) -> Matrix:
    """The front hit: the car turned nose to the pole (-x), its undeformed nose at the pole's face at contact."""
    x = rp.R + geom["nose"] - m.front_travel(t)
    return Matrix.Translation((x, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Z")


def place(ctx, st) -> dict:
    geom = ctx["geom"]
    hw = geom["body_half_width"]
    hit, pose = st.get("hit"), st.get("pose")
    info = {"hit": hit, "pose": pose, "u": round(st["u"], 5)}
    _ghost(ctx, pose == "cage")
    if hit == "front":
        t = st["t"]
        rp.place(ctx, dict(st, t=-5.0))                          # the street as before any side hit: whole car, no glass, no marks
        for wr in ctx["wraps"]:
            wr.apply(0.0, ctx["y_c"], hw)
        crush = max(0.0, m.front_travel(t))
        for d in ctx["front"]:
            d.apply(crush, geom["nose"])
        mw = _front_matrix(t, geom)
        ctx["root"].matrix_world = mw
        for o in ctx["skids"]:
            o.hide_render = True
        cam = dict(st["cam"])
        c.apply_cam(ctx["cam"], cam, clip=(0.03, 3000.0), shake=c.jitter(st["film_t"], 0.012 if 0 < t < 0.1 else 0.0))
        info.update({"t": round(t, 6), "front_travel_m": round(m.front_travel(t), 4), "front_crush_m": round(crush, 4)})
    else:
        for d in ctx["front"]:
            d.apply(0.0, geom["nose"])
        if hit == "side":
            sst = dict(st)
        else:
            sst = dict(st, t=REST_T if pose == "rest" else -60.0)
        inf = rp.place(ctx, sst)                                  # the car, the fold, glass, curtain, marks and the camera
        info.update(inf)
        if pose == "cage":
            info["t"] = None
            ctx["root"].matrix_world = Matrix.Translation((1.6, 0.6, 0.0))                     # parked whole on the road by the pole
            for o in ctx["skids"]:
                o.hide_render = True
            street.place_shards(ctx["pieces"], -1.0, 0.0)
        if st.get("car_cam"):                                     # the camera rides beside the car (its translation only)
            cam = dict(st["cam"])
            off = Vector(ctx["root"].matrix_world.translation)
            cam["loc"] = tuple(Vector(cam["loc"]) + off)
            cam["target"] = tuple(Vector(cam["target"]) + off)
            c.apply_cam(ctx["cam"], cam, clip=(0.03, 3000.0))
        t = sst["t"]
        depth = max(0.0, m.travel(t))
        bag, fill = ctx["bag"], m.curtain(t)
        if fill > 0:                                              # the curtain stays just inboard of the folding door
            bag.location = (max(-0.56, -hw + depth + 0.05), ctx["y_c"] - 0.25, 1.13 - 0.22 * fill)
    # inside: the passenger side opened, Bumper in the driver's seat
    on_cut = bool(st.get("cut"))
    for md in ctx["cutaway"]:
        md.show_render = on_cut
    for o in ctx["right_glass"]:
        o.hide_render = on_cut
    for o in ctx["cabin"]:
        o.hide_render = not on_cut
    drv = ctx["driver"]
    on_d = bool(st.get("seat"))
    c.show(drv["parts"], on_d)
    if on_d:
        t = st["t"] if st.get("t") is not None else REST_T
        k = min(1.0, max(0.0, m.travel(t) / m.STOP_M)) if t is not None else 1.0
        tilt = -0.15 * k                                          # thrown toward the struck side, into the curtain
        drv["root"].matrix_basis = (Matrix.Translation((SEAT_X, ctx["y_c"], SEAT_Z)) @ Matrix.Rotation(tilt, 4, "Y") @
                                    Matrix.Scale(SEAT_SCALE, 4))
        dummy.pose(drv, lean=0.05, seated=True, head_nod=0.06 * math.sin(2 * math.pi * 0.6 * st["film_t"]))
        for side in ("L", "R"):
            drv[f"knee_{side}"].rotation_euler = (-0.55, 0.0, 0.0)
        drv["shoulder_L"].rotation_euler = (1.25, 0.0, 0.0)
        drv["shoulder_R"].rotation_euler = (1.25, 0.0, 0.0)
        info.update({"driver": "seated", "driver_tilt": round(tilt, 3)})
    # Bumper standing by the car, a thumb up on "I'm"
    b = ctx["bumper"]
    on_b = bool(st.get("bumper"))
    c.show(b["parts"], on_b)
    if on_b:
        ft = st["film_t"]
        b["root"].matrix_world = Matrix.Translation((-1.2, 1.9, 0.95)) @ Matrix.Rotation(math.radians(135.0), 4, "Z")
        up = min(1.0, max(0.0, (ft - tl.word_at(5, "i'm") + 0.25) / 0.35))
        dummy.pose(b, lean=0.0, thumbs_up=up, seated=False, head_nod=0.1 * math.sin(2 * math.pi * 0.5 * ft))
        info.update({"bumper": "thumbs_up" if up >= 1.0 else ("raising" if up > 0 else "standing"), "thumbs_up": round(up, 3)})
    bpy.context.view_layer.update()
    return info


def main():
    a = rp.arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(rp.FRAME[0] * a.res_scale), round(rp.FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        if not st.get("film"):
            raise SystemExit(f"frame {f} is in the frozen opening: render_pole_3d.py draws it")
        info = place(ctx, st)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("POLE_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"pole-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
