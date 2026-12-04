"""EP.50 film after the frozen opening: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The same gore, car, barrels and sand
as the opening (render_barrels_3d.build), with this film's own additions: the barrels' plastic made see-through so the sand in each
shows at its own height (little in the front rows, a lot at the back), the car kept out of those shots; the cabin, and Bumper in the
driver's seat, the cab's front half cut away so we see him (the CC0 glass is near-black), sand heaped on the hood in front of him, and his thumb up. Every state is placed from the model
at the frame's time.

  blender -b -P benchmarks/sand_barrels/render_barrels_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate  # noqa: E402
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.rollover.render_rollover_film import _belt  # noqa: E402
from benchmarks.sand_barrels import barrels_film_timeline as tl  # noqa: E402
from benchmarks.sand_barrels import barrels_motion as m  # noqa: E402
from benchmarks.sand_barrels import gore  # noqa: E402
from benchmarks.sand_barrels import render_barrels_3d as rb  # noqa: E402
from benchmarks.side_pole.render_pole_film import SEAT_SCALE, SEAT_X, SEAT_Z, cabin  # noqa: E402

HERE = Path(__file__).resolve().parent
GHOST = {"Barrel yellow": 0.3, "Barrel hoop": 0.35, "Barrel lid": 0.25}       # the barrels' plastic made see-through (alpha)
AWAY = (0.0, -300.0, 0.0)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_barrels_film.py", "render_barrels_3d.py", "gore.py", "barrels_motion.py", "barrels_timeline.py",
              "barrels_film_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "road_safety/crash_cushion_motion.py").read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    h.update((HERE.parent / "side_pole/render_pole_film.py").read_bytes())
    h.update((HERE.parent / "rollover/render_rollover_film.py").read_bytes())
    return h.hexdigest()


def _fills(arr):
    """The sand in each barrel: a column as high as that barrel's load (shown only while the plastic is see-through)."""
    sand = gore.sand_mat()
    out = []
    for b in arr:
        h = m.fill_height(b["kg"])
        o = gore._cyl("Barrel fill", m.BARREL_D / 2 - 0.035, h, (0.0, 0.0, 0.02 + h / 2), sand, 40)
        o.parent = b["node"]
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.location = (0.0, 0.0, 0.02 + h / 2)
        o.hide_render = True
        b["fill"] = o
        b["fill_m"] = h
        out.append(o)
    return out


