"""EP.61 numbers: why you never open a hot radiator cap. Pure Python (no Blender): the set, the sim, the timeline and the tests read
the same sizes.

The car is the pinned CC0 sedan at rest (world = the car's frame: nose +y, its right +x, the ground z = 0). Its hood is cut out of the
body along the planes x = +-HOOD_X, y = HOOD_Y0, y = HOOD_Y1 and hinged at its back edge; under it, the engine bay built here: a
crossflow radiator behind the grille (its core in the y = RAD_Y plane), the filler neck and the pressure cap on its right-hand tank,
the fan shroud behind it, a transverse four-cylinder engine under a plastic cover, the hoses, the coolant reservoir, the battery, the
air box, the strut towers, the inner fender aprons, the firewall and its cowl, the radiator support with the hood latch and the prop
rod, the splash shield underneath.

The studio (far off, dark backdrop): the engine cut through one cylinder's axis (the block and the head, the water jacket round the
bore, the piston), and the radiator cap and its filler neck cut in half (the shell, the spring, the pressure valve and its rubber seal,
the vacuum valve, the overflow port). Sizes are those of a typical small car's radiator and a 16 psi (1.1 bar) cap, 47 mm across."""
from __future__ import annotations

import math

# ---------------------------------------------------------------- the car (measured from the pinned CC0 sedan)
HOOD_X, HOOD_Y0, HOOD_Y1 = 0.70, 0.905, 1.835      # the hood's cut lines
HOOD_HINGE = (0.0, HOOD_Y0, 0.842)                  # its hinge line (along x) at the back edge, on the skin
HOOD_OPEN = math.radians(58.0)                      # how far it is raised in the bay shots
HOOD_Z = ((0.905, 0.842), (1.30, 0.827), (1.50, 0.814), (1.70, 0.783), (1.80, 0.762), (1.835, 0.724))   # the skin along the middle


def hood_skin_z(y: float) -> float:
    """The closed hood's skin height (m) above y, by straight pieces between the measured points."""
    pts = HOOD_Z
    if y <= pts[0][0]:
        return pts[0][1]
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return pts[-1][1]


# ---------------------------------------------------------------- the radiator
RAD_Y = 1.700                                       # the core's middle plane
CORE = {"x0": -0.33, "x1": 0.33, "z0": 0.30, "z1": 0.62, "t": 0.027}
TANK = {"w": 0.055, "y0": RAD_Y - 0.031, "y1": RAD_Y + 0.027, "z0": 0.28, "z1": 0.645}    # each end tank, outside the core's x
NECK_C = (0.3575, RAD_Y - 0.002)                    # the filler neck's axis (x, y), on the right tank's top
NECK_Z0 = TANK["z1"]                                # where the neck rises from the tank
NECK_H = 0.030
NECK_RO, NECK_RI = 0.0165, 0.0136                   # the neck's outer and inner radius
SEAT_Z = NECK_Z0 + NECK_H                           # the cap's flange sits here (the neck's lip)
CAP_R, CAP_H = 0.0235, 0.021                        # the cap: 47 mm across its ears' circle, 21 mm tall
OVERFLOW = (NECK_C[0] + NECK_RO + 0.006, NECK_C[1], SEAT_Z - 0.011)     # the overflow nipple's tip, on the neck's side (above the seal)
LIQUID_Z = SEAT_Z - 0.026                           # the coolant's level in the neck (full, cold): under the valve's seat

