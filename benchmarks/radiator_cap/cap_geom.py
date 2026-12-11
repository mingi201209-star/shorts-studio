"""EP.61 numbers: why you never open a hot radiator cap. Pure Python (no Blender): the set, the sim, the timeline and the tests read
the same sizes.

The engine bay (world metres; the car faces +y, the ground is z = 0): a crossflow radiator across the front (its core in the y = 0
plane), the filler neck and the pressure cap on top of its right-hand tank, the upper hose from the left tank to the thermostat
housing, the lower hose from the right tank to the water pump, the fan and its shroud behind the core, the engine behind them under a
plastic cover, the coolant reservoir by the right fender, the radiator support in front, the hood open above.

The studio (far off, dark backdrop): the engine cut across one cylinder (the block and the head, the water jacket round the bore, the
piston), and the radiator cap and its filler neck cut in half (the shell, the spring, the pressure valve and its rubber seal, the
vacuum valve, the overflow port). Sizes are those of a typical small-car radiator and cap (a 16 psi / 1.1 bar cap: 0.045 m across)."""
from __future__ import annotations

import math

# ---------------------------------------------------------------- the engine bay
CORE = {"x0": -0.33, "x1": 0.33, "z0": 0.36, "z1": 0.76, "t": 0.027}       # the radiator core (centred on y = 0)
TANK = {"w": 0.055, "y0": -0.031, "y1": 0.027, "z0": 0.33, "z1": 0.79}     # each end tank (moulded nylon), outside the core's x
NECK_C = (0.3575, -0.002)                                                  # the filler neck's axis (x, y), on the right tank's top
NECK_Z0 = TANK["z1"]                                                       # where the neck rises from the tank
NECK_H = 0.030
NECK_RO, NECK_RI = 0.0165, 0.0136                                          # the neck's outer and inner radius
SEAT_Z = NECK_Z0 + NECK_H                                                  # the cap's flange sits here (the neck's lip)
CAP_R, CAP_H = 0.0235, 0.021                                               # the cap: 47 mm across its ears' circle, 21 mm tall
OVERFLOW = (NECK_C[0] + NECK_RO, NECK_C[1], SEAT_Z - 0.010)               # the overflow nipple on the neck's side (to the reservoir)
LIQUID_Z = SEAT_Z - 0.022                                                  # the coolant's level in the neck (cold, full)

RESERVOIR = {"x0": 0.50, "x1": 0.62, "y0": -0.30, "y1": -0.13, "z0": 0.60, "z1": 0.79}
SUPPORT_Y = (0.040, 0.105)                                                 # the radiator support's top bar (in front of the core)
SUPPORT_Z = (0.795, 0.83)
HOOD_HINGE = (0.0, -1.06, 0.93)                                            # the hood's hinge line (x across) at the cowl
HOOD_LEN, HOOD_W = 1.20, 1.46
HOOD_OPEN = math.radians(62.0)                                             # how far the hood is raised
FENDER_X = 0.79                                                            # the fenders' tops (each side)
FENDER_Z = 0.865
ENGINE = {"x0": -0.30, "x1": 0.27, "y0": -0.86, "y1": -0.30, "z0": 0.36, "z1": 0.80}

# the hoses' centre lines (rubber, 36 mm outer): radiator outlet -> engine
UPPER_HOSE = [(-0.362, 0.020, 0.745), (-0.362, 0.020, 0.80), (-0.33, -0.05, 0.845), (-0.25, -0.17, 0.85), (-0.18, -0.28, 0.83),
              (-0.15, -0.33, 0.80)]
LOWER_HOSE = [(0.385, -0.004, 0.40), (0.43, -0.07, 0.40), (0.43, -0.20, 0.41), (0.30, -0.30, 0.44), (0.16, -0.33, 0.46),
              (0.10, -0.33, 0.47)]
HOSE_R = 0.018
OVERFLOW_HOSE = [OVERFLOW, (OVERFLOW[0] + 0.05, OVERFLOW[1], OVERFLOW[2] + 0.002), (0.46, -0.07, 0.80), (0.52, -0.16, 0.805),
                 (0.545, -0.20, 0.80)]

# ---------------------------------------------------------------- the geyser (cap off a hot engine)
GRAV = 9.81
CAP_V0 = (0.85, 0.42, 3.05)                 # the cap's take-off (m/s): up, out over the right fender
CAP_SPIN = (9.0, 14.0, 4.0)                 # its tumble (rad/s about x, y, z)
JET_V = (3.6, 6.2)                          # the droplets' launch speeds (m/s)
JET_SPREAD = math.radians(11.0)             # their cone half-angle
JET_TILT = (0.06, 0.03)                     # the jet leans a little out over the fender (x, y per unit up)
JET_RISE, JET_HOLD, JET_FALL = 0.10, 1.25, 2.4    # the jet's rate: up in 0.1 s, full to 1.25 s, gone by 2.4 s (after the pop)
N_DROPS = 900                               # droplets launched over the eruption
STEAM_TAU = 2.8                             # the steam keeps coming, dying away this slowly


