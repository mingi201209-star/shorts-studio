"""EP.46 film after the frozen opening: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The same road, trailer and car as
the opening (render_under_3d.build), with this film's own additions: the hit with no guard (the bar and its struts gone; the car
goes under until the trailer's sill meets the windshield and pushes the roof's front back), Bumper in the driver's seat after the
guarded hit, and Bumper standing by the car at the end. Every hit is placed from the model (under_motion.py) at the frame's time.

  blender -b -P benchmarks/underride/render_under_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.underride import render_under_3d as ru  # noqa: E402
from benchmarks.underride import semi  # noqa: E402
from benchmarks.underride import under_film_timeline as tl  # noqa: E402
from benchmarks.underride import under_motion as m  # noqa: E402

HERE = Path(__file__).resolve().parent
SEAT = (-0.36, -0.42, 0.55)            # the driver's hip in the car's frame (left-hand drive), scaled dummy
SEAT_SCALE = 0.7
REST_T = 1.0                           # after the guarded hit: at rest


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_under_film.py", "render_under_3d.py", "semi.py", "under_motion.py", "under_timeline.py", "under_film_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    return h.hexdigest()


class Underrun:
    """With no guard: points of the car at the sill's height and above cannot pass the trailer's rear plane, so the roof's front, the
    pillars and the top of the windshield are pushed back; lower points (the hood, the bumper) pass under."""

    def __init__(self, deformable):
        self.d = deformable
        self.hi = np.where(deformable.p0[:, 2] > m.SILL_Z - 0.06)[0]

    def apply(self, root_dy: float):
        d = self.d
        out = d.local0.copy()
        if len(self.hi):
            p = d.p0[self.hi].copy()
            p[:, 1] += root_dy
            over = p[:, 1] - 0.0
            push = np.clip(over, 0.0, None)
            k = np.clip((p[:, 2] - (m.SILL_Z - 0.06)) / 0.12, 0.0, 1.0)            # a soft edge just under the sill
            p[:, 1] -= push * k
            p[:, 2] -= 0.04 * np.minimum(push, 0.5) * k                             # the roof's front crumpled down a little
            p[:, 1] -= root_dy
            out[self.hi] = (p - d.t) @ d.minv.T
        d.mesh.vertices.foreach_set("co", out.ravel())
        d.mesh.update()


def build(source: Path, samples: int):
    ctx = ru.build(source, samples)
    ctx["underrun"] = [Underrun(d) for d in ctx["deform"]]
    drv = dummy.build("Bumper driver")
    drv["root"].parent = ctx["root"]
    drv["root"].matrix_parent_inverse = Matrix.Identity(4)
    c.show(drv["parts"], False)
    b = dummy.build("Bumper")
    c.show(b["parts"], False)
    ctx["driver"], ctx["bumper"] = drv, b
    # a cut-away for the seat shot: the driver's side window and the cab behind it opened up (a box subtracted from the cab)
    fg = [o for o in bpy.data.objects if o.name.startswith("Front side glass")]
    ys = [(o.matrix_world @ Vector(v)).y for o in fg for v in o.bound_box]
    y0, y1 = min(ys) - ctx["root"].location.y, max(ys) - ctx["root"].location.y
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    cut = bpy.context.object
    cut.name = "Seat cutaway"
    print("SEAT_WINDOW " + json.dumps([round(y0, 3), round(y1, 3)]), flush=True)
    cut.parent = ctx["root"]
    cut.matrix_parent_inverse = Matrix.Identity(4)
    cut.location = (-0.75, (y0 + y1) / 2 - 0.1, 1.0)
    cut.scale = (1.3, (y1 - y0) + 0.5, 0.36)
    cut.hide_render = True
    cut.display_type = "WIRE"
    mods = []
    for name in ("Cab and roof", "Coachwork lower body"):
        ob = bpy.data.objects.get(name)
        if ob is not None:
            md = ob.modifiers.new("Seat cutaway", "BOOLEAN")
            md.operation, md.object, md.solver = "DIFFERENCE", cut, "EXACT"
            md.show_render = md.show_viewport = False
            mods.append(md)
    ctx["cutaway"] = mods
    seat = (SEAT[0], (y0 + y1) / 2 - 0.12, SEAT[2])                 # the hip under the front side window
    drv["root"].matrix_basis = Matrix.Translation(seat) @ Matrix.Scale(SEAT_SCALE, 4)
    ctx["side_glass"] = [o for o in bpy.data.objects if "side glass" in o.name and (o.matrix_world @ Vector(o.bound_box[0])).x < -20 + 1e9 and
                         sum((o.matrix_world @ Vector(v)).x for v in o.bound_box) < 0]
    gl = bpy.data.materials.get("glass")                          # clear glass, so the driver can be seen through the side window
    if gl is not None:
        bs = gl.node_tree.nodes.get("Principled BSDF")
        bs.inputs["Base Color"].default_value = (0.9, 0.95, 1.0, 1)
        bs.inputs["Transmission Weight"].default_value = 1.0
        bs.inputs["Roughness"].default_value = 0.02
        bs.inputs["Alpha"].default_value = 0.25
    ctx["guard_parts"] = [ctx["guard"]["bar"]] + ctx["guard"]["parts"]
    return ctx


def _car(ctx, show: bool):
    for o in [ctx["root"], *ctx["root"].children_recursive]:
        if o.type == "MESH" and not o.name.startswith(("Bumper", "Seat cutaway")):
            o.hide_render = not show


def place(ctx, st) -> dict:
    geom = ctx["geom"]
    hit, pose = st.get("hit"), st.get("pose")
    guard_on = st.get("guard", True)
    for o in ctx["guard_parts"]:
        o.hide_render = not guard_on
    info = {"hit": hit, "pose": pose, "guard": guard_on, "u": round(st["u"], 5)}
    _car(ctx, pose != "away")
    if hit == "none":
        t = st["t"]
        y = m.travel(t, False) - geom["nose"]                    # no guard: the first contact plane is the trailer's rear, y = 0
        ctx["root"].location = (ru.CAR_X, y, 0.0)
        ctx["body"].rotation_euler = (math.radians(m.pitch_deg(t, False)), 0.0, 0.0)
        for u in ctx["underrun"]:
            u.apply(y - ctx["y_build"])
        semi.bend_guard(ctx["guard"], 0.0)
        semi.place_debris(ctx["pieces"], -1.0, 0.0)
        ctx["steam"].hide_render = True
        info.update({"t": round(t, 6), "travel_m": round(m.travel(t, False), 4), "intrusion_m": round(m.intrusion(t), 4),
                     "speed_mps": round(m.speed(t, False), 3), "car_y": round(y, 4)})
        cam = dict(st["cam"])
        c.apply_cam(ctx["cam"], cam, clip=(0.03, 3000.0), shake=c.jitter(st["film_t"], 0.01 if 0.07 < t < 0.15 else 0.0))
    else:
        if hit == "guard":
            sst = dict(st)
        else:
            sst = dict(st, t=REST_T if pose == "rest" else -60.0)
        inf = ru.place(ctx, sst)                                 # sets the car, the crush, the bar, debris, steam and the camera
        info.update(inf)
        if pose == "away":
            info["t"] = None
        if st.get("car_cam"):                                    # the camera rides beside the car (its translation only)
            cam = dict(st["cam"])
            off = Vector(ctx["root"].location)
            cam["loc"] = tuple(Vector(cam["loc"]) + off)
            cam["target"] = tuple(Vector(cam["target"]) + off)
            c.apply_cam(ctx["cam"], cam, clip=(0.03, 3000.0))
    # Bumper in the driver's seat
    drv = ctx["driver"]
    on_d = bool(st.get("seat"))
    for md in ctx["cutaway"]:
        md.show_render = on_d
    for o in ctx["side_glass"]:
        o.hide_render = on_d
    c.show(drv["parts"], on_d)
    if on_d:
        dummy.pose(drv, lean=0.05, seated=True, head_nod=0.08 * math.sin(2 * math.pi * 0.6 * st["film_t"]))
        for side in ("L", "R"):                                  # legs out toward the pedals, not straight down
            drv[f"knee_{side}"].rotation_euler = (-0.55, 0.0, 0.0)
        drv["shoulder_L"].rotation_euler = (1.25, 0.0, 0.0)       # hands up on the wheel
        drv["shoulder_R"].rotation_euler = (1.25, 0.0, 0.0)
        info["driver"] = "seated"
    # Bumper standing by the car, a thumb up on "I'm"
    b = ctx["bumper"]
    on_b = bool(st.get("bumper"))
    c.show(b["parts"], on_b)
    if on_b:
        ft = st["film_t"]
        b["root"].matrix_world = Matrix.Translation((-1.55, -2.3, 0.95)) @ Matrix.Rotation(math.radians(200.0), 4, "Z")
        up = min(1.0, max(0.0, (ft - tl.word_at(5, "i'm") + 0.25) / 0.35))
        dummy.pose(b, lean=0.0, thumbs_up=up, seated=False, head_nod=0.1 * math.sin(2 * math.pi * 0.5 * ft))
        info.update({"bumper": "thumbs_up" if up >= 1.0 else ("raising" if up > 0 else "standing"), "thumbs_up": round(up, 3)})
    bpy.context.view_layer.update()
    return info


def main():
    a = ru.arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(ru.FRAME[0] * a.res_scale), round(ru.FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        if not st.get("film"):
            raise SystemExit(f"frame {f} is in the frozen opening: render_under_3d.py draws it")
        info = place(ctx, st)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("UNDER_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"under-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