def build(source: Path, samples: int):
    ctx = rb.build(source, samples)
    root, geom = ctx["root"], ctx["geom"]
    root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    glass = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Front side glass")]
    ys = [(o.matrix_world @ Vector(v)).y for o in glass for v in o.bound_box]
    y_seat = (min(ys) + max(ys)) / 2 - 0.12
    ctx["y_seat"] = y_seat
    ctx["driver_glass"] = [o for o in glass if sum((o.matrix_world @ Vector(v)).x for v in o.bound_box) < 0]
    ctx["driver_glass"] += [bpy.data.objects["Front windscreen"]]      # (the CC0 glass is near-black: we look in through the opening)
    ctx["cabin"] = cabin(root, y_seat)
    drv = dummy.build("Bumper driver")
    drv["root"].parent = root
    drv["root"].matrix_parent_inverse = Matrix.Identity(4)
    drv["root"].matrix_basis = Matrix.Translation((SEAT_X, y_seat, SEAT_Z)) @ Matrix.Scale(SEAT_SCALE, 4)
    ctx["belt"] = _belt(drv)
    c.show(drv["parts"], False)
    ctx["driver"] = drv
    ctx["fills"] = _fills(ctx["arr"])
    ctx["ghost"] = {}
    for name in GHOST:
        mt = bpy.data.materials.get(name)
        if mt is not None:
            ctx["ghost"][name] = mt.node_tree.nodes.get("Principled BSDF")
    # the sand thrown over the hood as the car ploughed in: a low lumpy heap ahead of the windscreen (car frame)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=40, ring_count=20)
    hood = bpy.context.object
    hood.name = "Hood sand"
    gore._lumpy(hood, k=77, strength=0.09)
    hood.data.materials.append(gore.sand_mat())
    gore._smooth(hood)
    hood.parent = root
    hood.matrix_parent_inverse = Matrix.Identity(4)
    hood.location = (0.05, geom["nose"] - 0.75, 0.86)
    hood.scale = (0.42, 0.34, 0.11)
    hood.hide_render = True
    ctx["hood_sand"] = hood
    # the CC0 cab is solid behind its near-black glass: for the seat shots its front half (windscreen, front pillars, the roof over
    # the front seats) is cut away above the beltline, the channel's cutaway (a boolean box in the car's frame, as EP.49's)
    cab = bpy.data.objects["Cab and roof"]
    ctx["openings"] = []
    for name, loc, size in (("Front cutaway", (0.0, 0.5, 1.15), (1.8, 1.0, 0.56)),):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        box = bpy.context.object
        box.name = name
        box.parent = root
        box.matrix_parent_inverse = Matrix.Identity(4)
        box.location, box.scale = loc, size
        box.hide_render = True
        box.display_type = "WIRE"
        md = cab.modifiers.new(name, "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", box
        md.show_render = md.show_viewport = False
        ctx["openings"].append(md)
    # daylight into the cabin through the open window (the overpass shades it)
    bpy.ops.object.light_add(type="AREA")
    fill = bpy.context.object
    fill.name = "Cabin fill"
    fill.data.shape, fill.data.size = "DISK", 1.0
    fill.data.energy = 12.0
    fill.visible_camera = False
    fill.data.color = (1.0, 0.95, 0.88)
    fill.hide_render = True
    ctx["fill"] = fill
    return ctx


def _ghost(ctx, on: bool):
    for name, bsdf in ctx["ghost"].items():
        bsdf.inputs["Alpha"].default_value = GHOST[name] if on else 1.0
    for o in ctx["fills"]:
        o.hide_render = not on


def place(ctx, st) -> dict:
    t = st["t"]
    info = rb.place(ctx, st)
    root = ctx["root"]
    no_car = bool(st.get("no_car"))
    if no_car:
        root.location = AWAY
    info["car"] = "out of shot" if no_car else "in shot"
    ghost = bool(st.get("ghost"))
    _ghost(ctx, ghost)
    info["ghost"] = ghost
    if ghost:
        info["fill_m"] = sorted({round(b["fill_m"], 3) for b in ctx["arr"]})
    seat = bool(st.get("seat"))
    if seat:
        ctx["dust"].hide_render = True                              # close in at the car: no dust cloud between us and him
    for o in ctx["cabin"]:
        o.hide_render = not seat
    for md in ctx["openings"]:
        md.show_render = seat
    for o in ctx["driver_glass"]:
        o.hide_render = seat                                         # his window down
    ctx["hood_sand"].hide_render = not (seat or (not no_car and t >= m.stop()["t"]))
    drv = ctx["driver"]
    c.show(drv["parts"] + ctx["belt"], seat)
    if seat:
        up = 0.0
        if st.get("thumb"):
            up = min(1.0, max(0.0, (st["film_t"] - tl.word_at(5, "i'm") + 0.3) / 0.35))
        dummy.pose(drv, lean=0.05, seated=True, thumbs_up=up, head_nod=0.0)
        info.update({"driver": "seated", "belt": "on", "glass": "out of the way", "thumbs_up": round(up, 3), "hood_sand": True})
    fl = ctx["fill"]
    fl.hide_render = not seat
    if seat:
        o = root.matrix_world.translation
        fl.location = Vector(o) + Vector((-0.3, ctx["y_seat"] + 0.45, 1.15))       # inside, over the dash, lighting his face
        fl.rotation_euler = (Vector((0.0, -1.0, -0.3))).to_track_quat("-Z", "Y").to_euler()
    if st.get("car_cam"):
        o = root.matrix_world.translation
        cm = dict(st["cam"])
        cm["loc"] = tuple(Vector(cm["loc"]) + Vector(o) + Vector((0.0, ctx["y_seat"], 0.0)))
        cm["target"] = tuple(Vector(cm["target"]) + Vector(o) + Vector((0.0, ctx["y_seat"], 0.0)))
        c.apply_cam(ctx["cam"], cm, clip=(0.05, 3000.0), shake=None)
    bpy.context.view_layer.update()
    geom = ctx["geom"]
    lo, hi = (-geom["body_half_width"], -geom["tail"], 0.0), (geom["body_half_width"], geom["nose"], geom["roof"])
    info["car_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], root.matrix_world, lo, hi)
    info["subject_box"] = info["array_box"] if no_car else info["car_box"]
    info["u"] = round(st["u"], 5)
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
            raise SystemExit(f"frame {f} is in the frozen opening: render_barrels_3d.py draws it")
        info = place(ctx, st)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("BARRELS_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"barrels-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
