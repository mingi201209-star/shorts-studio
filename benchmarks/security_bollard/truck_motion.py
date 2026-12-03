"""EP.48 film: the crash-rating test's truck into the middle post (pure). The nose crushes about 1.3 m in a quarter-sine pulse; the
truck's rear lifts as its nose stops, then drops back."""
from __future__ import annotations

import math

from benchmarks.security_bollard import bollard_motion as m

# the truck test (ASTM F2656 M50): the truck's nose crushes about 1.3 m into the post row and the bed stops inside the P1 metre
TRUCK_V = m.TRUCK_MPH * m.MPH
TRUCK_CRUSH_M = 1.3


def truck_pulse_s() -> float:
    return math.pi * TRUCK_CRUSH_M / (2.0 * TRUCK_V)


def truck_travel(t: float) -> float:
    if t <= 0:
        return TRUCK_V * t
    tau = truck_pulse_s()
    return TRUCK_CRUSH_M * math.sin(math.pi * min(t, tau) / (2.0 * tau))


def truck_pitch_deg(t: float) -> float:
    """The truck's rear lifts as its nose stops (a heavy box over a short stop), then drops back."""
    if t <= 0:
        return 0.0
    tau = truck_pulse_s()
    if t < 2.5 * tau:
        return -6.0 * math.sin(math.pi * t / (2.5 * tau))
    return 0.0
