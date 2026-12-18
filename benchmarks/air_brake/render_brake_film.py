"""EP.68 why a trailer that breaks loose brakes itself: photoreal 3D renderer (Blender, Cycles CPU), 1080x1920.

Each frame: the timeline's state (brake_timeline.frame_state) names the set ("road": the rig on the interstate, the car behind it in
the breakaway; "cab": the tractor's dash; "brake": the trailer's rear left brake cut open), the scenario (brake_sim.pose: the
breakaway, cruising, traffic, parked, the empty rig's skid, pulling over), the clock, the camera (already in the world's frame) and
what is drawn over it. On the road the shutter is real (each mover and the camera keyed a quarter of a frame either side, at their own
clock's values); the sparks' streaks ride with the camera (brake_fx).

Each frame's record carries the projected boxes of the subject and of the part its line explains (hook_gate.part_closeup), the
overlay's points and, with --clip-check, every pair of parts whose surfaces cross where they must not.

  blender -b -P benchmarks/air_brake/render_brake_film.py -- --source CAR.blend --out DIR [--frames A-B | --list f,g]
          [--res-scale S] [--samples N] [--telemetry-only] [--clip-check] [--no-trees]"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.air_brake import brake_fx as BFX
from benchmarks.air_brake import brake_geom as bg
from benchmarks.air_brake import brake_lines as BL
from benchmarks.air_brake import brake_parts as BP
from benchmarks.air_brake import brake_sim as bs
from benchmarks.air_brake import brake_timeline as tl
from benchmarks.air_brake import cab_set as CS
from benchmarks.mud_flaps import flap_set as FSET
from benchmarks.mud_flaps import render_flap_film as RF
from benchmarks.wheel_off import render_wheel_film as RW
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_world as WW

FRAME = (1080, 1920)
HERE = Path(__file__).resolve().parent
SUN_FROM, SUN_ELEV = (-0.95, -0.15), 14.0          # low from the left and a little behind (EP.62's and EP.66's afternoon)
SUN_COLOUR = (1.0, 0.74, 0.50)
KEY_FRAME = RW.KEY_FRAME
CAR_TYRE_R = bg.CAR_TYRE_R
HERO_END = "trailer2L"
ALLOWED = RF.ALLOWED | {frozenset(p) for p in (("fx", "road"), ("fx", "line"), ("hose", "trailer"), ("hose", "tractor"),
                                                 ("hose", "frame"),
                                                 # the verge's ground runs on under the carriageway, 3 cm down and never seen: a loaded
                                                 # tyre's flat (2.6 cm, 4.7 cm on the locked front axle as the nose drops) reaches it
                                                 # through the road it stands on (the preview's first shards, 2026-12-18)
                                                 ("wheel_in", "verge"), ("wheel_out", "verge"))} | BP.PARTS_ALLOWED
# named pairs that touch by design: the kingpin locked in the fifth wheel's jaws (coupled); the landing gear's sand shoes down on the
# road in the breakaway (they scrape: the sparks)
NAME_TOUCH = {frozenset(("Kingpin", "Fifth wheel")): None, frozenset(("Landing gear", "Carriageway pavement")): "break",
              frozenset(("Landing gear", "Carriageway lane line")): "break"}


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--res-scale", type=float, default=0.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--frames", default="0-0")
    p.add_argument("--list", default="")
    p.add_argument("--telemetry-only", action="store_true")
    p.add_argument("--clip-check", action="store_true")
    p.add_argument("--no-trees", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return p.parse_args(argv)


def sources_sha() -> str:
    h = hashlib.sha256()
    for f in sorted(HERE.glob("*.py")):
        if f.name not in ("build_audio.py", "thumb_text.py"):
            h.update(f.name.encode() + f.read_bytes())
    for f in ("wheel_off/rig.py", "wheel_off/wheel_set.py", "wheel_off/wheel_geom.py", "wheel_off/wheel_world.py",
              "doorhandle/door_real.py", "brake_vanes/vane_set.py", "fuel_breakaway/fuel_set.py", "mud_flaps/flap_set.py",
              "trailer_sway/sway_fx.py"):
        h.update((HERE.parent / f).read_bytes())
    return h.hexdigest()


# ---------------------------------------------------------------- build

def build(source: Path, samples: int, trees: bool = True) -> dict:
    t0 = time.time()
    C = FSET.car(source)                                   # (opens the car's file: first)
    sc = bpy.context.scene
    S.render_setup(sc, samples)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    sc.render.motion_blur_position = "CENTER"
    wd = S.world(sc, Vector((SUN_FROM[0], SUN_FROM[1], 0.0)), sun_elev_deg=SUN_ELEV, strength=0.75, sun_strength=6.0)
    wd["sun"].data.color = SUN_COLOUR
    env_map = next(n for n in sc.world.node_tree.nodes if n.bl_idname == "ShaderNodeMapping")
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA"))
    sc.collection.objects.link(fill)
    fill.data.shape, fill.data.size = "DISK", 0.6
    fill.data.color = (1.0, 0.93, 0.85)
    fill.data.energy = 0.0
    fill.visible_camera = False
    fill.rotation_mode = "QUATERNION"
    M = S.materials()
    RG.rig_materials(M)
    r = RG.rig(M, indicators=False)
    tl_lamps = bpy.data.objects.get("Tractor tail lamps")
    if tl_lamps is not None:                     # their tops met the trailer's crossmembers (z 1.10) when coupled: 2 cm lower
        tl_lamps.location.z -= 0.02
    Bk = BP.build(M, r)
    lines = build_lines(M, r)
    work = bpy.data.objects.new("Work light", bpy.data.lights.new("Work light", "SPOT"))
    sc.collection.objects.link(work)
    work.parent = r["trailer"]["root"]
    work.matrix_basis = BP.work_light_matrix(Bk)
    work.data.spot_size, work.data.spot_blend = BP.WORK["spot"], BP.WORK["blend"]
    work.data.shadow_soft_size = BP.WORK["radius"]
    work.data.color = (1.0, 0.95, 0.88)
    work.data.energy = 0.0
    Cb = CS.build(M, r)
    W = WW.build(with_trees=trees)
    WW.grade(sc)
    Fx = BFX.build()
    Fx["smoke"] = smoke_volume()
    Fx["puffs"].hide_render = True
    sc.cycles.volume_bounces = 0                       # single scattering (the smoke's own shade comes from the sun's shadow in it)
    sc.cycles.volume_step_rate = 1.0
    sc.cycles.volume_max_steps = 512
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    spins = [e["spin"] for e in r["ends"].values()]
    movers = [r["trailer"]["root"], r["tractor"]["root"], C["root"]] + spins + [w["node"] for w in C["wheels"].values()]
    for o in movers + [Fx["sparks"]]:
        o.rotation_mode = "QUATERNION"
    for e in r["ends"].values():
        for o in [e["spin"]] + [w["root"] for w in (e["outer"], e["inner"]) if w]:
            o.cycles.motion_steps = 3
    sc.cycles.transparent_max_bounces = 24
    bpy.context.view_layer.update()
    ctx = {"sc": sc, "cam": cam, "M": M, "rig": r, "car": C, "W": W, "Fx": Fx, "sun": wd["sun"], "env_map": env_map,
           "env_rot0": wd["rot"], "fill": fill, "work": work, "ev0": sc.view_settings.exposure, "movers": movers,
           "world_strength": sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value, "points": {},
           "build_s": round(time.time() - t0, 1), "Bk": Bk, "Cb": Cb, "lines": lines}
    ctx["all"] = [o for o in sc.objects if o.type == "MESH"]
    ctx["groups"] = groups(ctx)
    print("BRAKE_BUILD " + json.dumps({"seconds": ctx["build_s"], "objects": len(bpy.data.objects), "cab_faces_cut": C["cut"]}),
          flush=True)
    return ctx


def smoke_volume():
    """The tyre smoke: a volume object whose grid (brake_fx.smoke_grid, written as OpenVDB) is replaced every frame; white rubber
    smoke, a little forward-scattering."""
    vol = bpy.data.volumes.new("EP68 smoke")
    o = bpy.data.objects.new("FX smoke", vol)
    bpy.context.collection.objects.link(o)
    o["part"] = "fx"
    m = bpy.data.materials.new("EP68 tyre smoke")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.86, 0.86, 0.85, 1.0)
    pv.inputs["Density"].default_value = 1.0
    pv.inputs["Anisotropy"].default_value = 0.30
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    vol.materials.append(m)
    o.hide_render = True
    return o


def place_smoke(ctx, tau: float, on: bool) -> int:
    """This frame's smoke grid into the volume (two files in turn: a new path makes Blender load it afresh)."""
    import openvdb
    o = ctx["Fx"]["smoke"]
    res = BFX.smoke_grid(tau) if on else None
    if res is None:
        o.hide_render = True
        return 0
    D, i0, n = res
    g = openvdb.FloatGrid()
    g.copyFromArray(D, ijk=tuple(int(v) for v in i0), tolerance=1e-3)
    g.transform = openvdb.createLinearTransform(voxelSize=BFX.VOXEL)
    g.name = "density"
    g.gridClass = openvdb.GridClass.FOG_VOLUME
    k = ctx["smoke_k"] = ctx.get("smoke_k", 0) + 1
    path = ctx["smoke_dir"] / f"smoke_{k % 2}.vdb"
    openvdb.write(str(path), grids=[g])
    o.data.filepath = str(path)
    o.hide_render = False
    return n