# ---------------------------------------------------------------- the rest of the bay
SUPPORT = {"x": 0.60, "y0": 1.755, "y1": 1.805, "z0": 0.672, "z1": 0.702}   # the radiator support's top bar
LATCH = {"x": 0.045, "y0": 1.760, "y1": 1.800, "z1": 0.735}
SHROUD = {"x": 0.315, "y0": 1.600, "y1": 1.655, "z0": 0.305, "z1": 0.612, "fan_r": 0.142, "fan_c": (0.0, 0.455)}
ENGINE = {"x0": -0.33, "x1": 0.26, "y0": 1.02, "y1": 1.50, "z0": 0.30, "z1": 0.585}       # block + head (transverse)
VALVE_COVER = {"x0": -0.30, "x1": 0.22, "y0": 1.10, "y1": 1.44, "z0": 0.585, "z1": 0.645}
ENGINE_COVER = {"x0": -0.26, "x1": 0.19, "y0": 1.08, "y1": 1.46, "z0": 0.645, "z1": 0.705}
HEAT_SHIELD = {"x0": -0.28, "x1": 0.20, "y0": 1.505, "y1": 1.545, "z0": 0.36, "z1": 0.56}  # over the exhaust manifold (front)
INTAKE = {"x0": -0.30, "x1": 0.20, "y0": 0.97, "y1": 1.08, "z0": 0.44, "z1": 0.62}
THERMOSTAT = (-0.345, 1.38, 0.53)                   # the thermostat housing, on the head's left end
WATER_PUMP = (0.26, 1.43, 0.40)                     # the water pump's inlet, on the block's right end
RESERVOIR = {"x0": 0.445, "x1": 0.585, "y0": 1.36, "y1": 1.55, "z0": 0.47, "z1": 0.655, "level": 0.565}
RES_CAP = (0.515, 1.455, 0.655)
BATTERY = {"x0": -0.605, "x1": -0.425, "y0": 1.30, "y1": 1.50, "z0": 0.44, "z1": 0.615}
AIR_BOX = {"x0": 0.33, "x1": 0.585, "y0": 1.185, "y1": 1.345, "z0": 0.50, "z1": 0.665}   # between the strut tower and the reservoir
STRUT = {"x": 0.555, "y": 1.087, "r": 0.088, "z0": 0.585, "z1": 0.755}   # (above the tyre)                 # the strut towers' domes (the front axle's y)
APRON_X, LEDGE_Z = 0.615, 0.765                    # the inner fender aprons and the ledge under the fenders' cut edges
FIREWALL_Y, COWL = 0.925, {"y0": 0.862, "y1": 0.925, "z0": 0.792, "z1": 0.842}
SPLASH_Z = 0.265
HEADLAMP_BACK = {"x0": 0.345, "x1": 0.690, "y0": 1.737, "y1": 1.845, "z0": 0.575, "z1": 0.668}   # (under the support bar and the prop rod's pivot)

# the hoses' centre lines (rubber): radiator outlet -> engine
HOSE_R = 0.0175
UPPER_HOSE = [(-0.358, TANK["y0"] - 0.0005, 0.600), (-0.358, 1.64, 0.603), (-0.360, 1.585, 0.618), (-0.362, 1.52, 0.615),
              (-0.358, 1.46, 0.585), (THERMOSTAT[0], THERMOSTAT[1] + 0.045, THERMOSTAT[2] + 0.005),
              (THERMOSTAT[0], THERMOSTAT[1] + 0.022, THERMOSTAT[2] + 0.005)]          # its end over the thermostat's outlet
LOWER_HOSE = [(0.360, TANK["y0"] - 0.0005, 0.330), (0.360, 1.625, 0.334), (0.395, 1.555, 0.345), (0.39, 1.49, 0.37),
              (0.33, 1.44, 0.395), (WATER_PUMP[0] + 0.045, WATER_PUMP[1], WATER_PUMP[2]),
              (WATER_PUMP[0] + 0.018, WATER_PUMP[1], WATER_PUMP[2])]                 # its end over the pump's inlet
OVERFLOW_R = 0.0055
OVERFLOW_HOSE = [OVERFLOW, (OVERFLOW[0] + 0.035, OVERFLOW[1] - 0.005, OVERFLOW[2] + 0.004), (0.44, 1.64, 0.668),
                 (0.47, 1.57, 0.672), (0.49, 1.52, 0.666), (0.495, 1.50, RESERVOIR["z1"] + 0.004)]

# ---------------------------------------------------------------- the geyser (the cap off a hot engine)
GRAV = 9.81
CAP_V0 = (1.6, 0.9, 4.6)                    # the cap's take-off (m/s): up, out over the right fender and forward (it clears
                                            # the open hood, whose front edge stands behind the neck, and lands on the drive)
CAP_SPIN = (11.0, 15.0, 5.0)                # its tumble (rad/s about x, y, z)
JET_V = (3.4, 6.0)                          # the droplets' launch speeds (m/s)
JET_SPREAD = math.radians(10.0)             # their cone's half-angle
JET_TILT = (0.05, 0.04)                     # the jet leans a little to the right and forward (x, y per unit up)
JET_RISE, JET_HOLD, JET_FALL = 0.08, 1.30, 2.6    # the jet's rate: up in 0.08 s, full to 1.3 s, gone by 2.6 s (after the pop)
N_DROPS = 5400                              # droplets launched over the eruption
STEAM_TAU = 2.4                             # the steam keeps coming, dying away this slowly


def _cap_land() -> float:
    """When the flying cap comes down to the ground (its outer radius above it)."""
    a, b, c = 0.5 * GRAV, -CAP_V0[2], CAP_R - SEAT_Z
    return (-b + math.sqrt(b * b - 4.0 * a * c)) / (2.0 * a)


