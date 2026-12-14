"""EP.65 cabin set (Blender): a sedan's centre console between the front seats, seen from the driver's seat.

- The shift lever (an inline gate: P at the front, then R, N, D), its knob (leather, a chrome ring, the release button on the
  driver's side), four lamps beside the gate (the lit one is the lever's place: P red, the rest white). No letters anywhere.
- The classic rear of the console: the hand brake lever (its grip, the release button at its end) in its slot; or the modern rear:
  a flat top with the electric parking brake's switch (a tab that lifts, its red lamp) and a cup holder.
- Around them: the console's sides and the piano-black gate panel, the dash's centre stack (a dark screen, vents, knobs), the
  seats' inner bolsters, the carpet. Light: the low sun through the driver's window (leaf shadows sweep across when the car rolls:
  a moving gobo the camera cannot see), a soft sky light over the roof, the windscreen's glow behind the dash.

Frame (the set's root at ORIGIN): x towards the passenger, y forward, z up; the floor at z = 0. Parts: console, shifter, brake
lever, switch, seat, dash (the clip check's), gobo (not a solid)."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from benchmarks.brake_vanes import vane_set as VS
from benchmarks.doorhandle import door_real as R
from benchmarks.trailer_sway import sway_set as SS
from benchmarks.wheel_off import rig as RG
from benchmarks.wheel_off import wheel_set as S
from benchmarks.wheel_off import wheel_world as WW

_n, _l, _m = S._n, S._l, SS._m

ORIGIN = Vector((0.0, 6.0, -60.0))
TOP = 0.495                                      # the console's top (its panels' faces)
PANEL_Z = (0.480, TOP)
SHIFT_PIVOT = (0.0, 0.170, 0.455)
SHIFT_SLOT = (-0.0095, 0.0095, 0.144, 0.196)     # x0, x1, y0, y1
SHIFT_ANGLES = {"P": 14.0, "R": 5.0, "N": -3.5, "D": -12.0}   # degrees, the knob forward (+y) positive
GATE_LAMPS = {"P": 0.190, "R": 0.178, "N": 0.166, "D": 0.154}  # their y beside the slot
BRAKE_PIVOT = (0.0, -0.060, 0.456)
BRAKE_SLOT = (-0.024, 0.024, -0.440, -0.040)
BRAKE_UP = 26.0                                  # degrees: the lever fully pulled
SUN_DIR = Vector((-0.75, 0.43, 0.50)).normalized()   # towards the sun (from the driver's side, a little ahead, low)


def materials() -> dict:
    M = {}
    M["dash"] = SS.dash_mat("Console plastic")
    R.bsdf(M["dash"]).inputs["Base Color"].default_value = (0.055, 0.055, 0.058, 1)
    M["leather"] = R.pbr("Console leather", (0.045, 0.036, 0.030), 0.46, 0.0, Sheen_Weight=0.25, Sheen_Roughness=0.4)
    R.micro(M["leather"], scale=2600.0, bump=0.35, rough_var=0.15, smudge=0.25)
    M["seat"] = R.pbr("Seat leather", (0.06, 0.048, 0.04), 0.5, 0.0, Sheen_Weight=0.2, Sheen_Roughness=0.4)
    R.micro(M["seat"], scale=1800.0, bump=0.3, rough_var=0.15, smudge=0.3)
    M["piano"] = R.pbr("Piano black trim", (0.004, 0.004, 0.005), 0.12, 0.0, Coat_Weight=1.0, Coat_Roughness=0.015)
    M["chrome"] = R.pbr("Trim chrome", (0.88, 0.88, 0.9), 0.06, 1.0)
    M["satin"] = R.pbr("Satin aluminium trim", (0.62, 0.62, 0.64), 0.28, 1.0)
    M["carpet"] = R.pbr("Carpet", (0.04, 0.04, 0.042), 0.95, 0.0)
    R.micro(M["carpet"], scale=900.0, bump=0.8, rough_var=0.05, smudge=0.1)
    M["screen"] = R.pbr("Dark screen", (0.003, 0.003, 0.004), 0.05, 0.0, Coat_Weight=1.0, Coat_Roughness=0.01)
    M["vent"] = R.pbr("Vent plastic", (0.012, 0.012, 0.013), 0.6, 0.0)
    M["lamp_white"] = SS._emissive("Gate lamp white", (1.0, 0.95, 0.85), base=(0.1, 0.1, 0.1), rough=0.3)
    M["lamp_red"] = SS._emissive("Gate lamp red", (1.0, 0.06, 0.02), base=(0.2, 0.02, 0.02), rough=0.3)
    M["epb_red"] = SS._emissive("Parking brake lamp", (1.0, 0.08, 0.02), base=(0.18, 0.02, 0.02), rough=0.3)
    M["window"] = VS.emitter("Window daylight", (0.85, 0.9, 1.0), 1.2)
    M["gobo"] = R.pbr("Leaf shadow gobo", (0.0, 0.0, 0.0), 1.0, 0.0)
    return M


def _box(name, lo, hi, mat, part, parent, r=0.004, seg=3):
    return RG.boxes(name, [(lo, hi)], mat, part, parent, r=r, seg=seg)


def _frame(name, x0, x1, y0, y1, slot, z0, z1, mat, part, parent):
    """A panel x0..x1, y0..y1 (z0..z1) round a slot (sx0, sx1, sy0, sy1): four boxes."""
    sx0, sx1, sy0, sy1 = slot
    specs = [((x0, y0, z0), (sx0, y1, z1)), ((sx1, y0, z0), (x1, y1, z1)), ((sx0, y0, z0), (sx1, sy0, z1)), ((sx0, sy1, z0), (sx1, y1, z1))]
    return RG.boxes(name, specs, mat, part, parent, r=0.0015, seg=2)


def console(M, root) -> dict:
    parts = []
    # the body (to z 0.44), its side and end walls up to the panels, the cavity under the panels dark
    parts.append(_box("Console body", (-0.105, -0.62, 0.0), (0.105, 0.38, 0.44), M["dash"], "console", root, r=0.02))
    parts.append(RG.boxes("Console walls", [((-0.105, -0.62, 0.43), (-0.092, 0.38, PANEL_Z[0])), ((0.092, -0.62, 0.43), (0.105, 0.38, PANEL_Z[0])),
                                            ((-0.092, 0.365, 0.43), (0.092, 0.38, PANEL_Z[0])), ((-0.092, -0.62, 0.43), (-0.092 + 0.184, -0.605, PANEL_Z[0]))],
                          M["dash"], "console", root, r=0.002, seg=2))
    # the gate panel (piano black) round the shift slot, its satin bezel, the four lamps
    parts.append(_frame("Gate panel", -0.095, 0.095, 0.02, 0.365, SHIFT_SLOT, PANEL_Z[0], PANEL_Z[1], M["piano"], "console", root))
    sx0, sx1, sy0, sy1 = SHIFT_SLOT
    b = 0.004
    parts.append(_frame("Gate bezel", sx0 - b, sx1 + b, sy0 - b, sy1 + b, SHIFT_SLOT, PANEL_Z[1], PANEL_Z[1] + 0.0012, M["satin"], "console",
                        root))
    lamps = {}
    for k, y in GATE_LAMPS.items():
        lamps[k] = RG.cyls(f"Gate lamp {k}", [((0.030, y, PANEL_Z[1] + 0.0004), (0, 0, 1), 0.0032, 0.0008)],
                           M["lamp_red"] if k == "P" else M["lamp_white"], "console", root, seg=24)
        lamps[k].data.materials[0] = (M["lamp_red"] if k == "P" else M["lamp_white"]).copy()
    # the cavity's floor under the panels (dark)
    parts.append(_box("Console cavity", (-0.092, -0.605, 0.430), (0.092, 0.365, 0.4402), M["vent"], "console", root, r=0.0))
    return {"parts": parts, "lamps": lamps}


def shifter(M, root) -> dict:
    node = VS.empty("Shift lever", parent=root, mb=Matrix.Translation(SHIFT_PIVOT))
    parts = [RG.cyls("Shift stalk", [((0.0, 0.0, 0.075), (0, 0, 1), 0.0072, 0.15)], M["satin"], "shifter", node, seg=32)]
    parts.append(RG.cyls("Shift pivot", [((0.0, 0.0, 0.0), (1, 0, 0), 0.010, 0.028)], M["vent"], "shifter", node, seg=24))
    parts.append(RG.cyls("Knob ring", [((0.0, 0.0, 0.152), (0, 0, 1), 0.0205, 0.008)], M["chrome"], "shifter", node, seg=48,
                         r_bevel=0.0015))
    # the knob: leather, wider towards its top, a satin cap
    prof = [(0.0, 0.156), (0.0195, 0.156), (0.0235, 0.170), (0.0285, 0.195), (0.0300, 0.215), (0.0285, 0.229), (0.0240, 0.236),
            (0.0, 0.236)]
    parts.append(VS.lathe("Shift knob", prof, [M["leather"]], n=64, parent=node, part="shifter"))
    parts.append(VS.lathe("Shift knob cap", [(0.0, 0.2355), (0.0225, 0.2355), (0.0185, 0.2395), (0.0, 0.2402)], [M["satin"]], n=64,
                          parent=node, part="shifter"))
    bnode = VS.empty("Shift button", parent=node)
    btn = RG.boxes("Shift knob button", [((-0.0335, -0.010, 0.196), (-0.0275, 0.010, 0.214))], M["satin"], "shifter", bnode, r=0.0025)
    parts.append(btn)
    return {"node": node, "button": bnode, "parts": parts}


def brake_lever(M, root) -> dict:
    node = VS.empty("Hand brake lever", parent=root, mb=Matrix.Translation(BRAKE_PIVOT))
    parts = [RG.boxes("Brake lever arm", [((-0.006, -0.20, -0.010), (0.006, 0.0, 0.012))], M["dash"], "brake_lever", node, r=0.003)]
    # the grip: a rounded bar along -y, a little proud of the panel at rest; the release button in its end
    secs = []
    for y in np.linspace(-0.13, -0.33, 10):
        k = (y + 0.13) / -0.20
        rw = 0.016 + 0.003 * math.sin(math.pi * k)
        rh = 0.014 + 0.002 * math.sin(math.pi * k)
        secs.append([(rw * math.cos(a), y, 0.030 + rh * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)])
    parts.append(RG.loft("Brake lever grip", secs, [M["leather"]], "brake_lever", node))
    parts.append(RG.boxes("Brake lever neck", [((-0.008, -0.14, 0.006), (0.008, -0.05, 0.026))], M["dash"], "brake_lever", node, r=0.004))
    bnode = VS.empty("Brake button", parent=node)
    parts.append(RG.cyls("Brake release button", [((0.0, -0.335, 0.030), (0, 1, 0), 0.0075, 0.012)], M["chrome"], "brake_lever", bnode,
                         seg=24, r_bevel=0.0015))
    return {"node": node, "button": bnode, "parts": parts}


def rear_classic(M, root) -> list:
    return [_frame("Brake panel", -0.095, 0.095, -0.605, 0.02, BRAKE_SLOT, PANEL_Z[0], PANEL_Z[1], M["dash"], "console", root),
            _box("Armrest", (-0.105, -0.62, TOP), (0.105, -0.47, 0.575), M["leather"], "console", root, r=0.025, seg=4)]


def rear_modern(M, root) -> dict:
    parts = [_box("Modern rear panel", (-0.095, -0.605, PANEL_Z[0]), (0.095, 0.02, PANEL_Z[1]), M["piano"], "console", root, r=0.0015,
                  seg=2),
             _box("Armrest (modern)", (-0.105, -0.62, TOP), (0.105, -0.47, 0.575), M["leather"], "console", root, r=0.025, seg=4)]
    # the parking brake's switch: a satin bezel, the tab (lifts when it sets), its red lamp; a second button beside it (no symbol)
    parts.append(_box("Switch bezel", (0.022, -0.150, TOP + 0.0002), (0.072, -0.070, TOP + 0.0035), M["satin"], "switch", root, r=0.0015,
                      seg=2))
    tab = VS.empty("Switch tab", parent=root)
    parts.append(_box("Switch tab body", (0.030, -0.140, TOP + 0.0036), (0.064, -0.080, TOP + 0.0110), M["dash"], "switch", tab,
                      r=0.003, seg=3))
    lamp = RG.cyls("Parking brake lamp", [((0.047, -0.128, TOP + 0.0113), (0, 0, 1), 0.0042, 0.0007)], M["epb_red"], "switch", tab,
                   seg=24)
    parts.append(lamp)
    parts.append(_box("Hold button", (-0.062, -0.140, TOP + 0.0002), (-0.028, -0.090, TOP + 0.0075), M["dash"], "switch", root,
                      r=0.003, seg=3))
    parts.append(RG.cyls("Cup holder rims", [((sx * 0.045, -0.30, TOP + 0.0005), (0, 0, 1), 0.040, 0.0010) for sx in (-1, 1)],
                         M["satin"], "console", root, seg=48))
    parts.append(RG.cyls("Cup holder wells", [((sx * 0.045, -0.30, TOP + 0.0011), (0, 0, 1), 0.036, 0.0004) for sx in (-1, 1)],
                         M["vent"], "console", root, seg=48))
    return {"parts": parts, "tab": tab, "lamp": lamp}


def surroundings(M, root) -> list:
    parts = []
    parts.append(_box("Carpet", (-0.95, -1.10, -0.02), (0.95, 0.70, -0.0004), M["carpet"], "seat", root, r=0.0))   # (under the console)
    # the dash's centre stack in front of the console (tilted back): the screen, two vents with slats, three knobs
    st = VS.empty("Centre stack", parent=root, mb=Matrix.Translation((0.0, 0.40, 0.30)) @ Matrix.Rotation(math.radians(-16.0), 4, "X"))
    parts.append(_box("Centre stack body", (-0.17, 0.0, 0.0), (0.17, 0.16, 0.68), M["dash"], "dash", st, r=0.02))
    parts.append(_box("Centre stack screen", (-0.115, -0.004, 0.36), (0.115, 0.0005, 0.52), M["screen"], "dash", st, r=0.004))
    for sx in (-1, 1):
        parts.append(_box(f"Vent {sx:+d}", (sx * 0.035 - 0.05, -0.004, 0.56), (sx * 0.035 + 0.05, 0.0005, 0.62), M["vent"], "dash", st,
                          r=0.004))
        for k in range(5):
            z = 0.567 + k * 0.011
            parts.append(_box(f"Vent slat {sx:+d} {k}", (sx * 0.035 - 0.048, -0.008, z), (sx * 0.035 + 0.048, -0.003, z + 0.003),
                              M["satin"], "dash", st, r=0.0008, seg=2))
    parts.append(RG.cyls("Stack knobs", [((x, -0.012, 0.24), (0, 1, 0), 0.016, 0.022) for x in (-0.09, 0.0, 0.09)], M["satin"], "dash", st,
                         seg=40, r_bevel=0.002))
    parts.append(_box("Dash upper", (-0.95, 0.52, 0.80), (0.95, 0.95, 0.98), M["dash"], "dash", root, r=0.04))
    # the seats' cushions and backrests (their inner bolsters next to the console)
    for sx in (-1, 1):
        x0, x1 = (0.13, 0.62) if sx > 0 else (-0.62, -0.13)
        parts.append(_box(f"Seat cushion {sx:+d}", (x0, -0.78, 0.18), (x1, 0.06, 0.40), M["seat"], "seat", root, r=0.05, seg=4))
        xi = x0 if sx > 0 else x1 - 0.07
        parts.append(_box(f"Seat bolster {sx:+d}", (xi, -0.78, 0.38), (xi + 0.07, 0.02, 0.47), M["seat"], "seat", root, r=0.03, seg=4))
        bk = VS.empty(f"Seat back {sx:+d}", parent=root, mb=Matrix.Translation((0.0, -0.74, 0.38)) @ Matrix.Rotation(math.radians(14.0), 4, "X"))
        parts.append(_box(f"Seat backrest {sx:+d}", (x0, -0.16, 0.0), (x1, 0.0, 0.78), M["seat"], "seat", bk, r=0.05, seg=4))
    # the windows' daylight (out of focus beyond the dash and the driver's side)
    win = [VS.mesh_obj("Windscreen glow", [(-0.9, 1.05, 0.98), (0.9, 1.05, 0.98), (0.9, 1.30, 1.35), (-0.9, 1.30, 1.35)], [(0, 1, 2, 3)],
                       [M["window"]], parent=root, part="window"),
           VS.mesh_obj("Side window glow", [(-1.05, -0.9, 0.82), (-1.05, 0.55, 0.82), (-1.05, 0.55, 1.22), (-1.05, -0.9, 1.22)],
                       [(0, 1, 2, 3)], [M["window"]], parent=root, part="window")]
    for o in win:
        o.visible_shadow = False
    return parts + win


def gobo(M, root, seed=65) -> bpy.types.Object:
    """Leaf blobs on a plane across the sun's path (shadows only: the camera, reflections and the bounce light never see it)."""
    rng = np.random.default_rng(seed)
    V, F = [], []
    for _ in range(300):
        cy, cz = rng.uniform(-3.0, 3.0), rng.uniform(-0.5, 0.9)
        r = rng.uniform(0.018, 0.07)
        e = rng.uniform(0.5, 1.0)
        a0 = rng.uniform(0, math.pi)
        base = len(V)
        n = 12
        for k in range(n):
            a = 2 * math.pi * k / n
            dy, dz = r * math.cos(a), r * e * math.sin(a)
            V.append((0.0, cy + dy * math.cos(a0) - dz * math.sin(a0), cz + dy * math.sin(a0) + dz * math.cos(a0)))
        F.append(tuple(range(base, base + n)))
    node = VS.empty("Gobo slide", parent=root)
    # the plane faces the sun: its normal along SUN_DIR, 0.9 m out from the console's top along it
    q = SUN_DIR.to_track_quat("X", "Z").to_matrix().to_4x4()
    holder = VS.empty("Gobo frame", parent=root, mb=Matrix.Translation(Vector((0.0, 0.1, TOP)) + SUN_DIR * 0.9) @ q)
    node.parent = holder
    o = VS.mesh_obj("Leaf gobo", V, F, [M["gobo"]], parent=node, part="gobo", smooth=False)
    o.visible_camera = False
    o.visible_diffuse = False
    o.visible_glossy = False
    o.visible_transmission = False
    o.visible_volume_scatter = False
    return o, node


