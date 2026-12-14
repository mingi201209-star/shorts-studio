"""EP.65 numbers: why a car in Park can still roll away (the parking pawl). Pure Python (no Blender): the sets, the sim, the timeline
and the tests read the same sizes.

The narration's numbers (the facts' model, examples/episodes/ep65-facts): an empty mid-size sedan of 1,450 kg on a 20 % street, its
tyres' rolling radius 0.32 m, a final drive of 3.5, the parking gear's teeth meeting the pawl 48 mm from the shaft's centre:
1,194 lbf on the pawl's tooth (pawl_load). The drawn cars are the pinned CC0 sedan (scaled 0.85, a compact: its own tyre radius
0.281 m turns the drawn wheels).

The street (world): x across, y uphill, z up. A two-lane street climbs a 20 % grade between y = -20 and 120 m (vertical curves at
both ends); its kerbs at |x| = 4 m, pavements to 6 m, then verges, trees and the hillside. The cars park at the kerb on the -x side,
facing downhill (-y): the red one (the one that rolls) at RED_Y, the white one GAP metres below its nose.

The mechanism (its own frame, metres): the parking gear turns about +x at the origin; the plane of its face is (u, v) = (y, z). A
notch (gap) is centred straight up (+v) at gear angle 0; angles in that plane run from +v towards +u. The pawl pivots about a pin
(PIVOT) to the gear's left (-u) and lies over the gear's top, its tooth hanging down into the top notch when it is in (angle 0).
The park rod slides along u over the pawl's tail; its cone wedges between the pawl's heel and a fixed guide (GUIDE_V) and holds
the tooth down. A torsion spring lifts the pawl (PAWL_UP) whenever the cone lets it.

Units: SI inside; the narration's pounds come from LBF."""
from __future__ import annotations

import math

GRAV = 9.81
LB = 0.45359237                                  # kg
LBF = 4.4482216                                  # N
MPH = 0.44704                                    # m/s

# ---------------------------------------------------------------- the model behind the narration (ep65-facts)
MODEL_M = 1450.0                                 # kg: an empty mid-size sedan (3,197 lb, 1.6 short tons)
MODEL_TYRE_R = 0.32                              # m: its tyres' rolling radius
FINAL_DRIVE = 3.5
GEAR_CONTACT_R = 0.048                           # m: where the parking gear's teeth meet the pawl
GRADE = 0.20                                     # the street (and the grade US rules test a parking brake on)
THETA = math.atan(GRADE)                         # 11.31 degrees


def pawl_load(grade: float = GRADE, m: float = MODEL_M) -> dict:
    """The load on the pawl's tooth with the car held by it alone on a grade: the pull down the slope, its torque at the wheels,
    at the parking gear (through the final drive) and the tooth's force there."""
    th = math.atan(grade)
    down = m * GRAV * math.sin(th)
    wheel = down * MODEL_TYRE_R
    gear = wheel / FINAL_DRIVE
    tooth = gear / GEAR_CONTACT_R
    return {"grade": grade, "degrees": math.degrees(th), "down_n": down, "down_lbf": down / LBF, "wheel_nm": wheel, "gear_nm": gear,
            "tooth_n": tooth, "tooth_lbf": tooth / LBF}


TOOTH_LBF = pawl_load()["tooth_lbf"]             # 1,194 lbf (the card says 1,200 LB)
MODEL_TONS = MODEL_M / LB / 2000.0               # 1.6 short tons ("a ton and a half")

# ---------------------------------------------------------------- the drawn car (CAR_GEOMETRY of the pinned sedan, scaled 0.85)
NOSE, TAIL, ROOF, HALF_W = 1.926, 2.065, 1.258, 0.804
FRONT_AXLE, REAR_AXLE, TYRE_R = 1.087, 1.225, 0.281
WHEELBASE = FRONT_AXLE + REAR_AXLE
TYRE_FRONT_EDGE = 1.367                          # the front tyres' leading edge (car frame y)
TYRE_REAR_EDGE = -1.506                          # the rear tyres' trailing edge
CAR_M = 1450.0                                   # kg (both cars; the struck one empty too)
CAR_H = 0.55                                     # m: centre of mass over the road
CAR_K = 1.20                                     # m: pitch radius of gyration
CRR = 0.015                                      # rolling resistance (the free car rolls in neutral of everything: the pawl out)
MU_LOCKED = 0.70                                 # the struck car's locked tyres sliding on asphalt

# ---------------------------------------------------------------- the street
ROAD_HALF = 4.0                                  # kerb faces at |x| = 4 m (two 4 m lanes)
KERB_W, KERB_H = 0.15, 0.15
WALK = (ROAD_HALF + KERB_W, 6.0)                 # the pavement (|x|)
VERGE = (6.0, 9.0)
G_Y0, G_Y1 = -20.0, 120.0                        # the constant 20 % grade between these (y)
CURVE_L = 30.0                                   # the vertical curves' length at either end
PARK_X = -(ROAD_HALF - 0.25 - HALF_W)            # the parked cars' centre line: 25 cm off the -x kerb
RED_Y = 70.0                                     # the red car's reference point (parked, facing -y)
GAP = 30.0                                       # m: the red car's nose to the white car's tail
WHITE_Y = RED_Y - (NOSE + GAP + TAIL) * math.cos(THETA)   # the white car's reference point (GAP measured along the slope)


