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
from benchmarks.identity import dummy, xray  # noqa: E402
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
    # the rest of the film (after the frozen opening): eddy loops, the push arrow, ten-foot marks, the station's tyres, x-ray
    loops = cp.eddies(mt)
    arr = cp.arrow(mt)
    marks = cp.ten_foot_marks(mt)
    tyre_obs = cp.tyres(mt)
    mech = [c["fin"] for c in tr["cars"]] + [o for o in bpy.context.scene.objects if o.name.startswith(("Magnet ", "Channel "))] + loops + \
        [arr["shaft"], arr["head"]]
    xr = xray.Xray(mechanism=mech, spared=loops + [arr["shaft"], arr["head"]])

    def hide(obs, off):
        for o in obs:
            o.hide_render = off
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

    LEAN_PER_G = 0.35                                              # how far a rider tips forward per g of braking (rad)

    def place_train(s_front, t, decel=0.0):
        boxes = []
        for k, c in enumerate(tr["cars"]):
            s_mid = s_front - (cp.CAR_LEN / 2 + 0.2) - k * m.CAR_PITCH
            y, z, pitch = m.at_s(s_mid)
            c["root"].location = (0.0, y, z)
            c["root"].rotation_euler = (pitch, 0.0, 0.0)
            boxes.append((y, z))
            for j, d in enumerate(c["riders"]):
                dummy.pose(d, seated=True, lean=-0.15 + LEAN_PER_G * decel)
                cp.arms_up(d, 1.0, 0.25 * math.sin(7.0 * t + 1.3 * j + k))
        return boxes

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        t = sh["t"]
        st = m.state(t)
        lamps_on = t < tl.POWER_OFF_T
        set_lamps(lamps_on)
        opening = sh["segment"] in ("A1-dive", "A2-fin")
        boxes = place_train(st["s"], sh["film_t"], 0.0 if opening else st["decel_g"])   # the frozen opening as it was rendered
        hide(marks, not sh.get("marker"))
        hide(loops, not sh.get("eddy"))
        hide([arr["shaft"], arr["head"]], not sh.get("arrow"))
        hide(tyre_obs, opening)
        xr.set(bool(sh.get("xray")), glow_strength=2.2)
        lead = tr["cars"][0]["root"]
        bpy.context.view_layer.update()
        mw = lead.matrix_world.copy()
        fin_c = mw @ Vector((0.0, 0.0, cp.FIN_Z))
        for o in loops:
            dy, dz = o["d"]
            o.location = mw @ Vector((0.0, dy, cp.FIN_Z + dz))
            o.rotation_euler = (o["spin"] * 9.0 * sh["film_t"], math.pi / 2, 0.0)
        L = 0.4 + 1.6 * st["decel_g"]                               # the push grows with speed (F = C v)
        side = Vector((0.22, 0.0, 0.05))                            # beside the fin, pointing back along the track
        arr["shaft"].location = fin_c + side + Vector((0.0, 0.4 - L / 2, 0.0))
        arr["shaft"].scale = (1.0, 1.0, L)
        arr["head"].location = fin_c + side + Vector((0.0, 0.4 - L - 0.1, 0.0))
        for k2, o in enumerate(tyre_obs):
            if o.name.startswith("Tyre ") and not o.name.startswith("Tyre frame") and not o.name.startswith("Tyre hub"):
                o.rotation_euler = (0.0, 0.0, (1 if " -1" in o.name else -1) * st["s"] / 0.2)
        if sh.get("thumbs"):
            dummy.pose(tr["bumper"], seated=True, thumbs_up=min(1.0, max(0.0, (t - 7.6) / 0.5)))
        c = sh["cam"]
        loc, tgt = Vector(c["loc"]), Vector(c["target"])
        if c["rel"] == "train":                                    # ride with the lead car
            loc, tgt = mw @ loc, mw @ tgt
        elif c["rel"] == "follow":                                 # keep pace with the lead car, level
            off = Vector((0.0, lead.location.y, 0.0))
            loc, tgt = loc + off, tgt + off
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
                "xray": bool(sh.get("xray")), "eddy": bool(sh.get("eddy")), "arrow": bool(sh.get("arrow")), "marker": bool(sh.get("marker")),
                "tyres": st["tyres"], "stopped": st["stopped"], "thumbs": bool(sh.get("thumbs")),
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
