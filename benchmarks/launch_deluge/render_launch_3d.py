"""EP.44 a rocket's fire hitting its own launch pad: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The pad set
(pad.py), a clear Florida morning sky (physical sky, the Atlantic to the east), every state from the model (launch_motion.py) at the
frame's simulated time. No text anywhere.

  blender -b -P benchmarks/launch_deluge/render_launch_3d.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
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
from benchmarks.launch_deluge import launch_motion as m  # noqa: E402
from benchmarks.launch_deluge import launch_timeline as tl  # noqa: E402
from benchmarks.launch_deluge import pad  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402

FRAME = (1080, 1920)
SUN_EL, SUN_ROT = 24.0, 105.0                # a morning sun from the east-south-east, behind the camera's left shoulder
HERE = Path(__file__).resolve().parent


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_launch_3d.py", "pad.py", "launch_motion.py", "launch_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    return h.hexdigest()


def build(samples: int):
    sc, camob = c.scene_setup(samples, exposure=-1.7)
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 16
    c.sky(sc, SUN_EL, SUN_ROT, strength=0.3)
    c.sun_lamp(SUN_EL, SUN_ROT, 4.0)
    bpy.ops.mesh.primitive_plane_add(size=60000.0, location=(30000.0 + 2000.0, 0.0, pad.PAD_Z - 12.5))
    sea = bpy.context.object
    sea.name = "Atlantic"
    sea.data.materials.append(c.mat("Atlantic", (0.02, 0.06, 0.09), rough=0.12))
    ctx = {"cam": camob, "sc": sc, "ground": pad.ground(), "launcher": pad.launcher(), "rocket": pad.rocket(), "plumes": pad.plumes(),
           "steam": pad.steam(), "landmarks": pad.landmarks()}
    ctx["water"] = pad.water(ctx["launcher"]["nozzle_points"])
    c.bloom(sc, threshold=1.5, strength=0.2, size=0.6)
    return ctx


def place(ctx, st):
    t = st["t"]
    h = m.height(t)
    pad.place_rocket(ctx["rocket"], h)
    f = pad.place_plumes(ctx["plumes"], t, h)
    n = pad.place_steam(ctx["steam"], t, keep_clear=[st["cam"]["loc"]])
    pad.place_water(ctx["water"], t, f)
    shake = c.jitter(st["film_t"], (0.15 if not st.get("close") else 0.05) * f)
    c.apply_cam(ctx["cam"], st["cam"], clip=(0.1, 1.0e5), shake=shake)
    bpy.context.view_layer.update()
    box = hook_gate.project_box(ctx["sc"], ctx["cam"], Matrix.Identity(4), (-25.0, -20.5, pad.PAD_Z), (25.0, 20.5, max(pad.TOWER_H, m.STACK_H + h)))   # the subject: the pad (launcher, tower, rocket)
    return {"t": round(t, 6), "rocket_h_m": round(h, 4), "flame": round(f, 4), "boosters_lit": t >= 0, "core_lit": t >= m.CORE_IGNITION_T,
            "water_on": m.water_on(t), "billows": n, "cloud_r_m": round(m.cloud_radius(t), 3), "subject_box": box}


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.samples)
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
        print("LAUNCH_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"launch-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