def _meshes(objs):
    return [o for o in objs if o is not None and o.type == "MESH"]


def groups(ctx) -> dict:
    r, C = ctx["rig"], ctx["car"]
    G = {}
    G["rig"] = _meshes(list(r["root"].children_recursive))
    G["trailer"] = _meshes(list(r["trailer"]["root"].children_recursive))
    G["tractor"] = _meshes(list(r["tractor"]["root"].children_recursive))
    G["tandem_L"] = _meshes([o for k in ("trailer1L", "trailer2L") for e in (r["ends"][k],) for w in (e["outer"], e["inner"]) if w
                             for o in w["root"].children_recursive])
    G["car"] = _meshes(list(C["root"].children_recursive))
    G["glass"] = [C["glass"]]
    G.update(BP.groups(ctx["Bk"]))
    G.update(CS.groups(ctx["Cb"]))
    G["hoses"] = [o for k in ("red", "blue") for o in (ctx["lines"][k], ctx["lines"]["glad_" + k])]
    return G


# ---------------------------------------------------------------- the air lines between the tractor and the trailer

LINE_COLOUR = {"red": (0.50, 0.035, 0.03), "blue": (0.03, 0.12, 0.42)}


def build_lines(M, r) -> dict:
    """The two coiled lines (rebuilt each frame, parented to the trailer: they ride its motion blur) and the two gladhands on the
    trailer's front wall, each line's colour."""
    root = r["trailer"]["root"]
    out = {}
    for k, col in LINE_COLOUR.items():
        mt = BP.R.pbr(f"Air line {k}", col, 0.42, 0.0, coat_weight=0.4, coat_roughness=0.3)
        g = np.array(bg.GLAD_TRAILER[k])
        v, f = BL.cylinder(g + np.array([0.0, -0.045, 0.0]), (0.0, 1.0, 0.0), BL.GLAD["r"], BL.GLAD["l"])
        out["glad_" + k] = BP.make(f"Gladhand {k}", v, f, [0] * len(f), [mt], "hose", root, sharp=30.0)
        v, f = BL.merge(BL.line(g, g + np.array([0.0, 0.5, 0.0]), (0.0, 0.0, -1.0), None))
        out[k] = BP.make(f"Air line {k}", v, f, [0] * len(f), [mt], "hose", root, sharp=60.0)
    return out


