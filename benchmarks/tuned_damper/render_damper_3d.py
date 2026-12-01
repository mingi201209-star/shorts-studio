"""EP.39 skyscraper tuned mass damper: 100 % 3D renderer (Blender, Cycles CPU). A typhoon at night: house exposure and AgX Punchy,
a dim storm sky, the city's and the tower's lit windows, lightning. The opening (EP.38's teaser) was made first; the rest of the
film was added later without changing what the opening's frames see (every new part is hidden from the render outside its shot).
Everything that moves comes from damper_motion: the tower's sway (exaggerated SWAY_X times in the outside shots that say so), the
ball's swing, the gusts, the cables' pull, the dampers' heat, the office lamp. No text anywhere."""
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
from benchmarks.identity import dummy, xray  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.tuned_damper import damper_more as dm2  # noqa: E402
from benchmarks.tuned_damper import damper_motion as m  # noqa: E402
from benchmarks.tuned_damper import damper_parts as dp  # noqa: E402
from benchmarks.tuned_damper import damper_timeline as tl  # noqa: E402

FRAME = (1080, 1920)


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def area(name, loc, target, size, energy, colour):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.size = size
    ob.data.energy = energy
    ob.data.color = colour
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def main():
    args = arguments()
    args.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 16
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.15
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.05, 0.07, 0.10, 1)
    bg.inputs["Strength"].default_value = 1.0
    bpy.ops.object.light_add(type="SUN")
    moon = bpy.context.object
    moon.data.energy, moon.data.angle = 0.6, 0.2
    moon.data.color = (0.6, 0.7, 0.9)
    moon.rotation_euler = (0.7, 0.3, 0.8)

    mt = dp.mats()
    dp_city = dp.city(mt)
    tw = dp.tower(mt)
    dm = dp.damper(mt)
    for ob in dm["static"] + dm["frame"] + [dm["ball"], dm["bumper"]["root"]] + dm["cables"] + \
            [d["body"] for d in dm["dampers"]] + [d["rod"] for d in dm["dampers"]]:
        ob.parent = tw["root"]
    clouds = dp.clouds(mt)
    rain = dp.rain(mt)
    bolt = dp.bolt(mt)
    flash = area("Lightning flash", (-220.0, 60.0, 600.0), (0.0, 0.0, 400.0), 80.0, 0.0, (0.8, 0.88, 1.0))
    deck_key = area("Deck key", (8.0, -10.0, dp.DECK_Z + 14.0), (0.0, 0.0, dp.BALL_Z), 8.0, 9000.0, (1.0, 0.86, 0.66))
    deck_key.parent = tw["root"]
    deck_fill = area("Deck fill", (-12.0, 6.0, dp.DECK_Z + 6.0), (0.0, 0.0, dp.BALL_Z), 6.0, 2500.0, (0.6, 0.75, 1.0))
    deck_fill.parent = tw["root"]
    crown = area("Crown wash", (40.0, -60.0, 430.0), (0.0, 0.0, 470.0), 20.0, 1.2e6, (0.9, 0.95, 1.0))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    # the rest of the film's parts (hidden unless their shot shows them)
    bal = dm2.balance(mt)
    meas = dm2.measure(mt)
    gust = dm2.arrow("Gust", (0.55, 0.80, 1.0), r=3.2, strength=5.0)
    pull = dm2.arrow("Pull", (1.0, 0.06, 0.04), r=0.22, strength=9.0)
    ghost = dm2.ghost(tw["parts"])
    off = dm2.office(mt)
    mark = dm2.marker(mt)
    for ob in meas["all"] + [pull["root"], off["lamp_root"]] + [ob for ob in off["parts"] if ob.parent is None] + \
            [d["root"] for d in off["workers"]] + mark["all"] + [bpy.data.objects["Office fill"]]:
        ob.parent = tw["root"]
    new_parts = bal["all"] + meas["all"] + gust["all"] + pull["all"] + ghost["all"] + off["all"] + mark["all"]
    mech = [ob for ob in dm["ball"].children] + dm["cables"] + dm["frame"] + [d["body"] for d in dm["dampers"]] + [d["rod"] for d in dm["dampers"]]
    spared = dp_city + clouds + rain + [bolt]
    xr = xray.Xray(mechanism=mech, spared=spared)
    thermal = xray.thermal_material()
    damper_obs = [d["body"] for d in dm["dampers"]] + [d["rod"] for d in dm["dampers"]]
    segs_all = tl.segments()
    t0_of = {s_["label"]: s_["sim0"] for s_ in segs_all}

    def show(obs, on):
        for ob in obs:
            ob.hide_render = not on

    def place_rest(sh, st):
        """The rest of the film's state for this frame (every new part off unless its shot shows it). Returns its telemetry."""
        info = {}
        show(new_parts, False)
        k = sh.get("sway", 0.0)
        if k:                                                   # outside: the sway exaggerated k times, the tower leaning from its base
            tw["root"].location = (0.0, 0.0, 0.0)
            tw["root"].rotation_euler = (0.0, math.atan(k * st["tower"] / dp.H), 0.0)
            info.update({"sway_x": k, "top_shown_m": round(k * st["tower"], 4)})
        else:
            tw["root"].rotation_euler = (0.0, 0.0, 0.0)
        if sh.get("scale"):                                     # the balance tips toward the ball as the shot goes
            show(bal["all"], True)
            tip = math.radians(dm2.TIP_DEG) * tl._smooth(min(1.0, max(0.0, (sh["shot_t"] - 0.3) / 1.4)))
            piv = bal["beam_root"].location
            bal["beam_root"].rotation_euler = (0.0, -tip, 0.0)
            bal["ball_hang"].location = (piv.x - dm2.ARM * math.cos(tip), piv.y, piv.z - dm2.ARM * math.sin(tip))
            bal["pan_hang"].location = (piv.x + dm2.ARM * math.cos(tip), piv.y, piv.z + dm2.ARM * math.sin(tip))
            info.update({"tip_deg": round(math.degrees(tip), 4), "cars": len(bal["cars"]), "ball_t": m.TMD_KG / 1e3,
                         "cars_t": len(bal["cars"]) * m.CAR_KG / 1e3})
        rel = st["ball_rel"]
        th = math.asin(max(-0.3, min(0.3, rel / m.CABLE_L)))
        rise = m.CABLE_L * (1 - math.cos(th))
        if sh.get("measure"):                                   # down cable 0, from the frame to the ball's hitch
            from mathutils import Vector
            c = dm["cables"][0]
            out = Vector((math.cos(c["a"]), math.sin(c["a"]), 0.0)) * 0.45
            top = Vector((1.2 * math.cos(c["a"]), 1.2 * math.sin(c["a"]), dp.FRAME_Z)) + out
            bot = Vector((rel, 0.0, dp.BALL_Z + rise + m.BALL_R + 0.4)) + Vector((0.35 * math.cos(c["a"]), 0.35 * math.sin(c["a"]), 0.0)) + out
            g = min(1.0, max(0.0, (sh["shot_t"] - 0.25) / 1.5))
            d = bot - top
            ln = meas["line"]
            ln.location = top + d * (g / 2)
            ln.scale = (1.0, 1.0, max(1e-3, d.length * g))
            ln.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
            for tk, at in zip(meas["ticks"], (top, bot)):
                tk.location = at
                tk.rotation_euler = ln.rotation_euler
            show([ln, meas["ticks"][0]], g > 0)
            show([meas["ticks"][1]], g >= 1.0)
            info.update({"measure_frac": round(g, 4), "cable_m": round(d.length, 3)})
        if sh.get("gust"):                                      # the gusts' push on the tower's west face, at the crown
            f = m.force_frac(st["t"])
            ln_ = 20.0 + 40.0 * max(0.0, f)
            face_x = -27.0 + k * st["tower"] * 440.0 / dp.H
            gust["root"].location = (face_x - 8.0 - ln_ - gust["r"] * 5.0, -10.0, 430.0)
            gust["root"].rotation_euler = (0.0, 0.0, 0.0)
            gust["shaft"].scale = (1.0, 1.0, ln_)
            gust["shaft"].location = (ln_ / 2, 0.0, 0.0)
            gust["head"].location = (ln_ + gust["r"] * 2.5, 0.0, 0.0)
            show(gust["all"], True)
            info.update({"gust_frac": round(f, 4), "gust_arrow_m": round(ln_, 3)})
        if sh.get("pull"):                                      # the cables' pull on the tower, at the frame: toward the ball
            kn = m.cable_pull_kn(st["t"])
            ln_ = 0.4 + 6.0 * abs(kn) / (m.TMD_KG * m.G * m.BALL_SWING / m.CABLE_L / 1000.0)
            pull["root"].location = (0.0, -4.4, dp.FRAME_Z - 0.4)
            pull["root"].rotation_euler = (0.0, 0.0, 0.0 if kn >= 0 else math.pi)
            pull["shaft"].scale = (1.0, 1.0, ln_)
            pull["shaft"].location = (ln_ / 2, 0.0, 0.0)
            pull["head"].location = (ln_ + pull["r"] * 2.5, 0.0, 0.0)
            show(pull["all"], True)
            info.update({"pull_kn": round(kn, 2), "pull_arrow_m": round(ln_, 3)})
        if sh.get("ghost"):                                     # the sway without the ball, for the same storm
            gx = m.ghost_x(st["t"])
            ghost["root"].rotation_euler = (0.0, math.atan(k * gx / dp.H), 0.0)
            show(ghost["all"], True)
            info.update({"ghost_top_shown_m": round(k * gx, 4), "ghost_ratio": round(1.0 / (1.0 - m.reduction_broadband()), 4)})
        if sh.get("office"):
            show(off["all"], True)
            tilt = m.lamp_tilt(st["t"])
            off["lamp_root"].rotation_euler = (0.0, tilt, 0.0)
            for i, d in enumerate(off["workers"]):              # typing (the two on the right), one sipping, one reading
                dummy.pose(d, seated=True)
                d["shoulder_L"].rotation_euler = (1.05, 0.0, 0.0)
                d["shoulder_R"].rotation_euler = (1.05, 0.0, 0.0)
                d["elbow_L"].rotation_euler = (0.55 + 0.06 * math.sin(2 * math.pi * 3.1 * sh["film_t"] + i), 0.0, 0.0)
                d["elbow_R"].rotation_euler = (0.55 + 0.06 * math.sin(2 * math.pi * 2.7 * sh["film_t"] + 2 * i), 0.0, 0.0)
                d["head"].rotation_euler = (0.12 + 0.03 * math.sin(0.9 * sh["film_t"] + i), 0.0, 0.08 * math.sin(0.5 * sh["film_t"] + 3 * i))
            info.update({"lamp_tilt_deg": round(math.degrees(tilt), 5), "water_level": "flat"})
        if sh.get("shrug"):
            info["bumper"] = "shrugging" if sh["shot_t"] > 1.55 else "pointing"
        if sh.get("marker"):
            show(mark["all"], True)
            ln_ = mark["y"] - m.BALL_R
            mark["pointer"].location = (rel, m.BALL_R + ln_ / 2, dp.BALL_Z + rise)
            mark["tip"].location = (rel, mark["y"], dp.BALL_Z + rise)
            info.update({"pointer_x_m": round(rel, 4), "swing_ft": round(abs(rel) / dm2.FT, 3)})
        return info

    def place(sh):
        t = sh["t"]
        st = m.state(t)
        tw["root"].location = (st["tower"], 0.0, 0.0)          # the top floors' sway (the base barely moves; shown rigid)
        rel = st["ball_rel"]
        th = math.asin(max(-0.3, min(0.3, rel / m.CABLE_L)))
        dm["ball"].location = (rel, 0.0, dp.BALL_Z + m.CABLE_L * (1 - math.cos(th)))
        hitch = Vector((rel, 0.0, dp.BALL_Z + m.CABLE_L * (1 - math.cos(th)) + m.BALL_R + 0.4))
        for c in dm["cables"]:
            top = Vector((1.2 * math.cos(c["a"]), 1.2 * math.sin(c["a"]), dp.FRAME_Z))
            bot = hitch + Vector((0.35 * math.cos(c["a"]), 0.35 * math.sin(c["a"]), 0.0))
            d = top - bot
            c.location = (top + bot) / 2
            c.scale = (1.0, 1.0, d.length)
            c.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        ring = Vector((rel, 0.0, dp.BALL_Z - m.BALL_R + 0.2))
        for d in dm["dampers"]:
            foot = Vector((4.6 * math.cos(d["a"]), 4.6 * math.sin(d["a"]), dp.DECK_Z + 0.6))
            top = ring + Vector((1.5 * math.cos(d["a"]), 1.5 * math.sin(d["a"]), 0.0))
            v = top - foot
            q = v.to_track_quat("Z", "Y").to_euler()
            n = v.normalized()
            d["body"].location = foot + n * 1.1
            d["body"].rotation_euler = q
            d["rod"].location = top - n * 0.8
            d["rod"].rotation_euler = q
        lean = 0.04 * math.sin(2 * math.pi * t / m.T_B)
        dummy.pose(dm["bumper"], seated=False, lean=lean, thumbs_up=0.0)
        b = dm["bumper"]
        b["root"].rotation_euler = (0.0, 0.0, 0.35)
        for side, sx in (("L", -1), ("R", 1)):
            b[f"shoulder_{side}"].location = (sx * 0.24, 0.0, 0.52)
        b["head"].rotation_euler.y = 0.0
        if sh.get("shrug"):                                    # points back at the ball, then turns to us and shrugs ("I asked.")
            u_pt = min(1.0, max(0.0, sh["shot_t"] / 0.35))
            u_sh = min(1.0, max(0.0, (sh["shot_t"] - 1.55) / 0.3))
            b["root"].rotation_euler = (0.0, 0.0, -2.47)               # facing the camera, the ball behind his left shoulder
            if u_sh <= 0:                                          # left arm thrown back over the shoulder at the ball, looking at it
                b["shoulder_L"].rotation_euler = (0.7 + (-2.37 - 0.7) * u_pt, -0.77 * u_pt, 0.0)
                b["elbow_L"].rotation_euler = (0.7 + (0.2 - 0.7) * u_pt, 0.0, 0.0)
                b["head"].rotation_euler = (0.0, 0.0, 0.55 * u_pt)
            else:                                                  # shoulders up, forearms out, palms up, head tilted
                for side, sx in (("L", -1), ("R", 1)):
                    b[f"shoulder_{side}"].location = (sx * 0.24, 0.0, 0.52 + 0.05 * u_sh)
                    b[f"shoulder_{side}"].rotation_euler = (0.7 + (0.2 - 0.7) * u_sh, -sx * 0.35 * u_sh, -sx * 0.5 * u_sh)
                    b[f"elbow_{side}"].rotation_euler = (0.7 + (1.5 - 0.7) * u_sh, 0.0, 0.0)
                b["head"].rotation_euler = (0.08 * u_sh, 0.28 * u_sh, 0.0)
        for c in clouds:
            x, y, z = c["at"]
            c.location = (x + c["v"] * sh["film_t"] * 4.0, y, z)
            c.scale = (c["r"], c["r"] * 0.8, c["r"] * 0.35)
        on = bool(sh.get("lightning"))
        flash.data.energy = 4.0e8 if on else 0.0
        bolt.location = (-160.0, 220.0, 640.0) if on else (0.0, 0.0, -5000.0)
        st["rest"] = place_rest(sh, st)
        return st

    def place_rain(loc, fwd, sh=None):
        later = sh is not None and sh["segment"] not in ("A1-storm", "A2-ball")      # later shots: the rain falls (and blows in a gust)
        blow = later and bool(sh.get("gust"))
        for k, r in enumerate(rain):
            u = r["u"]
            ctr = loc + fwd * (3.0 + 30.0 * u[0])
            zf = ((u[1] * 7.3 + u[2] * 3.1 - (sh["film_t"] * 1.2 if later else 0.0)) % 1.0 - 0.5) * 30.0
            xf = (u[1] - 0.5) * 30.0 + ((sh["film_t"] * 25.0) % 30.0 if blow else 0.0)
            r.location = (ctr.x + ((xf + 15.0) % 30.0 - 15.0 if blow else xf), ctr.y + (u[2] - 0.5) * 30.0, ctr.z + zf)
            r.rotation_euler = (0.25, -0.9, 0.0) if blow else (0.25, 0.0, 0.0)

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        st = place(sh)
        c = sh["cam"]
        loc, tgt = Vector(c["loc"]), Vector(c["target"])
        if c["rel"] == "tower":
            loc.x += st["tower"]
            tgt.x += st["tower"]
        shake = 0.0 if c["rel"] == "tower" else 0.35 * math.sin(23.0 * sh["film_t"]) * math.sin(7.0 * sh["film_t"])
        loc.z += shake
        dd = cam.data
        dd.sensor_fit, dd.sensor_width, dd.lens, dd.clip_start, dd.clip_end = "HORIZONTAL", 36.0, c["lens"], 0.05, 9000.0
        dd.dof.use_dof = False
        base.set_camera(cam, loc, tgt)
        if c["rel"] == "tower" or sh["variant"] == "scale":        # no rain indoors (nor on the balance's dry stage)
            for r in rain:
                r.location = (0.0, 0.0, -5000.0)
        else:
            place_rain(loc, (tgt - loc).normalized(), sh)
        xr_on = bool(sh.get("xray"))
        xr.set(xr_on, glow_strength=2.2)
        crown.data.energy = 1.5e5 if xr_on else 1.2e6              # the crown's floodlight would wash the see-through glass out
        if xr_on and sh.get("thermal"):                        # the dampers' heat as a thermal camera shows it; the rest cold blue
            hot = m.heat_shown(t0_of[sh["segment"]], sh["t"])
            blue = xray.blueprint_material()
            for ob in mech:
                for slot in ob.material_slots:
                    slot.material = blue
            for ob in damper_obs:
                ob.color = (hot * (1.0 if "body" in ob.name else 0.75), 0.0, 0.0, 1.0)
                for slot in ob.material_slots:
                    slot.material = thermal
            st["rest"]["heat"] = round(hot, 4)
        bpy.context.view_layer.update()
        if sh["variant"] == "storm":
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), (-27.0 + st["tower"], -27.0, 420.0), (27.0 + st["tower"], 27.0, 500.0))
        elif sh["variant"] == "scale":
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), tuple(a + b for a, b in zip(tl.SC, (-36.0, -14.0, 0.0))), tuple(a + b for a, b in zip(tl.SC, (44.0, 14.0, 30.0))))
        elif sh["variant"] == "office":
            box = hook_gate.project_box(scene, cam, tw["root"].matrix_world, (-4.8, -18.4, dm2.OFFICE_Z), (4.8, -16.8, dm2.OFFICE_Z + 1.6))
        else:
            box = hook_gate.project_box(scene, cam, dm["ball"].matrix_world, (-m.BALL_R, -m.BALL_R, -m.BALL_R - 1.0), (m.BALL_R, m.BALL_R, m.BALL_R + 0.6))
        info = {"variant": sh["variant"], "t": round(sh["t"], 6), "tower": round(st["tower"], 5), "ball_rel": round(st["ball_rel"], 5),
                "lightning": bool(sh.get("lightning")), "subject_box": box}
        if st["rest"]:
            info["rest"] = st["rest"]
        if xr_on:
            info["xray"] = True
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return info

    segs = segs_all
    a0, b0 = (int(v) for v in args.frames.split("-"))
    frames = [int(v) for v in args.list.split(",")] if args.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        sh = tl.frame_state(f, segs)
        part = render(sh, args.out / f"frame_{f:05d}.png")
        info = {"frame": f, "segment": sh["segment"], "split": False, "parts": [part], "render_seconds": round(time.time() - t0, 1)}
        out.append(info)
        print("DAMPER_FRAME " + json.dumps(info), flush=True)
    (args.out / f"damper-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                             "frames": out}, indent=1))


if __name__ == "__main__":
    main()
