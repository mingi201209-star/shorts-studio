"""EP.45 film renderer for every frame after the frozen opening (Blender, Cycles CPU), 1080x1920. The same oval, car and barrier as
the opening (render_safer_3d.build), with this film's own additions: the driver (Bumper, in a seat and cage seen with the roof cut
away), a second car for "ready for the next car", and Bumper out on the banking at the end. Every hit is placed from the model
(safer_motion.py): the SAFER hit at x = 0, the bare-concrete hit on the stretch before the barrier starts. No text anywhere.

  blender -b -P benchmarks/safer_barrier/render_safer_film.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.safer_barrier import render_safer_3d as rs  # noqa: E402
from benchmarks.safer_barrier import safer_film_timeline as tl  # noqa: E402
from benchmarks.safer_barrier import safer_motion as m  # noqa: E402
from benchmarks.safer_barrier import track  # noqa: E402

HERE = Path(__file__).resolve().parent
DRIVER_IN_CAR = Matrix.Translation((-0.35, 0.32, 0.18)) @ Matrix.Rotation(math.radians(-90.0), 4, "Z")    # facing forward (+x)


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="136-136")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_safer_film.py", "safer_film_timeline.py", "render_safer_3d.py", "track.py", "safer_motion.py", "safer_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in (HERE.parent / "reentry_shield/film_dress.py", HERE.parent / "identity/dummy.py"):
        h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def cockpit(car_):
    """Inside the car, seen with the roof cut away: a seat, the roll cage's bars, the wheel, the window net; and the driver."""
    black = c.mat("Cockpit black", (0.02, 0.02, 0.022), rough=0.6)
    cage_m = c.mat("Roll cage", (0.08, 0.08, 0.085), rough=0.35, metal=1.0)
    net_m = c.mat("Window net", (0.01, 0.01, 0.01), rough=0.8)
    parts = []
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.55, 0.32, 0.55))
    seat = bpy.context.object
    seat.scale = (0.12, 0.62, 0.85)
    seat.data.materials.append(black)
    parts.append(seat)
    for (a, b) in (((0.9, 0.62, 0.15), (-0.4, 0.62, 1.12)), ((0.9, -0.62, 0.15), (-0.4, -0.62, 1.12)), ((-0.4, 0.62, 1.12), (-0.4, -0.62, 1.12)),
                   ((-0.4, 0.66, 1.1), (-1.4, 0.66, 0.3)), ((-0.4, -0.66, 1.1), (-1.4, -0.66, 0.3)), ((0.2, 0.7, 0.45), (-0.9, 0.7, 0.55))):
        a, b = Vector(a), Vector(b)
        d = b - a
        bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=d.length, vertices=12, location=(a + b) / 2)
        o = bpy.context.object
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        o.data.materials.append(cage_m)
        parts.append(o)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.018, location=(0.05, 0.32, 0.78), rotation=(0.0, math.radians(70.0), 0.0))
    w = bpy.context.object
    w.data.materials.append(black)
    parts.append(w)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(-0.2, 0.86, 0.95), rotation=(math.pi / 2, 0.0, 0.0))
    net = bpy.context.object
    net.scale = (0.7, 0.28, 1.0)
    net.data.materials.append(net_m)
    parts.append(net)
    for p in parts:
        p.parent = car_["root"]
        p.hide_render = True
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.45, 0.0, 0.85))   # the cut: the roof and the cockpit's top taken away
    cutter = bpy.context.object
    cutter.scale = (2.4, 1.5, 1.2)
    cutter.parent = car_["root"]
    cutter.hide_render = True
    cutter.display_type = "WIRE"
    mod = car_["body"].modifiers.new("Cutaway", "BOOLEAN")
    mod.operation, mod.object, mod.solver = "DIFFERENCE", cutter, "EXACT"
    mod.show_render = mod.show_viewport = False
    d = dummy.build("Bumper driver")
    d["root"].parent = car_["root"]
    d["root"].matrix_parent_inverse = Matrix.Identity(4)
    d["root"].matrix_basis = DRIVER_IN_CAR
    c.show(d["parts"], False)
    return {"parts": parts, "driver": d, "cut_mod": mod}


def build(samples: int):
    ctx = rs.build(samples)
    ctx["cockpit"] = cockpit(ctx["car"])
    ctx["car2"] = track.car(colour=(0.03, 0.18, 0.75), name="Next car")
    b = dummy.build("Bumper")
    c.show(b["parts"], False)
    ctx["bumper"] = b
    return ctx


def _show_car(car_, on: bool):
    for p in car_["parts"]:
        p.hide_render = not on