def _line_ends(scen: str, tau: float, which: str):
    p = bs.pose(scen, tau)
    Ti = np.linalg.inv(np.asarray(p["trailer"], float))
    Mk = np.asarray(p["tractor"], float)
    b = (Ti @ Mk @ np.r_[np.array(bg.LINE_TRACTOR[which], float), 1.0])[:3]
    return np.array(bg.GLAD_TRAILER[which], float), b, Ti[:3, :3] @ np.array([0.0, 0.0, -1.0])


def place_lines(ctx, st) -> dict:
    """The lines at the frame's clock: hanging, stretched (the breakaway, until each tears), torn (the breakaway after bg.torn_at;
    or a shot's own tear, st["hose_dt"] seconds since it, the blue a beat later)."""
    scen, tau = st["scen"], st["tau"]
    rec = {}
    for k in ("red", "blue"):
        a, b, down = _line_ends(scen, tau, k)
        dt, span0 = None, None
        if scen == "break" and tau >= bg.torn_at(k):
            dt = tau - bg.torn_at(k)
            a0, b0, _ = _line_ends(scen, bg.torn_at(k), k)
            span0 = float(np.linalg.norm(b0 - a0))
        elif st.get("hose_dt") is not None and st["hose_dt"] - (bg.TEAR_LAG if k == "blue" else 0.0) >= 0.0:
            dt = st["hose_dt"] - (bg.TEAR_LAG if k == "blue" else 0.0)
        v, f = BL.merge(BL.line(a, b, down, dt, span0))
        BP.refill(ctx["lines"][k], v, f, [0] * len(f), sharp=60.0)
        rec[k] = {"torn": dt is not None, "span": round(float(np.linalg.norm(b - a)), 3)}
    return rec


