"""EP.66 numbers (no Blender): the rig at highway speed, the stone its tread lets go of, the car that meets it, the flap that would
have caught it, the flap blown back like a sail, the slotted flap. Everything the film shows is worked out here or in flap_sim.

Frames:
- road: x across (+x to the right of the travel direction), y along it (+y the way the traffic goes), z up from the road; our
  right lane centred on x = 0 (EP.62's wheel_world). The rig's origin is at road (0, V * tau, 0): tau is the event's clock, 0 when
  the hero stone leaves the tread.
- rig: EP.62's (wheel_geom): x across, y forward with the trailer's rear doors at y = 0, z up.
- car: the CC0 sedan's (its reference point on the road between the axles, nose +y), at road (CAR_X, V * tau - CAR_GAP, 0); it
  follows at the rig's speed.

The stone: a point of the tread moves, relative to the road, at V (1 - cos psi) forward and V sin psi up, psi its angle past the
contact patch (the contact point is at rest, the top moves at 2 V). A stone the tread lets go of as it peels away from the road
(psi = PSI_HERO just past the patch's trailing edge) leaves almost straight up: 0.86 m/s forward and 7.0 m/s up. The car behind,
at the rig's speed, closes on it at V cos psi (63 mph) and meets it on its way down, CONTACT_Z up: the windshield. Relative to the
rig the same stone flies back at 63 mph, which is why a stone "thrown back" looks thrown.

Units: SI; inches and mph only where the narration says them."""
from __future__ import annotations

import math

from benchmarks.wheel_off import wheel_geom as g
from benchmarks.wheel_off import wheel_model as wm

G = 9.81
MPH = wm.MPH
INCH = 0.0254
V_MPH = 65.0
V = V_MPH * MPH                                   # 29.06 m/s: the rig's (and the car's) speed

# --- the rig (EP.62's 53 ft van and its sliding tandem) ---
R_TIRE = wm.R_TIRE                                # 0.507 m: 295/75R22.5
R_LOADED = wm.R_LOADED                            # 0.481 m
PATCH_HALF = math.sqrt(R_TIRE ** 2 - R_LOADED ** 2)   # 0.160 m: half the contact patch's length
AXLE = g.AX_TRAILER[0]                            # the rear axle (rig y)
AXLE_FRONT = g.AX_TRAILER[1]
HUB_X = g.HUB_X
OUTER_C = HUB_X + g.RIM_C_OUT                     # 1.145: the outer tyre's centre plane (|x|)
INNER_C = HUB_X + g.RIM_C_IN                      # 0.810: the inner tyre's
TYRE_HALF_W = 0.1475                              # the section's half width
GROOVES = g.GROOVES                               # the four grooves' offsets from a tyre's centre plane
OMEGA = V / R_LOADED                              # rad/s: the wheels' spin at speed

# --- the hero stone (the one the car meets) ---
STONE_R = 0.008                                   # m: its equivalent radius for the glass (a 16 mm chip: 16 x 8.4 x 9 mm)
PSI_HERO = math.radians(14.0)                     # its velocity leaving the tread: a point 14 deg past the patch (the tread peeling up)
HERO_SIDE = -1                                    # the left duals (the car follows on the left of the lane)
TYRE_U = wm.DISC + 0.0002 + g.OFFSET              # 0.1803: the outer tyre's centre plane out from its hub flange (wheel_set.wheel)
HERO_GROOVE = 1                                   # GROOVES[1] = -0.024: the groove 24 mm inboard of the outer tyre's centre
HERO_X = HERO_SIDE * (HUB_X + TYRE_U + GROOVES[HERO_GROOVE])     # -1.121
STONE_SEAT = 0.0055                               # its centre this far under the tread's face (wedged in the 10.5 mm groove)
PHI_REL = math.radians(19.0)                      # its angle behind the bottom when the tread lets go (the patch ends at 18.4)
LIFT_K = 0.004                                    # m: how round the loaded tread runs into its flat (tread_lift's smooth max)


def _tread_r(w: float) -> float:
    """The tread's face radius at w across it (wheel_geom.tyre_profile)."""
    prof = sorted((ww, r) for r, ww in g.tyre_profile() if abs(ww) < 0.107)
    for (w0, r0), (w1, r1) in zip(prof, prof[1:]):
        if w0 <= w <= w1:
            return r0 + (r1 - r0) * (w - w0) / (w1 - w0)
    raise ValueError(w)