def road_z(y: float) -> float:
    """The street's height (m) at y: flat below, the 20 % grade from G_Y0 to G_Y1, flat over the top, with smooth vertical curves
    (the grade fades in and out over CURVE_L) at both ends."""
    def ramp_int(a, b, x):
        # integral of smoothstep((t - a) / (b - a)) dt from a to x (clamped)
        L = b - a
        u = min(max((x - a) / L, 0.0), 1.0)
        return L * (u ** 3 - 0.5 * u ** 4) + max(0.0, x - b)
    a0, a1 = G_Y0 - CURVE_L, G_Y0
    b0, b1 = G_Y1, G_Y1 + CURVE_L
    return GRADE * (ramp_int(a0, a1, y) - ramp_int(b0, b1, y))


def road_grade(y: float, h: float = 0.01) -> float:
    return (road_z(y + h) - road_z(y - h)) / (2 * h)


# ---------------------------------------------------------------- the crash (both cars on the 20 % stretch)
ROLL_ACC = GRAV * (math.sin(THETA) - CRR * math.cos(THETA))          # 1.78 m/s2 down the slope
CRUSH_RED, CRUSH_WHITE = 0.20, 0.16              # m: each car's crush at its deepest (the red nose, the white tail)
CRUSH_SHARE = CRUSH_RED / (CRUSH_RED + CRUSH_WHITE)
CRUSH_ZONE_RED = (TYRE_FRONT_EDGE + 0.04, NOSE)  # car frame y: the red car's nose ahead of its front tyres folds
CRUSH_ZONE_WHITE = (-TAIL, TYRE_REAR_EDGE - 0.04)
RESTITUTION = 0.12

# ---------------------------------------------------------------- the mechanism (its own frame: (u, v) = (y, z), the gear about +x)
TEETH = 21
PITCH = 2 * math.pi / TEETH
R_TIP, R_ROOT = 0.057, 0.044                     # the gear's tips and the notches' floors
GAP_HALF_ROOT, GAP_HALF_TIP = 0.0042, 0.0050     # half the notch's width at its floor and at the tips (its walls flare a little)
TIP_CHAMFER = 0.0012                             # the notches' mouths eased
FACE = 0.024                                     # the gear's width along x
HUB_R, SHAFT_R = 0.030, 0.016
PAWL_T = 0.012                                   # the pawl's thickness along x (centred on the gear's face)
PIVOT = (-0.072, 0.065)                          # the pawl's pin
PIN_R = 0.0055
LEVER_V = (0.060, 0.070)                         # the pawl's arm: its underside and top (when in)
LEVER_U = (-0.082, 0.036)                        # its ends (the pivot's boss, the tail)
TOOTH_HALF = 0.0030                              # the pawl's tooth: 6 mm wide
TOOTH_TIP_V = R_ROOT + 0.003                     # its tip, 3 mm over the notch's floor when in
HEEL_U = (0.014, 0.036)                          # the heel on the tail's top, where the cone bears
HEEL_TOP = 0.074
PAWL_UP = math.radians(10.0)                     # the spring holds it up this far (its tooth clear of the tips)
ROD_V = 0.0843                                   # the park rod's axis (v)
ROD_R = 0.0040
CONE_R0, CONE_R1, CONE_L = 0.0035, 0.0098, 0.016  # the cone's tip and full radius, its taper's length
CONE_BODY = 0.022                                # its full-radius length behind the taper
GUIDE_V = 0.0945                                 # the guide's underside (the cone runs under it)
GUIDE_U = (-0.010, 0.046)
ROD_TIP_OUT, ROD_TIP_IN = 0.048, -0.004          # the cone's tip (u): out of Park, fully in
CASE_BACK = -0.030                               # the case's back wall (x) behind the gear


def gap_half(r: float) -> float:
    """Half the notch's width (m) at radius r."""
    k = min(max((r - R_ROOT) / (R_TIP - R_ROOT), 0.0), 1.0)
    return GAP_HALF_ROOT + (GAP_HALF_TIP - GAP_HALF_ROOT) * k


def flank_clear() -> float:
    """The gear's free turn (rad) either way before a notch's wall meets the pawl's tooth (first at the tooth's tip, where the
    notch is narrowest)."""
    r = TOOTH_TIP_V + 0.0008
    return (gap_half(r) - TOOTH_HALF) / r


def rot(p, c, a):
    """p turned by a (rad, from +v towards -u: positive lifts a point on c's +u side) about c, in the (u, v) plane."""
    du, dv = p[0] - c[0], p[1] - c[1]
    ca, sa = math.cos(a), math.sin(a)
    return (c[0] + du * ca - dv * sa, c[1] + du * sa + dv * ca)


# ---------------------------------------------------------------- the drivetrain drawn in the red car (its x-ray; car frame)
TRANSAXLE = {"lo": (-0.56, 0.93, 0.24), "hi": (-0.16, 1.33, 0.62)}   # the gearbox on the car's left of the engine
ENGINE = {"lo": (-0.16, 0.98, 0.30), "hi": (0.46, 1.62, 0.78)}
PARK_GEAR_CAR = (-0.36, 1.18, 0.44)              # the parking gear's centre in the car (its axis along x)
HALF_SHAFTS = [((-0.30, FRONT_AXLE, TYRE_R), (-0.70, FRONT_AXLE, TYRE_R)), ((-0.20, FRONT_AXLE, TYRE_R), (0.70, FRONT_AXLE, TYRE_R))]