# ---------------------------------------------------------------- the camera and the shutter

cam_matrix = RW.cam_matrix
key_shutter = RW.key_shutter
clear_keys = RW.clear_keys
apply_cam = RF.apply_cam


def _rx(a: float) -> Matrix:
    return Matrix.Rotation(a, 4, "X")


def _np_mat(M) -> Matrix:
    return Matrix([list(map(float, row)) for row in np.asarray(M)])


# ---------------------------------------------------------------- the road

def place_road(ctx, st) -> dict:
    r, C, Fx = ctx["rig"], ctx["car"], ctx["Fx"]
    CS.show(ctx["Cb"], False)
    scen = st["scen"]
    car_on = bool(st.get("car"))
    taus = [st["tau_sh"][0], st["tau_sh"][1], st["tau"]]
    cams = [st["cam_sh"][0], st["cam_sh"][1], st["cam"]]
    cam_c = np.array(st["cam"]["loc"])
    samples = []
    for tau, c in zip(taus, cams):
        m = {}
        p = bs.pose(scen, tau)
        m[r["trailer"]["root"].name] = _np_mat(p["trailer"])
        m[r["tractor"]["root"].name] = _np_mat(p["tractor"])
        for name, e in r["ends"].items():
            roll = p["roll_trailer"] if name.startswith("trailer") else p["roll_tractor"]
            m[e["spin"].name] = _rx(roll if name.endswith("L") else -roll)
        if car_on:
            m[C["root"].name] = _np_mat(bg.car_matrix(tau))
            rc = bg.car_roll(tau)
        else:
            m[C["root"].name] = Matrix.Translation((0.0, -900.0, 0.0))
            rc = 0.0
        for w in C["wheels"].values():
            m[w["node"].name] = Matrix.Translation(w["node"].matrix_basis.translation) @ _rx(-rc)
        m[Fx["sparks"].name] = Matrix.Translation(Vector(tuple(np.array(c["loc"]) - cam_c)))
        m[ctx["cam"].name] = cam_matrix(c)
        samples.append(m)
    samples = [samples[0], samples[2], samples[1]]           # (early, centre, late)
    ctx["sc"].render.use_motion_blur = True
    ctx["sc"].render.motion_blur_shutter = st.get("shutter", 0.5)
    key_shutter(ctx, samples, ctx["movers"] + [Fx["sparks"], ctx["cam"]])
    for o in C["root"].children_recursive:
        if o.type == "MESH" and o not in C["inside"]:
            o.hide_render = not car_on
    FSET.set_glass_view(C, st.get("glass") == "pov" and car_on)
    tau = st["tau"]
    sfx = st.get("scene_fx") or {}
    brk = scen == "break"
    n_sp = BFX.place_sparks(Fx["sparks"], tuple(st["tau_sh"]), (np.array(st["cam_sh"][0]["loc"]), np.array(st["cam_sh"][1]["loc"])),
                            cam_c, on=brk and bool(sfx.get("sparks")))
    n_sm = place_smoke(ctx, tau, on=brk and bool(sfx.get("smoke")))
    BFX.place_marks(Fx["marks"], tau, on=brk and bool(sfx.get("marks")))
    # the brakes: in the breakaway the trailer's spring brakes come on as its air goes (its rods out by the lock); else off
    if brk:
        u = (tau - bg.tau_tear()) / max(1e-3, bg.tau_lock() - bg.tau_tear())
        sa = 1.0 - (lambda x: x * x * (3 - 2 * x))(min(1.0, max(0.0, u)))
    else:
        sa = 1.0
    BP.show_hero_detail(ctx["Bk"], cut_view=False)
    ctx["work"].data.energy = 0.0
    rec = BP.pose(ctx["Bk"], bg.brake_state(0.0, sa), cutaway=0.0, insides=False)
    ctx["points"] = brake_points(ctx)
    return {"sparks": n_sp, "puffs": n_sm, "brake": rec, "lines": place_lines(ctx, st)}


