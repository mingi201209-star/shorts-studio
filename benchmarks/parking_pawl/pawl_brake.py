"""EP.65 brake set (Blender): a rear wheel's disc brake with an electric parking brake: the caliper's motor and gearbox bolted to
its back (line 9: "motors clamp the rear brakes").

The disc, the hub, the floating caliper, its pads and bracket are EP.59's (brake_vanes.vane_set, the vented disc's sizes). Behind
the caliper's piston housing (inboard): the gearbox (a dark moulded housing over the piston's axis and the motor's) and the motor's
can beside it, its plug; inside the gearbox (seen when its housing turns to a ghost: "X-ray") the motor's pinion and the big gear
that turns the spindle into the piston. The clamp: the motor spins, the big gear turns, the piston and the caliper's body squeeze
the pads (vane_geom.caliper_state) and the pads glow where they grip.

Frame: the disc's (vane_set.DISC_TO_WORLD at ORIGIN: the disc's axis along world +y, outboard; its y down). Parts: disc, hub,
caliper, piston, pad_in, pad_out, bracket, knuckle, motor, gearbox (inside the housing), backdrop."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_geom as G
from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.parking_pawl import pawl_mech as PM
from benchmarks.trailer_sway import sway_set as SS
from benchmarks.wheel_off import rig as RG

ORIGIN = Vector((0.0, 12.0, -60.0))
D = G.FRONT                                      # (a vented rear disc of the front's size: the caliper's numbers fit it)
PC = (G.PISTON_RC * math.cos(G.PHI_C), G.PISTON_RC * math.sin(G.PHI_C))   # the piston's axis (disc frame x, y)
MOTOR = (PC[0], PC[1] - 0.040)                   # the motor's axis: 40 mm towards the disc's -y (world up)
BOX_Z = (G.HOUSING_BACK - 0.0302, G.HOUSING_BACK - 0.0002)   # the gearbox along the disc's z (behind the piston housing)
CAN_Z = (BOX_Z[0] - 0.062, BOX_Z[0] + 0.0004)
BIG = {"teeth": 40, "r_tip": 0.0300, "r_root": 0.0272, "z": (BOX_Z[0] + 0.009, BOX_Z[0] + 0.017)}
PINION = {"teeth": 13, "r_tip": 0.0105, "r_root": 0.0080}
HOSE_DX, HOSE_Z = 0.014, G.HOUSING_BACK + 0.011          # the new banjo: on the housing's top, towards the hub, behind the bleed screw


def materials() -> dict:
    M = {}
    M["friction"] = VS.friction_iron("Rear disc friction face", heat=False)
    M["cast"] = VS.cast_iron("Rear disc cast iron")
    M["hat"] = VS.coated("Rear disc hat coating", (0.075, 0.077, 0.082))
    M["cut"] = R.pbr("Brake section iron", (0.24, 0.24, 0.245), 0.42, 0.55)
    M["cut_pad"] = R.pbr("Brake section pad", (0.06, 0.055, 0.05), 0.9, 0.0)
    M["cut_steel"] = R.pbr("Brake section steel", (0.5, 0.5, 0.52), 0.26, 1.0)
    M["caliper"] = VS.painted_casting("Rear caliper paint", (0.022, 0.022, 0.024), 0.42, 0.25)
    M["bracket"] = VS.cast_iron("Rear bracket cast iron", (0.17, 0.17, 0.175), rust=0.25, rust_col=(0.12, 0.065, 0.04))
    M["pad_fm"] = R.pbr("Rear pad friction material", (0.075, 0.068, 0.062), 0.88, 0.0)
    R.micro(M["pad_fm"], scale=3000.0, bump=0.5, rough_var=0.1, smudge=0.2)
    R.bsdf(M["pad_fm"]).inputs["Emission Color"].default_value = (1.0, 0.35, 0.06, 1)
    M["pad_bp"] = VS.coated("Rear pad backing plate", (0.018, 0.018, 0.02), 0.5, 0.2, flake=False)
    M["shim"] = R.pbr("Rear pad shim", (0.6, 0.6, 0.62), 0.3, 1.0)
    M["chrome"] = R.pbr("Rear piston chrome", (0.9, 0.9, 0.92), 0.06, 1.0)
    M["rubber"] = R.pbr("Brake rubber", (0.012, 0.012, 0.013), 0.55, 0.0, sheen_weight=0.2)
    M["hub"] = R.pbr("Rear hub steel", (0.27, 0.275, 0.28), 0.4, 1.0)
    R.micro(M["hub"], scale=1200.0, bump=0.03, rough_var=0.3, smudge=0.5)
    M["zinc"] = R.pbr("Rear zinc plated steel", (0.5, 0.505, 0.52), 0.34, 1.0)
    M["knuckle"] = VS.cast_iron("Rear hub carrier casting", (0.075, 0.075, 0.078), rust=0.15, rust_col=(0.065, 0.04, 0.026))
    M["shield"] = VS.painted_casting("Rear dust shield paint", (0.02, 0.02, 0.022), 0.5, 0.0)
    for k in ("caliper", "shield"):
        _brake_dust(M[k])
    M["motor"] = R.pbr("Parking brake motor housing", (0.030, 0.031, 0.033), 0.42, 0.0, Coat_Weight=0.3, Coat_Roughness=0.3)
    R.micro(M["motor"], scale=1400.0, bump=0.12, rough_var=0.15, smudge=0.2)
    SS._xray(M["motor"], R.bsdf(M["motor"]), colour=(0.55, 0.85, 1.0))
    M["can"] = R.pbr("Motor can steel", (0.32, 0.33, 0.34), 0.3, 1.0)
    M["gear"] = PM.machined("Parking brake gear steel", (0.62, 0.62, 0.64), 0.22)
    M["backdrop"] = R.pbr("Brake backdrop", (0.010, 0.011, 0.013), 0.85, 0.0)
    return M


def _brake_dust(mt, amount=0.16, colour=(0.075, 0.066, 0.058)):
    """vane_set.painted_casting's road dust (beige patches up to 45 %) read as camouflage on the dust shield seen whole: a thinner,
    darker film of brake dust instead."""
    for nd in mt.node_tree.nodes:
        if nd.bl_idname == "ShaderNodeMapRange" and abs(nd.inputs["To Max"].default_value - 0.45) < 1e-6:
            nd.inputs["To Max"].default_value = amount
        if nd.bl_idname == "ShaderNodeMix" and nd.data_type == "RGBA" and abs(nd.inputs[7].default_value[0] - 0.16) < 1e-6:
            nd.inputs[7].default_value = (*colour, 1)


def _stadium(c0, r0, c1, r1, n=24) -> list:
    """The convex hull of two circles (x, y), counter-clockwise."""
    dx, dy = c1[0] - c0[0], c1[1] - c0[1]
    dist = math.hypot(dx, dy)
    base = math.atan2(dy, dx)
    a = math.acos((r0 - r1) / dist)
    pts = []
    for t in np.linspace(base + a, base + 2 * math.pi - a, n):
        pts.append((c0[0] + r0 * math.cos(t), c0[1] + r0 * math.sin(t)))
    for t in np.linspace(base - a, base + a, n // 2):
        pts.append((c1[0] + r1 * math.cos(t), c1[1] + r1 * math.sin(t)))
    return pts


def _spur(teeth, r_tip, r_root, phase=0.0) -> list:
    p = 2 * math.pi / teeth
    pts = []
    for k in range(teeth):
        c = phase + k * p
        for a, r in ((-0.5 * p, r_root), (-0.28 * p, r_root), (-0.15 * p, r_tip), (0.15 * p, r_tip), (0.28 * p, r_root)):
            pts.append((r * math.cos(c + a), r * math.sin(c + a)))
    return pts


def _prism_z(name, outline, z0, z1, mats, part, parent, sharp=30.0):
    return VS.prism(name, outline, z0, z1, mats, parent=parent, part=part, sharp=sharp)


def motor_unit(M, body) -> dict:
    """The gearbox housing and the motor's can (on the caliper's body: they float with it), the gears inside."""
    parts = []
    box = _prism_z("Parking brake gearbox", _stadium(PC, 0.038, MOTOR, 0.0235), BOX_Z[0], BOX_Z[1], [M["motor"]], "motor", body)
    VS_bevel = box.modifiers.new("Edges", "BEVEL")
    VS_bevel.width, VS_bevel.segments, VS_bevel.limit_method = 0.002, 3, "ANGLE"
    parts.append(box)
    can = VS.lathe("Parking brake motor", [(0.0006, CAN_Z[0]), (0.0175, CAN_Z[0]), (0.0195, CAN_Z[0] + 0.002), (0.0195, CAN_Z[1]),
                                           (0.0006, CAN_Z[1])], [M["can"]], n=64, parent=body, part="motor", centre=MOTOR)
    parts.append(can)
    parts.append(VS.lathe("Motor end cap", [(0.0006, CAN_Z[0] - 0.006), (0.0185, CAN_Z[0] - 0.006), (0.0195, CAN_Z[0] - 0.004),
                                            (0.0195, CAN_Z[0] + 0.0001), (0.0006, CAN_Z[0] + 0.0001)], [M["motor"]], n=64,
                          parent=body, part="motor", centre=MOTOR))
    # the plug on the can's side (towards the disc's -x: away from the bracket), its locking tab
    px = MOTOR[0] - 0.0195
    parts.append(RG.boxes("Motor plug", [((px - 0.016, MOTOR[1] - 0.009, CAN_Z[0] + 0.012), (px + 0.001, MOTOR[1] + 0.009, CAN_Z[0] + 0.040))],
                          M["motor"], "motor", body, r=0.0015))
    parts.append(RG.boxes("Motor plug tab", [((px - 0.0185, MOTOR[1] - 0.004, CAN_Z[0] + 0.020), (px - 0.0158, MOTOR[1] + 0.004, CAN_Z[0] + 0.032))],
                          M["motor"], "motor", body, r=0.0006))
    # three bolts into the caliper's housing
    for a in (math.radians(200), math.radians(320), math.radians(80)):
        bx, by = PC[0] + 0.030 * math.cos(a), PC[1] + 0.030 * math.sin(a)
        parts.append(VS.lathe("Gearbox bolt", [(0.0006, BOX_Z[0] - 0.004), (0.0055, BOX_Z[0] - 0.004), (0.0055, BOX_Z[0] + 0.0001),
                                               (0.0006, BOX_Z[0] + 0.0001)], [M["zinc"]], n=6, parent=body, part="motor",
                              centre=(bx, by), sharp=20.0))
    # inside: the big gear on the piston's axis, the pinion on the motor's (turned by the renderer about their axes)
    big = VS.empty("Big gear spin", parent=body, mb=Matrix.Translation((PC[0], PC[1], 0.0)))
    pin = VS.empty("Pinion spin", parent=body, mb=Matrix.Translation((MOTOR[0], MOTOR[1], 0.0)))
    g1 = _prism_z("Parking brake big gear", _spur(BIG["teeth"], BIG["r_tip"], BIG["r_root"]), BIG["z"][0], BIG["z"][1], [M["gear"]],
                  "gearbox", big)
    g2 = _prism_z("Parking brake pinion", _spur(PINION["teeth"], PINION["r_tip"], PINION["r_root"], math.pi / PINION["teeth"]),
                  BIG["z"][0] + 0.0005, BIG["z"][1] - 0.0005, [M["gear"]], "gearbox", pin)
    sp = VS.lathe("Pinion shaft", [(0.0006, BOX_Z[0] + 0.003), (0.003, BOX_Z[0] + 0.003), (0.003, BOX_Z[1] - 0.003),
                                   (0.0006, BOX_Z[1] - 0.003)], [M["gear"]], n=24, parent=pin, part="gearbox")
    hubg = VS.lathe("Big gear hub", [(0.0006, BOX_Z[0] + 0.003), (0.008, BOX_Z[0] + 0.003), (0.008, BOX_Z[1] - 0.003),
                                     (0.0006, BOX_Z[1] - 0.003)], [M["gear"]], n=32, parent=big, part="gearbox")
    inside = [g1, g2, sp, hubg]
    return {"parts": parts, "inside": inside, "big": big, "pinion": pin}


def carrier(M, parent) -> list:
    """The hub carrier behind the hub (its bearing housing, the dust shield, a stub of the trailing arm)."""
    objs = [VS.lathe("Rear bearing housing", [(G.BEARING_R0, G.BEARING_Z[0]), (G.BEARING_R1, G.BEARING_Z[0]),
                                              (G.BEARING_R1, G.BEARING_Z[1] - 0.003), (G.BEARING_R1 - 0.003, G.BEARING_Z[1]),
                                              (G.BEARING_R0, G.BEARING_Z[1])], [M["knuckle"]], parent=parent, part="knuckle", n=96)]
    objs.append(VS.lathe("Rear dust shield", G.shield_profile(), [M["shield"]], None, 192, G.PHI_C + G.SHIELD_NOTCH,
                         G.PHI_C - G.SHIELD_NOTCH + 2 * math.pi, cap_mat=0, parent=parent, part="knuckle"))
    objs.append(VS.tube("Trailing arm stub", [(0.072, 0.018, -0.052), (0.15, 0.05, -0.075), (0.30, 0.09, -0.10)], 0.020, [M["knuckle"]],
                        parent=parent, part="knuckle", sides=20))
    return objs


def hose(M, body, caliper) -> list:
    """EP.59's hose and banjo leave the housing's back, where the gearbox sits now: off with them. This hose leaves a banjo on the
    housing's top (beside the bleed screw, towards the hub) and climbs to the body, leaning inboard over the gearbox."""
    for o in list(caliper["body"]):
        if o.name.startswith(("Rear caliper hose", "Rear caliper banjo")):
            caliper["body"].remove(o)
            bpy.data.objects.remove(o, do_unlink=True)
    bx, bz = PC[0] + HOSE_DX, HOSE_Z
    top = PC[1] - math.sqrt(G.HOUSING_R ** 2 - HOSE_DX ** 2)            # the housing's surface there (disc frame: -y is up)
    ey = top - 0.0025                                                    # the eye's middle (its foot 2 mm into the housing's boss)
    objs = [RG.cyls("Rear caliper banjo", [((bx, ey, bz), (0.0, 1.0, 0.0), 0.0085, 0.009)], M["zinc"], "caliper", body, seg=32,
                    r_bevel=0.0007),
            RG.cyls("Rear caliper banjo bolt", [((bx, ey - 0.0068, bz), (0.0, 1.0, 0.0), 0.0072, 0.0045)], M["zinc"], "caliper", body,
                    seg=6, r_bevel=0.0004),
            RG.cyls("Rear caliper hose ferrule", [((bx + 0.0135, ey, bz), (1.0, 0.0, 0.0), 0.0060, 0.014)], M["zinc"], "caliper", body,
                    seg=24, r_bevel=0.0005)]
    pts = VS._smooth_path([(bx + 0.016, ey, bz), (bx + 0.030, ey - 0.003, bz - 0.002), (bx + 0.040, ey - 0.030, bz - 0.008),
                           (bx + 0.046, ey - 0.12, bz - 0.030), (bx + 0.052, ey - 0.26, bz - 0.050), (bx + 0.056, ey - 0.42, bz - 0.065)], 48)
    objs.append(VS.tube("Rear caliper hose", pts, 0.0052, [M["rubber"]], parent=body, part="caliper", sides=16))
    return objs