def lights(root) -> dict:
    L = {}
    sun = bpy.data.objects.new("Cabin sun", bpy.data.lights.new("Cabin sun", "SUN"))
    bpy.context.collection.objects.link(sun)
    sun.parent = root
    sun.data.energy = 5.0
    sun.data.color = (1.0, 0.82, 0.62)
    sun.data.angle = math.radians(0.6)
    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = (-SUN_DIR).to_track_quat("-Z", "Y")
    L["sun"] = sun
    for name, loc, target, energy, size, colour in (("Cabin sky", (0.1, 0.0, 1.35), (0.0, 0.05, 0.5), 40.0, 1.2, (0.80, 0.88, 1.0)),
                                                    ("Cabin front", (0.25, 0.95, 1.05), (0.0, 0.1, 0.55), 18.0, 0.8, (1.0, 0.92, 0.82)),
                                                    ("Cabin rim", (0.85, -0.55, 0.85), (0.0, 0.0, 0.6), 9.0, 0.5, (0.85, 0.9, 1.0)),
                                                    ("Cabin fill", (-0.70, -0.70, 0.95), (0.0, -0.10, 0.50), 6.0, 0.9, (1.0, 0.95, 0.9))):
        lt = bpy.data.lights.new(name, "AREA")
        lt.energy, lt.size, lt.color = energy, size, colour
        o = bpy.data.objects.new(name, lt)
        bpy.context.collection.objects.link(o)
        o.parent = root
        o.location = loc
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y")
        L[name] = o
    return L