def _key_rig(ctx, st) -> None:
    """The rig on the shot's scenario, each shutter sample posed from its own clock (the wheels and the road blur as they really
    move), the car away, the road's effects off."""
    r, C, Fx = ctx["rig"], ctx["car"], ctx["Fx"]
    samples = []
    for tau, c in ((st["tau_sh"][0], st["cam_sh"][0]), (st["tau"], st["cam"]), (st["tau_sh"][1], st["cam_sh"][1])):
        p = bs.pose(st["scen"], tau)
        m = {r["trailer"]["root"].name: _np_mat(p["trailer"]), r["tractor"]["root"].name: _np_mat(p["tractor"]),
             C["root"].name: Matrix.Translation((0.0, -900.0, 0.0)), Fx["sparks"].name: Matrix.Identity(4),
             ctx["cam"].name: cam_matrix(c)}
        for name, e in r["ends"].items():
            roll = p["roll_trailer"] if name.startswith("trailer") else p["roll_tractor"]
            m[e["spin"].name] = _rx(roll if name.endswith("L") else -roll)
        for w in C["wheels"].values():
            m[w["node"].name] = Matrix.Translation(w["node"].matrix_basis.translation)
        samples.append(m)
    ctx["sc"].render.use_motion_blur = True
    ctx["sc"].render.motion_blur_shutter = st.get("shutter", 0.5)
    key_shutter(ctx, samples, ctx["movers"] + [Fx["sparks"], ctx["cam"]])
    for o in C["root"].children_recursive:
        if o.type == "MESH" and o not in C["inside"]:
            o.hide_render = True
    FSET.set_glass_view(C, False)
    Fx["sparks"].hide_render = True
    place_smoke(ctx, st["tau"], on=False)
    BFX.place_marks(Fx["marks"], st["tau"], on=False)
    place_lines(ctx, st)


def place_brake(ctx, st) -> dict:
    """The cutaway: the rig on the shot's scenario (rolling, braking to a stop, pulling away, cruising with no air, parked); the
    hero corner's dust shield cut open and its chamber cut as far as the shot says; every corner posed from the shot's brake state
    (one valve drives them all)."""
    Bk = ctx["Bk"]
    CS.show(ctx["Cb"], False)
    _key_rig(ctx, st)
    b = st.get("brake") or {"service": 0.0, **bg.brake_state(0.0, 1.0)}
    BP.show_hero_detail(Bk, cut_view=True)
    ctx["work"].data.energy = BP.WORK["power"] * float(st.get("work", 1.0))
    rec = BP.pose(Bk, b, cutaway=st.get("cutaway", 1.0), air_gain=0.0 if st.get("noair") else 1.0,
                  exhaust=st.get("exhaust", 0.0))
    ctx["points"] = brake_points(ctx)
    return {"brake": rec}


MPH = 2.236936


def cab_state(st) -> dict:
    """The cab's instruments from the frame's state: the air (both needles, the secondary a little under the primary), the speed
    and the engine (idling parked, about 1,350 rpm at 55 mph in top gear), the LOW AIR light, the PARK light with the knob out."""
    mph = abs(float(st.get("v") or 0.0)) * MPH
    return {"psi": st.get("psi"), "mph": mph, "rpm": 6.5 + 7.0 * min(1.0, mph / 55.0), "lamp": 1.0 if st.get("lamp") else 0.0,
            "park_lamp": 1.0 if float(st.get("knob") or 0.0) > 0.6 else 0.0, "knob": st.get("knob"), "pedal": st.get("pedal")}


