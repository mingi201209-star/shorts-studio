"""EP.67 numbers (no Blender): the intersection, the rig, the car. Everything the film shows is laid out here or worked out in
turn_sim.

Frames:
- road: x east, y north, z up from the road; the intersection's centre at the origin. Main Street runs north-south (x in [-HW, HW]),
  the cross street east-west (y in [-HW, HW]); two 12 ft lanes each way, a double yellow line down each middle. The rig comes up
  Main Street's northbound lanes (x > 0) and turns right (east) into the cross street's eastbound lanes (y < 0), round the
  south-east corner (its curb a quarter circle of CURB_R about CORNER_C).
- rig: EP.62's (wheel_geom): x across (+x its right), y forward with the trailer's rear doors at y = 0, z up. The tractor's own
  frame: its steer axle's centre on the road at the origin, y forward.
- car: the CC0 sedan's (scaled 0.85: its reference point on the road between the axles, nose +y).

Headings: clockwise from north, radians (a heading h points along (sin h, cos h)); a right turn adds to it.

Units: SI; feet only where the narration or the description says them."""
from __future__ import annotations

import math

from benchmarks.wheel_off import wheel_geom as g
from benchmarks.wheel_off import wheel_model as wm

FT = 0.3048

# --- the intersection ---
LANE = 12 * FT                           # 3.658 m
HW = 2 * LANE                            # 7.315: half of each street (two lanes each way)
CURB_R = 35 * FT                         # 10.668: the corners' curb radius (a truck route's corner)
CURB_H = 0.15                            # 6 in
GUTTER = 0.45                            # the concrete gutter pan along each curb (inside the street's width)
PARKWAY = 1.2                            # the grass strip between the curb and the sidewalk
WALK = 1.8                               # the sidewalk
CORNER_C = (HW + CURB_R, -(HW + CURB_R))  # the south-east corner's curb centre
X_RIGHT = 1.5 * LANE                     # 5.487: the northbound right lane's centre
X_LEFT = 0.5 * LANE                      # 1.829: the northbound left lane's centre
Y_EB_RIGHT = -1.5 * LANE                 # the eastbound right lane's centre
Y_EB_LEFT = -0.5 * LANE
CROSSWALK_W = 3.0
CROSSWALK_Y = (-(HW + PARKWAY + WALK + 0.30), -(HW + PARKWAY + WALK + 0.30) + CROSSWALK_W)   # across Main St's south leg
STOP_Y = CROSSWALK_Y[0] - 1.2            # the northbound stop line's front edge (4 ft before the crosswalk)
STOP_W = 0.45                            # (18 in)
LINE_W = 0.15                            # lane lines (4 in)

# --- the rig (EP.62's: a 53 ft dry van behind a sleeper tractor) ---
TRAILER_L, TRAILER_W, TRAILER_H = g.TRAILER_L, g.TRAILER_W, g.TRAILER_H
KINGPIN_Y = g.KINGPIN_Y                  # 15.240 (rig y)
TANDEM_Y = sum(g.AX_TRAILER) / 2         # 3.6725: the trailer tandem's centre (rig y)
L2 = KINGPIN_Y - TANDEM_Y                # 11.568: the kingpin to the tandem's centre
L1 = -sum(g.AX_DRIVE) / 2                # 6.050: the steer axle to the drive tandem's centre (the tractor's wheelbase)
A5 = g.TRACTOR_FIFTH + L1                # 0.200: the fifth wheel ahead of the drive tandem's centre
TRACTOR_Y = g.TRACTOR_Y                  # 21.090: the steer axle (rig y)
TRACTOR_NOSE = 1.52                      # the bumper's front face (tractor y)
TRACTOR_HALF_W = 1.30                    # the cab and the steer tyres' outer faces (|x|)
STEER_X = g.STEER_HUB_X - 0.155          # the steer wheel's rim centre (|x|)
DUAL_X = (g.HUB_X + g.RIM_C_IN, g.HUB_X + g.RIM_C_OUT)   # the inner and outer tyre centres (|x|)
R_TIRE = wm.R_TIRE                       # 0.507
R_LOADED = wm.R_LOADED                   # 0.481
TIRE_W = 0.295                           # 295 mm section
OUTER_HALF_W = DUAL_X[1] + TIRE_W / 2    # 1.293: the duals' outer sidewalls (2.59 m across)

# --- the car (the CC0 sedan at 0.85) ---
CAR_HALF_W = 0.804
CAR_NOSE, CAR_TAIL = 1.926, -2.065
CAR_FRONT_AXLE, CAR_REAR_AXLE = 1.087, -1.225
CAR_WHEEL_X = 0.709
CAR_TYRE_R = 0.281
HOOD_Y = (0.86, 1.85)                    # the hood's top surface between the windshield's foot and the nose (car y)
HOOD_Z = 0.84                            # the hood's top near the windshield (its front slopes to about 0.75)


def heading_vec(h: float) -> tuple[float, float]:
    return math.sin(h), math.cos(h)


def right_vec(h: float) -> tuple[float, float]:
    return math.cos(h), -math.sin(h)
