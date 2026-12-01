"""EP.41 lightning strike: 100 % 3D renderer (Blender, Cycles CPU). Night in a storm: house exposure and AgX Punchy, a dark blue
sky between cloud decks, rain streaking past, the bolt's flash lighting everything. The airliner is EP.40's. For now the opening
(EP.40's teaser); the rest of the film is added later without changing what the opening's frames see. Everything that moves comes
from lightning_motion: the strokes' flicker, the attachment's glow, the sparks; the clouds and rain stream past at cruise speed.
No text anywhere."""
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
from benchmarks.bird_strike import bird_motion as bm  # noqa: E402
from benchmarks.bird_strike import bird_parts as bp  # noqa: E402
from benchmarks.identity import dummy, xray  # noqa: E402
from benchmarks.plane_lightning import lightning_more as lm  # noqa: E402
from benchmarks.plane_lightning import lightning_motion as m  # noqa: E402
from benchmarks.plane_lightning import lightning_parts as lp  # noqa: E402
from benchmarks.plane_lightning import lightning_timeline as tl  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402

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


def main():
    args = arguments()
    args.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.view_settings.exposure = 0.15
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.06, 0.08, 0.13, 1)
    bpy.ops.object.light_add(type="SUN")
    moon = bpy.context.object
    moon.data.energy, moon.data.angle, moon.data.color = 1.6, 0.3, (0.6, 0.7, 0.95)
    moon.rotation_euler = (0.6, 0.2, 2.6)

    mt = bp.mats()
    plane = bp.airliner(mt)
    left = bp.engine(mt)
    right = bp.engine(mt, at=(-bm.ENGINE[0], bm.ENGINE[1], bm.ENGINE[2]), name="Right engine", detailed=False)
    for e in (left, right):                                       # cruise: a dim glow in the cabin windows and the strobes
        pass
    bpy.ops.object.light_add(type="AREA", location=(-20.0, -10.0, 45.0))
    fill = bpy.context.object                                         # the storm's dim glow on the plane's top
    fill.name = "Storm fill"
    fill.data.size, fill.data.energy, fill.data.color = 60.0, 6.0e4, (0.55, 0.65, 0.9)
    fill.rotation_euler = (Vector((0.0, -10.0, 0.0)) - fill.location).to_track_quat("-Z", "Y").to_euler()
    sky = lp.storm()
    bolt = lp.bolt()
    bpy.ops.object.light_add(type="AREA", location=(-30.0, 60.0, 120.0))
    flash = bpy.context.object
    flash.name = "Flash"
    flash.data.size, flash.data.energy, flash.data.color = 60.0, 0.0, (0.8, 0.88, 1.0)
    flash.rotation_euler = (Vector((0.0, 0.0, 0.0)) - flash.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.light_add(type="POINT", location=m.NOSE)
    nose_light = bpy.context.object
    nose_light.name = "Attachment light"
    nose_light.data.shadow_soft_size = 0.2
    bpy.ops.object.light_add(type="POINT", location=m.TAIL)
    tail_light = bpy.context.object
    tail_light.name = "Exit light"
    cabin = bp.emissive("Cabin glow", (1.0, 0.85, 0.6), 1.2)
    for ob in plane["parts"]:
        if ob.name.startswith("Cabin window"):
            ob.data.materials[0] = cabin
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    # the rest of the film's parts (hidden unless their shot shows them; the opening's frames never see them)
    wb = lm.wing_bolt()
    bd = lm.beads()
    cc = lm.cage_and_cabin()
    pnl = lm.copper_panel()
    tank = lm.wing_tank()
    cut = lm.cutaway()
    lab = lm.lab()
    seat = lm.hair_seat(plane["parts"])
    new_parts = wb["all"] + bd["beads"] + cc["all"] + pnl["all"] + tank["all"] + cut["all"] + lab["all"] + seat["all"]
    skin_names = ("Fuselage", "Cabin window", "Door outline", "Windscreen", "Beacon")
    skin = [ob for ob in plane["parts"] if ob.name.startswith(skin_names)]
    plane_all = plane["parts"] + left["parts"] + left["fan_parts"] + right["parts"] + right["fan_parts"]
    carbon = pnl["carbon"]
    saved_mats = {ob.name: [sl.material for sl in ob.material_slots] for ob in plane_all}
    win_mat = list(seat["window"].data.materials)
    xr = xray.Xray(mechanism=[tank["tank"]], spared=wb["channel"] + [wb["spot"]] + bolt["channel"] + [bolt["spot"], bolt["exit"]] + sky["rain"])
    nose_in = [ob for ob in bolt["channel"] if ob.name in ("Bolt in", "Bolt fork 0", "Bolt fork 1", "Bolt fork 2")]

    def show(obs, on):
        for ob in obs:
            ob.hide_render = not on

    def set_strength(mat, v):
        mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = v

    def place_rest(sh, t, g, on):
        """The rest of the film's state for this frame (every new part off unless its shot shows it). Returns its telemetry."""
        info = {}
        show(new_parts, False)
        seat["hole"].show_render = False
        for k, mt_ in enumerate(win_mat):
            seat["window"].data.materials[k] = mt_
        for ob in plane_all:                                           # carbon skin only in its shot
            for k, sl in enumerate(ob.material_slots):
                if sl.material is not saved_mats[ob.name][k]:
                    sl.material = saved_mats[ob.name][k]
        show(plane_all, True)
        if sh["segment"] in ("A1-storm", "A2-nose"):
            return info
        v = sh["variant"]
        if v != "plane":                                               # the panel, the cut-away, the lab: the plane's bolt is far away
            show(bolt["channel"] + [bolt["spot"], bolt["exit"]] + bolt["sparks"], False)
            flash.data.energy = nose_light.data.energy = tail_light.data.energy = 0.0
            show(plane_all, False)
        if sh.get("wing_bolt"):                                        # this time it attaches at the wingtip
            show(nose_in + [bolt["spot"]] + bolt["sparks"], False)
            nose_light.data.energy = 0.0
            show(wb["channel"] + [wb["spot"], wb["light"]], on)
            set_strength(wb["material"], 25.0 * g if on else 0.0)
            wb["light"].data.energy = 400.0 * g if on else 0.0
            info["attach"] = "wingtip"
        elif v == "plane":
            info["attach"] = "nose"
        if sh.get("beads") and on:                                     # the current's path over the skin, nose to tail
            show(bd["beads"], True)
            set_strength(bd["material"], 10.0 + 40.0 * g)
            for ob in bd["beads"]:
                s_ = (ob["phase"] + sh["shot_t"] * ob["speed"]) % 1.0
                ob.location = lm.bead_path(s_, ob["phi"])
                ob.rotation_euler = (0.0, 0.0, 0.0)
            info["beads"] = len(bd["beads"])
        if sh.get("cage"):
            show(skin, False)
            show(cc["all"], True)
            set_strength(cc["glow"], 2.0 + 10.0 * g)
            info["cage"] = True
        if sh.get("carbon"):
            for ob in plane_all:
                for sl in ob.material_slots:
                    if sl.material and sl.material.name in ("Airliner white", "Airliner belly grey", "Wing grey"):
                        sl.material = carbon
            info["carbon"] = True
        if v == "panel":
            show(pnl["all"], True)
            show([pnl["bolt"], pnl["spot"], pnl["hot"]], on)
            set_strength(pnl["copper"], (2.0 + 30.0 * g) if on else 0.0)
            pnl["hot"].data.energy = 120.0 * g if on else 0.0
            info["mesh_glow"] = round(g, 4)
        if sh.get("xray"):
            show(tank["all"], True)
            info["tank"] = True
        if v == "cut":
            show(cut["all"], True)
            for ob in cut["sparks"]:
                age = (sh["shot_t"] * 0.9 + ob["delay"]) % 0.5
                h = cut["heads"][ob["home"]].location
                ob.location = h + Vector(ob["dir"]) * ob["speed"] * age * 0.35 + Vector((0.0, 0.0, 0.03))
            cut["zap"].data.energy = 60.0 * g
            info.update({"sparks_outside": len(cut["sparks"]), "spark_inside": False})
        if v == "lab":
            show([ob for ob in lab["all"] if ob not in lab["arcs"] + lab["sparks"]], True)
            show(lab["arcs"], on)
            set_strength(lab["arc_mt"], 30.0 * g if on else 0.0)
            lab["arc_light"].data.energy = 3000.0 * g if on else 0.0
            for k, ob in enumerate(lab["sparks"]):
                age = t - (k % 4) * 0.06
                ob.hide_render = not (on and 0.0 <= age <= 0.3)
                ob.location = lab["top"] + Vector(ob["dir"]) * ob["speed"] * max(0.0, age) * 0.5
            info.update({"arc": on, "test_ka": m.TEST_KA})
        if sh.get("window"):
            show(seat["all"], True)
            seat["hole"].show_render = True
            seat["window"].data.materials[0] = seat["clear"]
            b = seat["bumper"]
            dummy.pose(b, seated=True)
            b["head"].rotation_euler = (0.0, 0.0, 0.0)
            for side in ("L", "R"):
                b[f"shoulder_{side}"].location = ((-1 if side == "L" else 1) * 0.24, 0.0, 0.52)
            pose = "calm"
            if sh.get("hair"):                                         # pats his head (the hair that stood up)
                u = min(1.0, max(0.0, (sh["shot_t"] - 0.15) / 0.35))
                for side, sx in (("L", -1), ("R", 1)):
                    b[f"shoulder_{side}"].rotation_euler = (0.7 + (2.8 - 0.7) * u, sx * -0.2 * u, sx * -0.9 * u)
                    b[f"elbow_{side}"].rotation_euler = (0.7 + (1.2 - 0.7) * u + 0.12 * math.sin(2 * math.pi * 3.0 * sh["shot_t"]) * u, 0.0, 0.0)
                pose = "hands on head"
            if sh.get("bald"):                                         # hands down, palms up: no hair
                u = min(1.0, max(0.0, (sh["shot_t"] - 0.1) / 0.3))
                for side, sx in (("L", -1), ("R", 1)):
                    b[f"shoulder_{side}"].location = (sx * 0.24, 0.0, 0.52 + 0.05 * u)
                    b[f"shoulder_{side}"].rotation_euler = (0.7 + (0.2 - 0.7) * u, -sx * 0.35 * u, -sx * 0.5 * u)
                    b[f"elbow_{side}"].rotation_euler = (0.7 + (1.5 - 0.7) * u, 0.0, 0.0)
                b["head"].rotation_euler = (0.08 * u, 0.28 * u, 0.0)
                pose = "shrug"
            info["bumper"] = pose
        return info

    def place(sh):
        t = sh["t"]
        g = m.glow(t)
        on = m.attached(t)
        bolt["material"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 25.0 * g if on else 0.0
        for ob in bolt["channel"] + [bolt["spot"], bolt["exit"]]:
            ob.hide_render = not on
        flash.data.energy = 2.5e6 * g if on else 0.0
        nose_light.data.energy = tail_light.data.energy = 300.0 * g if on else 0.0
        for k, s in enumerate(bolt["sparks"]):
            age = t - (k % 4) * 0.08
            s.hide_render = not (0.0 <= age <= 0.25 and on)
            s.location = Vector(m.NOSE) + Vector(s["dir"]) * s["speed"] * max(0.0, age) * 0.4
        a = bm.fan_angle(t) * 0.3
        left["fan"].rotation_euler = (0.0, a, 0.0)
        right["fan"].rotation_euler = (0.0, a + 0.3, 0.0)
        y = -m.V_AIR * (sh["film_t"] if not sh.get("slow") else t)    # the clouds stream past at cruise speed
        sky["root"].location = (0.0, (y % 5000.0) - 2500.0, 0.0)
        out = {"glow": round(g, 4), "current_ka": round(m.current_ka(t), 3), "attached": on}
        rest = place_rest(sh, t, g, on)
        if rest:
            out["rest"] = rest
        return out

    def place_rain(loc, fwd, film_t):
        for k, r in enumerate(sky["rain"]):
            r.hide_render = k >= 220
            u = r["u"]
            ctr = loc + fwd * (4.0 + 26.0 * u[0])
            dy = (u[1] * 31.7 - film_t * 9.0) % 1.0
            r.location = (ctr.x + (u[1] - 0.5) * 24.0, ctr.y + (dy - 0.5) * 40.0, ctr.z + (u[2] - 0.5) * 24.0)
            r.rotation_euler = (0.08, 0.0, 0.0)

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        info = place(sh)
        c = sh["cam"]
        dd = cam.data
        dd.sensor_fit, dd.sensor_width, dd.lens, dd.clip_start, dd.clip_end = "HORIZONTAL", 36.0, c["lens"], 0.05, 20000.0
        dd.dof.use_dof = False
        loc, tgt = Vector(c["loc"]), Vector(c["target"])
        base.set_camera(cam, loc, tgt)
        place_rain(loc, (tgt - loc).normalized(), sh["film_t"])
        if sh["variant"] == "lab":                                    # indoors: no rain
            for r in sky["rain"]:
                r.hide_render = True
        xr_on = bool(sh.get("xray"))
        xr.set(xr_on, glow_strength=3.0)
        if xr_on:                                                     # the x-ray: the storm drops out, a dark background
            show(sky["parts"], False)
        elif sh["segment"] not in ("A1-storm", "A2-nose"):
            show(sky["parts"], True)
        bpy.context.view_layer.update()
        if sh["segment"] == "A1-storm":                               # the subject: the plane
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), (-12.0, -38.0, -3.0), (12.0, 22.0, 5.0))
        else:
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), (-1.6, 17.0, -0.4), (1.6, 22.2, 2.8))
        info.update({"variant": sh["variant"], "t": round(sh["t"], 6), "subject_box": box})
        if xr_on:
            info["xray"] = True
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return info

    segs = tl.segments()
    a0, b0 = (int(v) for v in args.frames.split("-"))
    frames = [int(v) for v in args.list.split(",")] if args.list else list(range(a0, b0 + 1))
    out = []
    for f in frames:
        t0 = time.time()
        sh = tl.frame_state(f, segs)
        part = render(sh, args.out / f"frame_{f:05d}.png")
        info = {"frame": f, "segment": sh["segment"], "split": False, "parts": [part], "render_seconds": round(time.time() - t0, 1)}
        out.append(info)
        print("LIGHTNING_FRAME " + json.dumps(info), flush=True)
    (args.out / f"lightning-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                                "frames": out}, indent=1))


if __name__ == "__main__":
    main()