def place_cab(ctx, st) -> dict:
    """The cab from inside: the rig on the shot's scenario (the road and the world stream past the windows), the cab set in, its
    gauges, lamps, knob and treadle posed from the shot; the brakes as the shot's air leaves them (parked: the springs on)."""
    Bk = ctx["Bk"]
    _key_rig(ctx, st)
    BP.show_hero_detail(Bk, cut_view=False)
    ctx["work"].data.energy = 0.0
    BP.pose(Bk, bg.brake_state(0.0, 0.0 if st.get("scen") == "park" else 1.0), cutaway=0.0, insides=False)
    CS.show(ctx["Cb"], True)
    rec = CS.pose(ctx["Cb"], cab_state(st))
    ctx["points"] = CS.points(ctx["Cb"])
    return {"cab": rec}


def brake_points(ctx) -> dict:
    """The overlay's world points on the hero corner: the chamber's middle, its power spring's, the S-cam's, the upper shoe's lining."""
    c = ctx["Bk"]["hero"]
    Mw = ctx["rig"]["trailer"]["root"].matrix_world
    O, A = c["O"], c["A"]
    loc = {"chamber": O + 0.17 * A, "spring": O + 0.25 * A, "rod": c["pose"]["pc"] + 0.5 * (c["pose"]["p0"] - c["pose"]["pc"]),
           "cam": np.array([c["s"] * 0.82, c["ya"] + BP.CAM[0], BP.R_AX + BP.CAM[1]]),
           "lining": np.array([c["s"] * 0.76, c["ya"] + 0.200 * BP.E_T[0], BP.R_AX + 0.200 * BP.E_T[1]])}
    return {k: tuple(Mw @ Vector(tuple(map(float, v)))) for k, v in loc.items()}


def place_set(ctx, st) -> dict:
    if st["set"] == "road":
        return place_road(ctx, st)
    if st["set"] == "brake":
        return place_brake(ctx, st)
    if st["set"] == "cab":
        return place_cab(ctx, st)
    raise ValueError(f"no set {st['set']!r}")


# ---------------------------------------------------------------- projection, boxes, visibility, clipping

px = RW.px
proj = RW.proj
union_box = RW.union_box
_is_point = RW._is_point
_bvh = RW._bvh
_aabb = RW._aabb
points_box = RF.points_box
vert_box = RF.vert_box


def subject_box(ctx, keys) -> list[float]:
    G = ctx["groups"]
    return union_box(ctx, [o for k in keys if k in G for o in G[k] if not o.hide_render])


def visible_share(ctx, objs, n: int = 160) -> float:
    """RF's check with this film's touching pairs; the effects (smoke, sparks) and the gauges' glasses hide nothing solid, so they are
    out of it."""
    saved = RF.ALLOWED
    fx = [o for o in ctx["all"] if o.get("part") == "fx" and not o.hide_render]
    # the gauges' clear glasses hide nothing behind them (the needles and the dial show through)
    fx += [g["glass"] for g in ctx["Cb"]["cluster"]["gauges"].values() if g.get("glass") is not None and not g["glass"].hide_render]
    try:
        # (the air lines touch the trailer and the tractor at their ends, but either can still hide them: no exemption for them)
        RF.ALLOWED = {p for p in ALLOWED if "hose" not in p} if any(o.get("part") == "hose" for o in objs) else ALLOWED
        for o in fx:
            o.hide_render = True
        ctx.setdefault("F", {})
        return RF.visible_share(ctx, objs, n)
    finally:
        RF.ALLOWED = saved
        for o in fx:
            o.hide_render = False


def clip_check(ctx, st) -> list[str]:
    """Pairs of visible meshes of different parts whose surfaces cross where one of them moves on its own (the two halves of the
    rig apart, the car, the hoses, the brake's moving parts) against everything near them. ALLOWED pairs touch by design."""
    dg = bpy.context.evaluated_depsgraph_get()
    G = ctx["groups"]
    moving = [o for k in ctx.get("moving_groups", ("trailer", "tractor", "car")) for o in G.get(k, [])]
    moving = [o for o in moving if not o.hide_render and len(o.data.polygons)]
    if not moving:
        return []
    boxes = {a.name: _aabb(a) for a in moving}
    near = []
    for o in ctx["all"]:
        if o.hide_render or o.type != "MESH" or o.get("part") in (None, "graphic", "tree", "fx") or not len(o.data.polygons):
            continue
        if o.name not in boxes:
            boxes[o.name] = _aabb(o)
        near.append(o)
    trailer = {o.name for o in G["trailer"]}
    tractor = {o.name for o in G["tractor"]}
    car = {o.name for o in G["car"]}
    bad, seen = [], set()
    for a in moving:
        la, ha = boxes[a.name]
        for b in near:
            if a is b or a.get("part") == b.get("part"):
                continue
            same = (a.name in trailer and b.name in trailer) or (a.name in tractor and b.name in tractor) or \
                (a.name in car and b.name in car)
            if same:
                continue
            if frozenset((a["part"], b["part"])) in ALLOWED:
                continue
            key = frozenset((a.name, b.name))
            if key in NAME_TOUCH and NAME_TOUCH[key] in (None, st.get("scen")):
                continue
            if key in seen:
                continue
            seen.add(key)
            lb, hb = boxes[b.name]
            if np.any(ha < lb - 1e-4) or np.any(hb < la - 1e-4):
                continue
            if _bvh(a, dg).overlap(_bvh(b, dg)):
                bad.append(f"{a.name} x {b.name}")
    return bad