def lamps(root_world: Matrix) -> dict:
    L = {}
    c = root_world.translation
    for name, off, energy, size, colour in (("Brake key", (-0.55, -0.55, 0.45), 26.0, 0.5, (1.0, 0.95, 0.88)),
                                            ("Brake rim", (0.35, 0.45, 0.40), 14.0, 0.4, (0.85, 0.9, 1.0)),
                                            ("Brake fill", (-0.40, -0.35, -0.35), 6.0, 0.8, (1.0, 0.97, 0.93)),
                                            ("Brake top", (-0.05, -0.10, 0.60), 8.0, 0.5, (1.0, 0.92, 0.85))):
        lt = bpy.data.lights.new(name, "AREA")
        lt.energy, lt.size, lt.color = energy, size, colour
        o = bpy.data.objects.new(name, lt)
        bpy.context.collection.objects.link(o)
        o.location = c + Vector(off)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = (c + Vector((-0.12, -0.05, 0.0)) - o.location).to_track_quat("-Z", "Y")
        L[name] = o
    return L


def build(M=None) -> dict:
    M = M or materials()
    mw = Matrix.Translation(ORIGIN) @ VS.DISC_TO_WORLD
    root = VS.empty("Brake corner", mb=mw)
    spin = VS.empty("Brake disc spin", parent=root)
    B = {"root": root, "spin": spin, "M": M}
    B["disc"] = VS.disc("Rear disc", D, M, spin)
    B["hub"] = VS.hub("Rear hub", D, M, spin)
    par = {k: VS.empty(f"Rear caliper {k}", parent=root) for k in ("body", "piston", "pad_in", "pad_out")}
    B["parents"] = par
    B["caliper"] = VS.caliper("Rear caliper", D, M, M["caliper"], par)
    B["bracket"] = VS.bracket("Rear bracket", D, M, root)
    B["carrier"] = carrier(M, root)
    B["motor"] = motor_unit(M, par["body"])
    B["hose"] = hose(M, par["body"], B["caliper"])
    back = R.rbox("Brake backdrop", (-3.0, 1.2, -3.0), (3.0, 1.21, 3.0), M["backdrop"], r=0.0)
    back.matrix_world = Matrix.Translation(ORIGIN) @ back.matrix_world
    back["part"] = "backdrop"
    B["backdrop"] = back
    B["lamps"] = lamps(mw)
    return B