def tread_lift(phi: float) -> float:
    """How far the loaded tyre's tread is lifted at phi from straight down: where the rigid tyre would sink into the road its face
    is held on it (a smooth max of its height and the road's: the tread runs into the flat without a kink)."""
    z = R_LOADED - R_TIRE * math.cos(phi)
    return 0.5 * (math.sqrt(z * z + LIFT_K * LIFT_K) - z)


R_TREAD = _tread_r(GROOVES[HERO_GROOVE])          # 0.5069: the tread's face over the hero's groove
R_SEAT = R_TREAD - STONE_SEAT                     # 0.5014: the stone's centre's radius
REL_Y = -R_SEAT * math.sin(PHI_REL)               # -0.163: where it is let go, from the axle (behind it)
REL_Z = R_LOADED - R_SEAT * math.cos(PHI_REL) + tread_lift(PHI_REL)     # 0.008: its centre's height then

# --- the car (the pinned CC0 sedan, scaled 0.85: measured, pawl_cars / road_safety.render_jersey_barrier) ---
WS_NORMAL = (0.0, 0.7291, 0.6844)                 # the windshield's outward normal (car frame; the glass is flat)
WS_POINT = (0.0, 0.7381, 1.0)                     # a point on its outer face (car frame)
WS_Z = (0.881, 1.216)                             # its bottom and top edges
WS_HALF_W = 0.626
WS_T = 0.00257                                    # its thickness: the inner face this far in along -WS_NORMAL
WS_OUTLINE = ((-0.6264, 0.0029), (0.6264, 0.0029), (0.5278, 0.46), (-0.5279, 0.46))   # its outer face's corners: (x, up the
                                                  # glass from its bottom edge's middle), a trapezoid (measured in Blender)
EYE = (-0.36, 0.06, 1.10)                         # the driver's eye (car frame): 0.36 m left of the middle, 1.10 m up
CAR_HALF_W = 0.80
CAR_NOSE, CAR_TAIL = 1.926, -2.065
CAR_WHEEL_X = 0.709
CONTACT_Z = 1.05                                  # where on the glass the stone lands (its contact point's height)
CONTACT_CX = 0.024                                # the contact's x from the eye's line (car frame): just right of it


def ws_y(z: float) -> float:
    """The windshield's outer face (car frame y) at height z."""
    ny, nz = WS_NORMAL[1], WS_NORMAL[2]
    return WS_POINT[1] - (z - WS_POINT[2]) * nz / ny


# the car's place in the lane: the eye's line just left of the stone's, so the stone lands in front of the driver
CAR_X = HERO_X - (EYE[0] + CONTACT_CX)            # -0.737: the car hugs the lane's left line to see past the trailer


# ---------------------------------------------------------------- a stone the tread lets go of

def release_point(tau0: float = 0.0, x: float = HERO_X, axle: float = AXLE, z0: float = REL_Z) -> tuple:
    """Where the tread lets a stone go (road frame) at tau0: just behind the axle's contact patch."""
    return (x, V * tau0 + axle + REL_Y, z0)


def release_velocity(psi: float) -> tuple:
    """A stone let go psi past the contact patch, relative to the road: (0, V (1 - cos psi), V sin psi). Relative to the rig:
    (0, -V cos psi, V sin psi)."""
    return (0.0, V * (1.0 - math.cos(psi)), V * math.sin(psi))


def flight(dt: float, psi: float, p0: tuple) -> tuple:
    """A free stone dt after release (road frame): it barely moves forward; it goes up and comes down."""
    vy, vz = release_velocity(psi)[1:]
    return (p0[0], p0[1] + vy * dt, p0[2] + vz * dt - 0.5 * G * dt * dt)


def rig_frame(dt: float, psi: float, p0_rig: tuple) -> tuple:
    """The same stone in the rig's frame: it flies back at V cos psi (63 mph) and up."""
    vz = V * math.sin(psi)
    return (p0_rig[0], p0_rig[1] - V * math.cos(psi) * dt, p0_rig[2] + vz * dt - 0.5 * G * dt * dt)