def clip_check_brake(ctx) -> list[str]:
    """The brake corners' parts against each other and everything near them (the suspension, the axle, the hubs and drums, the
    wheels): pairs of different parts whose surfaces cross, unless they are one of the pairs that touch by design."""
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in ctx["Bk"]["objs"] if o.type == "MESH" and not o.hide_render and o.get("part") not in (None, "fx")
            and len(o.data.polygons)]
    if not objs:
        return []
    boxes = {o.name: _aabb(o) for o in objs}
    lo = np.min([b[0] for b in boxes.values()], axis=0) - 0.05
    hi = np.max([b[1] for b in boxes.values()], axis=0) + 0.05
    near = []
    for o in ctx["all"]:
        if o.hide_render or o.type != "MESH" or o.get("part") in (None, "graphic", "tree", "fx") or not len(o.data.polygons):
            continue
        if o.name not in boxes:
            boxes[o.name] = _aabb(o)
        lb, hb = boxes[o.name]
        if np.any(hb < lo) or np.any(lb > hi):
            continue
        near.append(o)
    bad, seen = [], set()
    for a in objs:
        la, ha = boxes[a.name]
        for b in near:
            if a is b or a.get("part") == b.get("part") or frozenset((a["part"], b["part"])) in ALLOWED:
                continue
            key = frozenset((a.name, b.name))
            if key in seen:
                continue
            seen.add(key)
            lb, hb = boxes[b.name]
            if np.any(ha < lb - 1e-4) or np.any(hb < la - 1e-4):
                continue
            if _bvh(a, dg).overlap(_bvh(b, dg)):
                bad.append(f"{a.name} x {b.name}")
    return bad


def clip_check_cab(ctx) -> list[str]:
    """The cab set's moving parts (the needles, the knob, the treadle, the boot and the leg) against what they could run into."""
    Cb = ctx["Cb"]
    if not Cb["shown"]:
        return []
    dg = bpy.context.evaluated_depsgraph_get()
    bad = []
    for a, b in CS.moving_pairs(Cb):
        if a.hide_render or b.hide_render:
            continue
        la, ha = _aabb(a)
        lb, hb = _aabb(b)
        if np.any(ha < lb - 1e-4) or np.any(hb < la - 1e-4):
            continue
        if _bvh(a, dg).overlap(_bvh(b, dg)):
            bad.append(f"{a.name} x {b.name}")
    return bad


# ---------------------------------------------------------------- the light

def _sun_dir(yaw_deg: float) -> tuple[Vector, float]:
    d = Vector((SUN_FROM[0], SUN_FROM[1], 0.0)).normalized()
    d = Matrix.Rotation(math.radians(yaw_deg), 3, "Z") @ d
    el = math.radians(SUN_ELEV)
    return Vector((d.x * math.cos(el), d.y * math.cos(el), math.sin(el))), math.atan2(d.y, -d.x)


