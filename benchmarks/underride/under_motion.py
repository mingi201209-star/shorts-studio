"""EP.46 a car hitting the back of a truck: the model behind every frame and claim (pure Python).

A midsize car (the CC0 sedan; the Insurance Institute for Highway Safety's tests use a 2010 Chevrolet Malibu) drives into the back
of a parked semitrailer at 35 mph, the speed of the IIHS underride tests. The trailer's floor (its rear sill) stands about 1.1 m off
the road, higher than the car's hood. Under the back hangs the rear underride guard: a steel bar about half a metre off the road
(US rules: its bottom no higher than 22 in, 560 mm) on two struts up to the trailer's frame.

With a guard that holds, the bar meets the car's bumper: the crumple zone in the nose takes the hit, the cabin stays whole.
Without one, the bumper and the hood pass under the sill; nothing stops the car until the sill reaches the base of the windshield
and the pillars, and the trailer pushes into the cabin.

Time t is seconds from the moment the car's nose meets the guard's plane (or, with no guard, the trailer's rear plane). Lengths in
metres; the trailer's rear face is the plane y = 0, the car comes in along +y; z up from the road."""
from __future__ import annotations

import math

G = 9.81
MPH = 0.44704
SPEED_MPH = 35.0
V = SPEED_MPH * MPH                       # 15.6 m/s
CAR_MASS_KG = 1600.0
SILL_Z = 1.12                             # the underside of the trailer's rear sill
FLOOR_Z = 1.22                            # the trailer's floor (48 in)
HOOD_Z = 0.86                             # the car's hood at the windshield's base
GUARD_Z = (0.40, 0.53)                    # the guard's bar, bottom and top (the bottom under 0.56 m)
GUARD_SETBACK = 0.15                      # the bar sits this far forward of the trailer's rear face
CRUSH_M = 0.55                            # the car's front crush against a guard that holds
GUARD_GIVE_M = 0.10                       # the guard's own bend
HOOD_UNDER_M = 1.15                       # nose to the windshield's base: how far the car goes under before the sill meets the glass
CABIN_INTRUSION_M = 0.55                  # with no guard, how far the sill pushes into the windshield and the pillars
UNDER_DECEL_G = 2.0                       # with no guard, the hood scraping under the sill hardly slows the car


def stop_m(guard: bool = True) -> float:
    return CRUSH_M + GUARD_GIVE_M if guard else HOOD_UNDER_M + CABIN_INTRUSION_M


def pulse_s() -> float:
    """The guard's stop: a half-sine of force over the stopping distance."""
    return math.pi * stop_m(True) / (2.0 * V)


def peak_g() -> float:
    return math.pi * V ** 2 / (4.0 * stop_m(True)) / G


def mean_g() -> float:
    return V ** 2 / (2.0 * stop_m(True)) / G


def _v_at_glass() -> float:
    return math.sqrt(max(0.0, V * V - 2 * UNDER_DECEL_G * G * HOOD_UNDER_M))


def _t_glass() -> float:
    return (V - _v_at_glass()) / (UNDER_DECEL_G * G)


def _tau_cabin() -> float:
    return math.pi * CABIN_INTRUSION_M / (2.0 * _v_at_glass())


def travel(t: float, guard: bool = True) -> float:
    """How far the car's nose has gone past the first contact plane."""
    if t <= 0:
        return V * t
    if guard:
        tau = pulse_s()
        return stop_m(True) * math.sin(math.pi * min(t, tau) / (2.0 * tau))
    tg = _t_glass()
    if t <= tg:
        return V * t - 0.5 * UNDER_DECEL_G * G * t * t
    tau = _tau_cabin()
    return HOOD_UNDER_M + CABIN_INTRUSION_M * math.sin(math.pi * min(t - tg, tau) / (2.0 * tau))


def speed(t: float, guard: bool = True) -> float:
    h = 1e-5
    return (travel(t + h, guard) - travel(t - h, guard)) / (2 * h)


def car_crush(t: float) -> float:
    """With the guard: the nose's crush (the bar takes its own give)."""
    if t <= 0:
        return 0.0
    return travel(t, True) * CRUSH_M / stop_m(True)


def guard_bend(t: float) -> float:
    if t <= 0:
        return 0.0
    return travel(t, True) * GUARD_GIVE_M / stop_m(True)


def intrusion(t: float) -> float:
    """With no guard: how far the sill has pushed past the windshield's base into the cabin."""
    return max(0.0, travel(t, False) - HOOD_UNDER_M)


def pitch_deg(t: float, guard: bool = True) -> float:
    """The car's nose dips as it brakes into the hit (and further as it noses under with no guard)."""
    if t <= 0:
        return 0.0
    k = 1.0 - math.exp(-t / 0.04)
    return -(1.5 if guard else 3.0) * k


def under_physics() -> dict:
    problems = []
    if not GUARD_Z[0] <= 0.56:
        problems.append("the guard's bottom is higher than 22 in")
    if not HOOD_Z < SILL_Z:
        problems.append("the hood is not below the sill: the car could not go under")
    if not 12 <= mean_g() <= 30:
        problems.append(f"the guarded stop averages {mean_g():.0f} g, outside a normal frontal crash")
    if not stop_m(False) > stop_m(True) + 0.8:
        problems.append("with no guard the car does not go much further in")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "speed_mph": SPEED_MPH, "v_mps": round(V, 2),
            "stop_m_guard": round(stop_m(True), 2), "stop_m_no_guard": round(stop_m(False), 2), "pulse_ms": round(1000 * pulse_s(), 1),
            "peak_g_guard": round(peak_g(), 1), "mean_g_guard": round(mean_g(), 1), "speed_at_glass_mps": round(_v_at_glass(), 2),
            "cabin_intrusion_m": CABIN_INTRUSION_M}


if __name__ == "__main__":
    import json
    print(json.dumps(under_physics(), indent=1))
