"""EP.43 film renderer for every frame after the frozen opening (Blender, Cycles CPU), 1080x1920. Each shot is drawn by one of
Long-form 2's photoreal sets (benchmarks/lf02_moon/sets_*.py: build once, place per frame) with this film's own 9:16 cameras, which are
added to the set's camera table under the shot's own kind (reentry_film_timeline.SHOTS); the sets themselves are not changed. Two
additions of this film's own: the Sun's disc for "half as hot as the Sun's surface" (the entry set has only its light), and Bumper
in a recovery boat for "Not me. I'm fine." No text anywhere.

  blender -b -P benchmarks/reentry_shield/render_reentry_film.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress  # noqa: E402
from benchmarks.reentry_shield import reentry_film_timeline as tl  # noqa: E402
from benchmarks.reentry_shield.render_reentry_3d import SUN_DIR  # noqa: E402

FRAME = (1080, 1920)
ROOT = Path(__file__).resolve().parents[2]
SUN_ANGLE_DEG = 0.53                       # the Sun's true size in the sky
H2_BOAT = Matrix.Translation((2.6, -6.2, 0.0)) @ Matrix.Rotation(math.radians(-35.0), 4, "Z")
BUMPER_IN_BOAT = Matrix.Translation((0.9, -1.2, 0.86)) @ Matrix.Rotation(math.radians(-118.0), 4, "Z")   # on the starboard tube, facing the camera


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="128-128")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    """This renderer, its timeline and every Long-form 2 set file it draws with (and the capsule they share)."""
    h = hashlib.sha256()
    files = [Path(__file__), ROOT / "benchmarks/reentry_shield/reentry_film_timeline.py", ROOT / "benchmarks/reentry_shield/orion.py",
             ROOT / "benchmarks/reentry_shield/reentry_motion.py", ROOT / "benchmarks/identity/dummy.py",
             ROOT / "benchmarks/reentry_shield/film_dress.py"]
    files += sorted((ROOT / "benchmarks/lf02_moon").glob("*.py"))
    for f in files:
        h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def _sun_disc(ctx):
    """The Sun as seen from orbit: a white-hot disc at its true size, far off along the light's source direction."""
    d = -Vector(SUN_DIR).normalized()
    dist = 2.0e6
    r = dist * math.tan(math.radians(SUN_ANGLE_DEG) / 2)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=24, location=d * dist)
    o = bpy.context.object
    o.name = "Sun disc"
    o.data.materials.append(c.mat("Sun disc", (1.0, 0.97, 0.9), emit=(1.0, 0.96, 0.88), strength=4000.0))
    o.visible_shadow = False
    o.hide_render = True
    ctx["sun_disc"] = o


def _bumper(ctx):
    b = dummy.build("Bumper")
    c.show(b["parts"], False)
    ctx["bumper"] = b


def build_set(set_name: str, samples: int):
    mod = importlib.import_module(f"benchmarks.lf02_moon.sets_{set_name}")
    for s in tl.SHOTS:                                         # this film's cameras, under its own kinds
        if s[2] == set_name:
            mod.CAMS[s[3]] = s[4]
    sc, camob = c.scene_setup(samples, getattr(mod, "EXPOSURE", -0.2))
    sc.render.resolution_x, sc.render.resolution_y = FRAME
    ctx = mod.build(sc, camob)
    if set_name == "entry":
        _sun_disc(ctx)
    if set_name in film_dress.DRESS:
        film_dress.DRESS[set_name](ctx, sc)
    if set_name == "ocean":
        _bumper(ctx)
    film_dress.grade(sc, bloom=(1.0, 0.45, 0.7) if set_name == "entry" else (1.5, 0.25, 0.6))
    return mod, sc, ctx


def place(mod, set_name, ctx, st):
    info = mod.place(ctx, st)
    if set_name in film_dress.PLACE:
        film_dress.PLACE[set_name](ctx, st)
    ex = mod.CAMS[st["kind"]][-1] if set_name != "entry" else {}
    if set_name == "entry":
        ctx["sun_disc"].hide_render = st["kind"] != "v_sun"
        info["sun_disc"] = st["kind"] == "v_sun"
    if set_name == "ocean":
        on = bool(ex.get("bumper"))
        b = ctx["bumper"]
        c.show(b["parts"], on)
        if on:
            boat, _ = ctx["boats"][0]
            ft = st["film_t"]
            boat.matrix_world = Matrix.Translation((0.0, 0.0, 0.1 * math.sin(1.1 * ft))) @ H2_BOAT
            b["root"].matrix_world = boat.matrix_world @ BUMPER_IN_BOAT
            fine = tl.word_at(8, "i'm")                        # "I'm fine": the thumb goes up
            up = min(1.0, max(0.0, (ft - fine + 0.25) / 0.35))
            turn = min(1.0, max(0.0, (ft - tl.word_at(8, "not")) / 0.4))
            dummy.pose(b, lean=-0.05, thumbs_up=up, seated=True, head_nod=0.15 * math.sin(math.pi * turn))
            info.update({"bumper": "thumbs_up" if up >= 1.0 else ("raising" if up > 0 else "seated"), "thumbs_up": round(up, 3)})
    return info


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    if min(frames) < tl.OPENING_FRAMES:
        raise SystemExit("frames before 128 are the frozen opening (render_reentry_3d.py)")
    by_set = {}
    for f in frames:
        by_set.setdefault(tl.frame_state(f, segs)["set"], []).append(f)
    out = []
    for set_name, fs in by_set.items():
        mod, sc, ctx = build_set(set_name, a.samples)
        sc.render.resolution_x, sc.render.resolution_y = round(FRAME[0] * a.res_scale), round(FRAME[1] * a.res_scale)
        for f in fs:
            t0 = time.time()
            st = tl.frame_state(f, segs)
            info = place(mod, set_name, ctx, st)
            path = a.out / f"frame_{f:05d}.png"
            sc.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            info.update({"set": set_name, "kind": st["kind"], "u": round(st["u"], 5), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
            rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
            out.append(rec)
            print("REENTRY_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"reentry-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
