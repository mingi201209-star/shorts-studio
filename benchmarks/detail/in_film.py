"""EP.79's own frames with the shared package in them. Its renderer, poses, light and checks run as they are; only what it asks for its metals
and its garage is answered from here, so no file of EP.79 is changed. A look at the package in a film's light, and an example of its use.

--how before: as the film is. steady: its own materials, each metal held on one side of a mirror's edge (look.steady), and nothing else.
after: the package's metals and garage (metals(), props.build()).

  blender -b --factory-startup -t 2 -P benchmarks/detail/in_film.py -- --how after --frames 801,995 --samples 16 --checks --out DIR
  python -m benchmarks.detail.in_film --sheet DIR docs/evidence      (lays FRAMES side by side: detail-assets-in-ep79.jpg)

Not a renderer of a film, and not named as one. It needs EP.79's sky and scans (python -m benchmarks.synchronizer.sync_assets)."""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from benchmarks.detail import params as P  # noqa: E402

HOW = {"before": "as EP.79 drew it", "steady": "the same + steady()", "after": "benchmarks/detail"}
# frames the level C reviews of EP.79 named (scratches like curly hair; plain drums; plain boxes behind), and the band of each to lay side by
# side (shares of the picture, from its top)
FRAMES = {1101: (0.0, 0.80), 995: (0.0, 0.76), 801: (0.0, 0.76)}
SHEET = "detail-assets-in-ep79.jpg"


def metals(theirs: dict) -> dict:
    """sync_set.materials() with the package's metals in place of its own, key by key. What is the film's own stays: the section that leaves a
    quarter out (sawn), the oil's film (oiled), the heat in a cut cone (temper)."""
    from benchmarks.detail import look as L
    from benchmarks.synchronizer import sync_set as S

    K, SAW, cut, oil = P.UNIT, S.SAW, S.sawn, S.oiled
    turned = lambda name, tone, **kw: L.turned_steel(f"Detail {name}", tone=tone, unit=K, **kw)  # noqa: E731
    pressed = lambda name, tone, **kw: L.plated_steel(f"Detail {name}", tone=tone, unit=K, **kw)  # noqa: E731
    saw = lambda name, tone: L.sawn_steel(f"Detail sawn {name}", tone=tone, across="x", unit=K)  # noqa: E731
    dark = dict(film_tone=(0.045, 0.044, 0.040))
    return {
        **theirs,
        "hub": cut(turned("hub steel", (0.36, 0.36, 0.365), rough=0.34), SAW["hub"]), "sawn hub": saw("hub", SAW["hub"]), "strut": cut(pressed("strut steel", (0.17, 0.165, 0.155)), SAW["hub"]),
        "sleeve": cut(oil(turned("sleeve steel", (0.23, 0.25, 0.28), rough=0.33), 0.35), SAW["sleeve"], window=True), "bright sleeve": cut(saw("teeth", (0.385, 0.38, 0.37)), SAW["sleeve"]),
        "sawn sleeve": saw("sleeve", SAW["sleeve"]), "sawn sill": saw("sill", (0.30, 0.29, 0.275)),
        "brass": cut(oil(L.aged_brass("Detail ring brass", unit=K), 0.4), SAW["brass"]), "sawn brass": saw("brass", SAW["brass"]),
        "gear": cut(oil(turned("gear steel", (0.36, 0.357, 0.35), rough=0.40), 0.35), SAW["gear"]), "sawn gear": S.temper(saw("gear", SAW["gear"]), 1.5),
        "cone": cut(oil(L.tempered_steel("Detail cone steel", field="object", peak=0.72, unit=K), 0.3, (0.85, 0.84, 0.80)), SAW["gear"]),
        "shaft": turned("shaft steel", (0.44, 0.44, 0.44)), "bearing steel": turned("bearing steel", (0.60, 0.60, 0.605)), "disc steel": turned("inertia disc", (0.46, 0.455, 0.445)),
        "black steel": L.cast_iron("Detail black stand", tone=(0.034, 0.034, 0.035), rust=0.05, unit=K), "cast iron": L.cast_iron("Detail fork iron", unit=K),
        "motor": L.tool_chest_paint("Detail motor paint", tone=(0.060, 0.105, 0.110), unit=K),
        "flywheel": cut(turned("flywheel iron", (0.30, 0.29, 0.28), rough=0.36), SAW["iron"]), "sawn iron": saw("iron", SAW["iron"]),
        "disc plate": cut(pressed("disc plate", (0.40, 0.39, 0.37)), SAW["strip"], 0.24), "plate": cut(turned("plate iron", (0.24, 0.25, 0.27), rough=0.34), SAW["plate"]), "sawn plate": saw("plate", SAW["plate"]),
        "cover": cut(pressed("stamped cover", (0.075, 0.105, 0.160), **dark), SAW["cover"]), "spring": cut(pressed("black spring", (0.125, 0.128, 0.136), **dark), SAW["cover"]),
    }


