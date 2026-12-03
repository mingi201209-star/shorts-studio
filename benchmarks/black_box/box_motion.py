"""EP.46 a plane's black box hitting the ground: the model behind every frame and claim (pure Python).

A flight recorder (generic: no markings) is two parts: a chassis that holds the electronics, and on top of it the crash-survivable
memory unit (CSMU): the memory boards packed in insulation inside a thick stainless-steel or titanium cylinder. It is painted bright
orange so searchers can see it, and an underwater locator beacon on its front pings at 37.5 kHz once a second when it gets wet.

The certification standard (EUROCAE ED-112, which the FAA's and Europe's rules call up) asks the CSMU to survive, among other
tests: an impact shock of 3,400 g for 6.5 ms (a half-sine pulse); a fire at 1,100 degrees C over the whole unit for 60 minutes; a
227 kg weight with a steel pin dropped from 3 m onto it; a crushing force of 22.25 kN for 5 minutes; and the water pressure 6,000 m
down for 30 days. The shock is the hit modelled here: a half-sine of 3,400 g peak over 6.5 ms stops a speed of
(2/pi) * 3,400 g * 6.5 ms = 138 m/s (about 310 mph), roughly a plane's speed into the ground, and the stop takes 0.45 m.

Time t is seconds from the moment of contact. Lengths in metres; the ground is z = 0, the box comes in along +x and down."""
from __future__ import annotations

import math

G = 9.81
MPH = 0.44704
PEAK_G = 3400.0
PULSE_S = 0.0065
V_HIT = 2.0 / math.pi * PEAK_G * G * PULSE_S         # 138 m/s: the speed the test's pulse stops
ANGLE_DEG = 32.0                                    # the box's path below the horizontal
FIRE_C, FIRE_MIN = 1100.0, 60.0
DEPTH_M = 6000.0
PING_KHZ = 37.5
PIN_KG, PIN_DROP_M = 227.0, 3.0
CRUSH_KN = 22.25
CAR_CRASH_G = 99.0                                  # EP.45's race car into bare concrete (the series' last hit) for comparison
# the recorder: chassis and the memory unit's cylinder on top (a typical solid-state recorder)
CHASSIS = (0.36, 0.13, 0.10)                        # length (x), width, height
CSMU_R, CSMU_L = 0.062, 0.17                        # the armoured memory cylinder
BEACON_R, BEACON_L = 0.017, 0.10
MASS_KG = 4.5
SOIL_SPRAY_MPS = 25.0                               # the fastest soil thrown out of the hit


def decel_g(t: float) -> float:
    if 0.0 < t < PULSE_S:
        return PEAK_G * math.sin(math.pi * t / PULSE_S)
    return 0.0


def speed(t: float) -> float:
    if t <= 0:
        return V_HIT
    if t >= PULSE_S:
        return 0.0
    return V_HIT - PEAK_G * G * PULSE_S / math.pi * (1.0 - math.cos(math.pi * t / PULSE_S))


def travel(t: float) -> float:
    """Distance along the path from the point of contact (negative before it)."""
    if t <= 0:
        return V_HIT * t
    tt = min(t, PULSE_S)
    a = PEAK_G * G * PULSE_S / math.pi
    return (V_HIT - a) * tt + a * PULSE_S / math.pi * math.sin(math.pi * tt / PULSE_S)


def stop_m() -> float:
    return travel(PULSE_S)


def box_position(t: float) -> tuple[float, float, float]:
    """The box's leading corner: along the path, down into the ground after contact."""
    s = travel(t)
    a = math.radians(ANGLE_DEG)
    return (s * math.cos(a), 0.0, -s * math.sin(a))


def tumble_deg(t: float) -> float:
    """The box turns end over end slowly as it falls (a few turns a second), and stops turning when it stops."""
    rate = 900.0                                    # degrees a second
    return -18.0 + rate * min(t, PULSE_S * 0.5) if t > 0 else -18.0 + rate * t


def crater(t: float) -> float:
    """The crater's growth: 0 before contact, 1 once the soil has been thrown out (a few tens of milliseconds)."""
    if t <= 0:
        return 0.0
    return 1.0 - math.exp(-t / 0.012)


def soil(t: float, speed_frac: float, up_frac: float) -> tuple[float, float]:
    """A thrown clod's (out, up) offset from the hit after t: thrown at a share of the fastest speed, falling under gravity."""
    if t <= 0:
        return 0.0, 0.0
    v = SOIL_SPRAY_MPS * speed_frac
    vu = v * up_frac
    vo = v * math.sqrt(max(0.0, 1.0 - up_frac * up_frac))
    return vo * t, max(-0.1, vu * t - 0.5 * G * t * t)


def black_box_physics() -> dict:
    problems = []
    if not 130 <= V_HIT <= 145:
        problems.append(f"the test pulse stops {V_HIT:.0f} m/s, not about 138")
    if abs(speed(PULSE_S)) > 1e-9:
        problems.append("the pulse does not end at rest")
    if not 0.4 <= stop_m() <= 0.5:
        problems.append(f"the stop takes {stop_m():.2f} m")
    if PEAK_G / CAR_CRASH_G < 30:
        problems.append("the comparison to the race car's hit is off")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "peak_g": PEAK_G, "pulse_ms": 1000 * PULSE_S,
            "v_hit_mps": round(V_HIT, 1), "v_hit_mph": round(V_HIT / MPH), "stop_m": round(stop_m(), 3),
            "times_the_race_car_hit": round(PEAK_G / CAR_CRASH_G), "fire_c": FIRE_C, "fire_min": FIRE_MIN, "depth_m": DEPTH_M,
            "ping_khz": PING_KHZ}


if __name__ == "__main__":
    import json
    print(json.dumps(black_box_physics(), indent=1))
