"""EP.40 bird strike: 100 % 3D renderer (Blender, Cycles CPU). A clear morning just after takeoff: house exposure and AgX Punchy, a
low golden sun, the sky warm at the horizon, the airfield far below. The opening (EP.39's teaser) was made first; the rest of the
film was added later without changing what the opening's frames see (every new part is hidden outside its shot). Everything that
moves comes from bird_motion: the fan's turn, the goose's path and wingbeat, the plane's climb, the hit, the tip's piece, the test
cell's cannon, the spool-down, the flock test's thrust. No text anywhere."""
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
from benchmarks.bird_strike import bird_more as bm  # noqa: E402
from benchmarks.bird_strike import bird_motion as m  # noqa: E402
from benchmarks.identity import dummy, xray  # noqa: E402
from benchmarks.bird_strike import bird_parts as bp  # noqa: E402
from benchmarks.bird_strike import bird_timeline as tl  # noqa: E402
from benchmarks.road_safety import render_jersey_barrier as base  # noqa: E402

FRAME = (1080, 1920)
PITCH = math.radians(12.0)          # the plane's nose-up attitude in the climb
FLOCK = [((0.0, 0.0, 0.0), 0.0), ((3.6, 3.2, 1.7), 0.9), ((6.4, 6.0, 3.1), 1.7), ((-4.2, 4.6, -1.6), 2.4), ((-7.6, 8.8, -2.7), 3.1)]


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sky(scene):
    """The morning sky: warm at the horizon, clear blue overhead, hazy below the horizon."""
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    bg = nt.nodes.get("Background")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.40, (0.62, 0.55, 0.46, 1)
    cr.elements[1].position, cr.elements[1].color = 0.85, (0.12, 0.30, 0.78, 1)
    for pos, col in ((0.5, (1.0, 0.66, 0.36, 1)), (0.525, (1.0, 0.78, 0.52, 1)), (0.57, (0.62, 0.72, 0.92, 1))):
        el = cr.elements.new(pos)
        el.color = col
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value, mp.inputs["From Max"].default_value = -1.0, 1.0
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0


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
    sky(scene)
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.data.energy, sun.data.angle, sun.data.color = 5.0, 0.02, (1.0, 0.84, 0.64)
    sun.rotation_euler = (Vector((0.35, 1.0, 0.28)) * -1).to_track_quat("-Z", "Y").to_euler()     # low, ahead and to the left

    mt = bp.mats()
    plane = bp.airliner(mt)
    left = bp.engine(mt)
    right = bp.engine(mt, at=(-m.ENGINE[0], m.ENGINE[1], m.ENGINE[2]), name="Right engine", detailed=False)
    geese = [bp.goose(mt, f"Goose {k}") for k in range(len(FLOCK))]
    bpy.ops.object.light_add(type="AREA", location=(m.ENGINE[0], m.ENGINE[1] + m.INLET_L + 1.2, m.ENGINE[2]))   # daylight coming in
    mouth = bpy.context.object                                         # through the intake's mouth (the sun is low and ahead)
    mouth.name = "Intake daylight"
    mouth.data.shape, mouth.data.size, mouth.data.energy, mouth.data.color = "DISK", 3.0, 2200.0, (1.0, 0.9, 0.78)
    mouth.rotation_euler = (math.pi / 2, 0.0, 0.0)
    ground = bp.airfield(mt)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    heading = math.pi - math.radians(m.GOOSE_HEADING)                 # it faces where it flies: at the plane, from the inboard side
    # the rest of the film's parts (hidden unless their shot shows them)
    shock = bm.shocks(left["fan"])
    bent = bm.bent_blades(left["fan"], mt)
    fx = bm.feathers(mt)
    kev = bm.belt(left["root"])
    piece = bm.fragment(left["root"], mt)
    tc = bm.cell(mt)
    cb = bm.cannon_birds(mt)
    seat = bm.window_seat(plane["parts"], mt)
    bpy.ops.object.light_add(type="POINT", location=tuple(Vector(m.ENGINE) + Vector(m.GOOSE_HIT) + Vector((0.5, 1.4, 0.3))))
    hit_light = bpy.context.object                                     # the hit, lit (daylight through the intake reaches it)
    hit_light.name = "Hit light"
    hit_light.data.energy, hit_light.data.color, hit_light.data.shadow_soft_size = 350.0, (1.0, 0.92, 0.8), 0.4
    new_parts = [hit_light] + shock + bent + fx["feathers"] + fx["chunks"] + kev["all"] + piece["all"] + tc["all"] + cb["all"] + seat["all"]
    hit_blades = [ob for ob in left["fan_parts"] if any(ob.name == f"Left engine blade {k}" for k in range(m.HIT_BLADES))]
    plane_obs = plane["parts"] + right["parts"] + right["fan_parts"] + ground["parts"]
    goose_obs = [ob for g in geese for ob in g["parts"] + [c for w in g["wings"] for c in w["pivot"].children]]
    liner = next(ob for ob in left["parts"] if ob.name == "Left engine intake liner")
    xr = xray.Xray(mechanism=[piece["piece"]], spared=[])
    focus = xray.glow_material("Xray glow belt", colour=(1.0, 0.82, 0.1), strength=4.5)
    sky_bg = scene.world.node_tree.nodes.get("Background")
    win_mat = list(seat["window"].data.materials)
    hit = Vector(m.ENGINE) + Vector(m.GOOSE_HIT)
    tang = Vector((-m.GOOSE_HIT[2], 0.0, m.GOOSE_HIT[0])).normalized()  # the fan's turn at the hit point

    def show(obs, on):
        for ob in obs:
            ob.hide_render = not on

    def burst(t, at, scale=1.0):
        """Feathers and pieces at time t after the hit at `at`: they fly out, slowed by the air (no further than 1.6 m)."""
        for ob in fx["feathers"]:
            d = Vector(ob["dir"])
            sp = ob["speed"] * scale
            dist = 1.6 * scale * (1 - math.exp(-sp * t / 1.6))
            ob.location = at + d * dist + Vector((0.0, -18.0 * t * scale, 0.0))
            ob.rotation_euler = tuple(w * t for w in ob["spin"])
        for k, ob in enumerate(fx["chunks"]):
            tk = t - k * m.blade_passing_s()
            ob.hide_render = tk <= 0
            tk = max(0.0, tk)
            ob.location = at + tang * (1.2 * (1 - math.exp(-120.0 * tk / 1.2))) * (1 + 0.1 * k) + Vector((0.0, -25.0 * tk, 0.05 * k))

    def place_rest(sh, t):
        """The rest of the film's state for this frame (all new parts off unless its shot shows them). Returns its telemetry."""
        info = {}
        show(new_parts, False)
        show(hit_blades, True)
        seat["hole"].show_render = False
        for k, mat in enumerate(win_mat):
            seat["window"].data.materials[k] = mat
        v = sh["variant"]
        if sh["segment"] in ("A1-goose", "A2-fan"):
            return info
        show(plane_obs, v == "plane")
        if v != "plane":
            show(goose_obs, False)
        if sh.get("shock"):
            show(shock, True)
            info["shock_fronts"] = len(shock)
        if sh.get("slice") or sh.get("wreck"):
            show([hit_light], True)
        if sh.get("slice") and t > 0:
            show(goose_obs[:len(geese[0]["parts"])] + [c for w in geese[0]["wings"] for c in w["pivot"].children], False)
            show(fx["feathers"], True)
            burst(t, hit)
            info.update({"blades_hit": m.blades_hit(t), "after_hit_s": round(t, 6)})
        if sh.get("bent"):
            show(hit_blades, False)
            show(bent, True)
            info["bent_blades"] = len(bent)
        if sh.get("frag"):
            show(kev["all"] + piece["all"], True)
            fr = m.fragment(t)
            piece["piece"].location = (fr["x"], -0.02, fr["z"])
            piece["piece"].rotation_euler = (math.pi / 2, 0.0, 0.4 + 6.0 * min(t, 0.002) * 100)
            info.update({"fragment_r": round(fr["r"], 4), "caught": fr["caught"]})
        if sh.get("belt"):
            info["belt"] = True
        if sh.get("window"):
            show(seat["all"], True)
            seat["hole"].show_render = True
            seat["window"].data.materials[0] = seat["clear"]
            wave = min(1.0, max(0.0, (sh["shot_t"] - 0.3) / 0.4))
            b = seat["bumper"]
            dummy.pose(b, seated=True, thumbs_up=wave)
            b["head"].rotation_euler = (0.0, 0.0, 0.0)
            if wave > 0:
                b["elbow_R"].rotation_euler.x += 0.35 * math.sin(2 * math.pi * 1.6 * sh["shot_t"]) * wave
            info["wave"] = round(wave, 3)
        if v == "cell":
            show(tc["all"], True)
            show([ob for ob in tc["smoke"]] + [tc["puff"]], False)
            hit_t = m.CANNON_L / m.CANNON_V
            wrecked = sh.get("wreck")
            if wrecked:
                th = hit_t + m.SPOOL_DOWN_S * (1 - math.exp(-max(0.0, t - hit_t) / m.SPOOL_DOWN_S))
                ang = -2 * math.pi * m.N1_RPM / 60.0 * (min(t, hit_t) if t <= hit_t else th)
                rpm = m.fan_rpm_cell(t, hit_t)
            else:
                ang, rpm = m.fan_angle(t), m.N1_RPM
            left["fan"].rotation_euler = (0.0, ang, 0.0)
            info.update({"fan_rpm": round(rpm, 2), "fan_angle": round(ang, 5)})
            if wrecked and t > hit_t:
                show(hit_blades, False)
                show(bent, True)
            if sh.get("cannon"):
                ahead = m.cannon_bird(t)
                g = cb["big"]
                show([ob for ob in cb["all"] if ob.name.startswith("Cannon goose")], ahead > 0)
                g["root"].location = Vector(m.ENGINE) + Vector((m.GOOSE_HIT[0], ahead, m.GOOSE_HIT[2]))
                g["root"].rotation_euler = (0.0, 0.0, math.pi)
                if 0.0 < t < 0.12:
                    show([tc["puff"]], True)
                    k = min(1.0, t / 0.04)
                    tc["puff"].scale = (0.3 + 1.4 * k, 0.6 + 2.5 * k, 0.3 + 1.4 * k)
                if t > hit_t:
                    show(fx["feathers"], True)
                    burst(t - hit_t, hit)
                info.update({"bird_ahead_m": round(max(0.0, ahead), 4), "wrecked": bool(wrecked and t > hit_t)})
            if sh.get("smoke"):
                for k, ob in enumerate(tc["smoke"]):
                    ob.hide_render = False
                    age = (t - 2.0) * 0.25 + 0.15 * k
                    ob.location = Vector(m.ENGINE) + Vector((0.3 * math.sin(k * 2.1), 2.3 + 0.2 * k, 0.6 + age * 1.2))
                    s_ = 0.35 + 0.5 * age
                    ob.scale = (s_, s_, s_)
                info.update({"smoke": True, "fire": False})
            if sh.get("flock_test"):
                for k, g in enumerate(cb["small"]):
                    ahead = m.cannon_bird(t) + 0.4 * k
                    on = ahead > 0
                    show([ob for ob in cb["all"] if ob.name.startswith(f"Small bird {k} ")], on)
                    g["root"].location = Vector(m.ENGINE) + Vector((0.5 * math.cos(k * 2.4), ahead, 0.5 * math.sin(k * 2.4) + 0.2))
                    g["root"].rotation_euler = (0.0, 0.0, math.pi)
                info.update({"small_birds": len(cb["small"]), "first_bird_ahead_m": round(max(0.0, m.cannon_bird(t)), 4)})
            if sh.get("thrust"):
                frac = m.thrust_frac(sh["u"])
                for k, ob in enumerate(tc["bars"]):
                    lvl = min(1.0, max(0.0, (frac - 0.25 * k) / 0.25))
                    node = ob.data.materials[0].node_tree.nodes
                    em = next(n for n in node if n.type == "EMISSION") if any(n.type == "EMISSION" for n in node) else None
                    if em is not None:
                        em.inputs["Strength"].default_value = 0.03 + 6.0 * lvl ** 3
                    else:
                        node.get("Principled BSDF").inputs["Emission Strength"].default_value = 0.03 + 6.0 * lvl ** 3
                info.update({"thrust_frac": round(frac, 4)})
        return info

    def place(sh):
        t = sh["t"]
        a = m.fan_angle(t)
        left["fan"].rotation_euler = (0.0, a, 0.0)
        right["fan"].rotation_euler = (0.0, a + 0.3, 0.0)
        g = m.goose(t)
        for k, (gs, (off, ph)) in enumerate(zip(geese, FLOCK)):
            gs["root"].location = Vector(m.ENGINE) + Vector((g["x"], g["y"], g["z"])) + Vector(off)
            gs["root"].rotation_euler = (0.0, 0.0, heading)
            flap = math.sin(2 * math.pi * 3.0 * t + 0.6 + ph)
            for w in gs["wings"]:
                w["pivot"].rotation_euler = (0.0, -w["side"] * (0.15 + 0.6 * flap), 0.0)
        c = m.climb(t)
        rot = Matrix.Rotation(-PITCH, 4, "X")
        ground["root"].matrix_world = rot @ Matrix.Translation((0.0, -c["s"] * math.cos(math.radians(m.CLIMB_DEG)), -c["alt"]))
        out = {"fan_angle": round(a, 5), "goose": [round(g["x"], 4), round(g["y"], 4), round(g["z"], 4)], "goose_ahead_m": round(g["ahead_m"], 4),
               "alt_m": round(c["alt"], 3)}
        rest = place_rest(sh, t)
        if rest:
            out["rest"] = rest
            out.update({k: rest[k] for k in ("fan_angle",) if k in rest})
        return out

    def render(sh, path):
        scene.render.resolution_x, scene.render.resolution_y = round(FRAME[0] * args.res_scale), round(FRAME[1] * args.res_scale)
        info = place(sh)
        c = sh["cam"]
        dd = cam.data
        dd.sensor_fit, dd.sensor_width, dd.lens, dd.clip_start, dd.clip_end = "HORIZONTAL", 36.0, c["lens"], 0.02, 20000.0
        dd.dof.use_dof = False
        base.set_camera(cam, Vector(c["loc"]), Vector(c["target"]))
        xr_on = bool(sh.get("xray"))
        xr.set(xr_on, glow_strength=2.2)
        sky_bg.inputs["Strength"].default_value = 0.08 if xr_on else 1.0
        if xr_on and sh.get("belt"):                                   # the line is about the belt: it glows yellow
            for slot in kev["belt"].material_slots:
                slot.material = focus
        bpy.context.view_layer.update()
        e = Vector(m.ENGINE)
        if sh["segment"] == "A1-goose":                               # the subject: the engine's front and the goose flying at it
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), tuple(e + Vector((-1.95, -1.0, -1.95))), tuple(e + Vector((1.95, m.INLET_L + 0.1, 1.95))))
        else:
            box = hook_gate.project_box(scene, cam, Matrix.Identity(4), tuple(e + Vector((-1.5, -0.3, -1.5))), tuple(e + Vector((1.5, 0.3, 1.5))))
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
        print("BIRD_FRAME " + json.dumps(info), flush=True)
    (args.out / f"bird-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                                                           "frames": out}, indent=1))


if __name__ == "__main__":
    main()
