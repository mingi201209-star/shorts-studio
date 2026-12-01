"""EP.41 lightning strike: 100 % 3D renderer (Blender, Cycles CPU). Night in a storm: house exposure and AgX Punchy, a dark blue
sky between cloud decks, rain streaking past, the bolt's flash lighting everything. The airliner is EP.40's. For now the opening
(EP.40's teaser); the rest of the film is added later without changing what the opening's frames see. Everything that moves comes
from lightning_motion: the strokes' flicker, the attachment's glow, the sparks; the clouds and rain stream past at cruise speed.
No text anywhere."""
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
from benchmarks.bird_strike import bird_motion as bm  # noqa: E402
from benchmarks.bird_strike import bird_parts as bp  # noqa: E402
from benchmarks.plane_lightning import lightning_motion as m  # noqa: E402
from benchmarks.plane_lightning import lightning_parts as lp  # noqa: E402
from benchmarks.plane_lightning import lightning_timeline as tl  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402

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


def main():
    args = arguments()
    args.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.15
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.06, 0.08, 0.13, 1)
    bpy.ops.object.light_add(type="SUN")
    moon = bpy.context.object
    moon.data.energy, moon.data.angle, moon.data.color = 1.6, 0.3, (0.6, 0.7, 0.95)
    moon.rotation_euler = (0.6, 0.2, 2.6)

    mt = bp.mats()
    plane = bp.airliner(mt)
    left = bp.engine(mt)
    right = bp.engine(mt, at=(-bm.ENGINE[0], bm.ENGINE[1], bm.ENGINE[2]), name="Right engine", detailed=False)
    for e in (left, right):                                       # cruise: a dim glow in the cabin windows and the strobes
        pass
    bpy.ops.object.light_add(type="AREA", location=(-20.0, -10.0, 45.0))
    fill = bpy.context.object                                         # the storm's dim glow on the plane's top
    fill.name = "Storm fill"
    fill.data.size, fill.data.energy, fill.data.color = 60.0, 6.0e4, (0.55, 0.65, 0.9)
    fill.rotation_euler = (Vector((0.0, -10.0, 0.0)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    sky = lp.storm()
    bolt = lp.bolt()
    bpy.ops.object.light_add(type="AREA", location=(-30.0, 60.0, 120.0))
    flash = bpy.context.object
    flash.name = "Flash"
    flash.data.size, flash.data.energy, flash.data.color = 60.0, 0.0, (0.8, 0.88, 1.0)
    flash.rotation_euler = (Vector((0.0, 0.0, 0.0)) - flash.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.light_add(type="POINT", location=m.NOSE)
    nose_light = bpy.context.object
    nose_light.name = "Attachment light"
    nose_light.data.shadow_soft_size = 0.2
    bpy.ops.object.light_add(type="POINT", location=m.TAIL)
    tail_light = bpy.context.object
    tail_light.name = "Exit light"
    cabin = bp.emissive("Cabin glow", (1.0, 0.85, 0.6), 1.2)
    for ob in plane["parts"]:
        if ob.name.startswith("Cabin window"):
            ob.data.materials[0] = cabin
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam

    def place(sh):
        t = sh["t"]
        g = m.glow(t)
        on = m.attached(t)
        bolt["material"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 25.0 * g if on else 0.0
        for ob in bolt["channel"] + [bolt["spot"], bolt["exit"]]:
            ob.hide_render = not on
        flash.data.energy = 2.5e6 * g if on else 0.0
        nose_light.data.energy = tail_light.data.energy = 300.0 * g if on else 0.0
        for k, s in enumerate(bolt["sparks"]):
            age = t - (k % 4) * 0.08
            s.hide_render = not (0.0 <= age <= 0.25 and on)
            s.location = Vector(m.NOSE) + Vector(s["dir"]) * s["speed"] * max(0.0, age) * 0.4
        a = bm.fan_angle(t) * 0.3
        left["fan"].rotation_euler = (0.0, a, 0.0)
        right["fan"].rotation_euler = (0.0, a + 0.3, 0.0)
        y = -m.V_AIR * (sh["film_t"] if not sh.get("slow") else t)    # the clouds stream past at cruise speed
        sky["root"].location = (0.0, (y % 5000.0) - 2500.0, 0.0)
        return {"glow": round(g, 4), "current_ka": round(m.current_ka(t), 3), "attached": on}

    def place_rain(loc, fwd, film_t):
        for k, r in enumerate(sky["rain"]):
            r.hide_render = k >= 220
            u = r["u"]
            ctr = loc + fwd * (4.0 + 26.0 * u[0])
            dy = (u[1] * 31.7 - film_t * 9.0) % 1.0
            r.location = (ctr.x + (u[1] - 0.5) * 24.0, ctr.y + (dy - 0.5) * 40.0, ctr.z + (u[2] - 0.5) * 24.0)
            r.rotation_euler = (0.08, 0.0, 0.0)

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        info = place(sh)
        c = sh["cam"]
        dd = cam.data
        dd.sensor_fit, dd.sensor_width, dd.lens, dd.clip_start, dd.clip_end = "HORIZONTAL", 36.0, c["lens"], 0.05, 20000.0
        dd.dof.use_dof = False
        loc, tgt = Vector(c["loc"]), Vector(c["target"])
        base.set_camera(cam, loc, tgt)
        place_rain(loc, (tgt - loc).normalized(), sh["film_t"])
        bpy.context.view_layer.update()
        if sh["segment"] == "A1-storm":                               # the subject: the plane
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), (-12.0, -38.0, -3.0), (12.0, 22.0, 5.0))
        else:
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), (-1.6, 17.0, -0.4), (1.6, 22.2, 2.8))
        info.update({"variant": sh["variant"], "t": round(sh["t"], 6), "subject_box": box})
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
        print("LIGHTNING_FRAME " + json.dumps(info), flush=True)
    (args.out / f"lightning-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                                "frames": out}, indent=1))


if __name__ == "__main__":
    main()
