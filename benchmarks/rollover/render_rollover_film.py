"""EP.49 film after the frozen opening: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The same field, car and roll as the
opening (render_rollover_3d.build), with this film's own additions: the body made see-through to show its steel cage (the A- and
B-pillars and roof rails the hardened steel, orange); both curtain airbags, filling as the car trips and staying full; the camera
riding on the car as it tips over; the passenger side's burst windows fallen out, the curtain filling the openings; the passenger side
opened to look in at Bumper hanging upside down in his seatbelt, and his thumb up. Every state is placed from the model at the
frame's time.

  blender -b -P benchmarks/rollover/render_rollover_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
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
from benchmarks import hook_gate  # noqa: E402
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield.film_dress import _bump_mat as fd_bump  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.rollover import render_rollover_3d as rr  # noqa: E402
from benchmarks.rollover import rollover_film_timeline as tl  # noqa: E402
from benchmarks.rollover import rollover_motion as m  # noqa: E402
from benchmarks.side_pole.render_pole_film import _tube, cabin  # noqa: E402
from benchmarks.side_pole.street import curtain  # noqa: E402

HERE = Path(__file__).resolve().parent
SEAT_X, SEAT_Z, SEAT_SCALE = -0.30, 0.48, 0.7      # the driver's hip in the car's frame (left-hand drive), scaled dummy
GHOST = {"blue": 0.3, "black": 0.45}                # body materials made see-through for the cage shots (alpha)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_rollover_film.py", "render_rollover_3d.py", "rural.py", "rollover_motion.py", "rollover_timeline.py",
              "rollover_film_timeline.py", "render_times.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    h.update((HERE.parent / "side_pole/render_pole_film.py").read_bytes())
    return h.hexdigest()


def cage(root):
    """The car's safety cage in its own frame. What carries the car on its roof is hot-stamped, hardened steel (orange): the A- and
    B-pillars and the roof rails over the doors; the sills, C-pillars and roof bows plain steel."""
    steel = base.material("Cage steel", (0.55, 0.6, 0.66), metal=0.85, rough=0.3)
    hard = base.material("Hardened steel", (1.0, 0.35, 0.05), metal=0.6, rough=0.3, emission=1.5)
    P = []
    for sx in (-1, 1):
        x0, x1 = sx * 0.74, sx * 0.64
        P += [_tube("Cage sill", (x0, -1.25, 0.38), (x0, 1.05, 0.38), 0.045, steel, root),
              _tube("Cage roof rail", (x1, -0.95, 1.2), (x1, 0.72, 1.2), 0.045, hard, root),
              _tube("Cage A-pillar", (sx * 0.7, 0.98, 0.82), (x1, 0.72, 1.2), 0.045, hard, root),
              _tube("Cage C-pillar", (x1, -0.95, 1.2), (sx * 0.7, -1.2, 0.86), 0.035, steel, root),
              _tube("Cage B-pillar", (x0, 0.0, 0.38), (x1, 0.0, 1.2), 0.05, hard, root)]
    for y in (0.72, -0.1, -0.95):
        P.append(_tube("Cage roof bow", (-0.64, y, 1.2), (0.64, y, 1.2), 0.03, steel, root))
    return P


def _belt(drv):
    """Bumper's seatbelt: the shoulder belt across his chest from his outer shoulder to his inner hip, and the lap belt."""
    web = fd_bump("Seatbelt webbing", (0.2, 0.21, 0.24), 0.7, 120.0, 0.15)
    out = []
    for name, a, b, parent in (("Shoulder belt", (-0.23, 0.155, 0.58), (0.16, 0.16, 0.0), drv["torso"]),
                               ("Lap belt", (-0.2, 0.17, -0.02), (0.2, 0.17, -0.02), drv["pelvis"])):
        a, b = Vector(a), Vector(b)
        d = b - a
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        o = bpy.context.object
        o.name = name
        o.data.materials.append(web)
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.075, 0.02, d.length, 1.0))
        o.hide_render = True
        out.append(o)
    return out