def pose(B, squeeze: float, motor_turns: float = 0.0, xray: float = 0.0, glow: float = 0.0, disc_turn: float = 0.0) -> None:
    """The clamp (squeeze 0..1: vane_geom.caliper_state), the motor's turns so far (the pinion; the big gear at 13/40 of them),
    the gearbox's housing as a ghost (xray), the pads' glow, the disc's turn (rad)."""
    st = G.caliper_state(D, squeeze)
    for k in ("body", "piston", "pad_in", "pad_out"):
        B["parents"][k].matrix_basis = Matrix.Translation((0.0, 0.0, st[k]))
    a = 2 * math.pi * motor_turns
    B["motor"]["pinion"].matrix_basis = Matrix.Translation((MOTOR[0], MOTOR[1], 0.0)) @ Matrix.Rotation(a, 4, "Z")
    B["motor"]["big"].matrix_basis = (Matrix.Translation((PC[0], PC[1], 0.0))
                                      @ Matrix.Rotation(-a * PINION["teeth"] / BIG["teeth"], 4, "Z"))
    SS.set_xray(B["M"]["motor"], xray)
    for o in B["motor"]["inside"]:
        o.hide_render = xray < 0.02
    R.bsdf(B["M"]["pad_fm"]).inputs["Emission Strength"].default_value = 7.0 * glow
    B["spin"].matrix_basis = Matrix.Rotation(disc_turn, 4, "Z")
