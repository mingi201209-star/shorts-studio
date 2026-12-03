"""EP.45 a race car hitting the wall at full speed: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The oval's set (track.py)
under a real sky (Poly Haven's CC0 HDRI, film_dress), every state from the model (safer_motion.py) at the frame's simulated time,
the channel's film grade. No text anywhere.

  blender -b -P benchmarks/safer_barrier/render_safer_3d.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks import hook_gate  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress as fd  # noqa: E402
from benchmarks.safer_barrier import safer_motion as m  # noqa: E402
from benchmarks.safer_barrier import safer_timeline as tl  # noqa: E402
from benchmarks.safer_barrier import track  # noqa: E402

FRAME = (1080, 1920)
SUN_FROM = Vector((-0.55, -1.0, 0.0)).normalized()      # an afternoon sun over the infield, lighting the wall's face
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
    for f in ("render_safer_3d.py", "track.py", "safer_motion.py", "safer_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    h.update((HERE.parent / "reentry_shield/film_dress.py").read_bytes())
    return h.hexdigest()


def build(samples: int):
    sc, camob = c.scene_setup(samples, exposure=-0.6)
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 12
    sun_dir = fd.hdri_sky(sc, SUN_FROM, strength=1.0)
    bpy.ops.object.light_add(type="SUN")
    fd._aim_sun(bpy.context.object, sun_dir, 3.5)
    ctx = {"cam": camob, "sc": sc, "track": track.track(), "barrier": track.barrier(), "stands": track.stands(), "car": track.car()}
    ctx["fx"] = track.effects()
    fd.grade(sc, bloom=(1.4, 0.25, 0.6), dispersion=0.01, haze=((0.62, 0.68, 0.76), 120.0, 1500.0, 0.2))
    return ctx


def place(ctx, st):
    t = st["t"]
    info = track.place(ctx, t)
    cam = dict(st["cam"])
    kl, kt = (1.0, 1.0) if st.get("follow") else st.get("pan", (0.0, 0.0))
    if kl or kt:                                               # the camera follows (or pans with) the car's wall-side corner
        dx = m.x_along(t)
        cam["loc"] = (cam["loc"][0] + kl * dx,) + tuple(cam["loc"][1:])
        cam["target"] = (cam["target"][0] + kt * dx,) + tuple(cam["target"][1:])
    shake = c.jitter(st["film_t"], 0.02 if t > 0 and t < 0.08 else 0.0)
    c.apply_cam(ctx["cam"], cam, clip=(0.05, 5000.0), shake=shake)
    bpy.context.view_layer.update()
    # the subject: the car and the wall beside it
    cm = track.car_pose(t)
    pts = [cm @ Vector((x, y, 0)) for x in (-2.5, 2.5) for y in (-1.0, 1.0)]
    lo = (min(p.x for p in pts), min(p.y for p in pts), -0.3)
    hi = (max(p.x for p in pts), m.STANDOFF_M, 1.3)
    info["subject_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], Matrix.Identity(4), lo, hi)
    info["t"] = round(t, 6)
    return info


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
        print("SAFER_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"safer-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
