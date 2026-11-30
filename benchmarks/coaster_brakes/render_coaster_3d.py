"""EP.38 roller coaster magnetic brakes: 100 % 3D renderer (Blender, Cycles CPU), house style from the first frame (sky 0.26, sun
6.5, exposure +0.15, AgX Punchy). For now the opening (EP.37's teaser); the rest of the film is added later without changing the
opening's code path. Everything that moves comes from coaster_motion: the train along the track, its speed, the fins in the
magnets. The park's lamps go out at the timeline's POWER_OFF_T. No text anywhere."""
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
from benchmarks.coaster_brakes import coaster_motion as m  # noqa: E402
from benchmarks.coaster_brakes import coaster_parts as cp  # noqa: E402
from benchmarks.coaster_brakes import coaster_timeline as tl  # noqa: E402
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.road_safety import cinematic  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402

FRAME = (1080, 1920)
SKY = 0.26
SUN = 6.5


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
    scene.cycles.transparent_max_bounces = 16
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.15
    scene.world = bpy.data.worlds.new("World")
    sun_to = cinematic.sun_vector((-0.4, -0.85), 24.0)                 # late-afternoon sun behind the camera's left: the train's face lit
    cinematic.apply_sky(scene, sun_to, strength=SKY, dust=0.7)
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.data.energy, sun.data.angle = SUN, 0.02
    sun.data.color = (1.0, 0.82, 0.62)
    sun.rotation_euler = Vector(cinematic.light_direction(sun_to)).to_track_quat("-Z", "Y").to_euler()

    mt = cp.mats()
    park = cp.park(mt)
    cp.track(mt)
    cp.magnets(mt)
    tr = cp.train(mt)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    lamp_strength = mt["lamp_on"].node_tree.nodes.get("Emission") or None

    def set_lamps(on):
        nt = mt["lamp_on"].node_tree
        for n in nt.nodes:
            if n.type == "EMISSION":
                n.inputs["Strength"].default_value = 30.0 if on else 0.0
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Emission Strength"].default_value = 30.0 if on else 0.0

    def place_train(s_front, t):
        boxes = []
        for k, c in enumerate(tr["cars"]):
            s_mid = s_front - (cp.CAR_LEN / 2 + 0.2) - k * m.CAR_PITCH
            y, z, pitch = m.at_s(s_mid)
            c["root"].location = (0.0, y, z)
            c["root"].rotation_euler = (pitch, 0.0, 0.0)
            boxes.append((y, z))
            for j, d in enumerate(c["riders"]):
                dummy.pose(d, seated=True, lean=-0.15)
                cp.arms_up(d, 1.0, 0.25 * math.sin(7.0 * t + 1.3 * j + k))
        return boxes

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        t = sh["t"]
        st = m.state(t)
        lamps_on = t < tl.POWER_OFF_T
        set_lamps(lamps_on)
        boxes = place_train(st["s"], sh["film_t"])
        c = sh["cam"]
        loc, tgt = Vector(c["loc"]), Vector(c["target"])
        if c["rel"] == "train":                                    # ride with the lead car
            lead = tr["cars"][0]["root"]
            bpy.context.view_layer.update()
            mw = lead.matrix_world.copy()
            loc, tgt = mw @ loc, mw @ tgt
        dd = cam.data
        dd.sensor_fit, dd.sensor_width, dd.lens, dd.clip_start, dd.clip_end = "HORIZONTAL", 36.0, c["lens"], 0.03, 900.0
        dd.dof.use_dof = True
        dd.dof.focus_distance = (tgt - loc).length
        dd.dof.aperture_fstop = c.get("fstop", 8.0)
        base.set_camera(cam, loc, tgt)
        bpy.context.view_layer.update()
        ys = [b[0] for b in boxes]
        zs = [b[1] for b in boxes]
        fins_in = sum(1 for k in range(m.CARS) if 0.0 <= st["s"] - (cp.CAR_LEN / 2 + 0.2) - k * m.CAR_PITCH <= m.brake_length())
        info = {"variant": sh["variant"], "t": round(t, 6), "s": round(st["s"], 4), "speed": round(st["speed"], 4),
                "decel_g": round(st["decel_g"], 4), "braking": st["braking"], "lamps_on": lamps_on, "fins_in_magnets": fins_in,
                "subject_box": hook_gate.project_box(scene, cam, tr["cars"][0]["root"].matrix_world, (-0.8, -1.5, 0.35), (0.8, 1.4, 2.0))}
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
        print("COASTER_FRAME " + json.dumps(info), flush=True)
    (args.out / f"coaster-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                              "frames": out}, indent=1))


if __name__ == "__main__":
    main()
