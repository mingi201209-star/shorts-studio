"""EP.48 film after the frozen opening: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The same plaza, bollards and car as the
opening (render_bollard_3d.build), with this film's own additions (film_parts.py): the ground cut open in front of the row to show a
post's buried length and its concrete footing; the crash-rating test's box truck run into the middle post at 50 mph (its nose crushing
round the post, its rear lifting, the post holding); the car's passenger side opened to look in at Bumper in the driver's seat behind
his airbag; and Bumper standing by the car at the end. Every hit is placed from the model at the frame's time.

  blender -b -P benchmarks/security_bollard/render_bollard_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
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
from benchmarks.crumple_zone import crumple_motion as cm  # noqa: E402
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.security_bollard import bollard_film_timeline as tl  # noqa: E402
from benchmarks.security_bollard import film_parts as fp  # noqa: E402
from benchmarks.security_bollard import plaza  # noqa: E402
from benchmarks.security_bollard import render_bollard_3d as rb  # noqa: E402
from benchmarks.underride import semi  # noqa: E402

HERE = Path(__file__).resolve().parent
SEAT_X, SEAT_Z, SEAT_SCALE = -0.30, 0.48, 0.7
REST_T = 1.0


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_bollard_film.py", "render_bollard_3d.py", "plaza.py", "film_parts.py", "bollard_motion.py", "bollard_timeline.py",
              "bollard_film_timeline.py", "truck_motion.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    return h.hexdigest()


class TruckCrush:
    """The truck's nose against the post (its own frame, built at the origin): crumple_motion's crush map over the bonnet and cab
    front, with a notch the post's width at the middle."""

    def __init__(self, ob):
        mesh = ob.data
        n = len(mesh.vertices)
        co = np.zeros(n * 3)
        mesh.vertices.foreach_get("co", co)
        self.mesh, self.local0 = mesh, co.reshape(n, 3)
        mw = np.array(ob.matrix_world)
        self.m3, self.t = mw[:3, :3], mw[:3, 3]
        self.p0 = self.local0 @ self.m3.T + self.t
        self.minv = np.linalg.inv(self.m3)

    def apply(self, s: float):
        out = self.local0.copy()
        if s > 1e-9:
            p = cm.crush_map(self.p0, s * 0.6, 0.0, length=1.9)
            bell = np.exp(-(self.p0[:, 0] / 0.3) ** 2)
            reach = np.clip((self.p0[:, 1] + 1.6) / 1.6, 0.0, 1.0)
            p[:, 1] -= s * 0.4 * bell * reach
            out = (p - self.t) @ self.minv.T
        self.mesh.vertices.foreach_set("co", out.ravel())
        self.mesh.update()


def build(source: Path, samples: int):
    ctx = rb.build(source, samples)
    root = ctx["root"]
    ctx["section"] = fp.section()
    ctx["ground"] = [bpy.data.objects[n] for n in ("Plaza", "Curb", "Street") if n in bpy.data.objects]
    tr = fp.truck()
    ctx["truck"] = tr
    ctx["truck_crush"] = [TruckCrush(o) for o in tr["crush"]]
    # the car's passenger side opened for the seat shot: a mask on the cab's and body's vertices inside a box (car frame)
    fg = [o for o in bpy.data.objects if o.name in ("Front side glass.002", "Front side glass.003")]
    ys = [(o.matrix_world @ Vector(v)).y - root.matrix_world.translation.y for o in fg for v in o.bound_box]
    y_seat = (min(ys) + max(ys)) / 2 - 0.12
    ctx["y_seat"] = y_seat
    mods = []
    for d in ctx["crush"]:
        ob = next((o for o in bpy.data.objects if o.type == "MESH" and o.data is d.mesh), None)
        if ob is None or ob.name not in ("Cab and roof", "Coachwork lower body"):
            continue
        p = d.p0
        inside = (p[:, 0] > -0.15) & (p[:, 2] > 0.8) & (np.abs(p[:, 1] - (y_seat - 0.1)) < 0.9)
        vg = ob.vertex_groups.new(name="Outside the cutaway")
        vg.add([int(i) for i in np.where(~inside)[0]], 1.0, "REPLACE")
        md = ob.modifiers.new("Seat cutaway", "MASK")
        md.mode, md.vertex_group = "VERTEX_GROUP", vg.name
        md.show_render = md.show_viewport = False
        mods.append(md)
    ctx["cutaway"] = mods
    ctx["right_glass"] = [bpy.data.objects[n] for n in ("Front side glass", "Front side glass.001", "Rear side glass", "Rear side glass.001")
                          if n in bpy.data.objects]
    from benchmarks.side_pole.render_pole_film import cabin
    ctx["cabin"] = cabin(root, y_seat)
    bag = fp.airbag()
    bag.parent = root
    bag.matrix_parent_inverse = Matrix.Identity(4)
    ctx["airbag"] = bag
    drv = dummy.build("Bumper driver")
    drv["root"].parent = root
    drv["root"].matrix_parent_inverse = Matrix.Identity(4)
    c.show(drv["parts"], False)
    b = dummy.build("Bumper")
    c.show(b["parts"], False)
    ctx["driver"], ctx["bumper"] = drv, b
    ctx["footing"] = [(f, tuple(f.location), tuple(f.scale)) for f in (bpy.data.objects.get(f"Bollard {k} footing") for k in range(5)) if f]
    return ctx