def build(how: str, samples: int) -> dict:
    """EP.79's scene, built by its own build(), with the two answers changed for as long as that takes."""
    import bpy

    from benchmarks.detail import gpu_guard, look, props
    from benchmarks.synchronizer import render_sync_film as F
    from benchmarks.synchronizer import sync_set as S

    theirs = S.materials, S.build_yard
    try:
        if how == "after":
            S.materials, S.build_yard = lambda: metals(theirs[0]()), lambda Mt, source=None: props.build()
        ctx = F.build(None, samples)
    finally:
        S.materials, S.build_yard = theirs
    if how != "before":
        print("IN_FILM steadied", sum(look.steady(mt) for mt in bpy.data.materials), "metals", flush=True)
    ctx["cards"] = gpu_guard.guard_after_reset(ctx["sc"])
    ctx["realism"].R = replace(F.DAYLIGHT, samples=0, still_samples=0)  # (exactly the samples asked for)
    ctx["sc"].cycles.samples = samples
    return ctx


def render(how: str, frames, samples: int, scale: float, out: Path, checks: bool = False) -> None:
    from benchmarks.synchronizer import render_sync_film as F
    from benchmarks.synchronizer import sync_timeline as tl

    out.mkdir(parents=True, exist_ok=True)
    ctx = build(how, samples)
    r = ctx["sc"].render
    r.resolution_x, r.resolution_y, r.resolution_percentage = round(F.FRAME[0] * scale), round(F.FRAME[1] * scale), 100
    segs = tl.segments()
    for f in frames:
        top, foot = FRAMES.get(f, (0.0, 1.0))
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0.0, 1.0, 1.0 - foot, 1.0 - top
        t0, st = time.time(), tl.frame_state(f, segs)
        F.render_one(ctx, f, segs, out / f"{how}-ep79-{f:04d}.png")
        rec = {"frame": f, "shot": st["segment"], "how": how, "seconds": round(time.time() - t0, 1)}
        if checks:  # the film's own: nothing through anything, nothing in the air
            F.pose_only(ctx, st)
            rec.update(clips=F.clip_check(ctx, st), gaps=F.contact_check(ctx, st))
        print("IN_FILM " + json.dumps(rec), flush=True)


def sheet(src: Path, dst: Path) -> int:
    """FRAMES in the three ways side by side, one JPEG; its size in bytes."""
    from benchmarks.detail import demo_still as D

    return D.sheet(src, dst / SHEET, [[(f"f{f}  {say}", f"{how}-ep79-{f:04d}") for how, say in HOW.items()] for f in FRAMES])


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--how", choices=tuple(HOW), default="after")
    a.add_argument("--frames", default=",".join(str(f) for f in FRAMES))
    a.add_argument("--samples", type=int, default=16)
    a.add_argument("--scale", type=float, default=1 / 3, help="of 1080 x 1920")
    a.add_argument("--checks", action="store_true", help="also run the film's own clip and contact checks on every frame")
    a.add_argument("--out", type=Path, default=Path("out"))
    a.add_argument("--sheet", nargs=2, type=Path, metavar=("DIR", "TO"), help="no Blender: the pictures in DIR side by side, as one JPEG in TO")
    a = a.parse_args(argv)
    if a.sheet:
        print({SHEET: sheet(*a.sheet)})
        return
    render(a.how, [int(f) for f in a.frames.split(",")], a.samples, a.scale, a.out.resolve(), a.checks)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
