"""EP.55 thumbnail (a photo, rendered on its own): the topic in one picture. In the footwell, the accelerator's long metal pad has slid
up and jammed under the trim (soap foam at its edges), the pedal held down with no foot on it; a pump bottle of soap
stands on the floor mat beside it (no foot: the pedal stays down on its own); a red warning glow from under the dash. 1080x1920 (the Short's cover) and 1280x720.

  blender -b -P benchmarks/pedal/render_pedal_thumb.py -- --source CAR.blend --out DIR [--samples N] [--res-scale S]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.lf02_moon import common as c
from benchmarks.pedal import pedal_geom as g
from benchmarks.pedal import pedal_timeline as tl
from benchmarks.pedal import render_pedal_film as rf


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--samples", type=int, default=128)
    p.add_argument("--res-scale", type=float, default=1.0)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = rf.build(a.source, a.samples)
    sc = ctx["sc"]
    S = ctx["S"]
    F, Bn = S["foot"], S["bench"]
    # the soap bottle moves from the bench to the footwell's floor mat
    holder = rf.PS.empty("Thumb bottle", F["root"], Matrix.Translation((0.1, 0.06, 0.012)) @ Matrix.Diagonal((1.1, 1.1, 1.1, 1.0)) @ Matrix.Rotation(0.5, 4, "Z") @ Matrix.Translation((-0.22, -0.2, 0.0)))
    for o in Bn["bottle"]:
        mw = o.matrix_basis.copy()
        o.parent = holder
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = mw
    # a red warning glow under the dash, aimed at the jam
    bpy.ops.object.light_add(type="AREA", location=g.world(g.FOOT_ORIGIN, (0.45, -0.25, 0.42)))
    red = bpy.context.object
    red.data.size, red.data.energy, red.data.color = 0.15, 6.0, (1.0, 0.08, 0.03)
    red.visible_camera = red.visible_glossy = red.visible_transmission = False
    red.rotation_euler = (Vector(g.world(g.FOOT_ORIGIN, g.along(g.LIP_S))) - red.location).to_track_quat("-Z", "Y").to_euler()
    views = {
        "thumb-1080x1920": ((1080, 1920), tl.fcam((0.12, -0.38, 0.2), (0.26, 0.02, 0.16), 30.0)),
        "thumb-1280x720": ((1280, 720), tl.fcam((0.1, -0.39, 0.2), (0.24, 0.03, 0.15), 26.0)),
    }
    f = 902                                                           # G1-stuck: the pad jammed, the pedal held down
    st = tl.frame_state(f)
    st = dict(st, foot_pose="off", soap=True, overlay=None, card=None, part=None)
    st["foot"] = dict(st["foot"], lifted=True, t=2.2)
    for name, (size, cam) in views.items():
        st["cam"] = dict(tl.resolve_cam(cam), roll=0.0)
        rf.place(ctx, st)
        c.show(Bn["bottle"], True)
        bpy.context.view_layer.update()
        sc.render.resolution_x, sc.render.resolution_y = round(size[0] * a.res_scale), round(size[1] * a.res_scale)
        sc.render.filepath = str(a.out / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("PEDAL_THUMB", name, flush=True)


if __name__ == "__main__":
    main()