def build(source: Path, samples: int):
    ctx = rr.build(source, samples)
    root = ctx["root"]
    root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    fg = [o for o in bpy.data.objects if o.name in ("Front side glass.002", "Front side glass.003")]
    ys = [(o.matrix_world @ Vector(v)).y for o in fg for v in o.bound_box]
    y_seat = (min(ys) + max(ys)) / 2 - 0.12
    ctx["y_seat"] = y_seat
    ctx["cage"] = cage(root)
    ctx["cabin"] = cabin(root, y_seat)
    bags = []
    for sx in (-1, 1):
        b = curtain()
        b.name = f"Curtain airbag {'driver' if sx < 0 else 'passenger'}"
        b.parent = root
        b.matrix_parent_inverse = Matrix.Identity(4)
        b["side"] = sx
        bags.append(b)
    ctx["curtains"] = bags
    drv = dummy.build("Bumper driver")
    drv["root"].parent = root
    drv["root"].matrix_parent_inverse = Matrix.Identity(4)
    drv["root"].matrix_basis = Matrix.Translation((SEAT_X, y_seat, SEAT_Z)) @ Matrix.Scale(SEAT_SCALE, 4)
    ctx["belt"] = _belt(drv)
    c.show(drv["parts"], False)
    ctx["driver"] = drv
    # the passenger side opened for the seat shots: its doors above the sill, its windows and that half of the roof cut away (a boolean
    # box in the car's frame: the body's side is made of long panels a vertex mask cannot cut), with the handles, seams and mirror on it
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    box = bpy.context.object
    box.name = "Cutaway box"
    box.parent = root
    box.matrix_parent_inverse = Matrix.Identity(4)
    box.location, box.scale = (0.4, y_seat - 0.1, 1.0), (1.9, 1.8, 1.1)       # x -0.55..1.35: past Bumper's middle
    box.hide_render = True
    box.display_type = "WIRE"
    mods = []
    for d in ctx["gives"]:
        ob = next((o for o in bpy.data.objects if o.type == "MESH" and o.data is d.mesh), None)
        if ob is None or ob.name not in ("Cab and roof", "Coachwork lower body"):
            continue
        md = ob.modifiers.new("Seat cutaway", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", box
        md.show_render = md.show_viewport = False
        mods.append(md)
    ctx["cutaway"] = mods
    extras = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(("Door handle", "Front door seam", "Rear door seam", "Mirror")):
            cx = sum((o.matrix_world @ Vector(v)).x for v in o.bound_box) / 8
            cy = sum((o.matrix_world @ Vector(v)).y for v in o.bound_box) / 8
            if cx > 0 and abs(cy - (y_seat - 0.1)) < 1.0:
                extras.append(o)
    ctx["cut_extras"] = extras
    # daylight into the opened cabin: a soft panel off the cut side, as the bright field would bounce it
    bpy.ops.object.light_add(type="AREA")
    fill = bpy.context.object
    fill.name = "Cabin fill"
    fill.data.shape, fill.data.size = "DISK", 1.2
    fill.data.energy = 60.0
    fill.visible_camera = False
    fill.data.color = (1.0, 0.95, 0.88)
    fill.hide_render = True
    ctx["fill"] = fill
    _clear_grass_under_car(ctx)
    ctx["near_seat"] = [o for o in ctx["cabin"] if o.name.startswith(("Seat cushion", "Seat back", "Head rest")) and o.location.x > 0]
    ctx["ghost"] = {}
    for name in GHOST:
        mt = bpy.data.materials.get(name)
        if mt is not None:
            ctx["ghost"][name] = mt.node_tree.nodes.get("Principled BSDF")
    return ctx


def _clear_grass_under_car(ctx):
    """No blades inside the car where it lies on its roof: the field's blades are re-grown from a finer grid with no density under
    the roof's footprint at rest (the car's flattened them; and a blade must not stand inside the cabin the cut-away opens)."""
    o = bpy.data.objects["Grass blades"]
    mats = list(o.data.materials)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=137, y_subdivisions=137, size=34.0, location=(14.0, 0.0, -0.005))
    g = bpy.context.object
    me = g.data
    bpy.data.objects.remove(g)
    for mt in mats:
        me.materials.append(mt)
    o.data = me
    x_rest, y_mid = m.rest_x(), ctx["y_mid"]
    half = ctx["hw"] + 0.1
    y0, y1 = -ctx["geom"]["tail"] - y_mid - 0.1, ctx["geom"]["nose"] - y_mid + 0.1
    vg = o.vertex_groups.new(name="Grass density")
    keep = [v.index for v in me.vertices if not (abs((o.matrix_world @ v.co).x - x_rest) <= half
                                                  and y0 <= (o.matrix_world @ v.co).y <= y1)]
    vg.add(keep, 1.0, "REPLACE")
    o.particle_systems[0].vertex_group_density = vg.name


def _ghost(ctx, on: bool):
    for name, bsdf in ctx["ghost"].items():
        bsdf.inputs["Alpha"].default_value = GHOST[name] if on else 1.0
    for o in ctx["cage"]:
        o.hide_render = not on


def _ride_cam(ctx, st, t: float) -> float:
    """The camera fixed to the car: its place and aim given in the car's own frame, carried round with it."""
    cm = st["cam"]
    loc, tgt = Vector(cm["loc"]), Vector(cm["target"])
    local = Matrix.Translation(loc) @ (tgt - loc).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    ctx["cam"].matrix_world = rr.car_matrix(t, ctx) @ local
    return ctx["cam"].matrix_world.translation.z


