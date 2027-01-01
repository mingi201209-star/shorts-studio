"""EP.84. The real car of the first and last shots, its two wipers at work, the rain: a generic five-door compact, nobody's in particular (no badge,
no letters, an empty plate), on a street. Plain numpy meshes in metres at their real size (no Blender).

The car's frame: x across, y along with the nose at -y (toward the lens), z up from the ground, the origin between the axles. The bodywork is
rain_sensor_body's, what is seen through the glass and what carries it rain_sensor_cabin's (both EP.83's), the street rain_sensor_yard's.

What moves is a closed form of two clocks that fit the film's length a whole number of times: the wipers' and the rain's. The wipers are laid on the
glass anew at every angle, so the rubber's lip stays on it; the rain is a set of camera-facing cards, each with its own place on its way down, cut
off at whatever of the car stands under it. No particles, no fluid."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.muffler_drain.muffler_geom import box, grid, join, lathe, moved, rot
from benchmarks.turbocharger.turbo_geom import plain

from . import rain_sensor_body as B
from . import rain_sensor_cabin as I
from . import rain_sensor_cut as cut
from . import rain_sensor_yard as Y

AT = (40.0, 0.0, 0.0)  # where the street stands (metres; the cutaway is at the origin)
NOSE, TAIL, AXLES, WHEEL_R, TRACK, HALF, SILL = B.NOSE, B.TAIL, B.AXLES, B.WHEEL_R, B.TRACK, B.HALF, B.SILL

# ---------------------------------------------------------------- the wipers

RAKE = math.radians(32.0)  # the windscreen's slope where the blades run: its own length over its depth seen from above is 1 / cos
FLAT = math.cos(RAKE)
ASIDE = 0.100  # metres: a blade runs beside the line from its pivot, this far
WIPERS = {  # pivot (x, y seen from above), the blade's inner and outer end along the arm, how far it turns (degrees)
    "Wiper left": ((0.500, -0.776), (0.045, 0.560), 84.0),  # (the driver's: the car's own left, +x)
    "Wiper right": ((-0.060, -0.776), (0.045, 0.600), 98.0),
}


def stroke(phase):
    """How far along its turn a blade is (0 at rest, 1 at the far end) at a share of its cycle: out and back, slowing at both ends."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * phase)


def on_glass(name, turn, s, e=ASIDE):
    """The place (seen from above) of a point s metres along an arm and e beside it, with the arm turned by `turn` degrees."""
    (px, py), _, _ = WIPERS[name]
    a = math.radians(turn)
    s, e = np.asarray(s, float), np.asarray(e, float)
    return np.stack(np.broadcast_arrays(px - s * math.cos(a) + e * math.sin(a), py + FLAT * (s * math.sin(a) + e * math.cos(a))), -1)


@functools.lru_cache(maxsize=None)
def spindle(name):
    """A wiper's pivot on the skin and the axis it turns about: square to the glass it sweeps, not to the cowl it stands in."""
    (px, py), _, _ = WIPERS[name]
    c = B.caster("top")
    (p,), _ = c.at([(px, py)])
    _, N = c.at([tuple(on_glass(name, t, 0.33)) for t in (25.0, 45.0, 65.0)])
    return p, cut.unit(N.mean(0))


def _turned(name, turn):
    """The rotation that carries the blade from rest to `turn` degrees: about the spindle, clockwise seen from outside."""
    _, n = spindle(name)
    a = -math.radians(turn)
    K_ = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    return np.eye(3) + math.sin(a) * K_ + (1 - math.cos(a)) * (K_ @ K_)


def _section(p, n, along, pts):
    """A cross-section at p: points (across, up) with `up` along the glass's normal."""
    side = cut.unit(np.cross(n, along))
    return [p + side * u + n * v for u, v in pts]


