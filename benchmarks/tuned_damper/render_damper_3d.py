"""EP.39 skyscraper tuned mass damper: 100 % 3D renderer (Blender, Cycles CPU). A typhoon at night: house exposure and AgX Punchy,
a dim storm sky, the city's and the tower's lit windows, lightning. For now the opening (EP.38's teaser); the rest of the film is
added later without changing the opening's code path. Everything that moves comes from damper_motion: the tower's sway and the
ball's swing. No text anywhere."""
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
from benchmarks import hook_gate  # noqa: E402
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.tuned_damper import damper_motion as m  # noqa: E402
from benchmarks.tuned_damper import damper_parts as dp  # noqa: E402
from benchmarks.tuned_damper import damper_timeline as tl  # noqa: E402

FRAME = (1080, 1920)


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def area(name, loc, target, size, energy, colour):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.size = size
    ob.data.energy = energy
    ob.data.color = colour
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def main():
    args = arguments()
    args.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 16
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.15
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.05, 0.07, 0.10, 1)
    bg.inputs["Strength"].default_value = 1.0
    bpy.ops.object.light_add(type="SUN")
    moon = bpy.context.object
    moon.data.energy, moon.data.angle = 0.6, 0.2
    moon.data.color = (0.6, 0.7, 0.9)
    moon.rotation_euler = (0.7, 0.3, 0.8)

    mt = dp.mats()
    dp.city(mt)
    tw = dp.tower(mt)
    dm = dp.damper(mt)
    for ob in dm["static"] + dm["frame"] + [dm["ball"], dm["bumper"]["root"]] + dm["cables"] + \
            [d["body"] for d in dm["dampers"]] + [d["rod"] for d in dm["dampers"]]:
        ob.parent = tw["root"]
    clouds = dp.clouds(mt)
    rain = dp.rain(mt)
    bolt = dp.bolt(mt)
    flash = area("Lightning flash", (-220.0, 60.0, 600.0), (0.0, 0.0, 400.0), 80.0, 0.0, (0.8, 0.88, 1.0))
    deck_key = area("Deck key", (8.0, -10.0, dp.DECK_Z + 14.0), (0.0, 0.0, dp.BALL_Z), 8.0, 9000.0, (1.0, 0.86, 0.66))
    deck_key.parent = tw["root"]
    deck_fill = area("Deck fill", (-12.0, 6.0, dp.DECK_Z + 6.0), (0.0, 0.0, dp.BALL_Z), 6.0, 2500.0, (0.6, 0.75, 1.0))
    deck_fill.parent = tw["root"]
    crown = area("Crown wash", (40.0, -60.0, 430.0), (0.0, 0.0, 470.0), 20.0, 1.2e6, (0.9, 0.95, 1.0))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam

    def place(sh):
        t = sh["t"]
        st = m.state(t)
        tw["root"].location = (st["tower"], 0.0, 0.0)          # the top floors' sway (the base barely moves; shown rigid)
        rel = st["ball_rel"]
        th = math.asin(max(-0.3, min(0.3, rel / m.CABLE_L)))
        dm["ball"].location = (rel, 0.0, dp.BALL_Z + m.CABLE_L * (1 - math.cos(th)))
        hitch = Vector((rel, 0.0, dp.BALL_Z + m.CABLE_L * (1 - math.cos(th)) + m.BALL_R + 0.4))
        for c in dm["cables"]:
            top = Vector((1.2 * math.cos(c["a"]), 1.2 * math.sin(c["a"]), dp.FRAME_Z))
            bot = hitch + Vector((0.35 * math.cos(c["a"]), 0.35 * math.sin(c["a"]), 0.0))
            d = top - bot
            c.location = (top + bot) / 2
            c.scale = (1.0, 1.0, d.length)
            c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        ring = Vector((rel, 0.0, dp.BALL_Z - m.BALL_R + 0.2))
        for d in dm["dampers"]:
            foot = Vector((4.6 * math.cos(d["a"]), 4.6 * math.sin(d["a"]), dp.DECK_Z + 0.6))
            top = ring + Vector((1.5 * math.cos(d["a"]), 1.5 * math.sin(d["a"]), 0.0))
            v = top - foot
            q = v.to_track_quat("Z", "Y").to_euler()
            n = v.normalized()
            d["body"].location = foot + n * 1.1
            d["body"].rotation_euler = q
            d["rod"].location = top - n * 0.8
            d["rod"].rotation_euler = q
        lean = 0.04 * math.sin(2 * math.pi * t / m.T_B)
        dummy.pose(dm["bumper"], seated=False, lean=lean, thumbs_up=0.0)
        for c in clouds:
            x, y, z = c["at"]
            c.location = (x + c["v"] * sh["film_t"] * 4.0, y, z)
            c.scale = (c["r"], c["r"] * 0.8, c["r"] * 0.35)
        on = bool(sh.get("lightning"))
        flash.data.energy = 4.0e8 if on else 0.0
        bolt.location = (-160.0, 220.0, 640.0) if on else (0.0, 0.0, -5000.0)
        return st

    def place_rain(loc, fwd):
        for k, r in enumerate(rain):
            u = r["u"]
            ctr = loc + fwd * (3.0 + 30.0 * u[0])
            r.location = (ctr.x + (u[1] - 0.5) * 30.0, ctr.y + (u[2] - 0.5) * 30.0, ctr.z + ((u[1] * 7.3 + u[2] * 3.1) % 1.0 - 0.5) * 30.0)
            r.rotation_euler = (0.25, 0.0, 0.0)

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        st = place(sh)
        c = sh["cam"]
        loc, tgt = Vector(c["loc"]), Vector(c["target"])
        if c["rel"] == "tower":
            loc.x += st["tower"]
            tgt.x += st["tower"]
        shake = 0.0 if c["rel"] == "tower" else 0.35 * math.sin(23.0 * sh["film_t"]) * math.sin(7.0 * sh["film_t"])
        loc.z += shake
        dd = cam.data
        dd.sensor_fit, dd.sensor_width, dd.lens, dd.clip_start, dd.clip_end = "HORIZONTAL", 36.0, c["lens"], 0.05, 9000.0
        dd.dof.use_dof = False
        base.set_camera(cam, loc, tgt)
        if c["rel"] == "tower":                                    # no rain indoors
            for r in rain:
                r.location = (0.0, 0.0, -5000.0)
        else:
            place_rain(loc, (tgt - loc).normalized())
        bpy.context.view_layer.update()
        if sh["variant"] == "storm":
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), (-27.0 + st["tower"], -27.0, 420.0), (27.0 + st["tower"], 27.0, 500.0))
        else:
            box = hook_gate.project_box(scene, cam, dm["ball"].matrix_world, (-m.BALL_R, -m.BALL_R, -m.BALL_R - 1.0), (m.BALL_R, m.BALL_R, m.BALL_R + 0.6))
        info = {"variant": sh["variant"], "t": round(sh["t"], 6), "tower": round(st["tower"], 5), "ball_rel": round(st["ball_rel"], 5),
                "lightning": bool(sh.get("lightning")), "subject_box": box}
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return info

    segs = tl.segments()
    a0, b0 = (int(v) for v in args.frames.split("-"))
    frames = [int(v) for v in args.list.split(",")] if args.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        sh = tl.frame_state(f, segs)
        part = render(sh, args.out / f"frame_{f:05d}.png")
        info = {"frame": f, "segment": sh["segment"], "split": False, "parts": [part], "render_seconds": round(time.time() - t0, 1)}
        out.append(info)
        print("DAMPER_FRAME " + json.dumps(info), flush=True)
    (args.out / f"damper-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                             "frames": out}, indent=1))


if __name__ == "__main__":
    main()
