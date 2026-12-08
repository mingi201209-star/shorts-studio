"""EP.55 the sets' layout (pure numbers, shared by the timeline's cameras and the renderer).

Four sets in one scene, each in its own frame (x forward, y left, z up; metres):
- "truck": the whole truck, origin on the ground midway between its axles. TRUCK_ORIGIN places it in the parking lot; the
  truck faces world +x. LOT rows of the same truck (instances) stand beside it.
- "foot": the driver's footwell, origin on the floor at the heel point under the accelerator. The accelerator hangs from PIVOT under
  the dash; its arm runs along ARM_DIR; the pad covers PAD_S (distances from the pivot along the arm). The lower dash trim ends in
  a lip at LIP_S, just above the pad. The brake pedal hangs beside it (y = BRAKE_Y).
- "bench": a workbench in the factory, origin on the bench top; a pedal arm lies along x with its pad.
- the truck's rear drive unit (under the truck, the "truck" frame)."""
from __future__ import annotations

import math

TRUCK_ORIGIN = (0.0, 0.0, 0.0)
FOOT_ORIGIN = (0.0, 260.0, 0.0)
BENCH_ORIGIN = (0.0, -260.0, 0.0)

# the truck
WHEELBASE = 3.81
FRONT_X, REAR_X = 2.92, -2.86
HALF_W = 1.0
WHEEL_R = 0.44
AXLES = (WHEELBASE / 2, -WHEELBASE / 2)
TRACK_Y = 0.86
APEX = (-0.35, 1.80)
NOSE = (FRONT_X, 0.98)
TAIL = (REAR_X, 1.13)
SILL_Z = 0.42
DRIVE_UNIT = (-WHEELBASE / 2 + 0.12, 0.0, 0.40)

# the lot: rows of trucks (instances) for "every truck built"
LOT_ROWS = 4
LOT_COLS = 7
LOT_DY = 2.9
LOT_DX = 6.6
LOT_START = (0.0, 4.2)

# the footwell
PIVOT = (0.50, 0.0, 0.50)
ARM_END = (0.26, 0.0, 0.02)
ARM_LEN = math.dist(PIVOT, ARM_END)
ARM_DIR = tuple((ARM_END[i] - PIVOT[i]) / ARM_LEN for i in range(3))
PAD_S = (0.27, 0.52)
PAD_W = 0.075
LIP_S = 0.235
RENDER_TRAVEL_DEG = 7.0              # the arm's swing at full travel (the pad moves about 5 cm)
BRAKE_Y = 0.22
BRAKE_PIVOT = (0.50, BRAKE_Y, 0.56)
BRAKE_END = (0.30, BRAKE_Y, 0.16)
BRAKE_TRAVEL_DEG = 9.0
CONTACT_S = 0.42                     # where the ball of the foot meets the accelerator's pad


def along(s: float) -> tuple:
    return tuple(PIVOT[i] + ARM_DIR[i] * s for i in range(3))


def world(origin, p) -> tuple:
    return (origin[0] + p[0], origin[1] + p[1], origin[2] + p[2])


def truck_profile_top(x: float) -> float:
    """The truck's roof line: one straight line from the nose up to the apex, another down to the tail."""
    if x >= APEX[0]:
        return APEX[1] + (NOSE[1] - APEX[1]) * (x - APEX[0]) / (NOSE[0] - APEX[0])
    return APEX[1] + (TAIL[1] - APEX[1]) * (x - APEX[0]) / (TAIL[0] - APEX[0])


def belt_z(x: float) -> float:
    return min(truck_profile_top(x) - 0.07, 1.12)


def top_half_w(x: float) -> float:
    """The top surface's half width: full over the hood and the bed's cover, the cabin's glass leaning in to the roof."""
    k = min(1.0, max(0.0, (truck_profile_top(x) - belt_z(x) - 0.07) / 0.55))
    return HALF_W - 0.05 - 0.26 * k