def time_down_to(z: float, psi: float, z0: float = REL_Z) -> float:
    """When a stone let go at psi comes back down through height z (the later root)."""
    vz = V * math.sin(psi)
    d = vz * vz - 2 * G * (z - z0)
    if d < 0:
        raise ValueError(f"a stone let go at {math.degrees(psi):.1f} deg never reaches {z:.3f} m")
    return (vz + math.sqrt(d)) / G


def peak(psi: float, z0: float = REL_Z) -> tuple[float, float]:
    """(the time, the height) of the top of its flight."""
    vz = V * math.sin(psi)
    return vz / G, z0 + vz * vz / (2 * G)


# ---------------------------------------------------------------- the meeting

def _contact_centre() -> tuple[float, float]:
    """The stone's centre at contact, in the car's frame (y, z): the glass point plus the stone's radius along the normal."""
    return ws_y(CONTACT_Z) + STONE_R * WS_NORMAL[1], CONTACT_Z + STONE_R * WS_NORMAL[2]


TAU_HIT = time_down_to(_contact_centre()[1], PSI_HERO)          # 1.265 s: the stone meets the glass
HIT_ROAD = flight(TAU_HIT, PSI_HERO, release_point())            # where (road frame)
CAR_GAP = V * TAU_HIT - (HIT_ROAD[1] - _contact_centre()[0])     # the car's reference point behind the rig's origin
CLOSING = V * math.cos(PSI_HERO)                                 # m/s: how fast the car meets the stone


def car_y(tau: float) -> float:
    return V * tau - CAR_GAP


def rig_y(tau: float) -> float:
    return V * tau


def to_car(p_road: tuple, tau: float) -> tuple:
    return (p_road[0] - CAR_X, p_road[1] - car_y(tau), p_road[2])


def to_rig(p_road: tuple, tau: float) -> tuple:
    return (p_road[0], p_road[1] - rig_y(tau), p_road[2])


def gaps() -> dict:
    """The distances the film's opening shows."""
    eye_road_y = car_y(0.0) + EYE[1]
    return {"car_gap_m": round(CAR_GAP, 3), "bumper_to_doors_m": round(CAR_GAP - CAR_NOSE, 2),
            "following_s": round((CAR_GAP - CAR_NOSE) / V, 2), "eye_to_doors_m": round(-eye_road_y, 2),
            "tau_hit_s": round(TAU_HIT, 4), "closing_mph": round(CLOSING / MPH, 1), "peak_m": round(peak(PSI_HERO)[1], 2),
            "forward_mps": round(release_velocity(PSI_HERO)[1], 3), "up_mps": round(release_velocity(PSI_HERO)[2], 3),
            "hit_descent_mps": round(V * math.sin(PSI_HERO) - G * TAU_HIT, 2)}


# ---------------------------------------------------------------- the flap (rig frame)

FLAP_W = 24 * INCH                                # 0.610 m: as wide as the dual pair's treads (Arizona: the full tread)
FLAP_T = 0.375 * INCH                             # 3/8 in rubber
FLAP_TOP = 0.952                                  # the clamp bar's bottom edge: where the rubber hangs from
FLAP_BOTTOM = 6 * INCH                            # 0.152 m: hanging, 6 in off the road (Arizona: at most 8 in)
FLAP_L = FLAP_TOP - FLAP_BOTTOM                   # 0.800 m (31.5 in)
TYRE_BACK = AXLE - R_TIRE                         # 2.543: the rear tyres' backs (rig y)
FLAP_GAP = 0.45                                   # the flap's front face this far behind the tyres
FLAP_Y = TYRE_BACK - FLAP_GAP                     # 2.093: the flap's front face (rig y)
FLAP_X = HUB_X + 0.0125                           # 0.978: the flap's centre (|x|), the dual pair's middle
ARIZONA_IN = 8.0
SAIL_DEG = 45.0                                   # how far the air blows it back at 65 mph (flap_sim.sail_angle)
FLUTTER_DEG = 2.5                                 # its flutter about that
BRACKET_DEG = 4.0                                 # with an anti-sail bracket: barely moves


def flap_bottom(theta: float, y: float = FLAP_Y) -> tuple[float, float]:
    """The flap's bottom edge (rig y, z) when it hangs theta back from straight down (pivoting at its clamp)."""
    return y - FLAP_L * math.sin(theta), FLAP_TOP - FLAP_L * math.cos(theta)


