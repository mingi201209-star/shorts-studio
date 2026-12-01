"""EP.43 a spacecraft hitting the air: photoreal 3D renderer (Blender, Cycles CPU). Orion's crew module at true size (orion.py),
95 km over the Pacific off Baja California on the day Artemis I came home (NOAA-20 VIIRS imagery of 11 December 2022 blended into
NASA's Blue Marble, true-scale Earth), the plasma it wears as emission-only volumes, hard sunlight, AgX. The ground turns beneath
at the capsule's real speed (11 km/s); the plasma's streaks rush back; on "hits" the glow flares. No text anywhere."""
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
from benchmarks.reentry_shield import orion  # noqa: E402
from benchmarks.reentry_shield import reentry_motion as m  # noqa: E402
from benchmarks.reentry_shield import reentry_timeline as tl  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.space_shield import real_scene as rs  # noqa: E402

FRAME = (1080, 1920)
ASSETS = Path(__file__).resolve().parents[2] / "assets/nasa_orion"
REGION = {"file": str(ASSETS / "region_viirs_2022-12-11.jpg"), "lat": (10.0, 42.0), "lon": (-140.0, -105.0)}
NADIR = (24.0, -130.0)            # the open Pacific west of Baja California, the day Artemis I came home (Baja ahead, off frame)
SUN_DIR = (-0.75, -0.25, -0.6)      # from over the camera's shoulder: no sun glint on the sea in view


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def capsule_rotation() -> Matrix:
    """The capsule's axis (+z, toward the docking tunnel) points back along its flight, tipped by the angle of attack."""
    v = Vector((0.0, math.cos(m.GAMMA), math.sin(m.GAMMA)))
    top = Matrix.Rotation(m.ATTACK, 3, "X") @ (-v)
    return top.to_track_quat("Z", "X").to_matrix().to_4x4()


def _jitter(t: float, k: float) -> Vector:
    """Buffeting: a small, smooth shake of the camera, stronger as the glow builds."""
    return Vector((math.sin(37.0 * t) + 0.5 * math.sin(91.0 * t + 1.0), math.sin(43.0 * t + 2.0), math.sin(29.0 * t + 0.4) + 0.4 * math.sin(77.0 * t))) * k


def main():
    args = arguments()
    args.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.2
    rs.world(scene, stars=0.35)
    earth = rs.earth(NADIR[0], NADIR[1], region=REGION, alt=m.ALT_OPENING)
    earth_c = Vector((0.0, 0.0, -(rs.R_EARTH + m.ALT_OPENING)))
    earth_rest = {o.name: o.matrix_world.copy() for o in earth["parts"]}
    cap = orion.build()
    cap["root"].matrix_world = capsule_rotation()
    earth_sun = rs.sun("Sun earth", direction=SUN_DIR, energy=4.0)
    near_sun = rs.sun("Sun near", direction=SUN_DIR, energy=5.0)
    rs.link_light(earth_sun, earth["parts"][:2], "Lit by the earth sun")
    col_near = rs.link_light(near_sun, cap["parts"], "Lit by the near sun")
    bpy.ops.object.light_add(type="SUN")
    eshine = bpy.context.object
    eshine.name = "Earthshine"
    eshine.data.energy, eshine.data.angle, eshine.data.color = 1.2, math.radians(60), (0.55, 0.7, 1.0)
    eshine.rotation_euler = Vector((0.0, 0.0, 1.0)).to_track_quat("-Z", "Y").to_euler()
    eshine.light_linking.receiver_collection = col_near
    eshine.light_linking.blocker_collection = col_near
    rs.link_light(cap["lamps"][0], cap["back"], "Lit by the plasma")
    for lp in cap["lamps"][1:]:
        lp.light_linking.receiver_collection = cap["lamps"][0].light_linking.receiver_collection
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    hits = tl.hits_at()

    def place(sh):
        t = sh["film_t"]
        flown, _ = m.flight(t)
        ang = flown / (rs.R_EARTH + m.ALT_OPENING)                     # the ground slides back beneath at 11 km/s
        turn = Matrix.Translation(earth_c) @ Matrix.Rotation(-ang, 4, "X") @ Matrix.Translation(-earth_c)
        for o in earth["parts"]:
            o.matrix_world = turn @ earth_rest[o.name]
        g = m.glow(t, hits)
        orion.set_glow(cap, g, -3.2 * t)
        return {"glow": round(g, 4), "flown_km": round(flown / 1000.0, 3), "speed_mph": round(m.speed_mph()), "alt_km": m.ALT_OPENING / 1000.0,
                "shock_standoff_m": round(m.shock_standoff_m(), 3)}

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        info = place(sh)
        c = sh["cam"]
        shake = 0.012 if sh.get("close") else 0.03
        loc = Vector(c["loc"]) + _jitter(sh["film_t"], shake * (0.5 + info["glow"]))
        tgt = Vector(c["target"])
        dd = cam.data
        dd.sensor_fit, dd.sensor_width, dd.lens = "HORIZONTAL", 36.0, c["lens"]
        dd.clip_start, dd.clip_end = 0.05, 2.0e7
        dd.dof.use_dof = c["fstop"] > 0
        if dd.dof.use_dof:
            dd.dof.focus_distance = (tgt - loc).length
            dd.dof.aperture_fstop = c["fstop"]
        base.set_camera(cam, loc, tgt)
        bpy.context.view_layer.update()
        box = hook_gate.project_box(scene, cam, capsule_rotation(), (-orion.RIM, -orion.RIM, -0.6), (orion.RIM, orion.RIM, 3.1))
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
        print("REENTRY_FRAME " + json.dumps(info), flush=True)
    (args.out / f"reentry-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                              "frames": out}, indent=1))


if __name__ == "__main__":
    main()
