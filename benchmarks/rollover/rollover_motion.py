"""EP.49 a car rolling over: the model behind every frame and claim (pure Python).

Most rollovers are "tripped": a car sliding sideways runs off the road, its leading tyres dig into the soft shoulder, and the car's
sideways speed turns into a roll. Here the CC0 sedan slides sideways at 25 mph off the asphalt; at the shoulder's edge (x = 0) it
trips and rolls toward +x across the field, about a turn a second at first, slowing as it tumbles: a turn and a half (540 degrees),
coming to rest on its roof.

The roof is what carries the car each time it comes down on it. In the US the roof must hold 3 times the car's weight (FMVSS 216a);
a "good" roof in the IIHS test holds at least 4 times the car's weight before its plate has pushed in 5 inches (127 mm). So the roof
here gives a few centimetres where it lands, and the pillars keep the space above the seats. The curtain airbags fire on the trip
and stay full for seconds (a rollover-rated curtain holds its pressure about 6 s) so that nobody is thrown out of a window.

Time t is seconds from the trip. Lengths in metres; the trip line is x = 0 (the asphalt is at -x, the grass field at +x); the car's
long axis is along y (its nose +y); z up from the ground. The roll angle phi turns the car about its long axis toward +x."""
from __future__ import annotations

import math

G = 9.81
MPH = 0.44704
SLIDE_MPH = 25.0
V = SLIDE_MPH * MPH                   # 11.2 m/s sideways at the trip
CAR_KG = 1500.0
ROLL_DEG = 540.0                      # a turn and a half: it comes to rest on its roof
ROLL_RATE0_DEG = 360.0                # about a turn a second at first
ROLL_S = 2.0 * ROLL_DEG / ROLL_RATE0_DEG        # 3.0 s: the roll rate falls off evenly to zero
FMVSS_216_SWR = 3.0                   # the US rule: the roof holds 3 x the car's weight
IIHS_GOOD_SWR = 4.0                   # the IIHS "good" roof: 4 x
IIHS_PLATE_M = 0.127                  # ... before the test plate has pushed in 5 in
ROOF_GIVE_M = 0.06                    # the roof here gives 6 cm where it lands
CURTAIN_FIRE_S = 0.05                 # the curtains fire as the car trips
CURTAIN_FULL_S = 0.08
CURTAIN_HOLD_S = 6.0
PRE_LEAN_DEG = 6.0                    # the body leans out on its springs as it slides


def phi_deg(t: float) -> float:
    """The roll angle in degrees: 0 until the trip, then a roll rate falling off evenly to zero at 540 degrees."""
    if t <= 0:
        return PRE_LEAN_DEG * min(1.0, max(0.0, 1.0 + t / 0.6))
    u = min(1.0, t / ROLL_S)
    return PRE_LEAN_DEG + (ROLL_DEG - PRE_LEAN_DEG) * (1.0 - (1.0 - u) ** 2)


def roll_rate_deg(t: float) -> float:
    if t <= 0 or t >= ROLL_S:
        return 0.0
    return 2.0 * (ROLL_DEG - PRE_LEAN_DEG) * (1.0 - t / ROLL_S) / ROLL_S


def x_at(t: float) -> float:
    """The car's centre across the shoulder: sliding at V up to the trip, then slowing evenly with the roll to a stop."""
    if t <= 0:
        return V * t
    u = min(t, ROLL_S)
    return V * u - 0.5 * (V / ROLL_S) * u * u


def rest_x() -> float:
    return x_at(ROLL_S)


def centre_height(t: float, half_w: float, half_h: float) -> float:
    """The body's centre above the ground: the lowest corner of its cross-section on the ground (a box half_w by half_h turned by phi),
    lifted off the ground in short hops while it is turning fast."""
    p = math.radians(phi_deg(t))
    h = half_w * abs(math.sin(p)) + half_h * abs(math.cos(p))
    hop = 0.0
    if 0 < t < ROLL_S:
        hop = 0.35 * (roll_rate_deg(t) / ROLL_RATE0_DEG) ** 2 * abs(math.sin(2.0 * p))
    return h + hop


def roof_landings() -> list[float]:
    """The times the car comes down on its roof (phi through 180 and on to 540, its rest)."""
    out = []
    for target in (180.0, 540.0):
        lo, hi = 0.0, ROLL_S
        for _ in range(60):
            mid = (lo + hi) / 2
            if phi_deg(mid) < target - 1e-9:
                lo = mid
            else:
                hi = mid
        out.append(hi)
    return out


def roof_crush(t: float) -> float:
    """How far the roof has given where it lands: a few centimetres at the first landing, a little more at the rest."""
    first, last = roof_landings()
    c = 0.0
    if t > first - 0.06:
        c = ROOF_GIVE_M * 0.7 * min(1.0, (t - first + 0.06) / 0.12)
    if t > last - 0.4:
        c = max(c, ROOF_GIVE_M * min(1.0, 0.7 + 0.3 * (t - last + 0.4) / 0.4))
    return c


def curtain(t: float) -> float:
    if t < CURTAIN_FIRE_S:
        return 0.0
    if t < CURTAIN_FULL_S:
        return (t - CURTAIN_FIRE_S) / (CURTAIN_FULL_S - CURTAIN_FIRE_S)
    return 1.0 if t < CURTAIN_HOLD_S else 0.6


def rollover_physics() -> dict:
    problems = []
    if not 15.0 <= SLIDE_MPH <= 35.0:
        problems.append(f"a tripped rollover at {SLIDE_MPH} mph sideways")
    if abs(phi_deg(ROLL_S) - ROLL_DEG) > 1e-6 or abs((ROLL_DEG % 360.0) - 180.0) > 1e-6:
        problems.append("the car does not come to rest on its roof")
    if not 200.0 <= ROLL_RATE0_DEG <= 500.0:
        problems.append(f"a roll rate of {ROLL_RATE0_DEG} deg/s")
    if ROOF_GIVE_M >= IIHS_PLATE_M:
        problems.append("the roof gives more than the IIHS test's 5 inches")
    if not FMVSS_216_SWR < IIHS_GOOD_SWR == 4.0:
        problems.append("the roof-strength claim is not four times the weight")
    if CURTAIN_HOLD_S < ROLL_S:
        problems.append("the curtains go down before the car stops rolling")
    lift = 0.5 * CAR_KG * V ** 2 / (CAR_KG * G)
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "slide_mph": SLIDE_MPH, "roll_deg": ROLL_DEG,
            "roll_s": round(ROLL_S, 2), "rest_x_m": round(rest_x(), 2), "roof_landings_s": [round(x, 3) for x in roof_landings()],
            "roof_give_m": ROOF_GIVE_M, "kinetic_head_m": round(lift, 2),
            "roof_load_good_kn": round(IIHS_GOOD_SWR * CAR_KG * G / 1000, 1)}


if __name__ == "__main__":
    import json
    print(json.dumps(rollover_physics(), indent=1))
