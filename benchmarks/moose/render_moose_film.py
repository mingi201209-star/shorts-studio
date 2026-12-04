"""EP.50 film after the frozen opening: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The same road, red car and scanned
moose as the opening (render_moose_3d.build), every state from the model at the frame's time: the legs folding, the body landing on the
windscreen (crazed from the moment it is hit), riding the pillars and roof, rolling over and dropping on the road behind as the car
brakes to a stop. This film's own addition: the cabin and Bumper in the driver's seat (his window down; the CC0 glass is near-black),
lit from inside, and his thumb up. No text anywhere.

  blender -b -P benchmarks/moose/render_moose_film.py -- --source CAR.blend --moose MOOSE.glb --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N]"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.moose import moose_film_timeline as tl  # noqa: E402
from benchmarks.moose import moose_motion as m  # noqa: E402
from benchmarks.moose import render_moose_3d as rm  # noqa: E402
from benchmarks.rollover.render_rollover_film import SEAT_SCALE, SEAT_X, SEAT_Z, _belt  # noqa: E402
from benchmarks.side_pole.render_pole_film import cabin  # noqa: E402

HERE = Path(__file__).resolve().parent


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_moose_film.py", "render_moose_3d.py", "moose_scan.py", "moose_motion.py", "moose_timeline.py",
              "moose_film_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("rollover/render_rollover_3d.py", "rollover/render_rollover_film.py", "rollover/rural.py",
              "reentry_shield/film_dress.py", "side_pole/render_pole_film.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


def cracked_windscreen():
    """A laminated windscreen hit hard: it stays in one piece, clear glass webbed with fine white cracks (Voronoi cell edges, thin),
    denser where the body landed; the opening's crazed glass is a frosted sheet that reads as a white board this close."""
    mt = bpy.data.materials.new("Cracked windscreen")
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.05
    co = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.feature = "DISTANCE_TO_EDGE"
    vo.inputs["Scale"].default_value = 22.0
    nt.links.new(co.outputs["Object"], vo.inputs["Vector"])
    line = nt.nodes.new("ShaderNodeMapRange")
    line.inputs["From Min"].default_value, line.inputs["From Max"].default_value = 0.0, 0.012
    line.inputs["To Min"].default_value, line.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(vo.outputs["Distance"], line.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0.03, 0.035, 0.04, 1)
    mix.inputs[7].default_value = (0.92, 0.95, 0.97, 1)
    nt.links.new(line.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.05, 0.7
    nt.links.new(line.outputs["Result"], rough.inputs["Value"])
    nt.links.new(rough.outputs["Result"], b.inputs["Roughness"])
    return mt


def build(source: Path, moose_glb: Path, samples: int):
    ctx = rm.build(source, moose_glb, samples)
    root = ctx["root"]
    root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    glass = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Front side glass")]
    ys = [(o.matrix_world @ Vector(v)).y for o in glass for v in o.bound_box]
    y_seat = (min(ys) + max(ys)) / 2 - 0.12
    ctx["y_seat"] = y_seat
    ctx["driver_glass"] = [o for o in glass if sum((o.matrix_world @ Vector(v)).x for v in o.bound_box) < 0]
    ctx["cabin"] = cabin(root, y_seat)
    drv = dummy.build("Bumper driver")
    drv["root"].parent = root
    drv["root"].matrix_parent_inverse = Matrix.Identity(4)
    drv["root"].matrix_basis = Matrix.Translation((SEAT_X, y_seat, SEAT_Z)) @ Matrix.Scale(SEAT_SCALE, 4)
    ctx["belt"] = _belt(drv)
    c.show(drv["parts"], False)
    ctx["driver"] = drv
    # the CC0 body is solid behind its near-black glass: for the seat shots the driver's door is cut away from mid-door up (the
    # channel's cutaway, as EP.49's: a boolean box in the car's frame, reaching past Bumper: the CC0 body is solid inside) so we see him
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    box = bpy.context.object
    box.name = "Driver window opening"
    box.parent = root
    box.matrix_parent_inverse = Matrix.Identity(4)
    box.location, box.scale = (-0.5, y_seat + 0.05, 0.9), (1.4, 1.1, 0.56)          # x -1.2..0.2: past Bumper
    box.hide_render = True
    box.display_type = "WIRE"
    ctx["opening"] = []
    for name in ("Cab and roof", "Coachwork lower body"):
        md = bpy.data.objects[name].modifiers.new("Driver cutaway", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", box
        md.show_render = md.show_viewport = False
        ctx["opening"].append(md)
    ctx["crazed"] = cracked_windscreen()
    bpy.ops.object.light_add(type="AREA")
    fill = bpy.context.object
    fill.name = "Cabin fill"
    fill.data.shape, fill.data.size = "DISK", 0.8
    fill.data.energy = 25.0
    fill.visible_camera = False
    fill.data.color = (1.0, 0.95, 0.88)
    fill.hide_render = True
    ctx["fill"] = fill
    return ctx


def place(ctx, st) -> dict:
    info = rm.place(ctx, st)
    root = ctx["root"]
    seat = bool(st.get("seat"))
    for o in ctx["cabin"]:
        o.hide_render = not seat
    for o in ctx["driver_glass"]:
        o.hide_render = seat                                         # his window down
    for md in ctx["opening"]:
        md.show_render = seat
    drv = ctx["driver"]
    c.show(drv["parts"] + ctx["belt"], seat)
    fl = ctx["fill"]
    fl.hide_render = not seat
    o = root.matrix_world.translation
    if seat:
        up = 0.0
        if st.get("thumb"):
            up = min(1.0, max(0.0, (st["film_t"] - tl.word_at(5, "i'm") + 0.3) / 0.35))
        dummy.pose(drv, lean=0.05, seated=True, thumbs_up=up, head_nod=0.0)
        info.update({"driver": "seated", "belt": "on", "window": "down", "thumbs_up": round(up, 3)})
        fl.location = Vector(o) + Vector((-0.75, ctx["y_seat"] + 0.35, 1.2))      # outside his open window, lighting his face
        fl.rotation_euler = Vector((1.0, -0.4, -0.35)).to_track_quat("-Z", "Y").to_euler()
    if st.get("follow"):                                            # the camera keeps pace with the car (given from its origin)
        cm = dict(st["cam"])
        y = root.matrix_world.translation.y
        cm["loc"] = (cm["loc"][0], cm["loc"][1] + y, cm["loc"][2])
        cm["target"] = (cm["target"][0], cm["target"][1] + y, cm["target"][2])
        c.apply_cam(ctx["cam"], cm, clip=(0.05, 3000.0), shake=None)
        bpy.context.view_layer.update()
        from benchmarks import hook_gate
        info["moose_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], ctx["moose"]["ob"].matrix_world, *rm.MOOSE_BOX)
    if st.get("car_cam"):
        cm = dict(st["cam"])
        off = Vector(o) + Vector((0.0, ctx["y_seat"], 0.0))
        cm["loc"] = tuple(Vector(cm["loc"]) + off)
        cm["target"] = tuple(Vector(cm["target"]) + off)
        c.apply_cam(ctx["cam"], cm, clip=(0.05, 3000.0), shake=None)
        bpy.context.view_layer.update()
        from benchmarks import hook_gate
        geom = ctx["geom"]
        lo, hi = (-ctx["hw"], -geom["tail"], 0.0), (ctx["hw"], geom["nose"], geom["roof"])
        info["car_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], root.matrix_world, lo, hi)
    info["subject_box"] = info["car_box"] if seat else info["moose_box"]
    info["u"] = round(st["u"], 5)
    return info


def main():
    a = rm.arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.moose, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(rm.FRAME[0] * a.res_scale), round(rm.FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        if not st.get("film"):
            raise SystemExit(f"frame {f} is in the frozen opening: render_moose_3d.py draws it")
        info = place(ctx, st)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("MOOSE_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"moose-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(),
                                                                              "frames": out}, indent=1))


if __name__ == "__main__":
    main()