def cap_flight(t: float) -> dict:
    """The cap blown off the neck at t = 0 (s): its centre and its tumble angles. Before 0 it sits on the neck; once it comes down on
    the drive it lies there flat (whichever way up the tumble left it), where it fell."""
    c0 = (NECK_C[0], NECK_C[1], SEAT_Z)
    if t <= 0.0:
        return {"c": c0, "rot": (0.0, 0.0, 0.0), "flying": False}
    tl = _cap_land()
    if t >= tl:
        rx, ry, rz = (w * tl for w in CAP_SPIN)
        kx, ky = round(rx / math.pi), round(ry / math.pi)
        up = (kx + ky) % 2 == 0                              # the shell's skirt (2.5 mm under the seat) or its top (6.2 mm) on the drive
        z = 0.0026 if up else 0.0063
        return {"c": (c0[0] + CAP_V0[0] * tl, c0[1] + CAP_V0[1] * tl, z), "rot": (kx * math.pi, ky * math.pi, rz), "flying": False,
                "landed": True}
    x = c0[0] + CAP_V0[0] * t
    y = c0[1] + CAP_V0[1] * t
    z = c0[2] + CAP_V0[2] * t - 0.5 * GRAV * t * t
    return {"c": (x, y, z), "rot": tuple(w * t for w in CAP_SPIN), "flying": True}


def jet_rate(t: float) -> float:
    """The eruption's strength (0..1) t seconds after the pop."""
    if t <= 0.0:
        return 0.0
    if t < JET_RISE:
        return t / JET_RISE
    if t < JET_HOLD:
        return 1.0
    if t < JET_FALL:
        u = (t - JET_HOLD) / (JET_FALL - JET_HOLD)
        return (1.0 - u) ** 2
    return 0.0


# ---------------------------------------------------------------- the studio (the cutaways)
STUDIO = (30.0, 0.0, 1.0)                   # the engine section: the cylinder's axis at the block's bottom; the cut is the x = 0 plane
CAPCUT = (30.0, 1.4, 1.25)                  # the cap section: the neck's axis at the seat (the cut is its x = 0 plane)
BLOCK_W, BLOCK_D = 0.104, 0.10              # the block's half width (y) and how deep it runs behind the cut (x)
BORE_R = 0.0405
LINER_RO = 0.0535                           # the cylinder liner's outside: the water jacket's inner wall
JACKET_RO = 0.0735                          # the water jacket's outer wall
JACKET_Z = (0.108, 0.2255)
BORE_Z0 = 0.09                              # the bore runs down into the crankcase (a round cavity across the block, round the crank)
DECK_Z = 0.235                              # the block's top (from the section's bottom)
GASKET = 0.0015
HEAD_Z1 = 0.355
HEAD_JACKET = {"ri": 0.052, "ro": 0.085, "z0": 0.262, "z1": 0.287}
CHAMBER = {"r": 0.040, "h": 0.016}          # the combustion chamber: a shallow dome in the head over the bore
PISTON_Z = (0.170, 0.234)                   # the piston's skirt bottom and crown (at top dead centre, 1 mm under the deck)
PISTON_STROKE = 0.060
# the moving parts that make it read as an engine: the crank, the rod and the pin; two valves worked by two camshafts; the plug.
# Everything is a half (x >= 0) like the block, cut on the x = 0 plane; the crank's axis and the camshafts run along x.
ENG = dict(
    crank_zc=0.060, crank_r=PISTON_STROKE / 2, rod_l=0.108,            # the pin's height at top dead centre: zc + r + l = 0.198
    pin_r=0.0085, small_r=0.0135, small_bore=0.0088, big_r=0.0145, big_bore=0.0098, rod_t=0.007,
    crank_pin_r=0.0095, web_r=0.040, web_x=(0.0085, 0.017), journal_r=0.018, cavity_r=0.047,
    zr=DECK_Z + GASKET + CHAMBER["h"],                                  # the chamber's roof: the closed valves' faces
    valve_y=0.019, head_r=0.0145, stem_r=0.0035, pocket_r=0.0150, pocket_h=0.008, guide_r=0.0042,
    ret_z=(0.1265, 0.1295), stem_top=0.1292,                            # the spring retainer and the stem's top (under the cam)
    cam_rb=0.010, cam_lift=0.006, cam_width=math.radians(100.0), cam_half_w=0.006, cam_x1=0.085,
    spring_r=0.0085, spring_wire=0.0012, spring_coils=5.0,
    plug_x=0.022, plug_hole=0.0058,
    tower_x=(0.045, 0.062), tower_bore=0.0104,
)
ENG["cam_z"] = ENG["zr"] + ENG["ret_z"][1] + 0.0002 + ENG["cam_rb"]   # the cam's base circle clears the retainer by 0.2 mm
ENG["pin_z_tdc"] = ENG["crank_zc"] + ENG["crank_r"] + ENG["rod_l"]