def light(ctx, st) -> dict:
    L = st.get("light") or {}
    sc = ctx["sc"]
    sc.view_settings.exposure = ctx["ev0"] + L.get("ev", 0.0)
    yaw = L.get("sun_yaw", 0.0)
    to_sun, want = _sun_dir(yaw)
    _, want0 = _sun_dir(0.0)
    ctx["sun"].rotation_quaternion = (-to_sun).to_track_quat("-Z", "Y")
    ctx["env_map"].inputs["Rotation"].default_value = (0.0, 0.0, ctx["env_rot0"] + want0 - want)
    f = ctx["fill"]
    # (in the cab its 0.6 m disc, a hand's breadth behind the lens, would mirror in the gauges' glass as a grey veil over the dial
    # and turn every chrome bezel white: there it lights, and is not seen in any reflection)
    f.visible_glossy = st["set"] != "cab"
    fill = L.get("fill")
    if fill:
        power, side, up = (list(fill) + [0.35, 0.25])[:3]
        mats = []
        for c in (st["cam_sh"][0], st["cam"], st["cam_sh"][1]):
            loc, tgt = Vector(c["loc"]), Vector(c["target"])
            fwd = (tgt - loc).normalized()
            right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
            p = loc + right * side + Vector((0.0, 0.0, up)) - fwd * 0.2
            mats.append({f.name: Matrix.LocRotScale(p, (tgt - p).to_track_quat("-Z", "Y"), Vector((1.0, 1.0, 1.0)))})
        key_shutter(ctx, mats, [f])
        f.data.energy = float(power)
    else:
        clear_keys([f])
        f.data.energy = 0.0
    return {"ev": round(sc.view_settings.exposure, 3), "sun_yaw": yaw, "fill": fill}


# ---------------------------------------------------------------- one frame

def place(ctx, st) -> dict:
    sc = ctx["sc"]
    extra = place_set(ctx, st)
    lit = light(ctx, st)
    lens = apply_cam(ctx, st["cam"])
    sc.frame_set(KEY_FRAME)
    bpy.context.view_layer.update()
    pts3 = tl.points(st, ctx)
    out = {"set": st["set"], "scen": st.get("scen"), "segment": st.get("segment"), "fstop": lens["fstop"],
           "subject_box": [round(v, 4) for v in subject_box(ctx, st.get("subject") or ["rig"])],
           "points": {k: proj(ctx, list(v)) for k, v in pts3.items() if v is not None},
           "t": st.get("t"), "u": st.get("u"), "card": st.get("card"), "tau": st.get("tau"), "light": lit, "fx_counts": extra,
           "cam": {"loc": [round(x, 4) for x in st["cam"]["loc"]], "target": [round(x, 4) for x in st["cam"]["target"]],
                   "lens": round(st["cam"]["lens"], 3), "roll": round(st["cam"].get("roll", 0.0), 3)}}
    if st.get("part"):
        out["part"] = st["part"]["name"]
        objs = [o for key in st["part"].get("groups", []) for o in ctx["groups"].get(key, []) if not o.hide_render]
        out["part_box"] = vert_box(ctx, objs) if objs else [0.0, 0.0, 0.0, 0.0]
        out["part_visible"] = round(visible_share(ctx, objs), 3) if objs else 0.0
    return out


def main():
    a = arguments()
    a.out.mkdir(parents=True, exist_ok=True)
    ctx = build(a.source, a.samples, trees=not a.no_trees)
    ctx["smoke_dir"] = a.out / "_smoke"
    ctx["smoke_dir"].mkdir(exist_ok=True)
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
        if a.clip_check:
            info["clips"] = clip_check(ctx, st) + clip_check_brake(ctx) + clip_check_cab(ctx)
            print("BRAKE_CLIP " + json.dumps({"frame": f, "segment": st.get("segment"), "clips": info["clips"]}), flush=True)
        if a.telemetry_only:
            out.append({"frame": f, "segment": st.get("segment"), "parts": [info]})
            print("BRAKE_TELEMETRY " + json.dumps({"frame": f, "segment": st.get("segment"), "part_box": info.get("part_box"),
                                                   "subject_box": info["subject_box"], "part_visible": info.get("part_visible")}),
                  flush=True)
            continue
        path = a.out / f"frame_{f:05d}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        info["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        rec = {"frame": f, "segment": st.get("segment"), "split": False, "parts": [info], "render_seconds": round(time.time() - t0, 1)}
        out.append(rec)
        print("BRAKE_FILM_FRAME " + json.dumps(rec, default=str), flush=True)
    (a.out / f"brake-film-frames-{frames[0]:05d}.json").write_text(json.dumps({"renderer_source_sha256": sources_sha(), "frames": out},
                                                                             indent=1, default=str))


if __name__ == "__main__":
    main()