def hits_flap(psi: float, theta: float = 0.0, axle: float = AXLE, y_flap: float = FLAP_Y) -> dict:
    """Where a stone let go at psi meets the flap's plane (a straight plate from the clamp, theta back): its height on the plate
    and whether that is on the rubber (caught) or below its bottom edge (it shoots out underneath)."""
    p0 = (0.0, axle + REL_Y, REL_Z)
    s, c = math.sin(theta), math.cos(theta)

    def side(dt):                       # the stone's centre's distance in front of the plate (positive: not there yet)
        _, y, z = rig_frame(dt, psi, p0)
        # the plate: through (y_flap, FLAP_TOP), direction (-s, -c) (down and back); its forward normal (c, -s)
        return (y - y_flap) * c - (z - FLAP_TOP) * s
    lo, hi = 0.0, 0.2
    if side(hi) > 0:
        raise ValueError("the stone never reaches the flap")
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if side(mid) > STONE_R:
            lo = mid
        else:
            hi = mid
    _, y, z = rig_frame(hi, psi, p0)
    along = ((y - y_flap) * -s + (z - FLAP_TOP) * -c)                  # how far down the plate from the clamp
    bottom_y, bottom_z = flap_bottom(theta, y_flap)
    # under the edge: the stone's top below the edge where it passes the edge's y
    dt_edge = (p0[1] - bottom_y) / (V * math.cos(psi))
    z_edge = rig_frame(dt_edge, psi, p0)[2]
    return {"dt": hi, "y": y, "z": z, "along": along, "on_rubber": along < FLAP_L - STONE_R,
            "clear_under_m": bottom_z - (z_edge + STONE_R), "margin_above_bottom_m": FLAP_L - along - STONE_R}


# ---------------------------------------------------------------- the slotted flap (louvres)

SLAT_N = 13                                       # louvres across the flap below its top band
SLAT_PITCH = 0.046                                # their spacing (m)
SLAT_CHORD = 0.064                                # each louvre's depth along its slope
SLAT_DEG = 42.0                                   # tilted down toward the back (air turns down through them)
SLAT_T = 0.006
SLOT_TOP = FLAP_TOP - 0.10                        # the solid band at the top (the clamp), the louvres below
SLOT_BAND_BOTTOM = 0.04                           # a solid strip along the bottom


def slat_zs() -> list[float]:
    """The louvres' front (upper) edges' heights."""
    return [SLOT_TOP - 0.012 - k * SLAT_PITCH for k in range(SLAT_N)]


def slats_overlap() -> float:
    """How much each louvre's height covers the gap to the next (> 0: no straight level line through: a stone meets a louvre)."""
    return SLAT_CHORD * math.sin(math.radians(SLAT_DEG)) + SLAT_T - SLAT_PITCH


# ---------------------------------------------------------------- the drag and the fuel (line 8: the EPA's category)

FUEL_SAVING = 0.01                                # EPA SmartWay: verified in the 1 % category (2016-10-06 letter)


def numbers() -> dict:
    """Every number the film draws or relies on, for the facts file and the tests."""
    hang = hits_flap(PSI_HERO, 0.0)
    sail = hits_flap(PSI_HERO, math.radians(SAIL_DEG + FLUTTER_DEG))
    sail_lo = hits_flap(PSI_HERO, math.radians(SAIL_DEG - FLUTTER_DEG))
    return {**gaps(), "flap_bottom_in": round(FLAP_BOTTOM / INCH, 2), "flap_len_in": round(FLAP_L / INCH, 1),
            "flap_behind_tyre_in": round(FLAP_GAP / INCH, 1),
            "hang_hit_height_m": round(hang["z"], 3), "hang_margin_m": round(hang["margin_above_bottom_m"], 3),
            "sail_clear_under_m": round(min(sail["clear_under_m"], sail_lo["clear_under_m"]), 3),
            "sail_edge_m": [round(v, 3) for v in flap_bottom(math.radians(SAIL_DEG))],
            "slats_overlap_m": round(slats_overlap(), 4), "car_x": round(CAR_X, 3)}


if __name__ == "__main__":
    import json
    print(json.dumps(numbers(), indent=1))