def wiper(name, turn, lean=0.0):
    """One wiper as it lies on the glass at `turn` degrees: nut, arm, a flat blade with its spoiler, the rubber whose lip drags behind by `lean` metres.
    In the arm's own frame (the spindle at the origin), so that the film's blur can turn it. Slots: 0 black, 1 rubber, 2 zinc."""
    c = B.caster("top")
    base, axis = spindle(name)
    _, (s0, s1), _ = WIPERS[name]
    out = []
    S = np.linspace(s0, s1, 34)
    P, N = c.at(on_glass(name, turn, S))
    T = cut.unit(np.gradient(P, axis=0))
    P = P - B.SUNK * N  # (the pane's outer face)
    lip, holder = [], []
    for k, (p, n, a) in enumerate(zip(P, N, T)):
        t = (S[k] - s0) / (s1 - s0)
        end = min(1.0, min(t, 1 - t) / 0.055)
        w, h = 0.0092 * (0.55 + 0.45 * end), 0.0105 * (0.35 + 0.65 * end) * (1.0 - 0.22 * abs(2 * t - 1) ** 2)
        lip.append(_section(p, n, a, [(-0.0007 + lean, 0.0002), (0.0007 + lean, 0.0002), (0.0013 + 0.3 * lean, 0.0052), (0.0042, 0.0062), (0.0042, 0.0094), (-0.0042, 0.0094), (-0.0042, 0.0062), (-0.0013 + 0.3 * lean, 0.0052)]))
        holder.append(_section(p, n, a, [(-w, 0.0092), (w, 0.0092), (1.02 * w, 0.0108), (0.62 * w, 0.0092 + 0.45 * h), (0.12 * w, 0.0092 + 0.95 * h), (-0.16 * w, 0.0092 + h), (-0.45 * w, 0.0092 + 0.62 * h), (-0.98 * w, 0.0112)]))
    out += [(*B._loft(lip), 1), (*B._loft(holder), 0)]
    # the arm: a hinge block on the spindle, a channel that rises and comes down on the blade's middle, the clip there
    m = 0.5 * (s0 + s1)
    u = np.linspace(0.0, 1.0, 22)
    rise = np.sin(math.pi * np.clip(0.10 + 0.78 * u, 0, 1)) ** 0.8
    Q, M_ = c.at(on_glass(name, turn, m * u, ASIDE * u * u * (3 - 2 * u)))
    D = cut.unit(np.gradient(Q, axis=0))
    rows = []
    for p, n, a, t, r in zip(Q, M_, D, u, rise):
        v = 0.0125 + 0.0185 * r - 0.0105 * max(0.0, (t - 0.80) / 0.20) ** 2
        w = 0.0122 - 0.0060 * t
        rows.append(_section(p, n, a, [(-w, v - 0.0042), (-w + 0.0016, v - 0.0042), (-w + 0.0016, v + 0.0006), (w - 0.0016, v + 0.0006), (w - 0.0016, v - 0.0042), (w, v - 0.0042), (w, v + 0.0018), (0.60 * w, v + 0.0034), (-0.60 * w, v + 0.0034), (-w, v + 0.0018)]))
    out.append((*B._loft(rows), 0))
    (p,), (n,) = c.at([on_glass(name, turn, m)])
    a = cut.unit(D[-1])
    R = np.column_stack([a, np.cross(n, a), n])
    out.append((*moved(box((-0.030, -0.0078, 0.0100), (0.030, 0.0078, 0.0212), 0.002), p - B.SUNK * n, R), 0))
    R = B._stand(axis)
    out.append((*moved(lathe([(0.0, -0.012), (0.0165, -0.012), (0.0165, 0.0150), (0.0140, 0.0185), (0.0, 0.0190)], 28), base, R), 0))
    out.append((*moved(lathe([(0.0, 0.0180), (0.0078, 0.0180), (0.0078, 0.0235), (0.0066, 0.0250), (0.0, 0.0255)], 6), base, R), 2))
    V, F, S_ = B.with_slots(out)
    return (np.asarray(V, float) - base) @ _turned(name, turn), F, S_  # (rows times R is R transposed times each point)


def turn_of(name, phase):
    return WIPERS[name][2] * stroke(phase)


def lean_of(phase):
    """The lip drags behind the blade and flips over as it turns round."""
    return -0.0021 * math.tanh(3.0 * math.sin(2 * math.pi * phase))


def wiper_matrix(name, phase):
    base, _ = spindle(name)
    m = np.eye(4)
    m[:3, :3] = _turned(name, turn_of(name, phase))
    m[:3, 3] = np.array(AT) + base
    return m


