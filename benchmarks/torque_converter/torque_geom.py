"""EP.77. The sectioned torque converter, its wheels pulled apart, a plate clutch with an axle, a ship's propeller, and the dials and bars as
plain numpy meshes (no Blender).

Written in units of 2.5 mm and built SCALE times as large, so the converter comes out life-size, 300 mm across. The converter's
frame: x along the shaft (the engine at -x, the gearbox at +x), z up. It is drawn as a section: whatever is round about the shaft (cover,
shells, plates, races) is a half with a sawn face at y = 0, which looks the same standing or turning; what is not round (the blades, the
flexplate's bolts) is whole, so that it can turn, and the picture leaves out what has turned in front of the cut (torque_set.section).
The proportions are a typical three-element converter's, drawn for this film, not one maker's part.

In every set the pump is on the gearbox's side (+x, the picture's right) and the turbine on the engine's (-x), as in the unit: the pulled-apart
wheels are laid out the same way round."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, prism, ring, rot, sweep
from benchmarks.turbocharger.turbo_geom import CUT, LIFT, blade, half_lathe, half_ring, hexagon, merge, mirrored, plain, shift, xprism

SCALE = 2.5
MM = 0.001
AXIS = 96.0  # the shaft's height over the bench
STATIONS = {"unit": (0.0, 0.0, AXIS), "pair": (460.0, 0.0, AXIS), "drive": (920.0, 0.0, AXIS)}

PUMP_BLADES, TURBINE_BLADES, STATOR_BLADES, GUIDE_VANES = 21, 19, 13, 17
RV, AX, AR = 39.0, 16.0, 20.0  # the torus: its middle's radius, half its width along the shaft, half its height
CV, CX, CR = 40.0, 5.6, 7.2  # its core, the same way
FACE = 1.0  # each wheel stands this far off the middle plane: the two never touch
IN_SHELL, IN_CORE = math.radians(138), math.radians(112)  # where a wheel's passage ends, by the stator
SHAFT_R = 6.4
SUPPORT = (7.6, 9.6)  # the fixed tube round the output shaft
RACE_IN, ROLLER_R, RACE_OUT = 13.7, 1.86, 21.0  # the one-way clutch: the fixed race, a roller, the stator's hub
ROLLERS = 8
STATOR_TIP, STATOR_HALF = 32.4, 6.2
FREE_DEG = 7.0  # how far the rollers run up out of their wedge
COVER_X, STROKE = -29.0, 3.0  # the cover's inner wall; how far the plate slides to reach it
CUT_BLADES, ARROW_Y, OIL_Y = 3.4, 1.5, 2.6  # behind the sawn face: where the blades are cut, where the arrows fly, where the oil's face stands
UNIT_LEN = 34.0  # the bar for a torque of one
STALL_RATIO = 2.5
DIAL_R, DIAL_GAP, DIAL_Z = 24.0, 54.0, 92.0  # a dial's radius, a pair's spacing, its height over the bench
REV_FULL, MPH_FULL = 3000.0, 40.0
FUEL_H = 90.0


# ---------------------------------------------------------------- the torus


def shell(phi, side=1, off=0.0):
    """(x, r) on the torus's outer wall, phi round from its top (the rim) by the wheel's own side to its foot."""
    return side * (AX + off) * math.sin(phi), RV + (AR + off) * math.cos(phi)


def core(phi, side=1, off=0.0):
    return side * (CX + off) * math.sin(phi), CV + (CR + off) * math.cos(phi)


S0, C0 = math.asin(FACE / AX), math.asin(FACE / CX)


def wall(side, off0, off1, a=S0, b=IN_SHELL, n=40):
    """The closed outline of a wheel's shell between two offsets from the torus's wall."""
    return [shell(p, side, off0) for p in np.linspace(a, b, n)] + [shell(p, side, off1) for p in np.linspace(b, a, n)]


def core_loop(side, n=20):
    return [core(p, side) for p in np.linspace(C0, IN_CORE, n)] + [core(p, side, -1.1) for p in np.linspace(IN_CORE, C0 + 0.05, n)]


def half(loop, n=84):
    return half_lathe(lambda a: loop, n)


def full(loop, n=96):
    """A closed (x, r) outline turned all the way round."""
    return ring([(r, x) for x, r in loop], n, "x")


def wheel_blades(side, count, bend, thick):
    """A wheel's blades between shell and core. bend(t): the angle a blade has turned by at a share t of its way from the rim in."""
    t = np.linspace(0, 1, 18)
    out = np.array([shell(S0 + (IN_SHELL - S0) * u, side) for u in t])
    inn = np.array([core(C0 + (IN_CORE - C0) * u, side) for u in t])
    one = blade(out, inn, [bend(u) for u in t], thick, root=0.5)
    return join(*[moved(one, R=rot("x", 2 * math.pi * i / count)) for i in range(count)])


PUMP_BEND = lambda t: 0.34 * t - 0.10 * t * t  # noqa: E731
TURBINE_BEND = lambda t: 0.62 * math.sin(math.pi * t) - 0.16 * t  # noqa: E731  (deeply dished: it turns the oil round)


def pump_blades(side=1):
    return wheel_blades(side, PUMP_BLADES, PUMP_BEND, 1.25)


def turbine_blades(side=-1):
    return wheel_blades(side, TURBINE_BLADES, TURBINE_BEND, 1.05)


def camber(entry, exit_, width, n=11):
    """A guide blade's middle line over its width: how far it has gone round (as a length) by each step, its slope turning from entry to
    exit (degrees; positive runs against the pump's turning)."""
    x = np.linspace(0, width, n)
    slope = np.tan(np.radians(np.linspace(entry, exit_, n)))
    return x, np.concatenate([[0], np.cumsum((slope[1:] + slope[:-1]) / 2 * np.diff(x))])


ENTRY, EXIT = 34.0, -56.0  # the stator's: it takes oil that comes round backward and sends it off forward