def cam_radius(psi: float) -> float:
    """The cam lobe's radius psi radians off its nose: the base circle with a cosine-squared bump."""
    w = ENG["cam_width"]
    psi = (psi + math.pi) % (2 * math.pi) - math.pi
    bump = ENG["cam_lift"] * math.cos(math.pi * psi / w) ** 2 if abs(psi) < w / 2 else 0.0
    return ENG["cam_rb"] + bump


def cam_follower_lift(phi: float, n: int = 720) -> float:
    """How far a flat follower under the cam is pushed down when the nose points phi radians off straight down: the profile's
    support (its farthest reach straight down) less the base circle, so the follower rides the cam without ever cutting into it."""
    best = 0.0
    for k in range(n):
        psi = 2 * math.pi * k / n
        best = max(best, cam_radius(psi) * math.cos(psi - phi))
    return best - ENG["cam_rb"]


def engine_pose(cycle: float) -> dict:
    """The engine at a point of its four-stroke cycle (0..1 = 720 crank degrees; 0 = top dead centre on the firing stroke):
    the crank angle, the pin's height (the exact slider-crank), the rod's tilt, the cams' angles and the valves' lifts."""
    th = 4.0 * math.pi * cycle
    r, l, zc = ENG["crank_r"], ENG["rod_l"], ENG["crank_zc"]
    s = r * math.sin(th)
    pin_z = zc + r * math.cos(th) + math.sqrt(l * l - s * s)
    out = {"theta": th, "pin_z": pin_z, "piston_dz": pin_z - ENG["pin_z_tdc"], "rod_tilt": math.asin(s / l),
           "crank_pin": (s, zc + r * math.cos(th))}
    for v, peak in (("exhaust", math.radians(270.0)), ("intake", math.radians(450.0))):
        beta = (th - peak) / 2.0                                       # the camshafts turn at half the crank's speed
        out[v] = {"cam": beta, "lift": cam_follower_lift(beta)}
    return out
CRACK = [(0.104, 0.162), (0.0975, 0.170), (0.1000, 0.180), (0.0915, 0.188), (0.0950, 0.196), (0.0865, 0.203), (0.0890, 0.211),
         (0.0805, 0.218), (0.0735, 0.221)]       # (y, z) on the cut face: from the block's outer wall in to the jacket, where ice splits it

# the cap and neck cut in half (rho, z from the seat; z up): lathe profiles, closed
NECK_PROFILE = [(NECK_RI, -0.040), (NECK_RO, -0.040), (NECK_RO, -0.003), (0.0195, -0.0015), (0.0195, 0.0), (0.0176, 0.0),
                (0.0176, -0.0012), (NECK_RI + 0.0012, -0.0012), (NECK_RI, -0.0035)]     # the lip (the cap's ears grip its underside)
SEAT_RING = [(0.0098, -0.0190), (NECK_RI - 0.0001, -0.0190), (NECK_RI - 0.0001, -0.0161), (0.0098, -0.0161)]   # the valve's seat
CAP_SHELL = [(0.0004, 0.0062), (0.0205, 0.0062), (0.0222, 0.0048), (0.0235, 0.0048), (0.0235, 0.0016), (0.0212, 0.0002),
             (0.0212, -0.0025), (0.0200, -0.0025), (0.0200, 0.0004), (0.0190, 0.0015), (0.0190, 0.0050), (0.0004, 0.0050)]
SPRING = {"r": 0.0088, "wire": 0.0011, "z_top": 0.0044, "z_seat": -0.0118, "coils": 5.5}   # the pressure spring (its seat: the valve)
VALVE = [(0.0004, -0.0136), (0.0122, -0.0136), (0.0122, -0.0124), (0.0004, -0.0124)]       # the pressure valve's plate
SEAL = [(0.0098, -0.0160), (0.0128, -0.0160), (0.0132, -0.0148), (0.0128, -0.01365), (0.0098, -0.01365)]   # its rubber seal
VACUUM = [(0.0004, -0.0178), (0.0038, -0.0178), (0.0038, -0.0146), (0.0015, -0.0146), (0.0015, -0.01362), (0.0004, -0.01362)]   # the
#                                           small vacuum valve hanging in the seat's hole on its stem
LIFT_OPEN = 0.0030                          # how far the pressure valve lifts (to the overflow) when the pressure beats the spring
