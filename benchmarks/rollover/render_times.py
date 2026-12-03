"""EP.49: when each face of the rolling car comes down (pure; the renderer and the sound both use it)."""
from __future__ import annotations

from benchmarks.rollover import rollover_motion as m


def _side_down_s() -> float:
    """When the car first lands on its +x side (phi 90): the side windows burst."""
    lo, hi = 0.0, m.ROLL_S
    for _ in range(50):
        mid = (lo + hi) / 2
        if m.phi_deg(mid) < 90.0:
            lo = mid
        else:
            hi = mid
    return hi


def impacts() -> list[tuple[float, str]]:
    """Every time a face of the car comes down (its +x side, the roof, the -x side, the wheels, the side again, the roof at rest)."""
    out = []
    for k, target in enumerate((90.0, 180.0, 270.0, 360.0, 450.0, 540.0)):
        lo, hi = 0.0, m.ROLL_S
        for _ in range(50):
            mid = (lo + hi) / 2
            if m.phi_deg(mid) < target:
                lo = mid
            else:
                hi = mid
        out.append((hi, ("side", "roof", "side", "wheels", "side", "roof")[k]))
    return [(0.0, "trip")] + out