# ---------------------------------------------------------------- the sensor behind the mirror, seen from the street

PAD_Y = -0.312  # the middle of the black pad on the windscreen, seen from above
PAD = (0.0225, 0.0185)  # half its width, half its height (metres)
WINDOWS = (0.0098, 0.0078, 0.0104)  # its two windows: how far either stands from the middle, half a window's width, half its height


@functools.lru_cache(maxsize=None)
def pad_frame():
    """The pad's place: the point of the pane's inner face at its middle, and the axes there (across, up the glass, out of the car)."""
    (p,), (n,) = B.caster("top").at([(0.0, PAD_Y)])
    x = np.array([1.0, 0.0, 0.0])
    return p - (B.SUNK + B.PANE + 0.0002) * n, np.column_stack([x, np.cross(n, x), n]), n


def sensor_pad():
    """The black housing that is bonded to the inside of the glass: a soft-edged face with two dark windows side by side. Slots: 0 black, 1 window."""
    at, R, _ = pad_frame()
    a, b = PAD
    ring_ = lambda k, r: cut.rounded([(-a + k, -b + k), (a - k, -b + k), (a - k, b - k), (-a + k, b - k)], r, n=6)  # noqa: E731
    rows = [(0.0035, -0.0150, 0.0050), (0.0008, -0.0130, 0.0066), (0.0, -0.0100, 0.0070), (0.0, -0.0009, 0.0070), (0.0008, 0.0, 0.0064)]
    out = [(*moved(B._layers([[(u, v, z) for u, v in ring_(k, r)] for k, z, r in rows], True), at, R), 0)]
    ox, wa, wb = WINDOWS
    for s in (1, -1):
        q = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        oval = [[(s * ox + k * wa * math.cos(w), k * wb * math.sin(w), z) for w in q] for k, z in ((1.0, 0.00002), (0.985, 0.00012))]
        V, F = grid(np.array(oval), close_v=True)
        out.append((*moved((V, F + [tuple(40 + i for i in range(40))]), at, R), 1))
    return B.with_slots(out)


# ---------------------------------------------------------------- the rain

RAIN_H = 5.0  # metres the nearer drops fall in one beat of the rain's clock; the far ones twice that in two
LAYERS = {  # depth before the lens (from, to), cards, their length and width in metres, beats to fall, how strong
    "Rain near": ((2.3, 4.6), 260, (0.15, 0.25), (0.0020, 0.0034), 1, 0.33), "Rain mid": ((4.6, 10.0), 1500, (0.20, 0.38), (0.0032, 0.0052), 1, 0.35), "Rain far": ((10.0, 26.0), 2200, (0.34, 0.64), (0.0070, 0.0120), 2, 0.28),
}
WIND = np.array([0.050, 0.020, -1.0])
LENS_CLEAR = (1.4, 2.2)  # metres before the lens over which a falling drop fades out: a nearer one would draw a line down the whole picture (the opening's own nearest is 2.24 m off)


OPENING = dict(aim=(0.0, -0.10, 0.70), az=-33.0, el=5.0, width=3.70, away=2.3, lift=-0.01)  # the opening's camera in the car's frame (rain_sensor_timeline draws with it)


def lens():
    """The opening camera's own place and axes in the car's frame (eye, right, up, ahead), which the rain's cards face and are spread over."""
    a, e = math.radians(OPENING["az"]), math.radians(OPENING["el"])
    d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    up = cut.unit(np.array([0, 0, 1.0]) - d * d[2])
    to = np.array(OPENING["aim"]) - up * OPENING["lift"] * OPENING["width"] * 16 / 9
    ahead = -d
    return to + OPENING["away"] * OPENING["width"] * d, cut.unit(np.cross(ahead, (0, 0, 1.0))), up, ahead