def guide_blades(count, r0, r1, half_width, entry, exit_, thick, rows=5):
    """A ring of aerofoils from r0 to r1; the oil comes in at +x and leaves at -x."""
    x, c = camber(entry, exit_, 2 * half_width)
    u = np.linspace(0, 1, len(x))
    t = thick * (1.48 * np.sqrt(u) - 0.63 * u - 1.76 * u ** 2 + 1.42 * u ** 3 - 0.45 * u ** 4) + 0.22
    mid = (r0 + r1) / 2
    P = []
    for r in np.linspace(r0, r1, rows):
        up = [(half_width - a, (b - c.mean() + h) / mid) for a, b, h in zip(x, c, t)]
        dn = [(half_width - a, (b - c.mean() - h) / mid) for a, b, h in zip(x, c, t)][::-1]
        P.append([(a, r * math.sin(q), r * math.cos(q)) for a, q in up + dn])
    V, F = grid(P, close_v=True)
    m = 2 * len(x)
    one = V, F + [tuple(range(m))[::-1], tuple((rows - 1) * m + i for i in range(m))]
    return join(*[moved(one, R=rot("x", 2 * math.pi * i / count)) for i in range(count)])


def stator_blades():
    return guide_blades(STATOR_BLADES, RACE_OUT - 0.4, STATOR_TIP + 0.3, STATOR_HALF, ENTRY, EXIT, 1.9)


def ramp(q):
    """The stator's hub from inside, by angle: a pocket for each roller, narrow at its start and wider along it."""
    u = (q / (2 * math.pi / ROLLERS)) % 1.0
    edge = 17.46 + 2.0 * np.clip((u - 0.20) / 0.62, 0, 1) ** 1.2
    return np.where(u < 0.86, edge, 15.0)


APART = 17.0  # pulled apart, each wheel's open face stands this much further off the middle
ROLLER_AT = 0.20  # a roller's middle in its pocket when it is wedged (a share of the pocket)


def race():
    """The stator's hub: round outside, eight ramped pockets inside."""
    q = np.linspace(0, 2 * math.pi, ROLLERS * 50, endpoint=False)
    r = ramp(q)
    h = STATOR_HALF + 1.2
    P = [[(x, rr * math.sin(a), rr * math.cos(a)) for x, rr in ((-h, RACE_OUT), (h, RACE_OUT), (h, ri), (-h, ri))] for a, ri in zip(q, r)]
    return grid(np.array(P), close_u=True, close_v=True)


def rollers():
    c = RACE_IN + ROLLER_R + 0.02
    out = []
    for i in range(ROLLERS):
        a = 2 * math.pi * (i + ROLLER_AT) / ROLLERS
        out.append(moved(lathe([(0.0, -6.6), (ROLLER_R - 0.3, -6.6), (ROLLER_R, -6.3), (ROLLER_R, 6.3), (ROLLER_R - 0.3, 6.6), (0.0, 6.6)], 24, "x"), (0, c * math.sin(a), c * math.cos(a))))
    return join(*out)


def springs():
    """A little coil in the wide end of every pocket, pushing its roller into the wedge."""
    out = []
    step = 2 * math.pi / ROLLERS
    c = RACE_IN + ROLLER_R + 0.35
    for i in range(ROLLERS):
        a0, a1 = step * (i + ROLLER_AT) + 0.135, step * (i + 0.855)
        t = np.linspace(0, 1, 46)
        w = 2 * math.pi * 4 * t
        a, r = a0 + (a1 - a0) * t, c + 1.15 * np.sin(w)
        for x in (-3.6, 3.6):
            out.append(sweep(np.stack([x + 1.15 * np.cos(w), r * np.sin(a), r * np.cos(a)], 1), 0.30, 6))
    return join(*out)


# ---------------------------------------------------------------- the unit, sawn open


def cover():
    """The engine's side of the case: a drum round the turbine, a flat wall, a nose in the crank's end."""
    x = COVER_X
    loop = [(0.98, 62.6), (0.98, 65.2)]
    loop += [(x + 2.0 - 5.0 * math.sin(a), 60.2 + 5.0 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 9)]
    loop += [(x - 3.0, 9.0), (x - 11.0, 9.0), (x - 11.0, 0.0), (x, 0.0)]
    loop += [(x + 3.4 - 3.4 * math.cos(a), 59.2 + 3.4 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)]
    weld = [(-0.8 + 2.4 * math.cos(a) + 1.0, 65.0 + 1.3 * math.sin(a)) for a in np.linspace(0, math.pi, 9)]
    pads = half_ring(x - 5.0, x - 3.02, 47.0, 55.0)
    return merge(half(loop), half(weld), pads)


def pump_shell():
    """The gearbox's side, welded to the cover: the pump's bowl, and the sleeve that comes out of its middle."""
    inner = [shell(p) for p in np.linspace(S0, IN_SHELL, 40)]
    outer = [shell(p, 1, 2.4) for p in np.linspace(math.radians(141), math.radians(9), 44)]
    loop = inner + [(12.2, 20.6), (12.6, 11.2), (44.0, 11.2), (44.0, 13.6), (17.4, 13.6), (15.8, 17.0)] + outer + [(4.6, 62.2), (4.6, 65.2), (1.0, 65.2)]
    return merge(half(loop), half(core_loop(1)))


def turbine_shell():
    """The driven bowl, its core, and the hub on the output shaft."""
    inner = [shell(p, -1) for p in np.linspace(S0, IN_SHELL, 40)]
    outer = [shell(p, -1, 1.5) for p in np.linspace(math.radians(141), S0, 40)]
    loop = inner + [(-11.6, 22.0), (-9.8, 19.0), (-9.8, SHAFT_R + LIFT), (-26.4, SHAFT_R + LIFT), (-26.4, 13.2), (-14.6, 13.2), (-13.4, 20.0)] + outer
    return merge(half(loop), half(core_loop(-1)))


def lockup_plate():
    """The piston inside the cover: a steel disc that slides on the turbine's hub, a ring of friction paper on its face. Drawn at rest."""
    x = COVER_X + STROKE
    disc = [(x + 0.8, 15.0), (x + 0.8, 58.5), (x + 3.4, 58.5), (x + 3.4, 40.0), (x + 4.6, 34.0), (x + 4.6, 16.6), (x + 8.0, 16.6), (x + 8.0, 13.2 + LIFT), (x + 0.8, 13.2 + LIFT)]
    paper = half_ring(x + LIFT, x + 0.78, 46.0, 58.0)
    return merge(half(disc), (*paper[:2], [2] * len(paper[1])))


def unit_race():
    """The stator's hub and shroud, the clutch's two rollers that the cut goes through."""
    h = STATOR_HALF + 1.2
    hub = half_ring(-h, h, 17.5, RACE_OUT)
    shroud = half_ring(-STATOR_HALF, STATOR_HALF, STATOR_TIP + 0.1, STATOR_TIP + 1.5)
    return merge(hub, shroud)