def build(M=None) -> dict:
    M = M or materials()
    root = VS.empty("Cabin", mb=Matrix.Translation(ORIGIN))
    K = {"root": root, "M": M}
    K["console"] = console(M, root)
    K["shifter"] = shifter(M, root)
    K["brake"] = brake_lever(M, root)
    K["classic"] = rear_classic(M, root)
    K["modern"] = rear_modern(M, root)
    K["around"] = surroundings(M, root)
    K["gobo"], K["gobo_node"] = gobo(M, root)
    K["lights"] = lights(root)
    return K


def pose(K, shift: float, button: float = 0.0, brake: float = 0.0, brake_button: float = 0.0, modern: bool = False,
         epb: float = 0.0, gear_lamp: str = "P", gobo: float = 0.0) -> None:
    """The shift lever at `shift` degrees (knob forward +), its button pressed `button` (0..1); the hand brake lever pulled `brake`
    (0..1) and its button `brake_button`; the modern rear (the switch lifted and lit by `epb`, 0..1) or the classic one; the gate's
    lamp for gear_lamp lit; the leaf shadows slid `gobo` metres (the car rolling forward slides them back)."""
    K["shifter"]["node"].matrix_basis = Matrix.Translation(SHIFT_PIVOT) @ Matrix.Rotation(math.radians(-shift), 4, "X")
    K["shifter"]["button"].matrix_basis = Matrix.Translation((0.004 * button, 0.0, 0.0))
    K["brake"]["node"].matrix_basis = Matrix.Translation(BRAKE_PIVOT) @ Matrix.Rotation(math.radians(-BRAKE_UP * brake), 4, "X")
    K["brake"]["button"].matrix_basis = Matrix.Translation((0.0, 0.005 * brake_button, 0.0))
    for o in K["brake"]["parts"] + K["classic"]:
        o.hide_render = modern
    for o in K["modern"]["parts"]:
        o.hide_render = not modern
    K["modern"]["tab"].matrix_basis = Matrix.Translation((0.0, 0.0, 0.003 * epb))
    SS.set_emission(K["M"]["epb_red"], 9.0 * epb)
    for k, o in K["console"]["lamps"].items():
        SS.set_emission(o.data.materials[0], (6.0 if k == "P" else 4.0) if k == gear_lamp else 0.0)
    K["gobo_node"].matrix_basis = Matrix.Translation((0.0, gobo, 0.0))
