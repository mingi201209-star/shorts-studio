"""EP.50 a car hitting a moose: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920. The pinned CC0 sedan (a deep red here) on
EP.49's country highway (rollover/rural.py) under the same afternoon sky, and the scanned moose (moose_scan.py, CC BY) standing
broadside across its lane. Every state comes from the model (moose_motion.py) at the frame's simulated time: the car's travel, the
legs swept and folded by the bumper, the body's fall, its ride up the windscreen and over the roof and its roll, the windscreen cracking
where the body hits it, the roof giving its two centimetres. No text anywhere.

  blender -b -P benchmarks/moose/render_moose_3d.py -- --source CAR.blend --moose MOOSE.glb --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N]"""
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
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.moose import moose_motion as m  # noqa: E402
from benchmarks.moose import moose_scan as ms  # noqa: E402
from benchmarks.moose import moose_timeline as tl  # noqa: E402
from benchmarks.rollover import render_rollover_3d as rr  # noqa: E402

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
MOOSE_BOX = ((-1.33, -0.45, 0.0), (1.33, 0.6, 2.32))


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--moose", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in ("render_moose_3d.py", "moose_scan.py", "moose_motion.py", "moose_timeline.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in ("rollover/render_rollover_3d.py", "rollover/rural.py", "reentry_shield/film_dress.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


def build(source: Path, moose_glb: Path, samples: int):
    ctx = rr.build(source, samples)
    red = (0.32, 0.02, 0.02, 1)                                             # a deep red, so the brown moose reads against it
    for nd in bpy.data.materials["blue"].node_tree.nodes:                  # (the paint's colour feeds EP.49's dirt mix)
        if nd.type == "MIX":
            nd.inputs[6].default_value = red
    ctx["dirt"].outputs[0].default_value = 0.0
    for o in [ctx["dust"]] + [b["ob"] for b in ctx["bits"]] + list(ctx["gouges"]) + list(ctx["marks"]):
        o.hide_render = True
    mo = ms.load(moose_glb)
    ctx["moose"] = mo
    ctx["standing"] = mo["rig"].standing()
    return ctx


def car_matrix(st_m) -> Matrix:
    return Matrix.Translation((tl.XM, st_m["car_y"], 0.0))


def moose_matrix(st_m) -> Matrix:
    return (Matrix.Translation((tl.XM, st_m["y"], st_m["z"])) @ Matrix.Rotation(st_m["phi"], 4, "X") @
            Matrix.Translation((0.0, 0.0, -m.Z0)))


def leg_pose(t: float) -> tuple[dict, dict]:
    """The bumper sweeps the near legs from t = 0 and the far legs a few centimetres later; they fold at the knee as they go; once
    the body is off its feet they trail."""
    near = min(1.0, max(0.0, m.V0 * t / 0.55))
    far = min(1.0, max(0.0, (m.V0 * t - 0.28) / 0.55))
    sweep, fold = {}, {}
    for name in ms.LEGS:
        s = near if "near" in name else far
        sweep[name] = math.radians(72.0 if "near" in name else 58.0) * s
        fold[name] = -math.radians(60.0) * s
    return sweep, fold


def place(ctx, st):
    t = max(0.0, st["t"])
    sm = m.state(t)
    root = ctx["root"]
    root.matrix_world = car_matrix(sm)
    give = min(m.summary()["roof_give_m"], sm["f_n"] / m.K_ROOF) if sm["contact_y"] is not None else 0.0
    if t > m.summary()["first_glass_t"] + 0.03:
        give = m.summary()["roof_give_m"] * 0.6                    # it springs most of the way back; a little stays
    for d in ctx["gives"]:
        d.apply(give)
    cracked = m.summary()["first_glass_t"] is not None and t >= m.summary()["first_glass_t"]
    for o in ctx["wind"]:
        o.material_slots[0].material = ctx["crazed"] if cracked else ctx["clear"]
    for o in ctx["side"]:
        o.material_slots[0].material = ctx["clear"]
    mo = ctx["moose"]
    mo["ob"].matrix_world = moose_matrix(sm)
    sweep, fold = leg_pose(t)
    mo["rig"].pose(sweep, fold)
    cam = dict(st["cam"])
    shake = c.jitter(st["film_t"], 0.012 if 0.0 < t < 0.25 else 0.0)
    c.apply_cam(ctx["cam"], cam, clip=(0.05, 3000.0), shake=shake)
    bpy.context.view_layer.update()
    geom = ctx["geom"]
    lo, hi = (-ctx["hw"], -geom["tail"], 0.0), (ctx["hw"], geom["nose"], geom["roof"])
    info = {"t": round(t, 6), "car_y": round(sm["car_y"], 4), "car_mph": round(sm["car_v"] / m.MPH, 2),
            "moose_y": round(sm["y"], 4), "moose_z": round(sm["z"], 4), "moose_roll_deg": round(math.degrees(sm["phi"]), 2),
            "contact_kn": round(sm["f_n"] / 1000, 2), "contact_y": None if sm["contact_y"] is None else round(sm["contact_y"], 3),
            "legs_swept": round(sweep["front near"] / math.radians(72.0), 3), "windscreen": "cracked" if cracked else "intact",
            "roof_give_m": round(give, 4)}
    info["car_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], root.matrix_world, lo, hi)
    info["moose_box"] = hook_gate.project_box(ctx["sc"], ctx["cam"], mo["ob"].matrix_world, *MOOSE_BOX)
    info["subject_box"] = info["moose_box"]
    return info


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.moose, a.samples)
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
        print("MOOSE_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"moose-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(),
                                                                         "standing": ctx["standing"], "frames": out}, indent=1))


if __name__ == "__main__":
    main()
