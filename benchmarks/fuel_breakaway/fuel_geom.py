"""EP.60 numbers (metres, seconds; pure Python, no Blender): the station, the car's motion, the hose, the breakaway coupling and the
nozzle. World axes: x across the lane (the island at +x), y along the lane (the car drives off toward +y), z up. The car's root is at
(0, y_car(t), 0); before t = 0 it stands at y = 0 with the nozzle in.

Sizes are those of a common dispenser hose line: a 3/4-inch hose (26 mm outside), a short whip hose from the dispenser's outlet to the
breakaway, the breakaway (two halves, ~165 mm long, ~54 mm at its collar), the main hose (2.4 m, about 8 ft) and the nozzle."""
from __future__ import annotations

import math

# ---------------------------------------------------------------- the island and the dispenser
ISLAND = {"x0": 1.45, "x1": 2.55, "y0": -4.6, "y1": 2.4, "h": 0.15}
PLINTH_H = 0.06                                   # the dispenser's base frame on the island
DISP = {"x0": 1.75, "x1": 2.25, "y0": -2.30, "y1": -1.20, "z0": ISLAND["h"] + PLINTH_H + 0.001, "top": 2.26}
OUTLET = (1.675, -1.40, 2.02)                     # the hose outlet's swivel (the whip hose hangs from it)
OUTLET2 = (1.675, -2.10, 2.02)                    # the other grade's hose (its nozzle in its boot)

# ---------------------------------------------------------------- the car (the pinned CC0 sedan, measured)
CAR_HALF_W = 0.804
CAR_TAIL, CAR_NOSE = 2.065, 1.926
CAR_ROOF = 1.258
TYRE_R = 0.281
REAR_AXLE, FRONT_AXLE, TRACK_HALF = -1.225, 1.087, 0.709
FUEL_DOOR = (0.7735, -1.55, 0.70)                 # the fuel door's centre on the right rear quarter (car frame)
POCKET_DEPTH = 0.05
MOUTH = (FUEL_DOOR[0] - POCKET_DEPTH, FUEL_DOOR[1], FUEL_DOOR[2])     # the filler neck's mouth (car frame)
SPOUT_DOWN = math.radians(25.0)                   # the spout goes into the neck 25 degrees below horizontal
D_IN = (-math.cos(SPOUT_DOWN), 0.0, -math.sin(SPOUT_DOWN))          # into the car
SPOUT_IN = 0.09                                   # how far the spout goes in
NOZZLE_OUT = 0.235                                # from the mouth to the nozzle's back end (along -D_IN)
N_ATTACH = (MOUTH[0] - D_IN[0] * NOZZLE_OUT, MOUTH[1], MOUTH[2] - D_IN[2] * NOZZLE_OUT - 0.028)   # the hose's swivel (car frame)

# the car drives off: 2.0 m/s^2 up to 3.2 m/s, holds it; the driver hears the bang and brakes (4 m/s^2) BRAKE_AFTER s after it
ACCEL, VMAX, DECEL = 2.0, 3.2, 4.0
BRAKE_AFTER = 0.8
WHATIF_DECEL = 6.0                                # without a breakaway the pump's pull stops the car hard


def car_y(t: float, t_brake: float | None = None, decel: float = DECEL) -> float:
    """The car's root along y at time t (t <= 0: standing with the nozzle in). t_brake: when the braking starts (None: never)."""
    if t <= 0.0:
        return 0.0
    t1 = VMAX / ACCEL
    def free(tt):
        return 0.5 * ACCEL * tt * tt if tt <= t1 else 0.5 * ACCEL * t1 * t1 + VMAX * (tt - t1)
    if t_brake is None or t <= t_brake:
        return free(t)
    y0 = free(t_brake)
    v0 = ACCEL * t_brake if t_brake <= t1 else VMAX
    tb = min(t - t_brake, v0 / decel)
    return y0 + v0 * tb - 0.5 * decel * tb * tb


def car_speed(t: float, t_brake: float | None = None, decel: float = DECEL) -> float:
    h = 1e-3
    return (car_y(t + h, t_brake, decel) - car_y(t - h, t_brake, decel)) / (2 * h)


# ---------------------------------------------------------------- the hose line
HOSE_R = 0.013
WHIP_L = 0.30
MAIN_L = 2.40
SEG = 0.04                                        # the hose's node spacing
UPPER_L, LOWER_L = 0.080, 0.085                   # the breakaway's halves, end to joint
COUPLING_R = 0.027                                # its widest (the collar)
SEPARATE_AT = 1.012                               # the main hose stretched 1.2 %: the pull that parts the halves (as a model)

# ---------------------------------------------------------------- the breakaway's insides (section shots), mm -> m
POPPET_STROKE = 0.006                             # each poppet's travel from open to its seat
SEAT_GAP = 0.00005                                # closed poppets stop this short of their seats (nothing passes through)
STEM_GAP = 0.00005                                # the two poppets' noses, pressed together, stop this short of each other


def poppet_open(sep: float) -> float:
    """How far open each poppet is (0 shut .. 1 open) when the halves are `sep` metres apart: the noses push each other open, so each
    closes by half the separation until it reaches its seat."""
    return max(0.0, 1.0 - 0.5 * sep / POPPET_STROKE)


def lerp(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))
