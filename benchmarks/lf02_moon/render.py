"""Long-form 2 renderer (Blender, Cycles CPU): renders the listed frames, set by set; each set module builds its own scene once and
places every frame (benchmarks/lf02_moon/sets_*.py). No text anywhere.

  blender -b --python benchmarks/lf02_moon/render.py -- --out DIR [--frames A-B | --list f,g,...] [--res-scale S] [--samples N]"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.lf02_moon import common  # noqa: E402
from benchmarks.lf02_moon import timeline as tl  # noqa: E402

HERE = Path(__file__).resolve().parent


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--jpeg", action="store_true", help="write JPEG (quality 95) instead of PNG: a long film's PNGs do not fit a runner")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in sorted(HERE.glob("*.py")):
        h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    by_set = {}
    for f in frames:
        st_name = tl.frame_state(f)["set"]
        if st_name != "nasa":                                       # real footage: made by the assembler from NASA's media
            by_set.setdefault(st_name, []).append(f)
    out = []
    for st_name, fs in by_set.items():
        mod = importlib.import_module(f"benchmarks.lf02_moon.sets_{st_name}")
        sc, camob = common.scene_setup(a.samples, getattr(mod, "EXPOSURE", -0.2))
        sc.render.resolution_x, sc.render.resolution_y = round(common.FRAME[0] * a.res_scale), round(common.FRAME[1] * a.res_scale)
        ctx = mod.build(sc, camob)
        if a.jpeg:
            sc.render.image_settings.file_format = "JPEG"
            sc.render.image_settings.quality = 95
        for f in fs:
            t0 = time.time()
            st = tl.frame_state(f)
            info = mod.place(ctx, st)
            path = a.out / f"frame_{f:05d}.{'jpg' if a.jpeg else 'png'}"
            sc.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            rec = {"frame": f, "segment": st["segment"], "set": st_name, "kind": st["kind"], "info": info,
                   "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "render_seconds": round(time.time() - t0, 1)}
            out.append(rec)
            print("LF02_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"lf02-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
