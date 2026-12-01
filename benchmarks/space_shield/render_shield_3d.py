"""EP.42 space junk: photoreal 3D renderer (Blender, Cycles CPU). True-scale Earth from NASA imagery 420 km below, NASA's models of
the station, Columbus and the Cupola, hard sunlight and blue earthshine, AgX, real camera depth of field in the close-ups. Every
moving thing comes from shield_motion: the junk's flight, the hit, the bumper's hole, the molten spray's cone, the cloth layers
bowing, the race against the bullet. No text anywhere."""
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
from benchmarks.identity import dummy  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402
from benchmarks.space_shield import real_scene as rs  # noqa: E402
from benchmarks.space_shield import real_sets as sets  # noqa: E402
from benchmarks.space_shield import shield_motion as m  # noqa: E402
from benchmarks.space_shield import shield_timeline as tl  # noqa: E402

FRAME = (1080, 1920)
INCOMING = Vector((-0.62, 0.35, -0.70)).normalized()   # the junk's flight in the wide shot: down from the upper right, ahead


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true", help="place and measure every frame without rendering it (shield-boxes-*.json)")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def _mat(name, colour, emit=None, strength=0.0):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    b = mt.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*colour, 1)
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return mt, b


def main():
    args = arguments()
    args.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.transmission_bounces = 8
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Base Contrast"
    scene.view_settings.exposure = -0.2
    rs.world(scene, stars=0.35)
    earth = rs.earth()
    iss = rs.station()
    wh = sets.whipple()
    col = sets.columbus()
    cup = sets.cupola()
    rc = sets.race()
    stg = sets.rocket_stage()
    plm = sets.plumes(iss["box"])
    # the wide shot's junk and its hit
    glint_m, glint_b = _mat("Junk glint", (1, 1, 1), emit=(1.0, 0.95, 0.85), strength=40.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(0, 0, 0))
    glint = bpy.context.object
    glint.name = "Junk glint"
    glint.data.materials.append(glint_m)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.015, depth=4.0)
    streak = bpy.context.object
    streak.name = "Junk streak"
    streak_m, _ = _mat("Junk streak", (1, 1, 1), emit=(0.9, 0.9, 1.0), strength=6.0)
    streak.data.materials.append(streak_m)
    flash_m, flash_b = _mat("Hit flash", (1, 1, 1), emit=(1.0, 0.9, 0.75), strength=80.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    flash = bpy.context.object
    flash.name = "Hit flash"
    flash.data.materials.append(flash_m)
    bpy.ops.object.light_add(type="POINT")
    hit_light = bpy.context.object
    hit_light.name = "Hit light"
    hit_light.data.color, hit_light.data.shadow_soft_size = (1.0, 0.8, 0.6), 0.2
    wide = [glint, streak, flash, hit_light]
    # the hit point: the first module surface along a ray toward the module stack
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ok, hit, nrm, *_ = scene.ray_cast(dg, Vector((-4.0, 6.0, 30.0)), Vector((0.12, -0.05, -1.0)).normalized())
    hit = hit if ok else Vector((0.0, 6.0, 2.2))
    print("SHIELD_HIT", tuple(round(v, 3) for v in hit), ok, flush=True)
    # lights: one sun for the planet, one for everything else (light linking), and earthshine from below
    earth_sun = rs.sun("Sun earth", energy=4.0)
    near_sun = rs.sun("Sun near", energy=5.5)
    bpy.ops.object.light_add(type="SUN")
    eshine = bpy.context.object
    eshine.name = "Earthshine"
    eshine.data.energy, eshine.data.angle, eshine.data.color = 1.6, math.radians(60), (0.55, 0.7, 1.0)
    eshine.rotation_euler = Vector((0.0, 0.0, 1.0)).to_track_quat("-Z", "Y").to_euler()
    near = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE") and o not in earth["parts"]]
    rs.link_light(earth_sun, earth["parts"][:2], "Lit by the earth sun")
    col_near = rs.link_light(near_sun, near, "Lit by the near sun")
    eshine.light_linking.receiver_collection = col_near
    eshine.light_linking.blocker_collection = col_near
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    groups = {"iss": iss["parts"], "whipple": [o for o in wh["all"] if o.type != "LIGHT"], "columbus": col["all"],
              "cupola": cup["all"], "race": rc["all"], "stage": stg["all"]}
    anchors = {"bullet": sets.RACE_AT, "iss": Vector((0, 0, 0)), "whipple": sets.WHIPPLE_AT, "columbus": sets.COLUMBUS_AT, "cupola": sets.CUPOLA_AT,
               "race": sets.RACE_AT, "stage": sets.STAGE_AT, "panel": Vector((sets.COLUMBUS_AT.x, col["mid_y"], col["lift_z"])),
               "chip": cup["chip_at"]}
    layer_rest = {o.name: list(o["rest"]) for o in wh["layers"]}

    def show(obs, on):
        for o in obs:
            o.hide_render = not on

    def place_wide(t):
        show(wide, False)
        info = {"hit": t >= 0}
        if t < 0:
            dist = -m.V_IMPACT * t
            p = hit - INCOMING * dist
            show([glint, streak], True)
            glint.location = p
            streak.location = p - INCOMING * 2.0
            streak.rotation_euler = INCOMING.to_track_quat("Z", "Y").to_euler()
            info["junk_dist_m"] = round(dist, 4)
        else:
            k = math.exp(-t / 0.0012)
            show([flash, hit_light], k > 0.01)
            flash.location = hit + nrm * 0.1
            flash.scale = (0.5 + 2.5 * (1 - k),) * 3
            hit_light.location = hit + nrm * 0.6
            hit_light.data.energy = 40000.0 * k
            info.update({"flash": round(k, 4), "junk_dist_m": 0.0})
        return info

    def place_whipple(t):
        c = sets.WHIPPLE_AT
        x = m.pellet_x(t)
        wh["junk"].hide_render = t >= 0
        wh["junk"].location = c + Vector((x - m.D_PELLET / 2, 0.0, 0.0))
        hole = 0.0 if t < 0 else min(0.0095, m.D_PELLET / 2 + 0.25 * m.V_IMPACT * t)
        wh["cutter"].scale = (max(hole, 1e-4),) * 3
        wh["cutter"].location = c
        wh["cutter"].hide_render = True
        cl = m.cloud(t)
        ca = m.caught(t)
        for d in wh["drops"]:
            d.hide_render = t <= 0
            if t > 0:
                v = Vector(d["dir"])
                s_ = d["speed"] * m.CLOUD_V_AXIAL * t
                depth = min(m.STUFF_X - 0.001 + ca["bulge"] * 0.8, v.x * s_)
                f = depth / max(v.x * s_, 1e-9)
                d.location = c + Vector((depth, v.y * s_ * f, v.z * s_ * f))
        for d in wh["back"]:
            d.hide_render = t <= 0
            if t > 0:
                d.location = c + Vector(d["dir"]) * d["speed"] * m.V_IMPACT * t
        cool = 0.0 if t <= 0 else min(1.0, t / 60e-6)
        wh["hot"].inputs["Emission Strength"].default_value = 45.0 * (1 - 0.8 * cool)
        wh["hot"].inputs["Emission Color"].default_value = (1.0, 0.85 - 0.35 * cool, 0.6 - 0.45 * cool, 1)
        k = math.exp(-max(t, 0.0) / 4e-6) if t >= 0 else 0.0
        wh["flash"].hide_render = not (t >= 0 and k > 0.02)
        wh["flash"].scale = (0.002 + 0.01 * (1 - k),) * 3
        wh["glow"].data.energy = 40.0 * k + (6.0 * (1 - cool) if t > 0 else 0.0)
        b = ca["bulge"]
        for o in wh["layers"]:                                         # the cloth bows back around the patch the spray hits
            rest = layer_rest[o.name]
            depth_k = 1.0 if "Kevlar" in o.name else (0.9 if "Nextel" in o.name else 0.0)
            vs = o.data.vertices
            for i, v in enumerate(vs):
                y, z = rest[3 * i + 1], rest[3 * i + 2]
                r2 = y * y + z * z
                v.co = (b * depth_k * math.exp(-r2 / (2 * (cl["patch_r"] * 0.9) ** 2)), y, z)
            o.data.update()
        return {"pellet_x": round(x, 6), "hole_r": round(hole, 5), "cloud_front": round(cl["front"], 5), "cloud_r": round(cl["radius"], 5),
                "at_cloth": cl["at_cloth"], "bulge_m": round(b, 5), "wall_hit": ca["wall_hit"]}

    def place_race(t):
        c = sets.RACE_AT
        fy, by = m.fleck_y(t), m.bullet_y(t)
        rc["fleck"].location = c + Vector((0.025, fy, 0.0))
        rc["fleck"].rotation_euler = (t * 2e5, t * 1.3e5, 0.0)
        rc["bullet"].location = c + Vector((-0.025, by, 0.0))
        rc["trail"].location = c + Vector((0.025, fy - 0.2, 0.0))
        rc["btrail"].location = c + Vector((-0.025, by - 0.045, 0.0))
        rc["trail"].scale = (1.0, max(0.02, min(1.0, fy / 0.4)), 1.0)
        rc["btrail"].scale = (1.0, max(0.02, min(1.0, by / 0.04)), 1.0)
        return {"fleck_m": round(fy, 5), "bullet_m": round(by, 5)}

    def place(sh):
        t = sh["t"]
        v = sh["variant"]
        for g, obs in groups.items():
            show(obs, g == v or (g == "iss" and v == "iss"))
        show(wh["all"], v == "whipple")
        show(plm["all"], False)
        wh["cutter"].hide_render = True
        info = {"t": round(t, 9)}
        if v == "iss":
            info.update(place_wide(t) if sh["segment"] == "A1-orbit" else {})
            if sh.get("burn"):
                u = sh["u"]
                show(plm["all"], True)
                plm["material"].inputs["Strength"].default_value = 6.0 * min(1.0, sh["shot_t"] / 0.2)
                iss["root"].location = (0.0, 0.0, 1.5 * u * u)
                show(stg["all"], True)
                stg["root"].location = Vector((-90.0 + 120.0 * u, 10.0, -32.0))
                stg["root"].rotation_euler = (0.4 + 0.6 * sh["film_t"], 0.2, 0.3 * sh["film_t"])
                info.update({"burn": True, "station_dz_m": round(1.5 * u * u, 4), "stage_x": round(-90.0 + 120.0 * u, 3)})
            else:
                iss["root"].location = (0.0, 0.0, 0.0)
        else:
            show(wide, False)
        if v == "whipple":
            info.update(place_whipple(t))
        if v == "race":
            info.update(place_race(t))
        if v == "columbus":
            lift = 1.0 if sh.get("lift") else 0.0
            col["panel"].hide_render = not lift
            info["panel_lifted"] = bool(lift)
        if v == "cupola":
            show([cup["chip"]] + cup["cracks"], True)
            b = cup["bumper"]
            show(b["parts"], bool(sh.get("bumper")))
            if sh.get("bumper"):
                dummy.pose(b, seated=False)
                b["root"].rotation_euler = (-math.pi / 2, 0.0, 0.0)          # floating face-down, looking out the window at Earth
                b["root"].location = (sets.CUPOLA_AT.x, sets.CUPOLA_AT.y - 0.75, cup["box"][0].z + 0.42)
                if sh.get("shrug"):
                    u = min(1.0, max(0.0, (sh["shot_t"] - 0.2) / 0.3))
                    for side, sx in (("L", -1), ("R", 1)):
                        b[f"shoulder_{side}"].rotation_euler = (0.7 + (0.2 - 0.7) * u, -sx * 0.35 * u, -sx * 0.5 * u)
                        b[f"elbow_{side}"].rotation_euler = (0.7 + (1.5 - 0.7) * u, 0.0, 0.0)
                    b["head"].rotation_euler = (0.08 * u, 0.28 * u, 0.0)
                info["bumper"] = "shrug" if sh.get("shrug") else "looking out"
            info["chip_mm"] = 7.0
        if v == "stage":
            stg["root"].location = sets.STAGE_AT
            stg["root"].rotation_euler = (0.4 + 0.6 * sh["film_t"], 0.2, 0.3 * sh["film_t"])
            info["stage_tumble"] = round(0.6 * sh["film_t"], 4)
        return info

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        info = place(sh)
        c = sh["cam"]
        if c["rel"] == "bullet":                                       # the camera rides with the bullet
            anchors["bullet"] = sets.RACE_AT + Vector((0.0, m.bullet_y(sh["t"]), 0.0))
        a = anchors[c["rel"]]
        loc, tgt = a + Vector(c["loc"]), a + Vector(c["target"])
        dd = cam.data
        small = sh["variant"] in ("whipple", "race") or c["rel"] in ("chip", "panel", "bullet")
        dd.sensor_fit, dd.sensor_width, dd.lens = "HORIZONTAL", 36.0, c["lens"]
        dd.clip_start, dd.clip_end = (0.002 if small else 0.05), 2.0e7
        dd.dof.use_dof = c["fstop"] > 0
        if dd.dof.use_dof:
            dd.dof.focus_distance = (tgt - loc).length
            dd.dof.aperture_fstop = c["fstop"]
        base.set_camera(cam, loc, tgt)
        bpy.context.view_layer.update()
        if sh["segment"] == "A1-orbit":
            box = hook_gate.silhouette_box(scene, cam, iss["parts"])           # the station's own silhouette: truss, arrays, modules
        else:
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), tuple(sets.WHIPPLE_AT + Vector((-0.01, 0.0, -0.06))),
                                        tuple(sets.WHIPPLE_AT + Vector((m.STANDOFF, 0.08, 0.06))))
        info.update({"variant": sh["variant"], "subject_box": box})
        if args.telemetry_only:
            return info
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
        print("SHIELD_FRAME " + json.dumps(info), flush=True)
    kind = "boxes" if args.telemetry_only else "frames"
    (args.out / f"shield-{kind}-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                             "frames": out}, indent=1))


if __name__ == "__main__":
    main()