@functools.lru_cache(maxsize=None)
def _columns(layer):
    """Where the cards of a layer fall: (foot on the ground, its share of the way at the clock's start, length, half width, what stands under it)."""
    (d0, d1), count, longs, wides, beats, _ = LAYERS[layer]
    rng = np.random.default_rng(840 + sorted(LAYERS).index(layer))
    eye, right, up, ahead = lens()
    u, d = rng.uniform(-0.44, 0.44, count), (rng.uniform(d0**2, d1**2, count)) ** 0.5
    flat = cut.unit(ahead * (1, 1, 0))
    P = eye + flat * d[:, None] + right * (u * d)[:, None]
    P[:, 2] = 0.0
    c = B.caster("top")
    inside = (np.abs(P[:, 0]) < HALF) & (P[:, 1] > NOSE) & (P[:, 1] < TAIL)
    under = np.zeros(count)
    if inside.any():
        Q, _ = c.at(P[inside][:, :2], strict=False)
        under[inside] = np.nan_to_num(Q[:, 2], nan=0.0) + 0.002
    keep = (np.linalg.norm(P - eye * (1, 1, 0), axis=1) > 0.9 * d0) & ((P[:, 0] < Y.PAVED - 0.2) | (d > 13.0))
    return P, rng.random(count), rng.uniform(*longs, count), rng.uniform(*wides, count) / 2, np.where(keep, under, 1e3)


def rain(layer, beat):
    """The cards of a layer when `beat` beats of the rain's clock have passed: (V, F). Every card is a quad with its own two fades (rain_uv)."""
    P, start, long, half, under = _columns(layer)
    beats = LAYERS[layer][4]
    high = RAIN_H * beats
    z1 = high * (1.0 - (start + beat / beats) % 1.0) + 0.05
    z0 = np.maximum(z1 - long, under)
    z1 = np.maximum(z1, z0)
    eye, *_ = lens()
    fall = cut.unit(WIND)
    side = cut.unit(np.cross(fall, P + np.column_stack([0 * z0, 0 * z0, (z0 + z1) / 2]) - eye)) * half[:, None]
    lean = WIND[:2] / -WIND[2]
    at = lambda z: np.column_stack([P[:, 0] - lean[0] * z, P[:, 1] - lean[1] * z, np.minimum(z, 60.0)])  # noqa: E731
    a, b = at(z0), at(z1)
    V = np.stack([a - side, a + side, b + side, b - side], 1).reshape(-1, 3)
    return V, [(k, k + 1, k + 2, k + 3) for k in range(0, 4 * len(P), 4)]


def rain_uv(layer):
    """(across -1..1, along 0..1, its own share of the layer's strength) of every corner."""
    n = LAYERS[layer][1]
    own = np.random.default_rng(99).uniform(0.45, 1.0, n)
    return np.tile([-1.0, 1.0, 1.0, -1.0], n), np.tile([0.0, 0.0, 1.0, 1.0], n), np.repeat(own, 4)


# ---------------------------------------------------------------- every object


def _trim():
    """What is black, bright or rubber on the body. Slots: 0 plastic, 1 mesh, 2 chrome, 3 the plate, 4 radiator, 5 reflector, 6 zinc, 7 rubber, 8 gloss black, 9 red glass."""
    return B.with_slots([B.grilles(), (*B.rubbers(), 7), (*B.pillars(), 8), (*B.frit(), 0), (*B.cowl(), 0), (*B.roof_things(), 0), (*B.tail_lamps(), 9)])


def _outside():
    """The door mirrors and the handles. Slots: 0 paint, 1 black, 2 mirror glass, 3 amber, 4 chrome."""
    h = B.handles()
    return B.with_slots([B.mirrors(), (h[0], h[1], [4 if k == 2 else k for k in h[2]])])


BODY = ("Car body", "Car glass", "Car trim", "Car lamps", "Car mirrors", "Car arches", "Car cabin", "Car frame", "Car wheels", "Sensor pad")
STREET = ("Road", "Pavement", "Garden ways", "House near", "House far", "Hedge", "Trees", "Beyond")
RAIN = tuple(LAYERS)
SWEPT = tuple(WIPERS)


