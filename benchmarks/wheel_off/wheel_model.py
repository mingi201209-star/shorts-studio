"""EP.62 numbers: every number the narration says, from common reference values (examples/episodes/ep62-facts/README.md), and the
wheel-off itself (the dual pair leaving the hub, rolling and hopping away; the bare hub sags a little, its drum well off the road).

Units: SI inside; pounds and inches only where the narration says them. `wheel_physics()` is the gate."""
from __future__ import annotations

import math

import numpy as np

LB = 0.45359237                      # kg per pound
LBF = 4.4482216                      # N per pound-force
MPH = 0.44704                        # m/s per mile an hour

# --- the wheels (row 1 of the facts file) ---
WHEEL_LB = 67.0                      # Accuride Accu-Lite 22.5 x 8.25 steel, hub-piloted, 10 bolt holes (51408)
TIRE_LB = 123.0                      # 295/75R22.5 (Goodyear G662, tire alone)
PAIR_LB = 2 * (WHEEL_LB + TIRE_LB)   # a dual pair: two wheels, two tires
PAIR_RANGE_LB = (2 * (65 + 107), 2 * (80 + 137))
STUDS = 10                           # hub-piloted: one set of ten nuts clamps both wheels of a dual pair

# --- the clamp (rows 3-4) ---
CLAMP_LBF = 50_000.0                 # per stud and nut at 450-500 ft-lb (Accuride)
CLAMP_N = CLAMP_LBF * LBF
E_STEEL = 205e9                      # Pa
D_STUD = 0.022                       # M22 x 1.5
AS_THREAD = 333.1e-6                 # m2: the tensile stress area, pi/4 (d - 0.9382 p)^2
A_SHANK = math.pi / 4 * D_STUD ** 2
HUB_FLANGE = 0.021                   # m: the stud's knurl through the hub flange (its head behind it)
DRUM_FLANGE = 0.014                  # the outboard-mounted drum's flange between hub and wheels
DISC = 0.0125                        # each steel wheel's disc at the bolt circle
GRIP = HUB_FLANGE + DRUM_FLANGE + 2 * DISC
HEAD_NUT = 0.4 * D_STUD              # the head's and the nut's own elastic share (VDI 2230's 0.4 d each)
BOLT_CIRCLE = 0.28575                # m (285.75 mm)
PILOT_D = 0.2201                     # the hub's pilot (centre bore)

# --- paper (row 5) ---
PAPER_MM = (0.07, 0.18)              # a sheet: 0.07-0.18 mm, copy paper about 0.1 mm
COPY_PAPER_MM = 0.10

# --- the rig (row 9) ---
HUBS = {"steer": 2, "drive": 4, "trailer": 4}
RETORQUE_MILES = (50, 100)

# --- the wheel-off (frame 1 and the loop) ---
SPEED_MPH = 60.0
V = SPEED_MPH * MPH                  # 26.8 m/s
G = 9.81
R_TIRE = 0.507                       # m: 295/75R22.5 is 1014 mm across (571.5 + 2 x 221.25)
R_LOADED = 0.481                     # loaded radius (the static deflection about 26 mm)
R_DRUM = 0.2095                      # a 16.5 in drum
DUAL_SPACING = 0.335                 # m between the two wheels' centres (6.6 in offset each side of the mounting face)
SECTION_W = 0.295


def stud_stretch_m(clamp_n: float = CLAMP_N) -> float:
    """The stud's elastic lengthening under the clamp: the shank through the hub flange and its head's share, the threaded part
    through the drum and both discs and the nut's share."""
    k_inv = (HUB_FLANGE + HEAD_NUT) / (E_STEEL * A_SHANK) + (DRUM_FLANGE + 2 * DISC + HEAD_NUT) / (E_STEEL * AS_THREAD)
    return clamp_n * k_inv


def joint_squeeze_m(clamp_n: float = CLAMP_N) -> float:
    """The clamped parts' own compression: a pressure cone around the hole (outer diameter 1.5 d + grip / 2)."""
    d_out = 1.5 * D_STUD + GRIP / 2
    a = math.pi / 4 * (d_out ** 2 - (D_STUD + 0.001) ** 2)
    return clamp_n * GRIP / (E_STEEL * a)


def clamp_after_settling(settle_m: float) -> float:
    """The clamp left (N) after the joint settles by settle_m (paint squashed, rust and dirt worked out): the stud and the joint
    spring back by that much together, so the clamp falls in proportion until it is gone."""
    total = stud_stretch_m() + joint_squeeze_m()
    return max(0.0, CLAMP_N * (1.0 - settle_m / total))


PAINTED_FACES = 4                    # the inner and outer wheels' discs, both faces each, are in the clamped stack
EXCESS_PAINT_MM = 0.25               # per face: a repainted wheel's build-up over the 3.5 mil (0.09 mm) limit, illustrative
PAINT_CREEP = 0.30                   # the share of that build-up that squashes out under the clamp (the film shows it)


def paint_settle_m() -> float:
    return PAINTED_FACES * EXCESS_PAINT_MM * 1e-3 * PAINT_CREEP