def place(ctx, st) -> dict:
    sc_hit = st.get("hit")
    car_ = ctx["car"]
    info = {"hit": sc_hit, "out": round(st["out"], 4)}
    track.place_barrier_out(ctx, st["out"])
    _show_car(car_, True)
    if sc_hit:
        safer = sc_hit == "safer"
        x0 = 0.0 if safer else tl.BARE_HIT_X
        info.update(track.place(ctx, st["t"], safer=safer, x0=x0))
        info["t"] = round(st["t"], 6)
    else:
        info["t"] = None
        track.place(ctx, -50.0)                              # resets the barrier, hides sparks and smoke (the car far off)
        if st.get("parked_beside"):                          # parked beside one module, for its length
            car_["root"].matrix_world = Matrix.Translation(((tl.MODULE_X[0] + tl.MODULE_X[1]) / 2, -1.55, track.track_z(-1.55))) @ \
                Matrix.Rotation(math.atan(track.BANK), 4, "X")
            info["parked_beside"] = True
        elif st.get("parked"):                               # where it came to rest, its corner crushed
            x, y, yaw = tl.PARK
            car_["root"].matrix_world = Matrix.Translation((x, y, track.track_z(y))) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ \
                Matrix.Rotation(math.atan(track.BANK), 4, "X")
            body = car_["body"]
            crush = m.car_crush(m.pulse_s())
            for v, (bx, by, bz) in zip(body.data.vertices, body["base"]):
                f = min(1.0, max(0.0, (bx - 0.6) / 1.6)) * min(1.0, max(0.0, (by - 0.3) / 0.6))
                v.co = (bx - 0.25 * crush * f, by - crush * f, bz - 0.05 * crush * f)
            body.data.update()
            info["parked"] = True
        else:
            _show_car(car_, False)
    # the roof cut away, the cockpit and the driver (whose body is thrown toward the wall by the hit)
    cut = bool(st.get("cutaway"))
    car_["greenhouse"].hide_render = cut
    ctx["cockpit"]["cut_mod"].show_render = cut
    for p in ctx["cockpit"]["parts"]:
        p.hide_render = not cut
    d = ctx["cockpit"]["driver"]
    c.show(d["parts"], cut)
    if cut:
        t = st["t"]
        safer = sc_hit == "safer"
        tau = m.pulse_s(safer)
        jolt = 0.0 if t <= 0 else (math.sin(math.pi * min(t, tau) / tau) if t <= tau else math.exp(-(t - tau) / 0.06))
        g = m.peak_g(safer)
        dummy.pose(d, lean=0.05, seated=True)
        d["torso"].rotation_euler = (d["torso"].rotation_euler[0], -0.006 * g * jolt, 0.0)     # thrown sideways, toward the wall
        d["head"].rotation_euler = (d["head"].rotation_euler[0], -0.005 * g * jolt, 0.0)
        info["driver_jolt"] = round(jolt, 4)
    # the next car, flat out along the groove
    c2 = ctx["car2"]
    on2 = bool(st.get("next_car"))
    _show_car(c2, on2)
    if on2:
        x = -60.0 + m.V * st["shot_t"]
        c2["root"].matrix_world = Matrix.Translation((x, -5.8, track.track_z(-5.8))) @ Matrix.Rotation(math.atan(track.BANK), 4, "X")
        info["next_car_x"] = round(x, 3)
    # Bumper out of the car, a little dizzy, then the thumb up
    b = ctx["bumper"]
    on_b = bool(st.get("bumper"))
    c.show(b["parts"], on_b)
    if on_b:
        x, y, _ = tl.PARK
        ft = st["film_t"]
        bx, by = x - 1.5, y - 2.2
        b["root"].matrix_world = Matrix.Translation((bx, by, track.track_z(by))) @ Matrix.Rotation(math.radians(180.0 + 15.0), 4, "Z")
        up = min(1.0, max(0.0, (ft - tl.word_at(5, "i'm") + 0.25) / 0.35))
        sway = 0.12 * math.sin(2 * math.pi * 0.7 * ft) * (1.0 - up)
        dummy.pose(b, lean=0.0, thumbs_up=up, seated=False, head_nod=0.1 * math.sin(2 * math.pi * 0.5 * ft))
        b["torso"].rotation_euler = (b["torso"].rotation_euler[0], sway, 0.0)
        info.update({"bumper": "thumbs_up" if up >= 1.0 else ("raising" if up > 0 else "dizzy"), "thumbs_up": round(up, 3)})
    # the camera: in the car's frame for the driver, else in the world
    cam = dict(st["cam"])
    if st.get("car_cam"):
        mw = car_["root"].matrix_world
        cam["loc"] = tuple(mw @ Vector(cam["loc"]))
        cam["target"] = tuple(mw @ Vector(cam["target"]))
    c.apply_cam(ctx["cam"], cam, clip=(0.03, 5000.0))
    return info


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(rs.FRAME[0] * a.res_scale), round(rs.FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    if min(frames) < tl.OPENING_FRAMES:
        raise SystemExit("frames before 136 are the frozen opening (render_safer_3d.py)")
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        info = place(ctx, st)
        info["u"] = round(st["u"], 5)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("SAFER_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"safer-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