def unit_rollers():
    c = RACE_IN + ROLLER_R + 0.03
    roll = lathe([(0.0, -6.0), (ROLLER_R, -6.0), (ROLLER_R, 6.0), (0.0, 6.0)], 20, "x")
    return join(*[moved(roll, (0, c * math.sin(a), c * math.cos(a))) for a in np.linspace(0.13, math.pi - 0.13, 6)])


def unit_support():
    """The fixed tube the stator's clutch grips. It comes out of the gearbox's side and never turns."""
    a, b = SUPPORT
    return half([(-7.4, a), (58.0, a), (58.0, b), (7.6, b), (7.4, RACE_IN), (-7.4, RACE_IN)])


def washers():
    """Bronze faces either side of the stator's hub."""
    return merge(half_ring(7.42, 9.2, 14.4, 19.6), half_ring(-9.2, -7.42, 14.4, 19.6))


def output_shaft():
    """Whole, so that it can turn: into the turbine's hub on one side, out through the fixed tube to a brake disc on the other. The disc has
    slots milled in both faces: its turning, and its standing still, can be seen."""
    body = lathe([(0.0, -26.0), (SHAFT_R - 0.6, -26.0), (SHAFT_R, -25.4), (SHAFT_R, 96.0), (SHAFT_R - 0.8, 96.8), (0.0, 96.8)], 48, "x")
    disc = ring([(SHAFT_R - 0.4, 78.0), (12.0, 78.0), (12.0, 82.0), (30.0, 82.0), (30.0, 85.0), (11.0, 85.0), (11.0, 88.0), (SHAFT_R - 0.4, 88.0)], 96, "x")
    studs = [moved(hexagon(2.0, 2.0), (85.0, 17.0 * math.sin(a), 17.0 * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 5, endpoint=False)]
    slots = []
    for x0, x1 in ((81.982, 82.06), (84.94, 85.018)):  # (under the pads' faces, which stand 0.04 off the disc)
        for k in range(10):
            slot = [(-1.1, 20.4), (1.1, 20.4), (4.6, 28.2), (2.4, 28.2)]
            V, F = prism([(z, y) for y, z in slot], x0, x1)
            slots.append(moved((V[:, [2, 1, 0]], [tuple(f)[::-1] for f in F]), R=rot("x", 2 * math.pi * k / 10)))
    return merge(join(body, disc, *studs), *[plain(q, 1) for q in slots])


FLEX_X = COVER_X - 5.02  # the flexplate's face on the cover's pads


def flexplate():
    """The thin plate that ties the crank to the cover, and its thick rim: round, so a half with sawn faces, as the cover."""
    x = FLEX_X
    return half([(x - 1.4, 9.4), (x, 9.4), (x, 57.0), (x + 0.6, 57.0), (x + 0.6, 60.0), (x - 3.4, 60.0), (x - 3.4, 57.0), (x - 1.4, 57.0)])


def flexplate_bolts():
    """What can be seen turning on the flexplate: its bolts, and the collars round its holes. Seated on its face, whole."""
    x = FLEX_X - 1.4 - LIFT
    out = []
    for k in range(6):
        a = 2 * math.pi * k / 6
        out.append(moved(hexagon(3.4, 2.9), (x - 2.9, 51.0 * math.sin(a), 51.0 * math.cos(a))))
        out.append(moved(ring([(5.4, x - 1.2), (7.2, x - 1.2), (7.2, x), (5.4, x)], 28, "x"), (0, 33.0 * math.sin(a + 0.52), 33.0 * math.cos(a + 0.52))))
    return join(*out)


def crank_end(x0):
    """The end of an engine's crank, its flange's face at x0: a journal, a web and the pin a rod would hold (whole, turning)."""
    flange = ring([(9.02, x0 - 5.0), (22.0, x0 - 5.0), (22.0, x0), (9.02, x0)], 64, "x")
    journal = lathe([(0.0, x0 - 34.0), (11.0, x0 - 34.0), (11.0, x0 - 4.9), (0.0, x0 - 4.9)], 48, "x")
    heads = [moved(hexagon(2.4, 2.4), (x0 - 7.3, 17.0 * math.sin(a), 17.0 * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]
    arc = [(24.0 * math.sin(a), 24.0 * math.cos(a)) for a in np.linspace(math.radians(110), math.radians(250), 14)]
    web = [(9.5 * math.sin(a), 26.0 + 9.5 * math.cos(a)) for a in np.linspace(math.radians(-80), math.radians(80), 12)]
    V, F = prism(web + arc, 0.0, 8.0)
    cheek = V[:, [2, 0, 1]] + (x0 - 41.9, 0, 0), F
    pin = lathe([(0.0, x0 - 58.0), (7.4, x0 - 58.0), (8.0, x0 - 57.4), (8.0, x0 - 41.8), (0.0, x0 - 41.8)], 40, "x")
    return join(flange, journal, *heads, cheek, moved(pin, (0, 0, 26.0)))


def pedestal(x0, x1, bore, r, wide=20.0, y0=None):
    """A bearing block on a foot: round its bore, down to the bench."""
    block = ring([(bore, x0), (r, x0), (r, x1), (bore, x1)], 56, "x")
    column = box((x0 + 0.6, -wide / 2, -AXIS + 5.0), (x1 - 0.6, wide / 2, -r * math.cos(math.asin(min(0.98, wide / 2 / r))) + 0.4))
    foot = box((x0 - 9.0, -wide / 2 - 10.0, -AXIS + LIFT), (x1 + 9.0, wide / 2 + 10.0, -AXIS + 5.4), 4.0)
    return join(block, column, foot)


def unit_stand():
    """The gearbox's side of the bench: it holds the fixed tube, and further out the output shaft."""
    return join(pedestal(47.0, 58.0, SUPPORT[1] + LIFT, 18.0, 22.0), pedestal(90.0, 98.0, SHAFT_R + LIFT, 13.0, 16.0))


def calliper():
    """The brake that holds the output: a bridge over the disc's top and two pads on its faces."""
    out = []
    for x0, x1 in ((80.4, 81.96), (85.04, 86.6)):
        out.append(box((x0, -8.0, 20.6), (x1, 8.0, 29.0)))
    out += [box((74.0, -9.5, 20.6), (80.42, 9.5, 36.0), 2.0), box((86.58, -9.5, 20.6), (93.0, 9.5, 36.0), 2.0), box((73.6, -9.9, 32.0), (93.4, 9.9, 38.5), 2.0)]  # (the bridge a little wider than its legs: no face of one lies in a face of the other)
    arm = box((91.0, -5.0, 10.0), (96.0, 5.0, 24.0))
    return join(*out, arm)


def oil_ring():
    """The oil's face in the cut, round the core in the torus's upper and lower half: a thin sheet, its rim on the walls."""
    loops = []
    for up in (1, -1):
        P = []
        for p in np.linspace(0, 2 * math.pi, 120, endpoint=False):
            side = 1 if math.sin(p) >= 0 else -1
            q = p if p <= math.pi else 2 * math.pi - p
            x, r = shell(q, side, -0.12)
            a, b = core(q, side, 0.12)
            if abs(a) < STATOR_HALF + 0.4 and q > IN_CORE:
                b = min(b, STATOR_TIP - 0.05)
            r = max(r, RACE_OUT + 0.12)
            P.append([(x, OIL_Y, up * r), (a, OIL_Y, up * b), (a, OIL_Y + 0.3, up * b), (x, OIL_Y + 0.3, up * r)])
        loops.append(grid(np.array(P), close_u=True, close_v=True))
    return join(*loops)


# ---------------------------------------------------------------- the wheels, whole and pulled apart


def whole_wheel(side, blades, thick, reach):
    """A wheel with its open face at x = 0 and its back toward `side`: bowl, blades, core, and its own shaft to the bearing."""
    inner = [shell(p, side) for p in np.linspace(S0, IN_SHELL, 34)]
    outer = [shell(p, side, thick) for p in np.linspace(math.radians(141), S0, 34)]
    s = side
    loop = inner + [(s * 11.6, 21.0), (s * 9.4, 17.0), (s * 9.4, 7.0), (s * 31.0, 7.0), (s * 31.0, 13.0), (s * 17.0, 13.0), (s * 15.4, 18.0)] + outer
    prof = [(0.0, 8.0), (5.4, 8.0), (8.0, 9.6), (8.0, reach - 0.6), (7.4, reach), (0.0, reach)]
    shaft = lathe([(r, x) for r, x in prof], 48, "x")
    shaft = shaft if side > 0 else mirrored(shaft)
    return join(full(loop), full(core_loop(side), 72), blades, shaft)


PUMP_REACH, TURBINE_REACH = 56.0, 58.0  # how far each wheel's shaft comes out behind it


def pump_wheel():
    return whole_wheel(1, wheel_blades(1, PUMP_BLADES, lambda t: PUMP_BEND(t), 1.25), 2.4, PUMP_REACH)


def turbine_wheel():
    return whole_wheel(-1, wheel_blades(-1, TURBINE_BLADES, lambda t: TURBINE_BEND(t), 1.05), 1.5, TURBINE_REACH)


def pump_crank():
    """The engine's crank on the end of the pump's shaft."""
    return mirrored(shift(crank_end(0.0), (-51.12, 0, 0)))  # (the shaft's end in the flange, on the journal's face)


def steam_turbine():
    """The rotor of a ship's steam turbine on the end of the pump wheel's shaft: a stepped drum, seven rows of short blades, longer toward
    the exhaust. In the pump wheel's own frame."""
    a, end, lean = PUMP_REACH - 4.4, PUMP_REACH, 0.55
    rows = [(a + 10.0 + 7.6 * i, 13.0 + 0.9 * i, 19.0 + 2.6 * i) for i in range(7)]  # (a row's middle, its drum, its tips)
    drum = [(0.0, end + LIFT), (12.6, end + LIFT)]
    for x, r, _ in rows:
        drum += [(r, x - 3.6), (r, x + 3.6)]
    last = rows[-1][0] + 4.4
    drum += [(12.0, last), (9.0, last + 1.6), (9.0, last + 9.0), (0.0, last + 9.0)]
    out = [ring([(8.0 + LIFT, a), (12.6, a), (12.6, end + 0.6), (8.0 + LIFT, end + 0.6)], 72, "x"), lathe(drum, 72, "x")]
    c, s = math.cos(lean), math.sin(lean)
    leaf = [(2.9 * p * c - 0.33 * q * s, 2.9 * p * s + 0.33 * q * c) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i, (x, r, tip) in enumerate(rows):
        one = moved(prism(leaf, r - 0.5, tip), (x, 0, 0))
        out += [moved(one, R=rot("x", 2 * math.pi * (k + 0.5 * (i % 2)) / 34)) for k in range(34)]
    return join(*out)


PROPELLER_R, PROPELLER_BLADES = 43.0, 4


def propeller():
    """A ship's propeller on the end of the turbine wheel's shaft: a hub with its cone, four broad blades, each a twisted leaf let into the
    hub. In the turbine wheel's own frame."""
    end = -TURBINE_REACH
    hub = ring([(8.0 + LIFT, end + 5.6), (11.6, end + 5.6), (12.6, end + 2.0), (12.0, end - 13.0), (8.0 + LIFT, end - 13.0)], 64, "x")
    cone = lathe([(0.0, end - LIFT), (8.4, end - LIFT), (8.4, end - 12.4), (12.0, end - 12.9), (10.6, end - 17.0), (6.6, end - 21.5), (0.0, end - 23.6)], 64, "x")
    u = np.linspace(0, 1, 26)
    rows = []
    for a in u:
        r = 9.8 + (PROPELLER_R - 9.8) * a
        half_chord = 15.5 * (math.sin(math.pi * min(1.0, 0.20 + 0.80 * a) ** 0.80) ** 0.55 if a < 0.995 else 0.12)  # (broad, round-tipped)
        half_chord = max(half_chord, 1.0) * (0.62 + 0.38 * min(1.0, a / 0.35))
        pitch = math.atan2(24.0, r)  # one screw: the nearer the hub, the steeper
        thick = 1.9 * (1 - a) + 0.45
        skew = 5.0 * a * a
        loop = []
        for side in (1, -1):
            for c in (np.linspace(-1, 1, 11) if side > 0 else np.linspace(1, -1, 11)[1:-1]):
                s, h = half_chord * c + skew, side * thick * math.sqrt(max(0.0, 1 - c * c)) / 2
                x, q = s * math.sin(pitch) * 0.72 + h * math.cos(pitch), s * math.cos(pitch) - h * math.sin(pitch)
                loop.append((end - 4.6 + x - 0.10 * (r - 9.8), r * math.sin(q / r), r * math.cos(q / r)))
        rows.append(loop)
    V, F = grid(rows, close_v=True)
    m = len(rows[0])
    leaf = V, F + [tuple(range(m))[::-1], tuple((len(rows) - 1) * m + i for i in range(m))]
    return join(hub, cone, *[moved(leaf, R=rot("x", 2 * math.pi * k / PROPELLER_BLADES)) for k in range(PROPELLER_BLADES)])


def stator():
    return join(race(), stator_blades())


def stator_shroud(whole=False):
    x, a, b = STATOR_HALF, STATOR_TIP + 0.1, STATOR_TIP + 1.5
    return ring([(a, -x), (b, -x), (b, x), (a, x)], 96, "x") if whole else half_ring(-x, x, a, b)


def stator_post():
    """The fixed race on its tube, and the block that holds the tube: none of it turns. It stands on a sledge."""
    a, b = SUPPORT
    h = STATOR_HALF + 1.2
    tube = ring([(a, -h - 0.6), (RACE_IN, -h - 0.6), (RACE_IN, h + 0.4), (b, h + 0.6), (b, 14.6), (a, 14.6)], 64, "x")
    return join(tube, pedestal(9.4, 14.4, b - 0.3, 14.0, 13.0))


VANE_R = (22.0, 51.0)


def guide_ring():
    """Fixed blades between two rings, on a post: 1905's third part. The outer ring's near half is sawn off, to see them."""
    r0, r1 = VANE_R
    vanes = guide_blades(GUIDE_VANES, r0 + 0.2, r1 + 0.6, 7.0, 30.0, -46.0, 2.6)
    hub = ring([(12.0, -8.0), (r0 + 0.8, -8.0), (r0 + 0.8, 8.0), (12.0, 8.0)], 72, "x")
    rim = half_ring(-8.0, 8.0, r1, r1 + 4.0)
    post = box((-6.0, 1.0, -AXIS + 5.0), (6.0, 14.0, -r1 - 1.6))
    foot = box((-8.0, -12.0, -AXIS + LIFT), (8.0, 29.0, -AXIS + 5.4), 3.0)  # (no wider than the ring: it leaves with it, behind the wheel)
    return merge(vanes, hub, rim, post, foot)


# ---------------------------------------------------------------- the plate clutch, the shaft and an axle


WHEEL_AT, WHEEL_R, AXLE_Y = 76.0, 46.0, 46.0


def flywheel():
    disc = lathe([(0.0, -34.0), (44.0, -34.0), (45.0, -33.0), (45.0, -23.0), (44.0, -22.0), (0.0, -22.0)], 96, "x")
    lugs = [moved(box((-33.0, -2.2, 44.0), (-23.4, 2.2, 46.6)), R=rot("x", 2 * math.pi * k / 12)) for k in range(12)]
    return join(disc, *lugs, crank_end(-33.98))


CLAMP = 2.4  # how far the plate comes to press the disc on the flywheel


def clutch_disc():
    """Two rings of friction on a steel disc with a splined hub. Its face at x = 0 meets the flywheel."""
    paper = ring([(24.0, 0.0), (39.0, 0.0), (39.0, 3.4), (24.0, 3.4)], 96, "x")
    disc = ring([(SHAFT_R + LIFT, 1.0), (27.0, 1.0), (27.0, 2.4), (SHAFT_R + LIFT, 2.4)], 96, "x")
    hub = ring([(SHAFT_R + LIFT, 0.4), (11.0, 0.4), (11.0, 7.0), (SHAFT_R + LIFT, 7.0)], 48, "x")
    damp = [moved(lathe([(0.0, -2.6), (2.0, -2.6), (2.0, 2.6), (0.0, 2.6)], 16, "y"), (2.5, 0, 18.0)) for _ in range(1)]
    springs_ = [moved(damp[0], R=rot("x", 2 * math.pi * k / 6)) for k in range(6)]
    return merge(plain(paper, 1), disc, hub, *springs_)


def pressure_plate():
    """Its working face at x = 0; it is held by the cover's straps."""
    body = ring([(22.0, 0.0), (40.0, 0.0), (40.0, 6.0), (30.0, 8.4), (22.0, 8.4)], 96, "x")
    lugs = [moved(box((1.4, -4.0, 39.0), (6.0, 4.0, 42.9)), R=rot("x", 2 * math.pi * k / 6)) for k in range(6)]
    return join(body, *lugs)


def clutch_cover():
    """The pressed cover bolted to the flywheel, its near half sawn off."""
    loop = [(-21.98, 41.6), (-21.98, 46.0), (-20.4, 46.0), (-20.4, 44.8), (-7.0, 44.8), (-3.4, 38.0), (-3.4, 20.0), (-5.0, 20.0), (-5.0, 37.2), (-8.2, 43.2), (-20.4, 43.2), (-20.4, 41.6)]
    return half(loop)


def drive_shaft():
    body = lathe([(0.0, -18.0), (SHAFT_R, -18.0), (SHAFT_R, WHEEL_AT - 16.1), (0.0, WHEEL_AT - 16.1)], 40, "x")
    yokes = [moved(hexagon(10.5, 7.0), (x, 0, 0)) for x in (14.0, 36.0)]
    return join(body, *yokes)


def bevel_box():
    x, s = WHEEL_AT, 16.0
    case = box((x - s, -s, -s), (x + s, s, s), 5.0)
    neck = ring([(SHAFT_R + LIFT, x - s - 8.0), (12.0, x - s - 8.0), (13.5, x - s + 0.5), (SHAFT_R + LIFT, x - s + 0.5)], 48, "x")
    side = [ring([(6.0 + LIFT, a), (11.0, a), (11.0, b), (6.0 + LIFT, b)], 40, "y") for a, b in ((-s - 6.0, -s + 0.5), (s - 0.5, s + 6.0))]
    column = box((x - 9.0, -8.0, -AXIS + 5.0), (x + 9.0, 8.0, -s + 0.5))
    foot = box((x - 26.0, -22.0, -AXIS + LIFT), (x + 26.0, 22.0, -AXIS + 5.4), 4.0)
    return join(case, neck, *[moved(m, (x, 0, 0)) for m in side], column, foot)


def road_wheel(y):
    """A tyre and its five-spoke rim about y, its middle at the origin's y."""
    r = WHEEL_R
    tyre = ring([(29.0, -8.0), (33.0, -9.4), (r - 5.0, -9.6), (r - 1.4, -8.0), (r, -5.0), (r, 5.0), (r - 1.4, 8.0), (r - 5.0, 9.6), (33.0, 9.4), (29.0, 8.0)], 96, "y")
    groove = [ring([(r - 0.6, y0 - 0.7), (r + 0.02, y0 - 0.7), (r + 0.02, y0 + 0.7), (r - 0.6, y0 + 0.7)], 96, "y") for y0 in (-2.6, 2.6)]
    rim = ring([(26.0, -8.4), (29.6, -8.4), (29.6, 8.4), (26.0, 8.4)], 80, "y")
    hub = lathe([(0.0, -6.6), (6.0, -6.6), (8.5, -4.0), (8.5, 4.0), (0.0, 4.0)], 40, "y")
    spokes = [moved(xprism([(-3.6, 6.0), (3.6, 6.0), (4.6, 27.0), (-4.6, 27.0)], -5.4, -1.6), R=rot("y", 2 * math.pi * k / 5)) for k in range(5)]
    return shift(merge(plain(tyre), *[plain(g, 2) for g in groove], plain(rim, 1), plain(hub, 1), *[plain(s, 1) for s in spokes]), (0, y, 0))


def axle_wheels():
    """Both wheels on their axle, the axle's middle at the origin."""
    axle = lathe([(0.0, -AXLE_Y - 3.0), (6.0, -AXLE_Y - 3.0), (6.0, AXLE_Y + 3.0), (0.0, AXLE_Y + 3.0)], 40, "y")
    back = road_wheel(0.0)
    back = (np.asarray(back[0]) * (1, -1, 1) + (0, AXLE_Y, 0), [tuple(f)[::-1] for f in back[1]], back[2])
    return merge(road_wheel(-AXLE_Y), back, plain(axle, 1))


SHOE_GAP = 3.0


def brake_shoe():
    """A curved block that comes down on the near tyre's crown (its face on the tyre at z = 0 of its own frame)."""
    r = WHEEL_R + 1.0
    a = np.linspace(-0.42, 0.42, 14)
    out = [(r * math.sin(q), r * math.cos(q) - r) for q in a] + [((r + 6.0) * math.sin(q), (r + 6.0) * math.cos(q) - r) for q in a[::-1]]
    ram = lathe([(0.0, 5.0), (3.0, 5.0), (3.0, 30.0), (0.0, 30.0)], 28)
    return merge(plain(xprism(out, -8.0, 8.0), 1), plain(ram))


def brake_frame():
    """The gallows the brake's ram comes out of, over the near wheel."""
    x, y, top = WHEEL_AT, -AXLE_Y, WHEEL_R + 26.0
    post = [box((x + s * 58.0 - 4.0, y - 5.0, -AXIS + LIFT), (x + s * 58.0 + 4.0, y + 5.0, top + 9.0)) for s in (1,)]
    beam = box((x - 9.0, y - 6.0, top), (x + 62.0, y + 6.0, top + 9.0))
    guide = moved(ring([(3.0 + LIFT, -6.0), (7.0, -6.0), (7.0, 0.5), (3.0 + LIFT, 0.5)], 40), (x, y, top))
    foot = box((x + 42.0, y - 16.0, -AXIS + LIFT * 2), (x + 72.0, y + 16.0, -AXIS + 5.0), 4.0)
    return join(*post, beam, guide, foot)


# ---------------------------------------------------------------- dials: a white face, black strokes, one red mark. No numbers


def dial_angle(share):
    """Where a needle stands, radians clockwise from straight up: three quarters of a turn from empty to full."""
    return math.radians(-135.0 + 270.0 * min(max(share, 0.0), 1.0))


def dial_case():
    r = DIAL_R
    return lathe([(0.0, 7.0), (r - 1.6, 7.0), (r, 5.4), (r, -2.0), (r - 1.8, -2.0), (r - 1.8, 0.6), (0.0, 0.6)], 80, "y")


def dial_stand(count):
    """One or two cases on their stems and a common foot; its frame's origin on the bench under the middle."""
    xs = [0.0] if count == 1 else [-DIAL_GAP / 2, DIAL_GAP / 2]
    out = []
    for x in xs:
        out += [moved(dial_case(), (x, 0, DIAL_Z)), moved(lathe([(0.0, 4.0), (3.0, 4.0), (3.0, DIAL_Z - DIAL_R + 1.5), (0.0, DIAL_Z - DIAL_R + 1.5)], 28), (x, 3.0, 0))]
    out.append(box((xs[0] - 13.0, -9.0, LIFT), (xs[-1] + 13.0, 15.0, 4.4), 4.0))
    return join(*out)


def dial_face(ticks, major, marked=None, band=None):
    """(V, F, slots 0 white, 1 black, 2 red): strokes at shares of the dial, one of them marked."""
    r = DIAL_R - 1.8

    def stroke(share, r0, w, slot, y=0.2):
        return plain(moved(box((-w / 2, y, r0), (w / 2, 0.45, r - 1.2)), R=rot("y", dial_angle(share))), slot)

    out = [plain(lathe([(0.0, 0.4), (r - LIFT, 0.4), (r - LIFT, 0.62), (0.0, 0.62)], 80, "y"))]
    out += [stroke(i / ticks, r - (6.4 if i % major else 9.6), 0.8 if i % major else 1.5, 1) for i in range(ticks + 1)]
    if marked is not None:
        out.append(stroke(marked, r - 13.0, 2.4, 2, 0.05))
    if band:
        a = np.linspace(dial_angle(band[0]), dial_angle(band[1]), 24)
        P = [[(q * math.sin(w), y, q * math.cos(w)) for q, y in ((r - 5.0, 0.1), (r - 1.4, 0.1), (r - 1.4, 0.44), (r - 5.0, 0.44))] for w in a]
        V, F = grid(np.array(P), close_v=True)
        out.append(plain((V, F + [(3, 2, 1, 0), tuple(4 * 23 + i for i in range(4))]), 2))
    return merge(*out)


def gap_band():
    """The wedge between where the pump's needle stands and where the turbine's does, on the turbine's dial. Built from 0 to one degree."""
    r = DIAL_R - 3.2
    a = np.linspace(0, math.radians(1.0), 4)
    P = [[(q * math.sin(w), y, q * math.cos(w)) for q, y in ((4.0, -0.25), (r, -0.25), (r, 0.12), (4.0, 0.12))] for w in a]
    V, F = grid(np.array(P), close_v=True)
    return V, F + [(3, 2, 1, 0), tuple(4 * 3 + i for i in range(4))]


def wedge(share_a, share_b, n=26):
    """gap_band's points for a real wedge (the picture reshapes nothing else)."""
    r = DIAL_R - 3.2
    a = np.linspace(dial_angle(share_a), dial_angle(share_b), n)
    P = [[(q * math.sin(w), y, q * math.cos(w)) for q, y in ((4.0, -0.25), (r, -0.25), (r, 0.12), (4.0, 0.12))] for w in a]
    V, F = grid(np.array(P), close_v=True)
    return V, F + [(3, 2, 1, 0), tuple(4 * (n - 1) + i for i in range(4))]


def needle():
    hand = xprism([(-1.5, -5.0), (1.5, -5.0), (0.5, DIAL_R - 4.4), (-0.5, DIAL_R - 4.4)], -1.0, -0.5)
    return join(hand, lathe([(0.0, -1.8), (2.8, -1.8), (2.8, 0.42), (0.0, 0.42)], 32, "y"))


# ---------------------------------------------------------------- the bars


BAR_H, ROW = 11.0, 9.5  # a bar's height; its middle this far over and under the rack's own


def bar_rack():
    """Two trays, one over the other, strokes every half: what lies on them can be compared. The origin: the bars' common start, between the rows."""
    x1 = UNIT_LEN * 2.5 + 16.0
    end = box((-5.0, -6.0, -ROW - BAR_H / 2 - 2.0), (-LIFT, 6.0, ROW + BAR_H / 2 + 2.0))
    trays = [box((-1.0, -6.0, s * ROW - BAR_H / 2 - 1.6), (x1, 6.0, s * ROW - BAR_H / 2 - LIFT)) for s in (1, -1)]
    strokes = [box((UNIT_LEN * k / 2 - 0.5, -6.5, s * ROW - BAR_H / 2 - 4.2), (UNIT_LEN * k / 2 + 0.5, -5.9, s * ROW - BAR_H / 2)) for s in (1, -1) for k in range(1, 6)]
    legs = [box((x - 2.5, 0.5, -RACK_Z + 4.0), (x + 2.5, 5.5, ROW - BAR_H / 2 - 0.4)) for x in (6.0, x1 - 8.0)]
    foot = [box((-8.0, -8.0, -RACK_Z + LIFT), (x1 + 4.0, 14.0, -RACK_Z + 4.4), 3.0)]
    return merge(end, *trays, *[plain(q, 1) for q in strokes], *[shift(q, (0, 6.0, 0)) for q in legs], *foot)


RACK_Z = 66.0  # the bars' middle over the bench


def bar():
    """A bar of length one along x, its foot on the tray."""
    return box((0.0, -4.5, -BAR_H / 2 + LIFT), (1.0, 4.5, BAR_H / 2 - 1.0))


def bar_head():
    return xprism([(0.0, -BAR_H / 2 + LIFT), (10.0, 0.0), (0.0, BAR_H / 2 + 1.0)], -4.5, 4.5)


def fuel_gauge():
    """A tall slot on a foot with a pale back and strokes up its side: how much fuel."""
    h = FUEL_H
    back = box((-9.0, 2.6, 20.0), (9.0, 6.0, 26.0 + h + 4.0))
    face = box((-8.0, 2.0, 26.0), (8.0, 2.62, 26.0 + h + 2.0))
    lid = box((-10.4, -4.0, 26.0 + h + 4.0 - LIFT), (10.4, 6.0, 26.0 + h + 7.0))
    walls = [box((s * 9.0 - 1.4, -4.0, 20.0), (s * 9.0 + 1.4, 6.0, 26.0 + h + 4.0)) for s in (1, -1)]
    floor = box((-9.0, -4.0, 20.0), (9.0, 6.0, 26.0 - LIFT))
    ticks = [box((9.0, -4.8, 26.0 + h * k / 10 - 0.5), (14.0 if k % 5 else 18.0, -3.4, 26.0 + h * k / 10 + 0.5)) for k in range(11)]
    post = box((-5.0, 0.0, 4.0), (5.0, 6.0, 20.4))
    foot = box((-16.0, -10.0, LIFT), (16.0, 14.0, 4.4), 4.0)
    return merge(back, *walls, lid, floor, *[plain(t, 1) for t in ticks], post, foot, plain(face, 2))


def fuel_column():
    """One high: the picture stretches it."""
    return box((-7.5, -3.0, 0.0), (7.5, 1.98, 1.0))


# ---------------------------------------------------------------- the marks in the air, the bench


ARROW = [(-8.0, -1.25), (0.2, -1.25), (-1.4, -4.7), (9.0, 0.0), (-1.4, 4.7), (0.2, 1.25), (-8.0, 1.25)]


def arrow_mark():
    """A solid little arrow: it flies along +x, its flat face toward -y. A slim shaft and a long swept head."""
    return xprism(ARROW, -0.40, 0.40)


def bench():
    """The garage's floor slab: everything stands on it (its top at z = 0)."""
    return box((-4800.0, -5600.0, -60.0), (4800.0, 1900.0, 0.0))


# ---------------------------------------------------------------- the parts

# name: (mesh, station, part, materials: the body's and the sawn face's)
@functools.lru_cache(maxsize=None)
def parts() -> dict:
    alu, steel, sawn = "cast aluminium", "steel", "sawn aluminium"
    rev = dial_face(12, 2)
    P = {
        "Cover": (cover(), "unit", "cover", (alu, sawn)),
        "Pump shell": (pump_shell(), "unit", "pump_shell", (alu, sawn)),
        "Pump blades": (pump_blades(), "unit", "pump", ("pump blades",)),
        "Turbine shell": (turbine_shell(), "unit", "turbine", ("blued steel", "sawn blued steel")),
        "Turbine blades": (turbine_blades(), "unit", "turbine", ("turbine blades",)),
        "Lock-up plate": (lockup_plate(), "unit", "lockup", (steel, "sawn steel", "friction paper")),
        "Unit race": (unit_race(), "unit", "stator", ("stator aluminium", sawn)),
        "Unit stator blades": (mirrored(stator_blades()), "unit", "stator", ("stator blades",)),
        "Unit rollers": (unit_rollers(), "unit", "one_way_clutch", (steel,)),
        "Unit support": (unit_support(), "unit", "support", ("cast iron", "sawn steel")),
        "Washers": (washers(), "unit", "washers", ("bronze", "bronze")),
        "Output shaft": (output_shaft(), "unit", "output_shaft", (steel, "black steel")),
        "Flexplate": (flexplate(), "unit", "flexplate", ("flexplate", "sawn steel")),
        "Flexplate bolts": (flexplate_bolts(), "unit", "flexplate_bolts", ("flexplate bolts",)),
        "Crank": (crank_end(COVER_X - 6.44), "unit", "crank", (steel,)),
        "Crank stand": (pedestal(COVER_X - 34.0, COVER_X - 22.0, 11.0 + LIFT, 20.0, 24.0), "unit", "crank_stand", ("black steel",)),
        "Unit stand": (unit_stand(), "unit", "unit_stand", ("black steel",)),
        "Calliper": (calliper(), "unit", "unit_stand", ("cast iron",)),
        "Oil": (oil_ring(), "unit", "oil", ("oil",)),
        "Pump wheel": (pump_wheel(), "pair", "pump", (alu,)),
        "Pump crank": (pump_crank(), "pair", "crank", (steel,)),
        "Pump stand": (pedestal(38.0, 50.0, 8.0 + LIFT, 17.0, 22.0), "pair", "pump_stand", ("black steel",)),
        "Turbine wheel": (turbine_wheel(), "pair", "turbine", ("blued steel",)),
        "Turbine stand": (pedestal(-50.0, -38.0, 8.0 + LIFT, 17.0, 22.0), "pair", "turbine_stand", ("black steel",)),
        "Propeller": (propeller(), "prop", "propeller", ("propeller bronze",)),
        "Steam turbine": (steam_turbine(), "prop", "steam_turbine", ("steam turbine",)),
        "Stator": (mirrored(stator()), "pair", "stator", ("stator aluminium",)),
        "Stator shroud": (stator_shroud(), "pair", "stator", ("stator aluminium", sawn)),
        "Stator shroud whole": (stator_shroud(True), "pair", "stator", ("stator aluminium",)),
        "Rollers": (rollers(), "pair", "one_way_clutch", (steel,)),
        "Roller springs": (springs(), "pair", "one_way_clutch", ("brass",)),
        "Stator post": (stator_post(), "pair", "support", ("cast iron",)),
        "Guide vanes": (mirrored(guide_ring()), "pair", "guide_vanes", ("cast iron", "sawn iron")),
        "Flywheel": (flywheel(), "drive", "flywheel", (steel,)),
        "Flywheel stand": (pedestal(-62.0, -50.0, 11.0 + LIFT, 20.0, 24.0), "drive", "flywheel_stand", ("black steel",)),
        "Clutch disc": (clutch_disc(), "drive", "clutch_disc", (steel, "friction paper")),
        "Pressure plate": (pressure_plate(), "drive", "pressure_plate", ("cast iron",)),
        "Clutch cover": (clutch_cover(), "drive", "clutch_cover", ("zinc", "sawn steel")),
        "Drive shaft": (drive_shaft(), "drive", "drive_shaft", (steel,)),
        "Bevel box": (bevel_box(), "drive", "bevel_box", ("cast iron",)),
        "Axle wheels": (axle_wheels(), "drive", "wheels", ("tyre", "milled aluminium", "dial black")),
        "Brake shoe": (brake_shoe(), "drive", "brake_shoe", (steel, "friction paper")),
        "Brake frame": (brake_frame(), "drive", "brake_frame", ("black steel",)),
        "Dial pair": (dial_stand(2), "prop", "dials", ("dial case",)),
        "Dial one": (dial_stand(1), "prop", "dials", ("dial case",)),
        "Face rev left": (rev, "prop", "dials", DIAL),
        "Face rev right": (rev, "prop", "dials", DIAL),
        "Face speed": (dial_face(8, 2, marked=13.0 / MPH_FULL), "prop", "dials", DIAL),
        "Face ratio": (dial_face(10, 5, marked=0.85), "prop", "dials", DIAL),
        "Needle left": (needle(), "prop", "dials", ("dial black",)),
        "Needle right": (needle(), "prop", "dials", ("needle blue",)),
        "Gap band": (wedge(0.0, 0.01), "prop", "dials", ("dial red",)),
        "Bar rack": (bar_rack(), "prop", "bar_rack", ("dial case", "dial white")),
        "Bar in": (bar(), "prop", "bars", ("bar in",)),
        "Bar stator": (bar(), "prop", "bars", ("bar stator",)),
        "Bar out": (bar(), "prop", "bars", ("bar out",)),
        "Head in": (bar_head(), "prop", "bars", ("bar in",)),
        "Head stator": (bar_head(), "prop", "bars", ("bar stator",)),
        "Head out": (bar_head(), "prop", "bars", ("bar out",)),
        "Fuel gauge": (fuel_gauge(), "prop", "fuel", ("dial case", "dial white", "gauge back")),
        "Fuel column": (fuel_column(), "prop", "fuel", ("bar fuel",)),
        "Fuel saved": (fuel_column(), "prop", "fuel", ("dial red",)),
        "Bench": (bench(), "world", "bench", ("floor",)),
    }
    return {k: ((m if len(m) == 3 else plain(m)), st, part, mats) for k, (m, st, part, mats) in P.items()}


DIAL = ("dial white", "dial black", "dial red")


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    """A part's own points in metres, as built (its frame is its station's, or its own: torque_sim.pose places it)."""
    return np.asarray(parts()[name][0][0], float) * MM * SCALE


def world(station, p=(0.0, 0.0, 0.0)) -> np.ndarray:
    """A point of a station (units) in the world (metres)."""
    base = STATIONS.get(station, (0.0, 0.0, 0.0))
    return (np.asarray(base, float) + np.asarray(p, float)) * MM * SCALE
