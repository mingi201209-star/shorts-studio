"""EP.40 bird strike: 100 % 3D renderer (Blender, Cycles CPU). A clear morning just after takeoff: house exposure and AgX Punchy, a
low golden sun, the sky warm at the horizon, the airfield far below. For now the opening (EP.39's teaser); the rest of the film is
added later without changing what the opening's frames see. Everything that moves comes from bird_motion: the fan's turn, the
goose's path and wingbeat, the plane's climb. No text anywhere."""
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
from benchmarks.bird_strike import bird_motion as m  # noqa: E402
from benchmarks.bird_strike import bird_parts as bp  # noqa: E402
from benchmarks.bird_strike import bird_timeline as tl  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402

FRAME = (1080, 1920)
PITCH = math.radians(12.0)          # the plane's nose-up attitude in the climb
FLOCK = [((0.0, 0.0, 0.0), 0.0), ((3.6, 3.2, 1.7), 0.9), ((6.4, 6.0, 3.1), 1.7), ((-4.2, 4.6, -1.6), 2.4), ((-7.6, 8.8, -2.7), 3.1)]


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sky(scene):
    """The morning sky: warm at the horizon, clear blue overhead, hazy below the horizon."""
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    bg = nt.nodes.get("Background")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.40, (0.62, 0.55, 0.46, 1)
    cr.elements[1].position, cr.elements[1].color = 0.85, (0.12, 0.30, 0.78, 1)
    for pos, col in ((0.5, (1.0, 0.66, 0.36, 1)), (0.525, (1.0, 0.78, 0.52, 1)), (0.57, (0.62, 0.72, 0.92, 1))):
        el = cr.elements.new(pos)
        el.color = col
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value, mp.inputs["From Max"].default_value = -1.0, 1.0
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0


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
    sky(scene)
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.data.energy, sun.data.angle, sun.data.color = 5.0, 0.02, (1.0, 0.84, 0.64)
    sun.rotation_euler = (Vector((0.35, 1.0, 0.28)) * -1).to_track_quat("-Z", "Y").to_euler()     # low, ahead and to the left

    mt = bp.mats()
    plane = bp.airliner(mt)
    left = bp.engine(mt)
    right = bp.engine(mt, at=(-m.ENGINE[0], m.ENGINE[1], m.ENGINE[2]), name="Right engine", detailed=False)
    geese = [bp.goose(mt, f"Goose {k}") for k in range(len(FLOCK))]
    bpy.ops.object.light_add(type="AREA", location=(m.ENGINE[0], m.ENGINE[1] + m.INLET_L + 1.2, m.ENGINE[2]))   # daylight coming in
    mouth = bpy.context.object                                         # through the intake's mouth (the sun is low and ahead)
    mouth.name = "Intake daylight"
    mouth.data.shape, mouth.data.size, mouth.data.energy, mouth.data.color = "DISK", 3.0, 2200.0, (1.0, 0.9, 0.78)
    mouth.rotation_euler = (math.pi / 2, 0.0, 0.0)
    ground = bp.airfield(mt)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    heading = math.pi - math.radians(m.GOOSE_HEADING)                 # it faces where it flies: at the plane, from the inboard side

    def place(sh):
        t = sh["t"]
        a = m.fan_angle(t)
        left["fan"].rotation_euler = (0.0, a, 0.0)
        right["fan"].rotation_euler = (0.0, a + 0.3, 0.0)
        g = m.goose(t)
        for k, (gs, (off, ph)) in enumerate(zip(geese, FLOCK)):
            gs["root"].location = Vector(m.ENGINE) + Vector((g["x"], g["y"], g["z"])) + Vector(off)
            gs["root"].rotation_euler = (0.0, 0.0, heading)
            flap = math.sin(2 * math.pi * 3.0 * t + 0.6 + ph)
            for w in gs["wings"]:
                w["pivot"].rotation_euler = (0.0, -w["side"] * (0.15 + 0.6 * flap), 0.0)
        c = m.climb(t)
        rot = Matrix.Rotation(-PITCH, 4, "X")
        ground["root"].matrix_world = rot @ Matrix.Translation((0.0, -c["s"] * math.cos(math.radians(m.CLIMB_DEG)), -c["alt"]))
        return {"fan_angle": round(a, 5), "goose": [round(g["x"], 4), round(g["y"], 4), round(g["z"], 4)], "goose_ahead_m": round(g["ahead_m"], 4),
                "alt_m": round(c["alt"], 3)}

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        info = place(sh)
        c = sh["cam"]
        dd = cam.data
        dd.sensor_fit, dd.sensor_width, dd.lens, dd.clip_start, dd.clip_end = "HORIZONTAL", 36.0, c["lens"], 0.02, 20000.0
        dd.dof.use_dof = False
        base.set_camera(cam, Vector(c["loc"]), Vector(c["target"]))
        bpy.context.view_layer.update()
        e = Vector(m.ENGINE)
        if sh["segment"] == "A1-goose":                               # the subject: the engine's front and the goose flying at it
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), tuple(e + Vector((-1.95, -1.0, -1.95))), tuple(e + Vector((1.95, m.INLET_L + 0.1, 1.95))))
        else:
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), tuple(e + Vector((-1.5, -0.3, -1.5))), tuple(e + Vector((1.5, 0.3, 1.5))))
        info.update({"variant": sh["variant"], "t": round(sh["t"], 6), "subject_box": box})
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return info

    segs = tl.segments(opening_only=True)
    a0, b0 = (int(v) for v in args.frames.split("-"))
    frames = [int(v) for v in args.list.split(",")] if args.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        sh = tl.frame_state(f, segs)
        part = render(sh, args.out / f"frame_{f:05d}.png")
        info = {"frame": f, "segment": sh["segment"], "split": False, "parts": [part], "render_seconds": round(time.time() - t0, 1)}
        out.append(info)
        print("BIRD_FRAME " + json.dumps(info), flush=True)
    (args.out / f"bird-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                           "frames": out}, indent=1))


if __name__ == "__main__":
    main()
