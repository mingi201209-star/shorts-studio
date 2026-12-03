"""EP.47 a car hitting a pole sideways: the model behind every frame and claim (pure Python).

The car (the CC0 sedan) has spun out and slides sideways, driver's side first, into a street-light pole. The US side-pole test
(FMVSS 214, the vehicle-to-pole test) slides the car at up to 20 mph (32 km/h), at 75 degrees, into a rigid pole 254 mm (10 in)
across, lined up with the driver's head. A car's front has about two feet of crumple zone ahead of the cabin; its side has only the
door: a few inches between the skin and the person inside. So the side is built as a cage (a B-pillar of hot-stamped boron steel,
beams inside the doors, a stiff sill and roof rail) and the head is caught by a side curtain airbag that drops down over the windows.

Here the car stops by wrapping around the pole: the door and sill fold in around it, a half-sine of force over the stopping distance.

Time t is seconds from the moment the door meets the pole. Lengths in metres; the pole stands at the origin; the car's side moves
toward -x (its nose points +y); z up from the road."""
from __future__ import annotations

import math

G = 9.81
MPH = 0.44704
SPEED_MPH = 20.0
V = SPEED_MPH * MPH                         # 8.9 m/s
ANGLE_DEG = 75.0                            # the car's path against its own length (90 would be straight sideways)
POLE_D = 0.254                              # 10 in
INTRUSION_M = 0.32                          # how far the door folds in around the pole
STOP_M = 0.34                               # the car's travel toward the pole after contact (the fold, plus a little give of the body)
WRAP_M = 0.38                               # the fold's half-width along the car
FRONT_CRUMPLE_M = 0.61                      # about two feet of crumple zone ahead of the cabin
SIDE_SPACE_M = 0.25                         # about ten inches from the door's skin to the person's shoulder
CURTAIN_FIRE_S = 0.006                      # the side sensors fire the curtain within a few milliseconds
CURTAIN_FULL_S = 0.028                      # and it is full in under 30 ms


def v_side() -> float:
    return V * math.sin(math.radians(ANGLE_DEG))


def v_along() -> float:
    return V * math.cos(math.radians(ANGLE_DEG))


def pulse_s() -> float:
    return math.pi * STOP_M / (2.0 * v_side())


def peak_g() -> float:
    return math.pi * v_side() ** 2 / (4.0 * STOP_M) / G


def mean_g() -> float:
    return v_side() ** 2 / (2.0 * STOP_M) / G


def travel(t: float) -> float:
    """How far the car's side has gone toward the pole past the moment of contact (negative before)."""
    if t <= 0:
        return v_side() * t
    tau = pulse_s()
    return STOP_M * math.sin(math.pi * min(t, tau) / (2.0 * tau))


def along(t: float) -> float:
    """The car's slide along its own length: on before contact, stopped by the pole's bite."""
    if t <= 0:
        return v_along() * t
    tau = pulse_s()
    return v_along() * tau * 0.4 * math.sin(math.pi * min(t, tau) / (2.0 * tau))


def intrusion(t: float) -> float:
    return INTRUSION_M * travel(t) / STOP_M if t > 0 else 0.0


def curtain(t: float) -> float:
    """The curtain airbag's fill, 0..1."""
    if t <= CURTAIN_FIRE_S:
        return 0.0
    u = min(1.0, (t - CURTAIN_FIRE_S) / (CURTAIN_FULL_S - CURTAIN_FIRE_S))
    return u * u * (3 - 2 * u)


def yaw_deg(t: float) -> float:
    """The car pivots a little about the pole as it stops (its back swings on)."""
    if t <= 0:
        return 0.0
    return 6.0 * (1.0 - math.exp(-t / 0.15))


def front_pulse_s() -> float:
    """The same pole hit nose first (for the comparison): the front's two feet of crumple zone fold over the stop."""
    return math.pi * FRONT_CRUMPLE_M / (2.0 * V)


def front_travel(t: float) -> float:
    if t <= 0:
        return V * t
    tau = front_pulse_s()
    return FRONT_CRUMPLE_M * math.sin(math.pi * min(t, tau) / (2.0 * tau))


def pole_physics() -> dict:
    problems = []
    if not V <= 20 * MPH + 1e-9:
        problems.append("faster than the test's 20 mph")
    if INTRUSION_M >= STOP_M:
        problems.append("the door folds in further than the car travels")
    if not FRONT_CRUMPLE_M > 2 * SIDE_SPACE_M:
        problems.append("the side does not have much less room than the front")
    if not 5 <= mean_g() <= 20:
        problems.append(f"the stop averages {mean_g():.0f} g")
    if curtain(pulse_s() * 0.5) < 1.0:
        problems.append("the curtain is not full before the door reaches the head")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "speed_mph": SPEED_MPH, "v_side_mps": round(v_side(), 2),
            "pulse_ms": round(1000 * pulse_s(), 1), "peak_g": round(peak_g(), 1), "mean_g": round(mean_g(), 1),
            "intrusion_m": INTRUSION_M, "front_crumple_m": FRONT_CRUMPLE_M, "side_space_m": SIDE_SPACE_M}


if __name__ == "__main__":
    import json
    print(json.dumps(pole_physics(), indent=1))
