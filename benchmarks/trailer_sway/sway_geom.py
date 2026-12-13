"""EP.64 numbers: why one box in the wrong spot can make a trailer flip the car towing it. Pure Python (no Blender): the set, the sim,
the timeline and the tests read the same sizes.

The car is the pinned CC0 sedan (render_jersey_barrier.load_source_car, measured there; scaled 0.85, so a compact): its frame has the
nose at +y, its right at +x, the ground at z = 0 and its origin 53 % of the wheelbase ahead of the rear axle. It gets a 2 in receiver
under its rear bumper, a ball mount and a 2 in ball (BALL).

The trailer is a small travel trailer (a 16 ft fiberglass-style camper): its own frame has the ball's centre at the origin, +y towards
the car (its nose), +x its right, z up from the road. The body is a rounded shell BODY_L long from BODY_Y0 back; one axle AXLE_E behind
the ball on two 14 in wheels; an A-frame tongue with the coupler, a tongue jack and two propane bottles. 1,800 lb empty plus one 200 lb
box: in the front locker (BOX_FRONT) the ball carries 10 % of the trailer's 2,000 lb; at the back wall (BOX_BACK) it carries nothing.

The road (wheel_off.wheel_world, EP.62's interstate): x across, y along our travel, z up, the road at z = 0, our right lane centred
on x = 0. The model's frame (sway_sim) has X along the road and Y to the left: world x = -Y, world y = X.

Units: SI inside; the narration's pounds and miles an hour come from LB and MPH."""
from __future__ import annotations

import math

GRAV = 9.81
LB = 0.45359237                                  # kg
MPH = 0.44704                                    # m/s
FT = 0.3048
IN = 0.0254

# ---------------------------------------------------------------- the car (CAR_GEOMETRY of the pinned sedan, scaled 0.85)
NOSE, TAIL, ROOF, HALF_W = 1.926, 2.065, 1.258, 0.804
FRONT_AXLE, REAR_AXLE, TYRE_R, TRACK_X = 1.087, 1.225, 0.281, 0.709
WHEELBASE = FRONT_AXLE + REAR_AXLE
CAR_M = 1400.0                                   # kg: the compact (about 1,300 kg) and its driver
CAR_K = 1.20                                     # m: its yaw radius of gyration
CAR_H = 0.55                                     # m: its centre of mass over the road
CAR_ROLL_K = 0.60                                # m: its roll radius of gyration about the centre of mass
CF, CR = 90e3, 100e3                             # N/rad: the front and rear axles' cornering stiffness (two tyres each)

# the hitch: a 2 in square receiver under the bumper, a ball mount with a short drop, a 2 in ball (the US class for this size)
BALL_R = 1.0 * IN                                # the ball: 2 in across
BALL = (0.0, -(TAIL + 0.115), 0.445)             # its centre in the car's frame (17.5 in over the road)
RECEIVER = {"y0": -1.86, "y1": -(TAIL + 0.03), "z": 0.29, "half": 1.0 * IN + 0.003}    # the receiver tube under the car's floor pan
#   (its underside 0.340 m up there), its mouth under the bumper: the tube, its collar and the crossbar a centimetre clear of both
HITCH_O = -BALL[1] - REAR_AXLE                   # m: the ball behind the rear axle

# ---------------------------------------------------------------- the trailer (its frame: the ball's centre at the origin)
TRAILER_EMPTY = 1800.0 * LB                      # kg
BOX_M = 200.0 * LB                               # kg: the one heavy box
TRAILER_M = TRAILER_EMPTY + BOX_M                # 2,000 lb loaded
TONGUE_L = 1.25                                  # m: the ball to the body's front wall (at the floor)
BODY_L, BODY_W = 4.90, 2.00
BODY_Y0 = -TONGUE_L                              # the front wall
BODY_Y1 = BODY_Y0 - BODY_L                       # the back wall
BODY_Z0, BODY_Z1 = 0.52, 2.55                    # the shell's underside and its roof (a 2 m tall shell)
AXLE_E = 4.00                                    # m: the ball to the axle
TRAILER_TYRE_R = 0.333                           # ST205/75R14
TRAILER_TRACK = 0.84                             # m: each wheel's centre out from the middle
TRAILER_TYRE_W = 0.205
EMPTY_D = 3.8211                                 # m: the empty trailer's centre of mass behind the ball (worked out: the loaded
#                                                  trailer with the box 6 cm behind the front wall put 10.0 % on the ball; moved back
#                                                  to clear the shell's rounded corner it puts 9.8 %, the crash run unchanged)
EMPTY_K = 1.75                                   # m: the empty trailer's yaw radius of gyration (its 6.15 m length, the furniture at the ends)
BOX = (0.60, 0.60, 0.55)                         # m: the crate's width (x), length (y), height (z)
BOX_K = 0.25                                     # m: the crate's own yaw radius
BOX_FRONT = -(TONGUE_L + 0.14 + BOX[1] / 2)      # the crate's centre in the front locker: its front face on the floor's front edge,
#                                                  behind the shell's rounded front-bottom corner
BOX_BACK = BODY_Y1 + 0.06 + BOX[1] / 2           # at the back wall
BOX_Z = BODY_Z0 + 0.08 + BOX[2] / 2              # on the floor
TRAILER_H = 1.10                                 # m: the loaded trailer's centre of mass over the road
TRAILER_ROLL_K = 0.85                            # m: its roll radius of gyration
C3 = 55e3                                        # N/rad: the trailer's axle (two ST tyres at about 450 kg each)
MU = 0.90                                        # the tyres on dry asphalt
MU_SLIDE = 0.45                                  # a shell or a car's side sliding on asphalt
PADS_TORQUE = 300.0                              # N m: a friction stabiliser's pads on the ball (the order of the clamped ball's
#                                                  resistance; the model's number, not a maker's)

CRUISE = 60.0 * MPH


def trailer_mass_props(box_y: float) -> dict:
    """The loaded trailer with the box's centre at box_y (its frame): mass, centre of mass behind the ball (d), yaw inertia about the
    centre of mass, and the ball's load (positive down) in newtons and as a share of the trailer's weight."""
    m = TRAILER_EMPTY + BOX_M
    d = (TRAILER_EMPTY * EMPTY_D + BOX_M * (-box_y)) / m
    inertia = TRAILER_EMPTY * (EMPTY_K ** 2 + (EMPTY_D - d) ** 2) + BOX_M * (BOX_K ** 2 + (-box_y - d) ** 2)
    tongue = m * GRAV * (AXLE_E - d) / AXLE_E
    return {"m": m, "d": d, "I": inertia, "tongue_N": tongue, "tongue_share": tongue / (m * GRAV),
            "tongue_lb": tongue / GRAV / LB}


def lever_lb(box_y: float) -> float:
    """What the box alone puts on the ball (lb, positive down): its weight times its distance ahead of the axle over the ball's."""
    return 200.0 * (AXLE_E + box_y) / AXLE_E


# ---------------------------------------------------------------- the semi that passes (EP.62's rig: wheel_off.wheel_geom)
SEMI_SPEED = 72.0 * MPH
LEFT_LANE_X = -3.66                              # the left lane's centre (world x; ours, the right lane, at x = 0)
SEMI_LANE_X = LEFT_LANE_X - 0.40                 # it keeps to the far side of its lane going by the swaying trailer
SEMI_HALF_W = 2.591 / 2                          # its trailer's 102 in
SEMI_LEN = 22.6                                  # its nose to its tail