def place(ctx, st) -> dict:
    t = st["t"]
    info = rr.place(ctx, st)
    ctx["dust"].hide_render = True                               # the film's shots are close: no dust cloud between us and the car
    ctx["dirt"].outputs[0].default_value = min(ctx["dirt"].outputs[0].default_value, 0.3)     # close up, a lighter coat of earth
    cam_at = Vector(st["cam"]["loc"])
    if not st.get("ride"):                                       # no clod lying right under a close camera's lens
        for b in ctx["bits"]:
            if not b["ob"].hide_render and (b["ob"].location - cam_at).length < 2.5:
                b["ob"].hide_render = True
    ghost = bool(st.get("ghost"))
    _ghost(ctx, ghost)
    info["ghost"] = ghost
    fill = m.curtain(t)
    y_c = ctx["y_seat"] - 0.25
    for b in ctx["curtains"]:
        b.hide_render = fill <= 0.0 or (b["side"] > 0 and bool(st.get("cut")))
        if fill > 0:
            b.location = (b["side"] * 0.6, y_c, 1.08 - 0.1 * fill)        # inside the window line, from the roof rail down
            b.scale = (0.3 + 0.5 * fill, 0.85, max(0.06, 0.62 * fill))
    info["curtain"] = round(fill, 3)
    on_cut = bool(st.get("cut"))
    for md in ctx["cutaway"]:
        md.show_render = on_cut
    for o in ctx["cut_extras"]:
        o.hide_render = on_cut
    out = on_cut or bool(st.get("glass_out"))
    for o in ctx["side"]:
        o.hide_render = out
    info["passenger_glass"] = "out" if out else info["side_glass"]
    for o in ctx["cabin"]:
        o.hide_render = not (on_cut or st.get("ride"))
    for o in ctx["near_seat"]:                                   # the passenger seat cut away too, so we see Bumper in his
        o.hide_render = o.hide_render or on_cut
    drv = ctx["driver"]
    on_d = bool(st.get("seat") or st.get("ride"))
    c.show(drv["parts"] + ctx["belt"], on_d)
    if on_d:
        upside = abs(math.cos(math.radians(m.phi_deg(t)))) > 0.7 and math.cos(math.radians(m.phi_deg(t))) < 0
        dummy.pose(drv, lean=0.05, seated=True, head_nod=0.0)
        if upside:                                               # hanging in his belt: arms and head fall toward the roof
            for side, sx in (("L", -1), ("R", 1)):
                drv[f"shoulder_{side}"].rotation_euler = (math.pi - 0.35, 0.0, sx * 0.2)
                drv[f"elbow_{side}"].rotation_euler = (0.25, 0.0, 0.0)
            drv["head"].rotation_euler = (-0.25, 0.0, 0.0)
        up = 0.0
        if st.get("thumb"):
            up = min(1.0, max(0.0, (st["film_t"] - tl.word_at(5, "i'm") + 0.3) / 0.35))
            if up > 0:                                           # his right arm out in front of him, the forearm up toward the sky, thumb up
                drv["shoulder_R"].rotation_euler = ((math.pi - 0.35) * (1 - up) + math.pi / 2 * up, 0.0, 0.2 * (1 - up))
                drv["elbow_R"].rotation_euler = (0.25 * (1 - up) - math.pi / 2 * up, 0.0, 0.0)
        info.update({"driver": "hanging_in_belt" if upside else "seated", "belt": "on", "thumbs_up": round(up, 3)})
    fl = ctx["fill"]
    fl.hide_render = not on_cut
    if on_cut:
        w = rr.car_matrix(t, ctx)
        fl.location = w @ Vector((1.4, ctx["y_seat"], 1.6))
        fl.rotation_euler = ((w.to_3x3() @ Vector((-1.0, 0.0, 0.0))).to_track_quat("-Z", "Y")).to_euler()
    if st.get("ride"):
        info["cam_z"] = round(_ride_cam(ctx, st, t), 3)
    bpy.context.view_layer.update()
    geom = ctx["geom"]
    lo, hi = (-ctx["hw"], -geom["tail"], 0.0), (ctx["hw"], geom["nose"], geom["roof"])
    info["subject_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], ctx["root"].matrix_world, lo, hi)
    info["u"] = round(st["u"], 5)
    return info


def main():
    a = rr.arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(rr.FRAME[0] * a.res_scale), round(rr.FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        if not st.get("film"):
            raise SystemExit(f"frame {f} is in the frozen opening: render_rollover_3d.py draws it")
        info = place(ctx, st)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("ROLLOVER_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"rollover-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
