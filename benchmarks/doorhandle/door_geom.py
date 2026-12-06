"""EP.54 the door set's layout (pure numbers, shared by the timeline's cameras and the renderer).

Set coordinates: x forward along the car, y out of the car's right side (toward the camera outside), z up; metres. The origin is on
the ground under the rear door's front edge (the B-pillar). The set stands on the road at SET_ORIGIN.

The rear door runs from x=0 back to x=-DOOR_L; its outer skin at y=0, its inner trim at y=-DOOR_T. The latch sits inside its rear
edge and closes on the striker pin on the C-pillar. The flush handle sits near the rear edge, under the window. The 12-volt battery
sits inside the front of the car, wired to the latch. Inside: the rear seat with a child seat and a child in it, the door's trim
with its electric open button, and, tucked under the mat in the door pocket, the loop of the cable release."""
from __future__ import annotations

SET_ORIGIN = (-6.8, -150.0, 0.0)        # on the shoulder; the car points up the road (set x = world +y)
DOOR_L = 0.95
DOOR_T = 0.13
SILL_Z = 0.38
BELT_Z = 0.98
ROOF_Z = 1.42
HINGE_X = 0.0                       # the rear door's hinges are on its front edge

HANDLE = (-0.76, 0.0, 0.90)         # the flush handle's centre on the skin
HANDLE_L, HANDLE_H = 0.20, 0.036
SWITCH = (-0.70, -0.022, 0.90)      # the microswitch behind the handle
LATCH = (-0.905, -0.065, 0.80)      # the latch's centre, inside the door's rear edge
STRIKER = (-DOOR_L - 0.035, -0.065, 0.80)
MOTOR = (-0.84, -0.07, 0.86)        # the latch's release motor, above the latch
BATTERY = (2.02, -0.45, 0.70)       # the 12-volt battery, inside the front of the car
BUTTON = (-0.17, -DOOR_T - 0.004, 0.86)    # the electric open button, at the front of the armrest
POCKET = (-0.40, -DOOR_T - 0.03, 0.60)     # the door pocket's floor (its mat covers the cable loop)
LOOP = (-0.24, -DOOR_T - 0.028, 0.605)     # the cable release's loop, under the mat
CHILD = (-0.42, -0.62, 0.94)        # the child's chest centre (in the child seat behind the door)
GLASS_HIT = (-0.62, 0.0, 1.18)      # where the window is struck


def world(p) -> tuple:
    """Set coordinates to the world: the set turned a quarter turn left (x to world +y, y to world -x)."""
    return (SET_ORIGIN[0] - p[1], SET_ORIGIN[1] + p[0], SET_ORIGIN[2] + p[2])
