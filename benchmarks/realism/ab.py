"""Before/after of the realism upgrades on an episode's own scene (one Blender run, Cycles CPU, 16 samples + OpenImageDenoise).

Builds the scene with the episode's renderer (the still check's interface: build, place, tl), renders the chosen frames as the
renderer has them ("before"), applies benchmarks/realism (look.upgrade, then each frame look.render_frame: motion blur from the
neighbouring frames, the drift, focus on the frame's hero, the rim) and renders them again ("after"). Read-only on the episode: it
changes nothing in the renderer's files and writes only to --out. Then `python3 -m benchmarks.realism.sheet DIR` draws the sheet.

  blender -b --factory-startup -P benchmarks/realism/ab.py -- --renderer benchmarks/brake_squeal/render_squeal_film.py \\
          --out DIR [--frames 0,120,300] [--size 270x480] [--samples 16] [--world keep|workshop] [--no-blur] [--no-drift]"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from benchmarks import still_check as SC  # noqa: E402
from benchmarks.realism import look as RL  # noqa: E402
from benchmarks.realism import params as RP  # noqa: E402


def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--renderer", required=True)
    p.add_argument("--source", type=Path, default=Path("/opt/bl/car.blend"))
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frames", default="", help="default: the still check's key frames")
    p.add_argument("--size", default="270x480")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--tier", choices=("FAST", "QUALITY"), default="FAST")
    p.add_argument("--world", choices=("keep", "workshop"), default="keep")
    p.add_argument("--no-blur", action="store_true")
    p.add_argument("--no-drift", action="store_true")
    p.add_argument("--set", action="append", default=[], metavar="FIELD=VALUE",
                   help="override a params.Realism field for the after pass, e.g. --set wear=0.5 --set rim_w=0")
    p.add_argument("--no-trees", action="store_true")
    p.add_argument("--no-fx", action="store_true")
    return p.parse_args(argv)


def overrides(pairs: list[str]) -> dict:
    """--set FIELD=VALUE pairs as typed values of params.Realism's fields."""
    fields = {f.name: f for f in dataclasses.fields(RP.Realism)}
    out = {}
    for kv in pairs:
        k, _, v = kv.partition("=")
        if k not in fields:
            raise SystemExit(f"--set {k}: not a params.Realism field ({', '.join(fields)})")
        cur = getattr(RP.FAST, k)
        out[k] = (v.lower() in ("1", "true", "yes")) if isinstance(cur, bool) else \
            tuple(float(x) for x in v.split(",")) if isinstance(cur, tuple) else type(cur)(v)
    return out


def hero_of(R, ctx, st, info) -> list:
    """The frame's hero: the part its line explains, else its first subject group, else what moves (the still check's rule)."""
    shown = SC.renderable(ctx["sc"])
    groups = SC.subject_groups(R, ctx, st, [], shown)
    return groups[0] if groups else []


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    R = SC.load_renderer(a.renderer)
    ctx = SC.build(R, a)
    sc, cam = ctx["sc"], ctx["cam"]
    tl = R.tl
    if hasattr(R, "still_setup"):
        R.still_setup(ctx, a.out)
    W, H = (int(v) for v in a.size.split("x"))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    Rz = dataclasses.replace(getattr(RP, a.tier), **{"motion_blur": not a.no_blur, **overrides(a.set)})
    sc.cycles.samples = RP.sample_budget(Rz, a.samples, (W, H))
    RL.sampling(sc, Rz)
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    segs = tl.segments()
    n = tl.frame_count()
    frames = SC.frame_list(a.frames) if a.frames else list(SC.key_frames(tl, [])[0])
    frames = [f for f in frames if 0 <= f < n]
    state = {f: tl.frame_state(f, segs) for f in frames}

    rows = {f: {"frame": f, "segment": state[f].get("segment")} for f in frames}
    for f in frames:                                                   # before: the renderer as it is
        t0 = time.time()
        info = R.place(ctx, state[f])
        p = a.out / "before" / f"{f:05d}.png"
        p.parent.mkdir(exist_ok=True)
        SC.render(sc, p)
        rows[f]["before_seconds"] = round(time.time() - t0, 2)
        rows[f]["clips_before"] = SC.clips_of(R, ctx, state[f])
        rows[f]["hero"] = [o.name for o in hero_of(R, ctx, state[f], info)]

    parts = [o for o in SC.renderable(sc, ctx.get("all") or None) if SC.is_part(R, o)]
    S = RL.upgrade(sc, cam, parts, Rz, world=a.world)

    def seg(g):
        return tl.frame_state(max(0, min(n - 1, g)), segs).get("segment")

    by_name = {o.name: o for o in sc.objects}
    for f in frames:                                                   # after
        t0 = time.time()
        p = a.out / "after" / f"{f:05d}.png"
        p.parent.mkdir(exist_ok=True)
        hero = [by_name[x] for x in rows[f]["hero"] if x in by_name]
        keep = list(R.no_blur(ctx, state[f])) if hasattr(R, "no_blur") else []
        rec = RL.render_frame(S, lambda g: R.place(ctx, tl.frame_state(g, segs)), f, tl.FPS, segment_of=seg, hero=hero, path=p,
                              last=n - 1, drift=not a.no_drift, no_blur=keep)
        rows[f]["kept_sharp"] = rec["kept_sharp"]
        rows[f]["after_seconds"] = round(time.time() - t0, 2)
        rows[f]["after_render_seconds"] = rec.get("render_seconds")
        rows[f]["dof"] = rec.get("dof")
        rows[f]["clips_after"] = SC.clips_of(R, ctx, state[f])           # the bevelled parts, through the renderer's own check
        rows[f]["blur_from"], rows[f]["keyed"] = rec["blur_from"], rec["keyed"]
        print("REALISM_AB " + json.dumps(rows[f]), flush=True)

    b = sum(r["before_seconds"] for r in rows.values())
    af = sum(r["after_seconds"] for r in rows.values())
    rep = {"renderer": a.renderer, "size": a.size, "samples": sc.cycles.samples, "tier": Rz.tier, "world": a.world, "frames": list(rows.values()),
           "upgrade": {"materials_worn": {k: v for k, v in S.report["wear"].items() if v},
                       "materials_left": sorted(k for k, v in S.report["wear"].items() if not v),
                       "bevelled_objects": len(S.report["bevel"]), "bevelled_edges": sum(S.report["bevel"].values()),
                       "setup_seconds": S.report["setup_seconds"]},
           "new_clips": sorted({c for r in rows.values() for c in set(r["clips_after"]) - set(r["clips_before"])}),
           "seconds": {"before": round(b, 1), "after": round(af, 1), "ratio": round(af / max(b, 1e-6), 2)},
           "settings": {k: v for k, v in vars(Rz).items() if k != "tags"}}
    (a.out / "realism-ab.json").write_text(json.dumps(rep, indent=1, default=str))
    print("REALISM_AB_DONE " + json.dumps(rep["seconds"]), flush=True)


if __name__ == "__main__":
    main()
