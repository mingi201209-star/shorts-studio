"""EP.63 numbers: why a quarter cup of water can kill an engine. Pure Python (no Blender): the set, the sim, the timeline and the
tests read the same sizes.

The car is the pinned CC0 sedan (render_jersey_barrier.load_source_car, measured there; the same cherry red as EP.61): its frame has
the nose at +y, its right at +x, the ground at z = 0 and its origin 53 % of the wheelbase ahead of the rear axle. Its air intake is a
slot under the left headlamp, just over the bumper (many cars breathe "low down at the front": the AA), 0.55 m off the road.

The road (hydro_world, EP.62's interstate): x across, y along our travel, z up, the dry road at z = 0. It sags into a dip (DIP_MAX
deep over DIP_HALF either side of y = 0) and the dip is flooded to WATER_Z: 0.45 m of brown water at its bottom, under the intake.

The studio (far off, a dark card behind): EP.61's engine cut down one cylinder's axis (radiator_cap.cap_set.engine_section, its
sizes in radiator_cap.cap_geom), with an intake runner into its port, the water that comes down it, the air drawn as dots, the rod
that buckles; and a drinking straw pushed end to end."""
from __future__ import annotations

import math

from benchmarks.radiator_cap import cap_geom as cg

GRAV = 9.81
# ---------------------------------------------------------------- the car (CAR_GEOMETRY of the pinned sedan, scaled 0.85)
NOSE, TAIL, ROOF, HALF_W = 1.926, 2.065, 1.258, 0.804
FRONT_AXLE, REAR_AXLE, TYRE_R, TRACK_X = 1.087, 1.225, 0.281, 0.709
BUMPER = {"x": 0.688, "y0": 1.83, "y1": 1.915, "z0": 0.357, "z1": 0.476}
HEADLAMP = {"x0": 0.336, "x1": 0.696, "z0": 0.599, "z1": 0.71}
HOOD_Z = 0.842                                   # the hood's skin at its front edge rises to this
INTAKE = {"x": -0.515, "y": 1.8644, "z": 0.553, "w": 0.150, "h": 0.052}  # the slot: its centre on the flat panel under the left
#                                                headlamp, 5 cm behind the bumper's face (measured: the panel at y 1.8644, normal +y)
# the snorkel (car frame; an off-roader's kit: a 3.5 in pipe): out of the right fender over the wheel, over the fender's edge and
# the cowl, in front of the mirror, up the windscreen's edge on the A-pillar, to a head over the roof facing forward. These are its
# guide points: the set pushes them out until the pipe clears every panel (and the mirror) by 5 mm, and smooths them.
SNORKEL_R = 0.045
SNORKEL = [(0.833, 1.10, 0.74), (0.845, 1.02, 0.83), (0.80, 0.95, 0.92), (0.71, 0.89, 0.965), (0.655, 0.83, 1.01),
           (0.645, 0.75, 1.10), (0.64, 0.665, 1.20), (0.64, 0.61, 1.29), (0.64, 0.60, 1.37)]
SNORKEL_HEAD = {"r": 0.068, "len": 0.17}         # the ram head: a short drum on the pipe's top, its mouth facing forward

# ---------------------------------------------------------------- the flood
DIP_MAX, DIP_HALF = 1.0, 70.0
WATER_Z = -0.55
DEPTH = DIP_MAX + WATER_Z                        # 0.45 m at the bottom: knee-deep


def dip(y: float) -> float:
    """How far the road and the land beside it sag (m) at y: a cosine-squared bowl, flat outside +-DIP_HALF."""
    if abs(y) >= DIP_HALF:
        return 0.0
    return DIP_MAX * math.cos(0.5 * math.pi * y / DIP_HALF) ** 2


def road_z(y: float) -> float:
    return -dip(y)


def road_slope(y: float) -> float:
    """dz/dy of the road at y."""
    if abs(y) >= DIP_HALF:
        return 0.0
    a = 0.5 * math.pi / DIP_HALF
    return DIP_MAX * 2.0 * math.cos(a * y) * math.sin(a * y) * a


