"""EP.51 film after the frozen opening: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The same field, sedan and tree as the
opening (render_overlap_3d.build), every state from the model at the frame's time. This film's additions: the crash test's rigid
barrier (steel, its inner edge rounded like a pole or a tree, the test's black-and-yellow edge markings) on a concrete test pad, shown in
place of the tree for line 3; the driver's door cut away (as EP.50's) to see Bumper in his seat behind his airbag, his thumb up. No text
anywhere.

  blender -b -P benchmarks/small_overlap/render_overlap_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N]"""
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
from benchmarks import hook_gate  # noqa: E402
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress as fd  # noqa: E402
from benchmarks.rollover.render_rollover_film import SEAT_X  # noqa: E402
from benchmarks.security_bollard import film_parts as fp  # noqa: E402
from benchmarks.small_overlap import overlap_v2_timeline as tl  # noqa: E402
from benchmarks.small_overlap import overlap_motion as m  # noqa: E402
from benchmarks.small_overlap import render_overlap_3d as ro  # noqa: E402

HERE = Path(__file__).resolve().parent


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_overlap_film.py", "render_overlap_3d.py", "overlap_motion.py", "overlap_timeline.py", "overlap_v2_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("rollover/render_rollover_3d.py", "rollover/render_rollover_film.py", "rollover/rural.py", "reentry_shield/film_dress.py",
              "side_pole/render_pole_film.py", "security_bollard/film_parts.py", "identity/dummy.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


def _box(name, lo, hi, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    o = bpy.context.object
    o.name = name
    o.location = tuple((a + b) / 2 for a, b in zip(lo, hi))
    o.scale = tuple(b - a for a, b in zip(lo, hi))
    o.data.materials.append(mat)
    bev = o.modifiers.new("Edges", "BEVEL")
    bev.width, bev.segments = 0.01, 2
    return o


def barrier():
    """The small-overlap test's rigid barrier: a steel-faced block 1.5 m tall whose inner edge is rounded (150 mm radius, about the
    trunk's) at the model's trunk position, reaching outward (-x) past the car's left side; black-and-yellow edge markings; and the
    concrete test pad the car runs on."""
    X, Y, R = tl.OX + m.XT, tl.OY + m.YT, m.R_TREE
    steel = fd._bump_mat("Barrier steel face", (0.32, 0.33, 0.34), 0.45, 40.0, 0.15)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8
    stripe = bpy.data.materials.new("Barrier edge markings")
    stripe.use_nodes = True
    nt = stripe.node_tree
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 3.0
    wave.wave_profile = "SAW"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (0.9, 0.62, 0.02, 1)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = (0.02, 0.02, 0.02, 1)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5
    pad = fd._bump_mat("Test pad concrete", (0.27, 0.265, 0.25), 0.9, 25.0, 0.2)
    H = 1.5
    P = [_box("Barrier block", (X - 2.2, Y, 0.0), (X + R, Y + 1.4, H), steel),
         _box("Barrier face", (X - 2.2, Y - R, 0.0), (X, Y, H), steel)]
    bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=H, vertices=48, location=(X, Y, H / 2))
    edge = bpy.context.object
    edge.name = "Barrier rounded edge"
    edge.data.materials.append(stripe)
    bpy.ops.object.shade_smooth()
    P.append(edge)
    P.append(_box("Barrier top cap", (X - 2.2, Y - R, H), (X + R, Y + 1.4, H + 0.04), stripe))
    W = [_box("Wide barrier block", (X - 2.2, Y - R, 0.0), (X + 2.4, Y + 1.4, H), steel),        # the older test: across the whole front
         _box("Wide barrier top cap", (X - 2.2, Y - R, H), (X + 2.4, Y + 1.4, H + 0.04), stripe)]
    pad = [_box("Test pad", (X - 9.0, Y - 30.0, -0.02), (X + 9.0, Y + 12.0, 0.012), pad)]
    for o in P + W + pad:
        o.hide_render = True
    return {"corner": P, "wide": W, "pad": pad}


def build(source: Path, samples: int):
    ctx = ro.build(source, samples)
    root = ctx["root"]
    ctx["barrier"] = barrier()
    bag = fp.airbag()
    bag.parent = root
    bag.matrix_parent_inverse = Matrix.Identity(4)
    ctx["airbag"] = bag
    glass = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Front side glass")]
    root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    ctx["driver_glass"] = [o for o in glass if sum((o.matrix_world @ Vector(v)).x for v in o.bound_box) < 0]
    y_seat = ctx["y_seat"]
    bpy.ops.mesh.primitive_cube_add(size=1.0)                 # the driver's door cut away from mid-door up (EP.50's cutaway)
    box = bpy.context.object
    box.name = "Driver window opening"
    box.parent = root
    box.matrix_parent_inverse = Matrix.Identity(4)
    box.location, box.scale = (-0.5, y_seat + 0.05, 0.9), (1.4, 1.1, 0.56)
    box.hide_render = True
    box.display_type = "WIRE"
    ctx["opening"] = []
    for name in ("Cab and roof", "Coachwork lower body"):
        md = bpy.data.objects[name].modifiers.new("Driver cutaway", "BOOLEAN")
        md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", box
        md.show_render = md.show_viewport = False
        ctx["opening"].append(md)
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
    t = st["t"]
    seat = bool(st.get("seat"))
    ghost_seat = seat and float(st.get("ghost", 0.0)) > 0.5         # seen through the see-through body: no cutaway
    info = ro.place(ctx, {**st, "t": max(0.0, t), "seat": ghost_seat})
    root = ctx["root"]
    if t < 0.0:                                                     # still driving at the barrier: back along its line
        root.matrix_world = Matrix.Translation((0.0, t * m.V0, 0.0)) @ root.matrix_world
        info["car_xy"] = (info["car_xy"][0], round(info["car_xy"][1] + t * m.V0, 4))
        info["t"] = round(t, 6)
    mode = st.get("barrier")
    mode = "corner" if mode is True else mode
    on_b = bool(mode)
    for k, objs in ctx["barrier"].items():
        for o in objs:
            o.hide_render = not (on_b and (k == "pad" or k == mode))
    for o in ctx["tree"]:
        o.hide_render = on_b
    if ghost_seat:
        seat = False                                                  # (ro.place drew the cabin and the dummy)
    for o in ctx["cabin"]:
        o.hide_render = not (seat or ghost_seat)
    for o in ctx["driver_glass"]:
        o.hide_render = seat
    for md in ctx["opening"]:
        md.show_render = seat
    drv = ctx["driver"]
    if not ghost_seat:
        c.show(drv["parts"] + ctx["belt"], seat)
    else:
        info.update({"driver": "seated", "see_through": True})
    bag = ctx["airbag"]
    bag.hide_render = not (seat and st.get("airbag"))
    fl = ctx["fill"]
    fl.hide_render = not seat
    mw = root.matrix_world
    if seat:
        up = 0.0
        if st.get("thumb"):
            up = min(1.0, max(0.0, (st["film_t"] - tl.word_at(5, "i'm") + 0.3) / 0.35))
        dummy.pose(drv, lean=0.08, seated=True, thumbs_up=up, head_nod=0.0)
        ys = ctx["y_seat"]
        bag.location = (SEAT_X, ys + 0.28, 0.98)                    # out of the wheel, in front of his chest and face
        bag.scale = (0.55, 0.3, 0.5)
        info.update({"driver": "seated", "belt": "on", "airbag": "out" if st.get("airbag") else None, "thumbs_up": round(up, 3)})
        fl.location = mw @ Vector((-0.75, ys + 0.35, 1.2))
        fl.rotation_euler = (mw.to_3x3() @ Vector((1.0, -0.4, -0.35))).to_track_quat("-Z", "Y").to_euler()
    if st.get("car_cam"):
        cm = dict(st["cam"])
        off = Vector((0.0, ctx["y_seat"], 0.0))
        cm["loc"] = tuple(mw @ (Vector(cm["loc"]) + off))
        cm["target"] = tuple(mw @ (Vector(cm["target"]) + off))
        c.apply_cam(ctx["cam"], cm, clip=(0.05, 3000.0), shake=None)
        bpy.context.view_layer.update()
        geom = ctx["geom"]
        lo, hi = (-ctx["hw"], -geom["tail"], 0.0), (ctx["hw"], geom["nose"], geom["roof"])
        info["car_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], mw, lo, hi)
    elif t < 0.0:
        bpy.context.view_layer.update()
        geom = ctx["geom"]
        lo, hi = (-ctx["hw"], -geom["tail"], 0.0), (ctx["hw"], geom["nose"], geom["roof"])
        info["car_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], root.matrix_world, lo, hi)
    info["subject_box"] = info["car_box"]
    info.update({"barrier": mode or False, "tree": not on_b, "u": round(st["u"], 5),
                 "heading_deg": round(math.degrees(math.atan2(-mw[0][1], mw[1][1])), 2)})
    return info


def main():
    a = ro.arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(ro.FRAME[0] * a.res_scale), round(ro.FRAME[1] * a.res_scale)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        if not st.get("film"):
            raise SystemExit(f"frame {f} is in the frozen opening: render_overlap_3d.py draws it")
        info = place(ctx, st)
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("OVERLAP_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"overlap-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(),
                                                                                "frames": out}, indent=1))


if __name__ == "__main__":
    main()
