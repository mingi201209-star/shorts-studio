"""EP.52 the 1997 moose test: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The pinned CC0 sedan reshaped into a tall,
narrow small car (its body 25% taller, 5% narrower, 8% shorter on the same wheels), on EP.49's country highway under the afternoon sky;
the scanned moose (moose_scan.py, CC BY) standing across the right lane; orange cones marking the test's lanes. Every state from the
model (elk_motion.py) at the frame's time: the car's path and heading, the steering, the body's swing on its springs, the inside wheels
lifting and the car tipping over its outside wheels onto its side; for the fixed car the outside front brake glowing while the computer
brakes it. Extras for single shots: the body see-through, the stability computer (a small glowing box) with glowing lines to the four
brakes, each lighting in turn, and a row of the same car for the recall.

No text in the scene. Each frame's record carries the projected points the assembly draws its glowing force lines from (the centre of
mass, the point on the road where the turn's push and the weight together meet it, the two wheel tracks) in 1080x1920 pixels.

  blender -b -P benchmarks/elk_test/render_elk_film.py -- --source CAR.blend --moose MOOSE.glb --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N]"""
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
from benchmarks.elk_test import elk_motion as m
from benchmarks.elk_test import elk_timeline as tl
from benchmarks.lf02_moon import common as c
from benchmarks.moose import moose_motion as mm
from benchmarks.moose import moose_scan as ms
from benchmarks.moose import render_moose_3d as rm
from benchmarks.rollover import render_rollover_3d as rr

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
PAINT = {"1997": (0.55, 0.56, 0.57, 1), "fixed": (0.02, 0.07, 0.3, 1)}
GHOST = {"blue": 0.2, "black": 0.3, "glass": 0.12}
SHAPE_XY = (0.95, 0.92)                   # the body narrowed and shortened (its height: elk_timeline.SHAPE)
ROW_X = (-4.8, -2.4, 2.4)                 # the recall row: copies beside the car, at y = ROW_Y
ROW_Y = 120.0
ESP_GREEN = (0.2, 1.0, 0.45)


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--moose", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_elk_film.py", "elk_motion.py", "elk_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("rollover/render_rollover_3d.py", "rollover/rural.py", "reentry_shield/film_dress.py", "moose/moose_scan.py",
              "moose/render_moose_3d.py", "moose/moose_motion.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


def glow_mat(name, colour, strength):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Emission Color"].default_value = (*colour, 1)
    b.inputs["Emission Strength"].default_value = strength
    return mt


def cones():
    """The test's lanes in orange cones (model frame + XM): the entry lane, the other lane past the moose, the exit lane further on."""
    orange = c.mat("Cone orange", (0.9, 0.22, 0.02), 0.55)
    white = c.mat("Cone band", (0.9, 0.9, 0.88), 0.4)
    base = c.mat("Cone base", (0.03, 0.03, 0.03), 0.8)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.15, radius2=0.025, depth=0.5, location=(0, 0, 0.27))
    cone = bpy.context.object
    cone.data.materials.append(orange)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.1, depth=0.07, location=(0, 0, 0.34))
    band = bpy.context.object
    band.data.materials.append(white)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.015))
    foot = bpy.context.object
    foot.scale = (0.36, 0.36, 0.03)
    foot.data.materials.append(base)
    spots = [(sx, y) for y in (-30.0, -26.5, -23.0, -19.5, -16.0) for sx in (-1.15, 1.15)]
    spots += [(sx, y) for y in (-3.0, -1.0, 1.0) for sx in (-4.6,)]
    spots += [(sx, y) for y in (28.0, 31.5, 35.0, 38.5) for sx in (-1.15, 1.15)]
    out = []
    for i, (x, y) in enumerate(spots):
        for proto in (cone, band, foot):
            o = proto.copy()
            bpy.context.collection.objects.link(o)
            o.location = (tl.XM + x, y, proto.location.z)
            out.append(o)
    for proto in (cone, band, foot):
        bpy.data.objects.remove(proto, do_unlink=True)
    return out