def depth_at(y: float) -> float:
    return max(0.0, WATER_Z - road_z(y))


EDGE_Y = -DIP_HALF * 2.0 / math.pi * math.acos(math.sqrt(-WATER_Z / DIP_MAX))   # where the road meets the water (on our side)

# ---------------------------------------------------------------- the engine (EP.61's section) and what this film adds to it
# EP.61's chamber was 17.5 mm tall over the deck (a compression ratio of about 4); this film's is cut to 4.2 mm so the cylinder's
# volume at the top of the stroke is a tenth of its volume at the bottom, as in a real engine (the K20C2's 10.8:1, facts row 5). Set
# before radiator_cap.cap_set.engine_section reads it (the chamber's roof, the valves' seats and the camshafts' height follow).
_DROP = cg.CHAMBER["h"] - 0.0042                # the roof comes down this far; the valves' stems grow by as much, so the springs,
cg.CHAMBER["h"] = 0.0042                         # the retainers and the camshafts stay where EP.61 had them
cg.ENG["zr"] = cg.DECK_Z + cg.GASKET + cg.CHAMBER["h"]
cg.ENG["ret_z"] = (cg.ENG["ret_z"][0] + _DROP, cg.ENG["ret_z"][1] + _DROP)
cg.ENG["stem_top"] = cg.ENG["stem_top"] + _DROP
cg.ENG["cam_z"] = cg.ENG["zr"] + cg.ENG["ret_z"][1] + 0.0002 + cg.ENG["cam_rb"]
PORT_Z, PORT_R = cg.ENG["zr"] + 0.0110, 0.0075   # the intake port: a channel in the head from the intake valve's pocket out to the
#                                                  head's side (y +), under its water jacket
STUDIO = (400.0, 0.0, 60.0)                      # the section's root (the cylinder's axis at the block's bottom), far off the road
BORE_R = cg.BORE_R
CLEAR_Z = cg.DECK_Z + cg.GASKET                  # the piston's crown at the top of its stroke sits 1 mm under the deck; the head over it
STROKE = cg.PISTON_STROKE
# the cylinder's volume at the top of its stroke and at the bottom: their ratio is this engine's compression ratio (about 10: the
# narration's "ten times smaller")
A_BORE = math.pi * BORE_R ** 2
V_TOP = A_BORE * (cg.DECK_Z - cg.PISTON_Z[1]) + math.pi * (BORE_R + 0.0015) ** 2 * cg.GASKET + math.pi * cg.CHAMBER["r"] ** 2 * \
    (cg.ENG["zr"] - cg.DECK_Z - cg.GASKET)      # over the crown to the deck; the gasket's hole; the chamber cut in the head
V_BOTTOM = V_TOP + A_BORE * STROKE
COMPRESSION = V_BOTTOM / V_TOP
WATER_ML = 58.0                                  # the water this cylinder gulped: just under a quarter cup (59.1 mL), more than the room
STOP_DZ = -(WATER_ML * 1e-6 - V_TOP) / A_BORE    # at the top: the piston stops this far under its top (m) and the rod takes the rest
# the intake runner (section frame: y across the cut face, z up): from the head's side, out and up to the air box (off the picture)
RUNNER = [(cg.BLOCK_W, PORT_Z), (0.125, PORT_Z + 0.001), (0.150, PORT_Z + 0.009), (0.170, PORT_Z + 0.026), (0.182, PORT_Z + 0.050),
          (0.188, PORT_Z + 0.085), (0.190, PORT_Z + 0.140)]
RUNNER_WALL = 0.0025
# the straw (studio): a drinking straw, 21 cm long, 6 mm across, pushed end to end until it bows
STRAW = {"l": 0.21, "r": 0.003, "wall": 0.0003, "at": (0.0, 0.40, 0.0)}
ROD_L = cg.ENG["rod_l"]
