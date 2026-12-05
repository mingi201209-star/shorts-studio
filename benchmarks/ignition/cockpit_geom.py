"""EP.53 the cockpit set's layout (pure numbers, shared by the timeline's cameras and the renderer).

Set coordinates: x to the driver's right, y forward, z up, metres, the origin on the floor under the driver; the set stands on the
road at SET_ORIGIN (in the right lane, looking up the road). The steering column runs from the wheel's hub W forward and down
(TILT_DEG) into the dash. The ignition lock sits on the column's right side; its key turns about an axis parallel to the column.

The column frame (used for the key, the switch and the macro cameras): origin at the lock's face, X = right (r), Y = into the dash
along the column (d), Z = the lock's "up" (u). Turning the key clockwise as the driver sees it is a positive rotation about Y."""
from __future__ import annotations

import math

TILT_DEG = 22.0
SET_ORIGIN = (-3.3, -150.0, 0.0)
W = (0.0, 0.40, 0.95)                    # the steering wheel's hub centre
_t = math.radians(TILT_DEG)
D = (0.0, math.cos(_t), -math.sin(_t))    # along the column, into the dash
U = (0.0, math.sin(_t), math.cos(_t))     # the lock's "up"
R = (1.0, 0.0, 0.0)
IGN_ALONG = 0.12                          # the lock's face: this far along the column from the hub
IGN_SIDE = 0.07                           # and this far to the right of its axis
IGN_DOWN = 0.05                           # and below it: seen through the wheel's opening at about half past four
P_IGN = tuple(W[i] + D[i] * IGN_ALONG + R[i] * IGN_SIDE - U[i] * IGN_DOWN for i in range(3))
CLUSTER = (0.0, 0.74, 1.04)               # the instrument cluster's face centre (facing the driver)
DIAL_X = (-0.085, 0.085)                  # tachometer, speedometer
DIAL_R = 0.06
LAMPS_Z = -0.075                          # the warning lamps' row below the dials' centres

# the switch inside the lock's housing (column frame)
SWITCH_Y = 0.034                          # the rotor's middle, behind the lock's face
ROTOR_R = 0.0100
ROTOR_LEN = 0.018
NOTCH_D = 0.0016                          # the notches' depth
PLUNGER_R = 0.0024
PLUNGER_LEN = 0.0085
SPRING_TOP = 0.0285                       # the spring's seat in the housing (above the axis)


def col(dx: float, dy: float, dz: float) -> tuple:
    """A point in the column frame, in set coordinates."""
    return tuple(P_IGN[i] + R[i] * dx + D[i] * dy + U[i] * dz for i in range(3))


def world(p) -> tuple:
    return tuple(SET_ORIGIN[i] + p[i] for i in range(3))


def rotor_r(phi: float, acc_rad: float) -> float:
    """The rotor's radius at its own angle phi (clockwise from its top): notches at 0 (RUN) and acc (ACCESSORY), the hump between."""
    if -0.5 * acc_rad <= phi <= 1.5 * acc_rad:
        return ROTOR_R - NOTCH_D * (1.0 + math.cos(2 * math.pi * phi / acc_rad)) / 2.0
    return ROTOR_R


def plunger_tip(theta_rad: float, acc_rad: float) -> float:
    """The plunger's tip above the axis for the key's angle (the rotor turned by theta: under the plunger is its angle -theta)."""
    return rotor_r(-theta_rad, acc_rad)