def cap_flight(t: float) -> dict:
    """The cap blown off the neck at t = 0 (s): its centre and its tumble angles. Before 0 it sits on the neck."""
    if t <= 0.0:
        return {"c": (NECK_C[0], NECK_C[1], SEAT_Z + CAP_H / 2), "rot": (0.0, 0.0, 0.0), "flying": False}
    x = NECK_C[0] + CAP_V0[0] * t
    y = NECK_C[1] + CAP_V0[1] * t
    z = SEAT_Z + CAP_H / 2 + CAP_V0[2] * t - 0.5 * GRAV * t * t
    return {"c": (x, y, z), "rot": tuple(w * t for w in CAP_SPIN), "flying": True}


def jet_rate(t: float) -> float:
    """The eruption's strength (0..1) t seconds after the pop."""
    if t <= 0.0:
        return 0.0
    if t < JET_RISE:
        return t / JET_RISE
    if t < JET_HOLD:
        return 1.0
    if t < JET_FALL:
        u = (t - JET_HOLD) / (JET_FALL - JET_HOLD)
        return (1.0 - u) ** 2
    return 0.0


# ---------------------------------------------------------------- the studio (the cutaways)
STUDIO = (30.0, 0.0, 1.0)                   # the engine section's origin: the cut face's bottom centre (the face is the x = 0 plane)
CAPCUT = (30.0, 1.2, 1.25)                  # the cap section's origin: the neck's axis at the seat
BLOCK_L = 0.36                              # the block and head run this far behind the cut (+x)
BORE_R = 0.0405
DECK_Z = 0.235                              # the block's top (from the section's bottom)
GASKET = 0.0015
HEAD_Z1 = 0.355
PISTON_Z = (0.142, 0.206)                   # the piston's skirt bottom and crown

# the block's section (y, z): the outline and the water jacket's channels (holes; each runs the block's length)
BLOCK_OUTLINE = [(-0.118, 0.0), (0.118, 0.0), (0.118, 0.03), (0.104, 0.07), (0.104, DECK_Z), (-0.104, DECK_Z), (-0.104, 0.07),
                 (-0.118, 0.03)]
JACKET = [[(-0.0735, 0.108), (-0.0535, 0.108), (-0.0525, 0.2255), (-0.0735, 0.2255)],
          [(0.0535, 0.108), (0.0735, 0.108), (0.0735, 0.2255), (0.0525, 0.2255)]]
HEAD_OUTLINE = [(-0.104, DECK_Z + GASKET), (0.104, DECK_Z + GASKET), (0.104, 0.30), (0.092, HEAD_Z1), (-0.092, HEAD_Z1),
                (-0.104, 0.30)]
HEAD_JACKET = [[(-0.085, 0.262), (-0.052, 0.262), (-0.048, 0.287), (-0.085, 0.287)],
               [(0.052, 0.262), (0.085, 0.262), (0.085, 0.287), (0.048, 0.287)],
               [(-0.016, 0.296), (0.016, 0.296), (0.016, 0.318), (-0.016, 0.318)]]
CRACK = [(0.104, 0.165), (0.0965, 0.172), (0.0995, 0.181), (0.0905, 0.188), (0.0935, 0.196), (0.0855, 0.203), (0.0880, 0.212),
         (0.0795, 0.219), (0.0735, 0.222)]       # from the block's outer wall in to the jacket (on the cut face): where ice splits it

# the cap and neck cut in half (rho, z from the seat; z up): lathe profiles, closed
NECK_PROFILE = [(NECK_RI, -0.040), (NECK_RO, -0.040), (NECK_RO, -0.003), (0.0195, -0.0015), (0.0195, 0.0), (0.0176, 0.0),
                (0.0176, -0.0012), (NECK_RI + 0.0012, -0.0012), (NECK_RI, -0.0035)]     # the lip (the cap's ears grip its underside)
SEAT_RING = [(0.0098, -0.0115), (NECK_RI, -0.0115), (NECK_RI, -0.0085), (0.0098, -0.0085)]  # the seat the valve's seal presses on
CAP_SHELL = [(0.0004, 0.0062), (0.0205, 0.0062), (0.0222, 0.0048), (0.0235, 0.0048), (0.0235, 0.0016), (0.0212, 0.0002),
             (0.0212, -0.0025), (0.0200, -0.0025), (0.0200, 0.0004), (0.0190, 0.0015), (0.0190, 0.0050), (0.0004, 0.0050)]
SPRING = {"r": 0.0088, "wire": 0.0011, "z_top": 0.0045, "z_seat": -0.0072, "coils": 4.5}   # the pressure spring (its seat: the valve)
VALVE = [(0.0004, -0.0086), (0.0122, -0.0086), (0.0122, -0.0074), (0.0004, -0.0074)]       # the pressure valve's plate
SEAL = [(0.0098, -0.0110), (0.0128, -0.0110), (0.0132, -0.0098), (0.0128, -0.0086), (0.0098, -0.0086)]   # its rubber seal
VACUUM = [(0.0004, -0.0125), (0.0038, -0.0125), (0.0038, -0.0094), (0.0004, -0.0094)]      # the small vacuum valve under it
LIFT_OPEN = 0.0030                          # how far the pressure valve lifts (to the overflow) when the pressure beats the spring