def reshape(ctx):
    """The CC0 sedan's body (not its wheels) scaled about the road under the car's reference point: taller, a little narrower and
    shorter; the wheels moved with the arches."""
    body = ctx["body"]
    car = next(o for o in body.children if o.name.startswith("CC0 detailed sedan"))
    shape = bpy.data.objects.new("Body shape", None)
    bpy.context.collection.objects.link(shape)
    shape.parent = body
    shape.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    mw = car.matrix_world.copy()
    car.parent = shape
    car.matrix_world = mw
    for w in ctx["wheels"].values():
        w["base"] = Vector((w["base"].x, w["base"].y * SHAPE_XY[1], w["base"].z))
        w["node"].location = w["base"]
    ctx["shape"] = shape
    set_shape(ctx, tl.SHAPE["1997"])


def set_shape(ctx, z: float):
    ctx["shape"].scale = (SHAPE_XY[0], SHAPE_XY[1], z)


def esp_parts(root):
    """The stability computer: a small glowing box low in the engine bay, and a glowing line from it to each brake (shown see-through
    only)."""
    mt = glow_mat("ESP glow", ESP_GREEN, 6.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    box = bpy.context.object
    box.name = "ESP unit"
    box.scale = (0.22, 0.16, 0.12)
    box.data.materials.append(mt)
    unit = Vector((0.32, 1.25, 0.62))
    box.parent = root
    box.matrix_parent_inverse = Matrix.Identity(4)
    box.location = unit
    return {"box": box, "unit": unit, "mat": mt, "lines": {}}


def esp_lines(ctx):
    root, esp = ctx["root"], ctx["esp"]
    for key, w in ctx["wheels"].items():
        a, b = esp["unit"], Vector((w["base"].x * 0.85, w["base"].y, w["base"].z))
        mid, d = (a + b) / 2, b - a
        mt = glow_mat(f"ESP line {key}", ESP_GREEN, 3.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.012, depth=d.length)
        ln = bpy.context.object
        ln.name = f"ESP line {key}"
        ln.data.materials.append(mt)
        ln.parent = root
        ln.matrix_parent_inverse = Matrix.Identity(4)
        ln.matrix_basis = Matrix.Translation(mid) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        esp["lines"][key] = {"ob": ln, "mat": mt}


def brakes(ctx):
    """Each wheel's brake parts get their own copy of their material with an emission set per frame (the brake glowing while it
    is applied)."""
    out = {}
    for key, w in ctx["wheels"].items():
        parts = [o for o in w["node"].children_recursive if o.type == "MESH" and "brake" in o.name.lower()]
        nodes = []
        for o in parts:
            for slot in o.material_slots:
                if slot.material is None:
                    continue
                mt = slot.material.copy()
                slot.material = mt
                b = mt.node_tree.nodes.get("Principled BSDF")
                if b is not None:
                    b.inputs["Emission Color"].default_value = (1.0, 0.25, 0.03, 1)
                    nodes.append(b)
        out[key] = nodes
    return out


def recall_row(ctx):
    """Three more of the same car beside it (linked copies of the whole car), shown for the recall only."""
    root = ctx["root"]
    base = [root] + list(root.children_recursive)
    bpy.ops.object.select_all(action="DESELECT")
    rows = []
    for k, x in enumerate(ROW_X):
        for o in base:
            o.hide_set(False)
            o.select_set(True)
        bpy.context.view_layer.objects.active = root
        bpy.ops.object.duplicate(linked=True)
        new = list(bpy.context.selected_objects)
        top = next(o for o in new if o.parent is None or o.parent not in new)
        top.matrix_world = Matrix.Translation((tl.XM + x, ROW_Y, 0.0))
        rows.append({"root": top, "objs": new})
        bpy.ops.object.select_all(action="DESELECT")
    for r in rows:
        r["meshes"] = [o for o in r["objs"] if o.type == "MESH"]
        c.show(r["meshes"], False)
    return rows


def build(source: Path, moose_glb: Path, samples: int):
    ctx = rr.build(source, samples)
    ctx["dirt"].outputs[0].default_value = 0.0
    for o in [ctx["dust"]] + [b["ob"] for b in ctx["bits"]] + list(ctx["gouges"]) + list(ctx["marks"]):
        o.hide_render = True
    root = ctx["root"]
    root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    ctx["paint"] = [nd for nd in bpy.data.materials["blue"].node_tree.nodes if nd.type == "MIX"]
    ctx["ghost_mats"] = {}
    for name in GHOST:
        mt = bpy.data.materials.get(name)
        if mt is not None and mt.node_tree.nodes.get("Principled BSDF") is not None:
            ctx["ghost_mats"][name] = mt.node_tree.nodes.get("Principled BSDF")
    g = bpy.data.objects.get("Grass blades")                    # a mown verge: no tall blades hiding the wheels
    if g is not None:
        g.hide_render = True
    reshape(ctx)
    mo = ms.load(moose_glb)
    ctx["moose"] = mo
    ctx["standing"] = mo["rig"].standing()
    mo["ob"].matrix_world = rm.moose_matrix(mm.state(0.0))
    ctx["cones"] = cones()
    ctx["esp"] = esp_parts(root)
    esp_lines(ctx)
    ctx["brakes"] = brakes(ctx)
    ctx["row"] = recall_row(ctx)
    ctx["radius"] = ctx["geom"]["tyre_radius"]
    ctx["half_track"] = abs(next(iter(ctx["wheels"].values()))["base"].x)
    return ctx


def car_matrix(ctx, s: dict, shape_z: float) -> tuple[Matrix, float]:
    """Place and heading from the model, then the tip about the outside wheels' line, lifted so no corner of the body goes below the
    road (on its side the body is wider than the wheels)."""
    th = s["theta"]
    side = 1.0 if th > 0 else -1.0
    piv = Vector((side * ctx["half_track"], 0.0, 0.0))
    tip = Matrix.Translation(piv) @ Matrix.Rotation(th, 4, "Y") @ Matrix.Translation(-piv)
    hw = ctx["hw"] * SHAPE_XY[0]
    lift = 0.0
    if th != 0.0:
        for x in (-hw, hw):
            for z in (0.3 * shape_z, ctx["geom"]["roof"] * shape_z):
                p = tip @ Vector((x, 0.0, z))
                lift = max(lift, -p.z)
    mw = (Matrix.Translation((tl.XM + s["x"], s["y"], lift)) @ Matrix.Rotation(s["psi"], 4, "Z") @ tip)
    return mw, lift


def px(ctx, p: Vector) -> list[float] | None:
    uv = world_to_camera_view(ctx["sc"], ctx["cam"], p)
    if uv.z <= 0:
        return None
    return [round(uv.x * FRAME[0], 1), round((1.0 - uv.y) * FRAME[1], 1)]


def place(ctx, st) -> dict:
    car = st["car"]
    t = st["t"]
    s = m.state(car, t)
    for nd in ctx["paint"]:
        nd.inputs[6].default_value = PAINT[car]
    set_shape(ctx, st["shape"])
    for name, bsdf in ctx["ghost_mats"].items():
        bsdf.inputs["Alpha"].default_value = 1.0 - (1.0 - GHOST[name]) * st["ghost"]
    root, body = ctx["root"], ctx["body"]
    row = st["row"]
    if row:
        mw, lift = Matrix.Translation((tl.XM, ROW_Y, 0.0)), 0.0
        s = dict(s, theta=0.0, phi=0.0, delta=0.0, dist=0.0, esp_n=0.0, on_side=False)
    else:
        mw, lift = car_matrix(ctx, s, st["shape"])
    root.matrix_world = mw
    body.rotation_euler = (0.0, s["phi"], 0.0)
    spin = -s["dist"] / ctx["radius"]
    for key, w in ctx["wheels"].items():
        steer = s["delta"] if key.startswith("front") else 0.0
        w["node"].rotation_euler = (spin, 0.0, steer)
    for r in ctx["row"]:
        c.show(r["meshes"], row)
    # the outside front brake glowing while the computer brakes it (turning right: the left one, and the other way)
    glow = {k: 0.0 for k in ctx["brakes"]}
    if s["esp_n"] > 1.0:
        out_key = "front_left" if s["r"] < 0 else "front_right"
        glow[out_key] = 2.0 + 28.0 * min(1.0, s["esp_n"] / m.ESP_MAX)
    esp_on = st["esp"]
    lit = None
    if esp_on:                                   # the computer's lines light one brake at a time, in turn
        order = ["front_left", "front_right", "rear_right", "rear_left"]
        lit = order[min(3, int(st["u"] * 4.0))]
        glow[lit] = 18.0
    for k, nodes in ctx["brakes"].items():
        for b in nodes:
            b.inputs["Emission Strength"].default_value = glow[k]
    c.show([ctx["esp"]["box"]], esp_on)
    for k, ln in ctx["esp"]["lines"].items():
        c.show([ln["ob"]], esp_on)
        ln["mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 9.0 if k == lit else 1.5
    shake = c.jitter(st["film_t"], 0.01 if (s["on_side"] and s["speed"] > 2.0) else 0.0)
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.05, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    # the overlay's points: the centre of mass in the swinging body, the road point under it, where the push line meets the road
    # (in the car's frame at the centre of mass's height and place), the two wheel tracks
    h = m.CARS[car]["h"]
    if st["shape"] != tl.SHAPE[car]:                      # (lowering on screen: the centre of mass comes down with the body)
        h = m.CARS["1997"]["h"] + (m.CARS["fixed"]["h"] - m.CARS["1997"]["h"]) * (tl.SHAPE["1997"] - st["shape"]) / (
            tl.SHAPE["1997"] - tl.SHAPE["fixed"])
    bw = root.matrix_world @ Matrix.Rotation(s["phi"], 4, "Y")
    cg = bw @ Vector((0.0, 0.0, h))
    rx = s["res_x"] if not row else 0.0
    hit = root.matrix_world @ Vector((rx, 0.0, 0.0)) if not row else None
    ht = ctx["half_track"]
    geom = ctx["geom"]
    lo = (-ctx["hw"] * SHAPE_XY[0], -geom["tail"] * SHAPE_XY[1], 0.0)
    hi = (ctx["hw"] * SHAPE_XY[0], geom["nose"] * SHAPE_XY[1], geom["roof"] * st["shape"])
    info = {"t": round(t, 6), "car": car, "u": st["u"], "x": round(s["x"], 4), "y": round(s["y"], 4),
            "heading_deg": round(math.degrees(s["psi"]), 3), "speed_mph": round(s["speed"] / m.MPH, 2), "ay_g": round(s["ay_g"], 4),
            "roll_deg": round(math.degrees(s["phi"]), 3), "tip_deg": round(math.degrees(s["theta"]), 3), "on_side": s["on_side"],
            "inside_wheels_up": s["theta"] != 0.0 and not row, "esp_n": round(s["esp_n"], 1), "lift_m": round(lift, 4),
            "shape_z": round(st["shape"], 4), "ghost": st["ghost"], "esp_shown": esp_on, "esp_lit": lit, "row": row,
            "brake_glow": {k: v for k, v in glow.items() if v > 0}, "overlay": st["overlay"], "card": st["card"],
            "points": {"cg": px(ctx, cg), "cg_ground": px(ctx, Vector((cg.x, cg.y, 0.0))),
                       "push_hit": px(ctx, hit) if hit is not None else None,
                       "track_left": px(ctx, root.matrix_world @ Vector((-ht, 0.0, 0.0))),
                       "track_right": px(ctx, root.matrix_world @ Vector((ht, 0.0, 0.0))),
                       "roof_left": px(ctx, root.matrix_world @ Vector((-ht, 0.0, geom["roof"] * st["shape"]))),
                       "outward": px(ctx, cg + root.matrix_world.to_3x3() @ Vector((math.copysign(0.9 * min(1.2, abs(s["ay_g"])),
                                                                                                 s["ay_g"]), 0.0, 0.0)))},
            "push_past_wheels": (not row) and (abs(rx) >= m.TRACK / 2 - 1e-6 or s["theta"] != 0.0),
            "half_track_m": round(ht, 4)}
    info["car_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], root.matrix_world, lo, hi)
    info["subject_box"] = info["car_box"]
    info["moose_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], ctx["moose"]["ob"].matrix_world, *rm.MOOSE_BOX)
    return info


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.moose, a.samples)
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
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("ELK_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"elk-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(),
                                                                            "standing": ctx["standing"], "frames": out}, indent=1))


if __name__ == "__main__":
    main()