@functools.lru_cache(maxsize=None)
def parts() -> dict:
    """{object: ((V, F, slots), part, materials)}, in metres."""
    P = {
        "Car body": (B.painted(), "car_body", ("car paint", "car panel", "car well", "car seam")), "Car glass": (B.glass(), "car_glass", ("car glass", "car cover")),
        "Car trim": (_trim(), "car_body", ("car black", "car mesh", "car chrome", "car plate", "car radiator", "car reflector", "car zinc", "car rubber", "car gloss", "car tail")),
        "Car lamps": (B.lamps(), "car_body", ("car lamp house", "car lens", "car strip", "car chrome", "car reflector", "car amber", "car satin")), "Car mirrors": (_outside(), "car_body", ("car paint", "car black", "car mirror", "car amber", "car chrome")),
        "Car arches": (B.arch_lips(), "car_body", ("car panel", "car well")), "Car cabin": (I.cabin(), "car_cabin", ("cabin dark", "cabin cloth", "car black", "seat cloth", "car zinc", "car mirror")),
        "Car wheels": (I.wheels(), "car_wheels", ("tyre", "alloy", "car well", "car zinc", "disc steel", "caliper")), "Car frame": (I.frame(), "car_frame", ("frame steel", "frame black", "boot rubber", "car zinc")),
        "Sensor pad": (sensor_pad(), "sensor_pad", ("pad black", "pad window")),
        **{n: (wiper(n, turn_of(n, 0.25), lean_of(0.25)), "wipers", ("wiper black", "blade rubber", "car zinc")) for n in WIPERS},
        "Road": (Y.road(), "ground", ("asphalt",)), "Pavement": (Y.pavement(), "ground", ("kerb", "slab", "sand", "grass")), "Garden ways": (Y.drives(), "scenery", ("slab",)),
        "House near": (Y.house(0), "scenery", Y.HOUSE), "House far": (Y.house(1), "scenery", Y.HOUSE_B), "Hedge": (Y.hedge(), "scenery", ("hedge", "hedge heart")),
        "Trees": (Y.trees(), "scenery", ("tree leaves", "hedge heart", "bark")), "Beyond": (Y.beyond(), "scenery", ("far wall", "far roof", "tree leaves", "hedge heart")),
        **{n: (rain(n, 0.0), "fx", ("rain",)) for n in RAIN},
    }
    out = {k: ((m if len(m) == 3 else plain(m)), part, mats) for k, (m, part, mats) in P.items()}
    for name, low in (("Car body", 0.10), ("Car wheels", 0.0002)):  # (nothing under the sills, and a tyre stands on the ground, not in it)
        (V, F, slots), part, mats = out[name]
        V = np.array(V, float)
        V[:, 2] = np.maximum(V[:, 2], low)
        out[name] = ((V, F, slots), part, mats)
    return out


def normals(name):
    """The points' own normals where a mesh was cut out of the smooth skin (zero: the mesh's own), or None."""
    return B.normals(name)


@functools.lru_cache(maxsize=None)
def verts(name) -> np.ndarray:
    return np.asarray(parts()[name][0][0], float)


SHAPES = {  # the meshes that are made anew from the state: object: (its numbers, the points from them)
    **{n: ((lambda s, n=n: (round(turn_of(n, s["wipe"]), 3), round(lean_of(s["wipe"]), 5))), (lambda turn, lean, n=n: wiper(n, turn, lean)[0])) for n in WIPERS},
    **{n: ((lambda s, n=n: (round(s["rain"] % LAYERS[n][4], 5),)), (lambda beat, n=n: rain(n, beat)[0])) for n in RAIN},
}


def pose(name, st) -> np.ndarray:
    if name in WIPERS:
        return wiper_matrix(name, st["wipe"])
    m = Y.house_matrix(("House near", "House far").index(name)) if name.startswith("House") else np.eye(4)
    m[:3, 3] += AT
    return m


JOINTS = [dict(a=a, b=b) for a, b in (("car_wheels", "ground"), ("car_body", "car_frame"), ("car_glass", "car_body"), ("car_cabin", "car_body"), ("car_frame", "car_wheels"), ("sensor_pad", "car_glass"), ("wipers", "car_body"), ("wipers", "car_glass"))]
SEATS = [("car_frame", "car_wheels"), ("car_body", "car_wheels"), ("car_body", "car_frame"), ("car_glass", "car_body"), ("car_glass", "car_cabin"), ("car_cabin", "car_body"), ("car_cabin", "car_frame"), ("wipers", "car_body"), ("ground", "scenery")]  # bolted, welded, bonded in, inside the arch; the spindles come up through the cowl
