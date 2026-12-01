"""EP.42 space junk: 100 % 3D renderer (Blender, Cycles CPU). Low orbit in hard sunlight: house exposure and AgX Punchy, black
space with stars, the Earth's blue curve below. For now the opening (EP.41's teaser); the rest of the film is added later without
changing what the opening's frames see. Everything that moves comes from shield_motion: the chip's flight, the hit, the hole, the
debris cloud's spread. The junk is enlarged in the wide shot so it can be seen. No text anywhere."""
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
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.space_shield import shield_motion as m  # noqa: E402
from benchmarks.space_shield import shield_parts as sp  # noqa: E402
from benchmarks.space_shield import shield_timeline as tl  # noqa: E402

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
    sp.space_world(scene)
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.data.energy, sun.data.angle, sun.data.color = 4.5, 0.01, (1.0, 0.97, 0.92)
    sun.rotation_euler = Vector((0.5, 0.6, -0.6)).to_track_quat("-Z", "Y").to_euler()      # it shines from the left, above and behind us
    planet = sp.earth()
    mod = sp.module()
    jk = sp.junk()
    st = sp.shield_set()
    bpy.ops.object.light_add(type="AREA", location=(0.0, 0.0, -60.0))
    glow = bpy.context.object                                          # earthshine: the blue planet lights the module's underside
    glow.name = "Earthshine"
    glow.data.size, glow.data.energy, glow.data.color = 60.0, 4.0e4, (0.5, 0.7, 1.0)
    glow.rotation_euler = (math.pi, 0.0, 0.0)                          # facing up
    bpy.ops.object.light_add(type="AREA", location=tuple(sp.SET_AT + Vector((-0.4, -0.5, 0.35))))
    set_fill = bpy.context.object                                      # the close-up's soft fill (sunlight off a solar wing)
    set_fill.name = "Set fill"
    set_fill.data.size, set_fill.data.energy, set_fill.data.color = 0.6, 40.0, (0.85, 0.9, 1.0)
    set_fill.rotation_euler = (sp.SET_AT - set_fill.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    hit = Vector(sp.HIT)
    d_in = sp.INCOMING
    nrm = Vector((0.0, math.sin(sp.HIT_PHI), math.cos(sp.HIT_PHI)))
    station = planet["parts"] + mod["parts"]
    set_parts = [st["bumper"], st["blanket"], st["wall"], st["chip"], st["patch"], st["puff"], st["light"]] + st["brackets"] + st["frags"] + st["ejecta"] + [set_fill]
    wide = [jk["chip"], jk["streak"], jk["flash"], jk["light"]] + jk["glitter"]

    def show(obs, on):
        for ob in obs:
            ob.hide_render = not on

    def place_station(t):
        """The wide shot: the chip flies in along INCOMING (its distance from the hit at 10 km/s), the flash and glitter after."""
        show(wide, False)
        info = {}
        if t < 0:
            dist = -m.V_IMPACT * t
            p = hit - d_in * dist
            show([jk["chip"], jk["streak"]], True)
            jk["chip"].location = p
            jk["streak"].location = p - d_in * 1.5
            jk["streak"].rotation_euler = d_in.to_track_quat("Z", "Y").to_euler()
            info["chip_dist_m"] = round(dist, 4)
        else:
            k = math.exp(-t / 0.0012)                                   # the flash fades over ~1 ms (a third of a second on screen)
            show([jk["flash"], jk["light"]], k > 0.01)
            jk["flash"].scale = (0.4 + 2.5 * (1 - k),) * 3
            jk["light"].data.energy = 4000.0 * k
            for g in jk["glitter"]:
                g.hide_render = t > 0.004
                g.location = hit + Vector(g["dir"]) * g["speed"] * min(t, 0.004) * 400.0
            info.update({"flash": round(k, 4), "chip_dist_m": 0.0})
        info["hit"] = t >= 0
        return info

    def place_set(t):
        """The close-up: the fragment flies in, the bumper's hole opens, the cloud spreads (cone, from the model), lands on the wall."""
        c = sp.SET_AT
        info = {}
        x = m.pellet_x(t)
        st["chip"].hide_render = t >= 0
        st["chip"].location = c + Vector((x - m.D_PELLET / 2, 0.0, 0.0))
        hole_r = 0.0 if t < 0 else min(0.0085, m.D_PELLET / 2 + 0.5 * m.V_IMPACT * t * 0.02)
        st["cutter"].scale = (max(hole_r, 1e-4),) * 3
        st["cutter"].location = c
        cl = m.cloud(t)
        for f in st["frags"]:
            on = t > 0
            f.hide_render = not on
            if on:
                d = Vector(f["dir"])
                s_ = f["speed"] * m.CLOUD_V_AXIAL * t
                depth = min(m.STANDOFF - 0.013, d.x * s_)                # lands on the blanket
                f.location = c + Vector((depth, d.y * s_ * (depth / max(d.x * s_, 1e-9)), d.z * s_ * (depth / max(d.x * s_, 1e-9))))
        for e in st["ejecta"]:
            e.hide_render = t <= 0
            if t > 0:
                e.location = c + Vector(e["dir"]) * e["speed"] * m.V_IMPACT * t
        k = math.exp(-max(t, 0.0) / 6e-6) if t >= 0 else 0.0
        st["puff"].hide_render = not (t >= 0 and k > 0.02)
        st["puff"].scale = (0.002 + 0.008 * (1 - k),) * 3
        st["light"].data.energy = 30.0 * k + (8.0 if cl["at_wall"] else 0.0)
        st["patch"].hide_render = not cl["at_wall"]
        r = cl["wall_patch_r"]
        st["patch"].scale = (r, r, 1.0)
        info.update({"pellet_x": round(x, 6), "hole_r": round(hole_r, 5), "cloud_front": round(cl["front"], 5), "cloud_r": round(cl["radius"], 5),
                     "at_wall": cl["at_wall"]})
        return info

    def place(sh):
        t = sh["t"]
        v = sh["variant"]
        show(station, v == "station")
        show(set_parts, v == "set")
        st["cutter"].hide_render = True
        if v == "station":
            info = place_station(t)
        else:
            show(wide, False)
            info = place_set(t)
        info["t"] = round(t, 9)
        return info

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        info = place(sh)
        c = sh["cam"]
        dd = cam.data
        near = 0.002 if sh["variant"] == "set" else 0.05
        dd.sensor_fit, dd.sensor_width, dd.lens, dd.clip_start, dd.clip_end = "HORIZONTAL", 36.0, c["lens"], near, 20000.0
        dd.dof.use_dof = False
        base.set_camera(cam, Vector(c["loc"]), Vector(c["target"]))
        bpy.context.view_layer.update()
        if sh["segment"] == "A1-orbit":                                # the subject: the module
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), (-sp.MOD_L / 2 - 0.6, -sp.SHIELD_R, -sp.SHIELD_R), (sp.MOD_L / 2 + 0.6, sp.SHIELD_R, sp.SHIELD_R))
        else:
            c0 = sp.SET_AT
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), tuple(c0 + Vector((-0.01, 0.0, -0.06))), tuple(c0 + Vector((m.STANDOFF + 0.005, 0.06, 0.06))))
        info.update({"variant": sh["variant"], "subject_box": box})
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
        print("SHIELD_FRAME " + json.dumps(info), flush=True)
    (args.out / f"shield-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                             "frames": out}, indent=1))


if __name__ == "__main__":
    main()