# --- the flight: the dual pair after the last nut spins off (left side, the forensic pattern) ---
E_BOUNCE = 0.42                      # a truck tire at 110 psi on asphalt (vertical restitution)
MU_ROLL = 0.012                      # rolling resistance of the freed wheel
LEAN_RATE = math.radians(14.0)       # rad/s: the inner wheel tips outward once nothing holds it upright
LEAN_MAX, LEAN_TAU = math.radians(35.0), 0.28   # the outer wheel, kicked at its inner edge by the drum's lip, tips fast toward 35 deg
YAW_RATE = (math.radians(20.0), math.radians(6.0))   # rad/s: a leaning wheel steers toward its lean (outer, inner)
BACK_V = (0.25, 0.35)                # m/s: each wheel's loss of speed as it leaves (the inner one drags its bore over the drum's lip)
OUT_V = (3.4, 2.2)                   # m/s: the sideways throw as each wheel comes off (outer, inner; away from the trailer). The two
                                     # part at 1.2 m/s, faster than the outer one's lean brings its lower half in (at 0.3 m/s it cut
                                     # through the inner one for half a second); the inner one, shoved out by the drum's lip behind the
                                     # outer one, clears the mud flap 0.68 m behind the axle (at 1.3 out and 2.2 back it went through)
VZ0 = (3.4, 1.4)                     # m/s up as each wheel leaves (outer, inner): see flight
T_HOP = (0.07, 0.0)                  # s: the outer wheel rolls out from under the trailer's side rail (0.11 m over its tyre) before
                                     # its spring-back lifts it (hopping at once it went up into the rail)


def flight(t: float, which: int = 0) -> dict:
    """One wheel of the freed pair at t seconds after it clears the studs (which: 0 the outer wheel, 1 the inner one). The truck's
    frame: x out to the left of the trailer, y back along the road from the hub (the truck pulls away at V while the wheel slows a
    little), z up. Returns the wheel centre, its spin angle and its lean. A simple ballistic hop with restitution: the outer wheel
    leaves with an upward kick from the hub's lip (the inner one rolls), each landing loses height by E_BOUNCE squared."""
    # m/s up: the tyres' own spring-back as the load comes off them (half the loaded deflection's energy, ~2.4 m/s) plus the kick of
    # the dropping drum's lip on the inner wheel's bore as the pair leaves it
    vz0 = VZ0[which]
    z0 = R_LOADED
    x0 = (DUAL_SPACING / 2) * (1 if which == 0 else -1) + 0.05
    # vertical: a chain of parabolas, from T_HOP
    z, vz, tt = z0, vz0, max(t - T_HOP[which], 0.0)
    while True:
        t_land = (vz + math.sqrt(vz * vz + 2 * G * max(z - R_LOADED, 0.0))) / G
        if tt <= t_land:
            zc = z + vz * tt - 0.5 * G * tt * tt
            break
        tt -= t_land
        z, vz = R_LOADED, E_BOUNCE * (vz - G * t_land) * -1
        if vz < 0.25:
            zc = R_LOADED
            break
    v_wheel = V * (1.0 - MU_ROLL * t) - BACK_V[which]     # the freed wheel keeps nearly road speed
    back = BACK_V[which] * t + 0.5 * MU_ROLL * V * t * t     # how far the truck has pulled ahead of it
    lat = x0 + OUT_V[which] * t
    if which == 0:                                           # kicked at its inner edge: it tips fast, then less, and steers out
        lean = LEAN_MAX * (1.0 - math.exp(-t / LEAN_TAU))
    else:
        lean = min(LEAN_RATE * t, LEAN_MAX)
    yaw = min(YAW_RATE[which] * t, math.radians(60.0))
    spin = v_wheel * t / R_TIRE
    return {"x": lat, "y": back, "z": zc, "spin": spin, "lean": lean, "yaw": yaw}


AXLE_DROOP = 0.05                    # m: how far the bare axle end sags once its wheels are gone (the tandem's other axle carries the
                                     # corner, so the drum stays well clear of the road: R_LOADED - R_DRUM is 0.27 m)


def wheel_physics() -> dict:
    s = stud_stretch_m()
    j = joint_squeeze_m()
    paint = paint_settle_m()
    left = clamp_after_settling(paint) / CLAMP_N
    nuts = sum(HUBS.values()) * STUDS
    f0 = flight(0.25, 0)
    checks = {
        "pair_almost_400_lb": 340.0 <= PAIR_LB < 400.0 and PAIR_RANGE_LB[0] < 400.0,
        "ten_nuts_hold_the_pair": STUDS == 10,
        "fifty_thousand_pounds_a_stud": CLAMP_LBF == 50_000.0,
        "stretch_two_sheets_of_paper": 2 * PAPER_MM[0] <= s * 1e3 <= 2 * PAPER_MM[1] and abs(s * 1e3 / COPY_PAPER_MM - 2.0) < 0.6,
        "stretch_elastic": CLAMP_N / AS_THREAD < 0.9 * 940e6,     # under class 10.9's 940 MPa yield, so it springs back
        "paint_drains_most_of_the_clamp": left < 0.25,
        "a_hundred_nuts": nuts == 100,
        "retorque_50_100_miles": RETORQUE_MILES == (50, 100),
        "wheel_hops_off": f0["z"] > R_LOADED + 0.2,
        "drum_clear_of_the_road": R_LOADED - AXLE_DROOP - (R_DRUM + 0.012 + 0.009) > 0.15,
    }
    return {"pair_lb": PAIR_LB, "stud_stretch_mm": round(s * 1e3, 3), "joint_squeeze_mm": round(j * 1e3, 3),
            "stretch_in_sheets": round(s * 1e3 / COPY_PAPER_MM, 2), "stress_mpa": round(CLAMP_N / AS_THREAD / 1e6, 1),
            "paint_settle_mm": round(paint * 1e3, 3), "clamp_left_after_paint": round(left, 3), "nuts": nuts,
            "half_million_lbf": STUDS * CLAMP_LBF, "speed_ms": round(V, 2), "checks": checks, "ok": all(checks.values())}


if __name__ == "__main__":
    import json
    print(json.dumps(wheel_physics(), indent=1))