def _car(ctx, show: bool):
    for o in [ctx["root"], *ctx["root"].children_recursive]:
        if o.type == "MESH" and not o.name.startswith(("Bumper ", "Seat ", "Head rest", "Rear bench", "Dash", "Steering wheel",
                                                       "Driver airbag")):
            o.hide_render = not show


def place(ctx, st) -> dict:
    hit, pose = st.get("hit"), st.get("pose")
    info = {"hit": hit, "pose": pose, "u": round(st["u"], 5)}
    section = pose == "section"
    for o in ctx["section"]:
        o.hide_render = not section
    for o in ctx["ground"]:
        o.hide_render = section
    for p in ctx["posts"]:
        for o in p["below"]:
            o.hide_render = not section
    for foot, loc, sc in ctx["footing"]:                         # the footings cut in half by the section plane (y = 0), the posts seen in them
        if section:
            foot.location = (loc[0], 0.215, loc[2])
            foot.scale = (sc[0], sc[1] * 0.5, sc[2])
        else:
            foot.location, foot.scale = loc, sc
    tr = ctx["truck"]
    for o in tr["parts"]:
        o.hide_render = hit != "truck"
    if hit == "truck":
        t = st["t"]
        s = max(0.0, fp.truck_travel(t))
        for d in ctx["truck_crush"]:
            d.apply(s)
        tr["root"].matrix_world = (Matrix.Translation((0.0, -rb.R + fp.truck_travel(t), 0.0)) @
                                   Matrix.Translation((0.0, -6.3, 0.0)) @ Matrix.Rotation(math.radians(-fp.truck_pitch_deg(t)), 4, "X") @
                                   Matrix.Translation((0.0, 6.3, 0.0)))
        _car(ctx, False)
        semi.place_debris(ctx["pieces"], t, -rb.R)
        ctx["steam"].hide_render = True
        c.apply_cam(ctx["cam"], dict(st["cam"]), clip=(0.05, 3000.0), shake=c.jitter(st["film_t"], 0.015 if 0 < t < 0.1 else 0.0))
        info.update({"t": round(t, 6), "truck_travel_m": round(fp.truck_travel(t), 4), "truck_crush_m": round(s, 4),
                     "past_line_m": round(max(0.0, fp.truck_travel(t)) - fp.TRUCK_CRUSH_M + 0.0, 4), "post_moved_m": 0.0})
    else:
        sst = dict(st, t=REST_T)
        inf = rb.place(ctx, sst)
        info.update(inf)
        info["t"] = None
        _car(ctx, not section)
        if section or st.get("seat"):
            ctx["steam"].hide_render = True
        if section:
            semi.place_debris(ctx["pieces"], -1.0, -rb.R)
            info["buried_m"] = plaza.m.POST_BELOW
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
    ctx["airbag"].hide_render = not on_d
    if on_d:
        ys = ctx["y_seat"]
        drv["root"].matrix_basis = Matrix.Translation((SEAT_X, ys, SEAT_Z)) @ Matrix.Scale(SEAT_SCALE, 4)
        dummy.pose(drv, lean=0.12, seated=True, head_nod=0.05 * math.sin(2 * math.pi * 0.6 * st["film_t"]))
        for side in ("L", "R"):
            drv[f"knee_{side}"].rotation_euler = (-0.55, 0.0, 0.0)
        drv["shoulder_L"].rotation_euler = (1.25, 0.0, 0.0)
        drv["shoulder_R"].rotation_euler = (1.25, 0.0, 0.0)
        bag = ctx["airbag"]
        bag.location = (SEAT_X, ys + 0.36, 0.92)                 # out of the wheel, in front of his chest and head
        bag.scale = (0.32, 0.2, 0.3)
        info.update({"driver": "seated", "airbag": "out"})
    b = ctx["bumper"]
    on_b = bool(st.get("bumper"))
    c.show(b["parts"], on_b)
    if on_b:
        ft = st["film_t"]
        b["root"].matrix_world = Matrix.Translation((1.5, -2.6, 0.95)) @ Matrix.Rotation(math.radians(218.0), 4, "Z")
        up = min(1.0, max(0.0, (ft - tl.word_at(5, "i'm") + 0.25) / 0.35))
        dummy.pose(b, lean=0.0, thumbs_up=up, seated=False, head_nod=0.1 * math.sin(2 * math.pi * 0.5 * ft))
        info.update({"bumper": "thumbs_up" if up >= 1.0 else ("raising" if up > 0 else "standing"), "thumbs_up": round(up, 3)})
    bpy.context.view_layer.update()
    return info


def main():
    a = rb.arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(rb.FRAME[0] * a.res_scale), round(rb.FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        if not st.get("film"):
            raise SystemExit(f"frame {f} is in the frozen opening: render_bollard_3d.py draws it")
        info = place(ctx, st)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("BOLLARD_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"bollard-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
