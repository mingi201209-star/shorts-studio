"""EP.44 film renderer for every frame after the frozen opening (Blender, Cycles CPU), 1080x1920: the opening's pad set
(render_launch_3d.build: pad.py, the sky, the Atlantic), each shot's simulated time and camera (launch_film_timeline), the Olympic
pool and Bumper's viewing spot (launch_extra), the film grade. No text anywhere.

  blender -b -P benchmarks/launch_deluge/render_launch_film.py -- --out DIR [--frames A-B | --list f,g] [--res-scale S] [--samples N]"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.launch_deluge import launch_extra as ex  # noqa: E402
from benchmarks.launch_deluge import launch_film_timeline as tl  # noqa: E402
from benchmarks.launch_deluge import launch_motion as m  # noqa: E402
from benchmarks.launch_deluge import render_launch_3d as rl  # noqa: E402
from benchmarks.lf02_moon import common as c  # noqa: E402
from benchmarks.reentry_shield import film_dress  # noqa: E402

HERE = Path(__file__).resolve().parent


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
    h = hashlib.sha256()
    for f in ("render_launch_film.py", "launch_film_timeline.py", "launch_extra.py", "render_launch_3d.py", "pad.py", "launch_motion.py"):
        h.update(f.encode() + (HERE / f).read_bytes())
    for f in (HERE.parent / "reentry_shield/film_dress.py", HERE.parent / "identity/dummy.py"):
        h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def dress(ctx):
    """The land seen from far: patches of dry grass and sand in the scrub; the deluge's jets as broken spray, not solid tubes; the
    flame trench lit by the exhaust (orange, from the deflector)."""
    scrub = bpy.data.materials.get("Scrub")
    if scrub:
        nt = scrub.node_tree
        b = nt.nodes["Principled BSDF"]
        old = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 0.0004, 6.0
        rr = nt.nodes.new("ShaderNodeMapRange")
        rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = 0.45, 0.65
        nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.inputs["B"].default_value = (0.16, 0.14, 0.08, 1)
        if old:
            nt.links.new(old, mx.inputs["A"])
        else:
            mx.inputs["A"].default_value = b.inputs["Base Color"].default_value
        nt.links.new(rr.outputs["Result"], mx.inputs["Factor"])
        nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    spray = bpy.data.materials.get("Water spray")
    if spray:
        nt = spray.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Transmission Weight"].default_value = 0.0
        b.inputs["Roughness"].default_value = 0.6
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.noise_dimensions = "4D"
        nz.name = "Spray flow"
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 2.6, 14.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        rr = nt.nodes.new("ShaderNodeMapRange")
        rr.inputs["From Min"].default_value, rr.inputs["From Max"].default_value = 0.4, 0.62
        nt.links.new(nz.outputs["Fac"], rr.inputs["Value"])
        nt.links.new(rr.outputs["Result"], b.inputs["Alpha"])
        vol = nt.nodes.new("ShaderNodeVolumeScatter")         # the mist inside the jet: spray, not a solid tube
        vol.inputs["Density"].default_value = 0.35
        vol.inputs["Color"].default_value = (0.9, 0.93, 0.96, 1)
        nt.links.new(vol.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
        ctx["spray_flow"] = nz
    # the deck awash: a sheet of running water over the launcher's deck around the flame hole while the deluge flows
    wm = bpy.data.materials.new("Deck water")
    wm.use_nodes = True
    nt = wm.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.55, 0.62, 0.66, 1)
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Transmission Weight"].default_value = 0.6
    b.inputs["IOR"].default_value = 1.33
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.4, 10.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.5
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    foam = nt.nodes.new("ShaderNodeMapRange")
    foam.inputs["From Min"].default_value, foam.inputs["From Max"].default_value = 0.58, 0.7
    nt.links.new(nz.outputs["Fac"], foam.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs["A"].default_value = (0.55, 0.62, 0.66, 1)
    mx.inputs["B"].default_value = (0.95, 0.97, 1.0, 1)
    nt.links.new(foam.outputs["Result"], mx.inputs["Factor"])
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    hx, hy = rl.pad.HOLE
    bx, by = rl.pad.BASE[0] / 2, rl.pad.BASE[1] / 2
    sheet = []
    for (x0, x1, y0, y1) in ((-bx + 1, -hx / 2, -by + 1, by - 1), (hx / 2, bx - 1, -by + 1, by - 1), (-hx / 2, hx / 2, -by + 1, -hy / 2),
                             (-hx / 2, hx / 2, hy / 2, by - 1)):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=((x0 + x1) / 2, (y0 + y1) / 2, 0.06))
        o = bpy.context.object
        o.scale = (x1 - x0, y1 - y0, 1.0)
        o.data.materials.append(wm)
        o.hide_render = True
        sheet.append(o)
    ctx["deck_water"], ctx["deck_flow"] = sheet, nz
    bpy.ops.object.light_add(type="POINT", location=(0.0, 40.0, rl.pad.PAD_Z - 8.0))
    lp = bpy.context.object
    lp.data.color, lp.data.shadow_soft_size = (1.0, 0.45, 0.12), 3.0
    ctx["trench_lamp"] = lp


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = rl.build(a.samples)
    sc = ctx["sc"]
    sc.render.resolution_x, sc.render.resolution_y = round(rl.FRAME[0] * a.res_scale), round(rl.FRAME[1] * a.res_scale)
    pool = ex.pool()
    view = ex.viewer()
    film_dress.grade(sc, bloom=(1.5, 0.22, 0.6), dispersion=0.01, haze=((0.55, 0.65, 0.78), 150.0, 5000.0, 0.55))
    dress(ctx)
    segs = tl.segments()
    a0, b0 = (int(v) for v in a.frames.split("-"))
    frames = [int(v) for v in a.list.split(",")] if a.list else list(range(a0, b0 + 1))
    if min(frames) < tl.OPENING_FRAMES:
        raise SystemExit("frames before 128 are the frozen opening (render_launch_3d.py)")
    out = []
    for f in frames:
        t0 = time.time()
        st = tl.frame_state(f, segs)
        for o in pool:
            o.hide_render = not st.get("pool")
        sc.view_settings.exposure = -1.7 + st.get("exposure", 0.0)
        ctx["trench_lamp"].data.energy = 5.0e6 * min(1.0, max(0.0, st["t"] + 0.5)) if st.get("trench_light") else 0.0
        info = rl.place(ctx, st)
        if "spray_flow" in ctx:                                 # the spray streams (its noise moves with time)
            ctx["spray_flow"].inputs["W"].default_value = 2.5 * st["film_t"]
        for o in ctx["deck_water"]:
            o.hide_render = not m.water_on(st["t"])
        ctx["deck_flow"].inputs["W"].default_value = 1.5 * st["film_t"]
        if st.get("shake"):                                     # the roar shaking the camera
            ctx["cam"].location += c.jitter(st["film_t"], st["shake"])
        info.update(ex.place_viewer(view, st, bool(st.get("bumper"))))
        info.update({"pool": bool(st.get("pool")), "pool_fill": round(ex.pool_fill(), 4) if st.get("pool") else None, "u": round(st["u"], 5)})
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st["segment"], "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("LAUNCH_FILM_FRAME " + json.dumps(rec), flush=True)
    (a.out / f"launch-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out}, indent=1))


if __name__ == "__main__":
    main()
