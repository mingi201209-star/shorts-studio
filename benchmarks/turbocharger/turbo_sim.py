"""EP.76. Where every part is at a timeline state, and what the picture is about: matrices, groups, marks in the air, seats. Pure numpy.

The wheels, the shaft and the crank are drawn in slow motion (WHEEL_STEP a film frame): at 200,000 rpm a wheel turns 139 times between
two frames of a 24 frame film. The crank of the hook's second shot turns at exactly a 25th of the drawn wheel's pace."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import turbo_geom as G

FPS = 24
WHEEL_STEP = 12.0  # degrees a film frame, about (the timeline rounds it so that the film's turns are whole). The turbine's blades stand 32.7
# degrees apart and the compressor's 30: a step under half of that reads as turning forward, and the shutter smears a blade over a fifth of the
# gap. At 24 (review 1) both wheels seemed to turn backward, 8.7 and 6 degrees a frame, and were a smear; at 40 the turbine was one lump
RATIO = 25.0  # 200,000 rpm over a typical engine's 8,000 (Garrett)

ease = lambda x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, x)))  # noqa: E731


def mat(t=(0, 0, 0), R=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    m[:3, 3] = t
    return m


# ---------------------------------------------------------------- the engine


def crank_slider(phi):
    """(the crank pin, the piston pin) in the engine's millimetres; phi 0 is top dead centre."""
    x, z = G.THROW * math.sin(phi), G.CRANK_Z + G.THROW * math.cos(phi)
    return (x, z), z + math.sqrt(G.ROD ** 2 - x * x)


RIM = 2.2  # mm: the piston's rim stands this far over the middle of its crown


def crown(phi):
    return crank_slider(phi)[1] + 29.8


def crown_at(st) -> float:
    """The crown's height as the piston is drawn on this frame: a knock's jolt moves it too."""
    return crown(math.radians(st["crank"] + st["jolt"]))


JOLT_DEG = 1.6  # how far a knock's blow throws the crank against its turning (the piston jumps with it)
SHOCK_S, SHOCK_EVERY = 0.21, 0.34  # a blow's front crosses the chamber in this long; the next follows


def blow(age):
    """(how far the shock's front has crossed the chamber, 0..1, or -1 between blows; the crank's jolt in degrees) `age` seconds after the knock."""
    if age < 0:
        return -1.0, 0.0
    a = age % SHOCK_EVERY
    return (a / SHOCK_S if a < SHOCK_S else -1.0), -JOLT_DEG * math.exp(-a / 0.075) * math.cos(2 * math.pi * 11.0 * a)


OPEN_SIDE = ("turbine_wheel", "compressor_wheel", "turbine_housing", "wastegate", "actuator_rod")  # taken off in D9, to look at the shield behind them


def pose(st) -> dict:
    """{object: 4 x 4 world matrix} of what is shown (metres)."""
    a = math.radians(st["spin"])
    turn = G.rot("x", a)
    k = G.MM * G.SCALE
    out = {}

    def put(name, p=(0, 0, 0), R=None):
        base = G.STATIONS.get(G.parts()[name][1], (0, 0, 0))
        out[name] = mat((np.asarray(base, float) + p) * k, R)

    for name, (_, _, part, _) in G.parts().items():
        if part == "coke" or (st["open_side"] and part in OPEN_SIDE) or (part in ("coin", "coin_stand") and not st["coin"]):
            continue
        if name == ("Piston" if st["hurt"] > 0.5 else "Piston damaged"):
            continue
        put(name)
    for name in ("Compressor wheel", "Turbine wheel"):
        if name in out:
            put(name, R=turn)
    put("Slice shaft", R=G.rot("y", math.radians(st["shaft"])))
    if st["baked"] > 0.02:
        for name in ("Coke inner", "Coke outer"):
            put(name)
            out[name][1, 3] += (1 - ease(st["baked"])) * 1.4 * k  # (the crust comes up through the oil's face as it forms)
    # the wastegate and its rod
    px, pz = G.PIVOT
    f = math.radians(st["flap"])
    if "Wastegate" in out:
        put("Wastegate", (px, 0, pz), G.rot("y", -f))
    e = np.array([px - G.LEVER * math.cos(f), pz - G.LEVER * math.sin(f)])
    lean = math.atan2(G.CAN_X - e[0], 134.0 - e[1])
    e -= G.SLACK * st["slack"] * np.array([math.sin(lean), math.cos(lean)])  # (the slot in its eye: the rod starts down, along itself, before it pushes the lever)
    if "Actuator rod" in out:
        put("Actuator rod", (e[0], 0, e[1]), G.rot("y", lean))
    put("Actuator spring", (G.CAN_X, 0, G.SPRING_Z), np.diag([1.0, 1.0, (e[1] + G.PLATE - G.SPRING_Z) / G.SPRING_H]))
    put("Gauge needle", G.GAUGE, G.rot("z", math.radians(G.GAUGE_TURN)) @ G.rot("y", G.dial_angle(st["boost"])))
    # the engine
    phi = math.radians(st["crank"] + st["jolt"])
    (cx, cz), pin = crank_slider(phi)
    put("Crank", (0, 0, G.CRANK_Z), G.rot("y", phi))
    jar = 0.08 * math.sin(2.1 * st["frame"]) if st["knock"] > 0.5 else 0.0
    put("Piston damaged" if st["hurt"] > 0.5 else "Piston", (jar, 0, pin))
    put("Rod", (jar, 0, pin), G.rot("y", math.atan2(jar - cx, pin - cz)))
    for name, s, lift in (("Intake valve", -1, st["inlet"]), ("Exhaust valve", 1, st["outlet"])):
        put(name, (s * 19.0, 0, G.HEAD_Z - 1.2 - 8.5 * lift))
    for name, s in (("Intake spring", -1), ("Exhaust spring", 1)):
        put(name, (s * 19.0, 0, G.HEAD_Z + 62.0))
    return out


# ---------------------------------------------------------------- the marks: arrows on their paths, motes in the cylinder

HOT, WARM, COOL, AIR = (0.95, 0.115, 0.010), (0.95, 0.24, 0.035), (0.20, 0.42, 0.72), (0.58, 0.72, 0.84)
_t = G.TURBINE
_c = G.COMPRESSOR


def _turbo(points):
    return ("turbo", G.curve(points, 14))


PATHS = {
    # exhaust: out of the scroll's sawn face (never from deep behind it, where the first arrows seemed to come out of the wastegate), in
    # between the blades (hidden there), out along the shaft
    "scroll top": _turbo([(_t["xm"] - 5, 8, _t["rv"] + 5), (_t["xm"] - 4, 2, _t["rv"] - 1), (_t["xm"] - 1, -3, 39), (_t["xm"], -4, 30), (_t["xm"], -5, 22)]),
    "scroll low": _turbo([(_t["xm"] - 4, 8, -50), (_t["xm"] - 3, 2, -45), (_t["xm"] - 1, -3, -37), (_t["xm"], -4, -29), (_t["xm"], -5, -22)]),
    "tail": _turbo([(60, -4, 9), (76, -4, 9.5), (112, -4, 12)]),
    "tail low": _turbo([(60, -4, -9), (76, -4, -9.5), (112, -4, -12)]),
    "bypass": _turbo([(_t["xm"] + 3, 8, _t["rv"] + 4), (_t["xm"] + 7, 2, _t["rv"] + 2), (47, -2, _t["rv"]), (62, -5, 41), (84, -6, 38), (112, -6, 40)]),
    # air: in along the shaft, out through the narrow gap into the other scroll and off down its pipe
    "breath": _turbo([(-122, -6, 5), (-96, -5, 4), (-64, -4, 3)]),
    "breath low": _turbo([(-122, -6, -9), (-96, -5, -8), (-64, -4, -6)]),
    "breath top": _turbo([(-120, -7, 16), (-96, -6, 13), (-64, -4, 11)]),
    "packed top": _turbo([(-_c["xm"], -3, 26), (-_c["xm"], -3, 38), (-_c["xm"] - 1, 0, 49), (-_c["xm"] - 1, 6, 53), (-_c["xm"], 12, 54)]),
    "packed low": _turbo([(-_c["xm"], -3, -26), (-_c["xm"], -3, -37), (-_c["xm"] - 1, 0, -46), (-_c["xm"] - 1, 6, -50), (-_c["xm"], 12, -51)]),
    # coolant: along the sawn face where the jacket is open, then round behind the oil's way in (above) and way out (below)
    # (straight runs in the face from wall to wall, a short turn, and straight back: review 2 saw a long slow turn break every arrow up)
    "jacket": ("turbo", G.arc_path([(17.1, -0.5, 17), (3.4, -0.5, 17), (3.4, 11.5, 17), (-10.8, 11.5, 17), (-10.8, -0.5, 20.2), (-10.8, -0.5, 12.4)], 1.5, 8)),
    "jacket low": ("turbo", G.arc_path([(-10, -0.5, -12.4), (-10, -0.5, -20.2), (-10, 12.6, -16), (14, 12.6, -16), (14, -0.5, -20.2), (14, -0.5, -12.4)], 1.5, 8)),
    # the compressor's own pressure, up the sawn-open hose and down into the can
    "pressure": ("turbo", G.hose_path()[1:] - (0, 0.4, 0)),
    "glare": _turbo([(78, -2, 8), (56, -2, 8), (28, -2, 8)]), "glare low": _turbo([(78, -2, -10), (56, -2, -10), (28, -2, -10)]), "glare top": _turbo([(78, 0, 23), (56, 0, 23), (28, 0, 23)]),
    "intake": ("engine", np.concatenate([[(-262, 0, G.HEAD_Z + 52.6), (-240, 0, G.HEAD_Z + 52.6)], G.RUNNER[::-1], G.PORTS[-1][::-1][1:-1]]) + (0, -1.0, 0)),
    "exhaust": ("engine", np.concatenate([G.PORTS[1][1:], G.arc_path([(62, 0, G.HEAD_Z + 36.7), (118, 0, G.HEAD_Z + 52), (240, 0, G.HEAD_Z + 52)], 50.0, 8)[1:]]) + (0, -1.0, 0)),
    "in pipe": ("cooler", G.curve([(-(G.CORE["x"] + 104), 23, 332), (-(G.CORE["x"] + 97), 23, 290), (-(G.CORE["x"] + 91), 23, 252)], 14)),
    "out pipe": ("cooler", G.arc_path([(G.CORE["x"] + 12, 21.5, G._tz(8)), (G.CORE["x"] + 66.0, 21.5, G._tz(8)), (G.CORE["x"] + 95.5, 21.5, G._tz(8) + 80.0)], 30.0, 10)),
}
for _i in G.OPEN_TUBES:
    PATHS[f"tube {_i}"] = ("cooler", np.array([(x, 27.0, G._tz(_i)) for x in np.linspace(-G.CORE["x"] + 1, G.CORE["x"] - 1, 30)]))


@functools.lru_cache(maxsize=None)
def _length(name):
    P = PATHS[name][1]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return P, s


def along(name, q):
    """(point, direction) at a share q of a path (mm in its station)."""
    P, s = _length(name)
    d = np.clip(q, 0, 1) * s[-1]
    p = np.array([np.interp(d, s, P[:, i]) for i in range(3)])
    e = 0.02 * s[-1]
    b = np.array([np.interp(min(s[-1], d + e), s, P[:, i]) for i in range(3)])
    a = np.array([np.interp(max(0, d - e), s, P[:, i]) for i in range(3)])
    return p, (b - a) / max(np.linalg.norm(b - a), 1e-9)


ARROWS = 44
FADE = {"jacket": 2.4, "jacket low": 2.4}  # mm over which an arrow grows and shrinks at its path's ends (the others: 9)
CRUMB = {"jacket": 0.35, "jacket low": 0.35}  # the least share of its size an arrow is drawn at (the others: 0.12): smaller, in a pocket as small, it is a speck
PHASE = {"jacket low": 2.7}  # mm its arrows run ahead: while one pocket's arrow turns away the others show theirs whole


TURN_AWAY = {"jacket": (14.0, 34.0), "jacket low": (14.0, 34.0)}  # degrees an arrow's flat side has turned from the lens: whole, and gone. (Review
# 2 asked for "gone by about 50"; at 38 the nose of a coolant arrow is already 1.8 mm under the water's face, and what is left of it is a sliver)
END_ON = (62.0, 76.0)  # the same for the open paths, where nothing cuts an arrow: only one that flies at the lens or away from it goes
SINK = {"jacket": (-0.48, 0.05), "jacket low": (-0.48, 0.05)}  # mm behind the sawn face: whole, and gone (behind it the water hides them)


def turned(d, view) -> float:
    """How far an arrow's flat side is turned away from the lens, in degrees (it flies along d; view: from it to the eye)."""
    return math.degrees(math.asin(min(1.0, abs(float(np.dot(d, view))) / max(np.linalg.norm(d) * np.linalg.norm(view), 1e-12))))


def whole(path, angle, y) -> float:
    """The size an arrow is drawn at, 0..1, by how far it has turned from the lens and how deep it has gone."""
    a, b = TURN_AWAY.get(path, END_ON)
    near, far = SINK.get(path, (1e6, 2e6))
    return min(ease((b - angle) / (b - a)), ease((far - y) / (far - near)))


def arrows(st) -> list:
    """[(4 x 4 matrix, colour)] of the arrows in the air: each flow is (path, spacing in mm, size, speed in mm a frame, first and last
    colour, how far it has come: 0..1)."""
    out = []
    eye = np.asarray(st["cam"]["loc"], float)
    k = G.MM * G.SCALE
    for path, gap, size, speed, c0, c1, reach in st["flows"]:
        station, _ = PATHS[path]
        total = _length(path)[1][-1]
        n = max(1, int(total / gap))
        for i in range(n):
            q = ((i * gap + speed * (st["clock"] + st["ahead"]) + PHASE.get(path, 0.0)) % (n * gap)) / (n * gap)
            if q > reach:
                continue
            p, d = along(path, q)
            w = (np.asarray(G.STATIONS[station]) + p) * k
            view = eye - w
            up = np.cross(d, view)
            if np.linalg.norm(up) < 1e-6:
                continue
            up /= np.linalg.norm(up)
            face = np.cross(up, d)  # toward the lens
            s = size * k / 1.0 * ease(min(q, 1 - q, max(reach - q, 0) + (1e9 if reach >= 1 else 0)) * total / FADE.get(path, 9.0)) * whole(path, turned(d, view), p[1])
            if s < CRUMB.get(path, 0.12) * size * k:
                continue
            m = np.eye(4)
            m[:3, :3] = np.stack([d, -face, up], 1) * s
            m[:3, 3] = w
            out.append((m, tuple(a + (b - a) * q for a, b in zip(c0, c1))))
    return out[:ARROWS]


def drawn_rate(flow) -> float:
    """How much gas a flow's arrows stand for, by eye: their area times how many pass in a frame (an arrow's own length is 16 mm at size 1)."""
    path, gap, size, speed = flow[0], *flow[1:4]
    n = max(1, int(_length(path)[1][-1] / gap))
    return size ** 2 * speed * n / _length(path)[1][-1]


def bypass_share(flows) -> float | None:
    """The share of the exhaust in the top of the scroll that goes round the wheel (None: neither way is drawn)."""
    by = {f[0]: drawn_rate(f) for f in flows}
    a, b = by.get("bypass", 0.0), by.get("scroll top", 0.0)
    return a / (a + b) if a + b else None


JACKET = dict(x=(-14.0, 18.0), r=(11.5, 22.5), face=-3.2)  # the water's own bounds (turbo_geom.coolant), and how far a mark may tip out of its sawn face where it dives or comes up


def in_jacket(P, margin=0.0) -> np.ndarray:
    """Which points (mm, the turbo's frame) are in the water, `margin` mm from every wall. What lies on the sawn face counts as in it: the
    two oil ways are iron there however near the lens a mark floats."""
    P = np.asarray(P, float).reshape(-1, 3)
    x, y, z = P[:, 0], np.maximum(P[:, 1], 0.0), P[:, 2]
    r = np.hypot(y, z)
    ok = (P[:, 1] >= JACKET["face"]) & (x >= JACKET["x"][0] + margin) & (x <= JACKET["x"][1] - margin) & (r >= JACKET["r"][0] + margin) & (r <= JACKET["r"][1] - margin)
    for lo, hi in (G.BOSS, G.SUMP):
        ok &= ~((x > lo[0] - margin) & (x < hi[0] + margin) & (y < hi[1] + margin) & (z > lo[2] - margin) & (z < hi[2] + margin))
    return ok


def jacket_arrows(st) -> list:
    """[(nose, tail and barbs in mm in the turbo's frame, degrees its flat side is turned from the lens, its size)] of the coolant's arrows."""
    out, k = [], G.MM * G.SCALE
    corners = np.array([(8.0, 0, 0), (-8.0, 0, 1.7), (-8.0, 0, -1.7), (0.5, 0, 4.6), (0.5, 0, -4.6)])
    for m, _ in arrows(dict(st, flows=[f for f in st["flows"] if f[0].startswith("jacket")])):
        out.append(((corners @ m[:3, :3].T + m[:3, 3]) / k - G.STATIONS["turbo"], turned(m[:3, 0], np.subtract(st["cam"]["loc"], m[:3, 3])), float(np.linalg.norm(m[:3, 0])) / k))
    return out


def jacket_marks(st) -> np.ndarray:
    """The nose, the tail and the two barbs of every coolant arrow drawn (mm, the turbo's frame)."""
    out = [P for P, _, _ in jacket_arrows(st)]
    return np.concatenate(out) if out else np.zeros((0, 3))


MOTES, MIST, TANK = 1500, 2200, 4400


@functools.lru_cache(maxsize=None)
def _seeds():
    g = np.random.default_rng(76)
    r = 40.0 * np.sqrt(g.random(MOTES))
    a = g.random(MOTES) * math.pi
    return r * np.cos(a), np.maximum(r * np.sin(a), 0.5) - 3.0, g.random(MOTES), g.random((MOTES, 3)), g.random(MOTES)


MOTE_R, MIST_R = (0.17, 0.26), (0.09, 0.15)  # mm: the least radius and its spread (review 1: 0.40 + 0.55 and 0.30 + 0.45 were beads)
TANK_R = (0.17, 0.26)  # the opened tank's air is a mist too (review 2: 1,100 grains of 0.55 + 0.45 were beads)
TANK_COOL, TANK_HOT = (0.235, 0.335, 0.425), (0.66, 0.415, 0.365)  # and a muted one, deep enough to show its level against bright aluminium
EMBER_TALL = 1.6  # embers are drawn out upward by this


def _grains(st) -> np.ndarray:
    """Where the cylinder's MOTES grains hang on this frame, mm in the engine's frame."""
    x, y, z, j, _ = _seeds()
    top, low = G.HEAD_Z - 14.0, crown_at(st) + 3.0  # (clear of the piston's rim, however the blow throws it)
    h = max(top - low, 1.0)
    f = st["clock"] / FPS
    shake = 1.0 + 3.0 * st["knock"]
    P = np.stack([x, y, low + h * z], 1) + shake * np.stack([np.sin(2 * math.pi * (1.1 * f + j[:, k]) * (1 + j[:, k])) for k in range(3)], 1) * (1.4, 0.5, 1.4)
    P[:, 2] = np.clip(low + np.abs(P[:, 2] - low), low, top + 8.0)  # (thrown back off the crown: stopped at it, they stood on it in a row)
    P[:, :2] *= np.minimum(1.0, 41.5 / np.maximum(np.hypot(P[:, 0], P[:, 1]), 1e-9))[:, None]  # (inside the liner, however hard it shakes)
    return P


def motes(st) -> tuple[np.ndarray, np.ndarray]:
    """(centres in the world, radii) of what fills the cylinder: st['air'] of the MOTES of air, or st['fire'] embers."""
    n = np.arange(MOTES) / MOTES
    R = (MOTE_R[0] + MOTE_R[1] * _seeds()[4]) * np.clip((max(st["air"], st["fire"]) - n) / 0.02, 0, 1)  # (the last few shrink away or grow in: none pops)
    return (_grains(st) + np.asarray(G.STATIONS["engine"])) * G.MM * G.SCALE, R * G.MM * G.SCALE


def flare(st) -> np.ndarray:
    """How far each grain has flared up, 0..1: the knock's front lights the embers it runs through, and they die down behind it. (Up to
    review 3 it put them out: a dark lane, and the front had to be read off its own thin line.)"""
    if st["shock"] < 0:
        return np.zeros(MOTES)
    P = _grains(st)
    return np.interp(shock_behind(st, P[:, 0], P[:, 2]), *FLARE) * shock_left(st["shock"])


def ember_colour(st) -> tuple:
    """The embers' colour: HOT in a burn, dimmer once it knocks, so that the front stands out. It follows the knock over its 3 or 4 frames (review 3: it jumped in one)."""
    k = min(max(st["knock"], 0.0), 1.0)
    return tuple(a + (b - a) * k for a, b in zip(HOT, EMBER_KNOCK))


def spray(st) -> tuple[np.ndarray, np.ndarray]:
    """The water and alcohol: a fine mist from the nozzle down the runner."""
    g = np.random.default_rng(9)
    n = MIST
    q = (g.random(n) + 0.055 * st["frame"] * (0.7 + 0.6 * g.random(n))) % 1.0
    q = q * st["mist"]
    tip = np.array([-145.6, 1.0, G.HEAD_Z + 58.0])
    d = np.array([0.93, 0.0, -0.36])
    a, r = g.random(n) * 2 * math.pi, g.random(n) ** 0.8
    P = tip + q[:, None] * 62.0 * d + np.stack([np.zeros(n), np.abs(np.sin(a)) * r, np.cos(a) * r], 1) * (0.5 + 10.0 * q)[:, None]
    P[:, 2] += 9.5 * q ** 2 * 1.4
    R = np.where(np.arange(n) / n < min(1.0, 3 * st["mist"]), MIST_R[0] + MIST_R[1] * g.random(n), 0.0) if st["mist"] > 0 else np.zeros(n)
    return (P + np.asarray(G.STATIONS["engine"])) * G.MM * G.SCALE, R * G.MM * G.SCALE


@functools.lru_cache(maxsize=None)
def _tank_seeds():
    g = np.random.default_rng(80)
    return g.random((TANK, 3)), g.random((TANK, 3)), g.random(TANK)


def tank(st) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(centres in the world, radii of the cooled motes, radii of those still hot) in the opened tank: it is full of air all along, and the
    cooled share st['tank'] of it stands as a level from the floor up."""
    q, j, size = _tank_seeds()
    f = st["clock"] / FPS
    P = G.tank_air(np.clip(q + 0.016 * np.sin(2 * math.pi * (0.6 * f * (0.6 + j) + j)), 0.0, 1.0))
    R = (TANK_R[0] + TANK_R[1] * size) * (1.0 if st["tank"] > 0 else 0.0)
    cool = q[:, 2] < st["tank"]
    return (P + np.asarray(G.STATIONS["cooler"])) * G.MM * G.SCALE, np.where(cool, R, 0.0) * G.MM * G.SCALE, np.where(cool, 0.0, R) * G.MM * G.SCALE


SHOCK_FROM, SHOCK_R = (36.0, 3.0, G.HEAD_Z - 9.0), (6.0, 92.0)  # mm: the corner where the last of the charge goes off by itself; the front's radius there and across. It stands 3 mm behind the sawn face: in front of it, its light lay on the barrel's edge


# The front is a sheet of flame seen from its side, in millimetres however far it has run: how bright it is at so many mm behind its leading edge.
# (Review 2: a band half its radius wide was an orange pillar. Review 3: 5 % of its radius, 0.9 to 3.1 mm, with teeth 1.7 times as big, was a wire loop and then lightning.)
SHOCK_BACK, SHOCK_K = (0.0, 2.0, 4.5, 8.0, 13.0, 20.0, 28.0, 38.0), (0.0, 1.0, 0.94, 0.77, 0.48, 0.28, 0.12, 0.0)
SHOCK_ROWS = (0.0, 0.5, 1.0, 1.5, 2.0, 2.6, 3.4, 4.5, 5.8, 7.2, 8.5, 10.0, 12.0, 14.5, 17.0, 20.0, 24.0, 29.0, 35.0, 42.0, 52.0)  # the mesh's own rows, mm back along its rays
SHOCK_EMIT = 0.85
SHOCK_COVER = (0.8, 0.75)  # it hides what is behind it in full from this brightness on, and then this much of it
SHOCK_CORE, SHOCK_GROWN = 0.64, (20.0, 38.0)  # how bright the middle of the small new flame is, and the radii (mm) between which it burns out: a pocket of fire, no ring
SHOCK_YOUNG = 0.35  # and how much softer its edge is
SHOCK_LICK = 0.25  # how much of its glow the darkest places behind its edge lack
SHOCK_CLEAR, SHOCK_SOFT = 3.0, 1.5  # mm over the crown where the front's light ends, over the piston's rim too; and the mm over which it does
SHOCK_IN = 0.25  # the share of its way over which it comes up: the small round start is never seen as an outline
FLARE = (-2.5, 0.0, 7.0, 20.0), (0.0, 1.0, 1.0, 0.0)  # embers: how far they flare at so many mm behind the front's edge
HEAT = {"ember": 1.35, "flare": 1.7}  # how strongly an ember glows, and one that has flared up
EMBER_KNOCK, EMBER_FLARE = (0.50, 0.060, 0.006), (1.0, 0.21, 0.020)  # embers once it knocks, and those the front is running through


@functools.lru_cache(maxsize=None)
def _edge_waves():
    g = np.random.default_rng(77)
    return 0.010 * g.normal(size=22), np.arange(3, 25), g.uniform(0, 2 * math.pi, 22)


def shock_edge(q) -> np.ndarray:
    """The leading edge's distance from the corner at angles q, as a share of the front's radius: a flame's slow billows, no teeth and no circle."""
    q = np.asarray(q, float)
    return 1.0 + sum(a * (3.0 / f) ** 0.8 * np.sin(f * q + p) for a, f, p in zip(*_edge_waves()))


def shock_behind(st, x, z) -> np.ndarray:
    """How many mm points of the engine's frame lie behind the front's leading edge on this frame (under 0: it has not come yet)."""
    flat = shock_flat(st)
    dx, dz = np.asarray(x, float) - SHOCK_FROM[0], (np.asarray(z, float) - SHOCK_FROM[2]) / flat
    rho = np.maximum(np.hypot(dx, dz), 1e-6)
    edge = shock_radius(st) * shock_edge(np.arctan2(dz, dx))
    steep = np.hypot(dx / rho, dz / rho / flat)  # (across the squashed bow a mm is more than a mm of its radius; at its middle there is no across)
    return (edge - rho) / steep ** np.clip(2.0 * rho / edge, 0.0, 1.0)


def shock_glow(st, x, z) -> np.ndarray:
    """The front's brightness, 0..1, at points of the engine's frame: SHOCK_K by the millimetre, uneven behind its edge as a flame is."""
    d = shock_behind(st, x, z)
    lick = 0.5 + 0.5 * np.sin(0.42 * x + 1.4 * np.sin(0.55 * z)) * np.sin(0.95 * z + 1.2 * np.sin(0.35 * x))
    young = 1.0 - ease((shock_radius(st) - SHOCK_GROWN[0]) / (SHOCK_GROWN[1] - SHOCK_GROWN[0]))
    k = np.maximum(np.interp(d * (1.0 - SHOCK_YOUNG * young), SHOCK_BACK, SHOCK_K), SHOCK_CORE * young * (d > 2 * SHOCK_BACK[1]))
    return k * (1.0 - SHOCK_LICK * lick * np.clip((d - 4.0) / 6.0, 0.0, 1.0))


def shock_sheet(st, n=240) -> tuple[np.ndarray, np.ndarray]:
    """(points n x rows x 3 in the engine's mm, brightness n x rows) of the knock's front on this frame: what the renderer draws and the gate measures."""
    q = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rho = np.maximum((shock_radius(st) * shock_edge(q))[:, None] - np.asarray(SHOCK_ROWS)[None], 0.02)
    x, z = SHOCK_FROM[0] + rho * np.cos(q)[:, None], SHOCK_FROM[2] + shock_flat(st) * rho * np.sin(q)[:, None]
    return np.stack([x, np.full_like(x, SHOCK_FROM[1]), z], -1), shock_glow(st, x, z)


def shock_fade(p) -> float:
    """How much of the front is left when it has crossed a share p of the chamber: all in its corner, nothing at the far wall."""
    return max(0.0, 1.0 - max(p, 0.0)) ** 0.35


def shock_intro(p) -> float:
    """How far the front has come up when it has crossed a share p of the chamber."""
    return ease(p / SHOCK_IN)


def shock_left(p) -> float:
    """What the front shines with at p: come up, and not yet died away."""
    return shock_intro(p) * shock_fade(p)


def shock_room(st) -> tuple:
    """(x from, x to, z from, z to) in the engine's mm: where the front may shine, between the piston as it stands on this frame and the head,
    inside the bore. The shader reads it (shock_colour) and so does the gate (shock_light)."""
    return -G.BORE_R, G.BORE_R, crown_at(st) + SHOCK_CLEAR, G.HEAD_Z


def shock_colour(st) -> tuple:
    """What turbo_set.front reads off the object: the room's floor (the world's metres) and how much of the front shines."""
    return (G.STATIONS["engine"][2] + shock_room(st)[2]) * G.MM * G.SCALE, shock_left(st["shock"]), 0.0


def shock_light(st, sheet=None) -> tuple[np.ndarray, np.ndarray]:
    """(points, light) of the front as turbo_set.front draws it: its brightness times how much it covers, cut to its room."""
    P, k = sheet or shock_sheet(st)
    x0, x1, z0, z1 = shock_room(st)
    room = ((P[..., 0] > x0) & (P[..., 0] < x1) & (P[..., 2] < z1)) * np.clip((P[..., 2] - z0) / SHOCK_SOFT, 0.0, 1.0)
    return P, SHOCK_EMIT * k * np.clip(k / SHOCK_COVER[0], 0.0, 1.0) * SHOCK_COVER[1] * shock_left(st["shock"]) * room


def shock_lit(st) -> np.ndarray:
    """The points of the knock's front that shine on this frame (mm, the engine's frame)."""
    if st["shock"] < 0:
        return np.zeros((0, 3))
    P, light = shock_light(st)
    return P[light > 0.002]


def shock_shape(st, sheet=None) -> dict | None:
    """The front measured off its own drawn points and light, in mm: `width`, how wide the part of it is that shines at least half as bright as its
    brightest (the median and the least along its edge); `wobble`, how far that edge strays from a smooth bow, from its furthest forward to its
    furthest back; `peak`, its brightest light; `hollow`, how dark its inside is beside its edge (1: an outline). None: nothing of its edge is in the room."""
    sheet = sheet or shock_sheet(st)
    P, light = shock_light(st, sheet)
    peak = float(light.max())
    if peak <= 0:
        return None
    P, (x0, x1, z0, z1) = P[..., [0, 2]], shock_room(st)
    # the brightness along each ray without the room's cut, so that a ray that runs out through the head is not taken for a narrow front
    k = sheet[1]
    glow = k * np.clip(k / SHOCK_COVER[0], 0.0, 1.0)
    half, rays = 0.5 * glow.max(), []
    for p, g in zip(P, glow):
        on = np.nonzero(g >= half)[0]
        if not len(on):
            continue
        i, j = on[0], on[-1]
        cut = lambda a, b: p[a] + (p[b] - p[a]) * (half - g[a]) / (g[b] - g[a])  # noqa: E731
        rays.append((cut(i - 1, i) if i else p[0], cut(j + 1, j) if j + 1 < len(p) else p[-1]))
    if not rays:
        return None
    lead, back = (np.array(v) for v in zip(*rays))
    seen = (lead[:, 0] > x0) & (lead[:, 0] < x1) & (lead[:, 1] > z0 + SHOCK_SOFT) & (lead[:, 1] < z1)
    if seen.sum() < 5:
        return None
    width = np.sqrt(((lead[seen][:, None] - back[None]) ** 2).sum(-1)).min(1)
    d = (lead[seen] - (SHOCK_FROM[0], SHOCK_FROM[2])) / (1.0, shock_flat(st))
    rho = np.hypot(*d.T)
    off = (rho - rho.mean()) / np.hypot(d[:, 0] / rho, d[:, 1] / rho / shock_flat(st))
    return dict(width=float(np.median(width)), least=float(width.min()), wobble=float(np.ptp(off)), peak=peak, hollow=float(1.0 - np.median(glow[:, -1]) / glow.max()))


def shock_flat(st) -> float:
    """The front's height for its width: a bow from the head to the piston however deep the chamber stands on this frame, and no upright band."""
    r = shock_radius(st)
    return max(0.021 * (G.HEAD_Z - crown_at(st)), min(r, 10.0) / r)  # (small, it is a round pocket and no flat slit)


def shock_radius(st) -> float:
    """How far the front has run from its corner, mm (sideways)."""
    return SHOCK_R[0] + (SHOCK_R[1] - SHOCK_R[0]) * st["shock"]


# ---------------------------------------------------------------- groups: what a shot is about

ALL = lambda V: np.ones(len(V), bool)  # noqa: E731
_front = lambda V: V[:, 1] < 3.0  # noqa: E731  (the sawn faces: they carry the whole outline)
GROUPS = {
    "compressor wheel": [("Compressor wheel", ALL)], "turbine wheel": [("Turbine wheel", lambda V: V[:, 0] > 24.0)],
    "both wheels": [("Compressor wheel", ALL), ("Turbine wheel", ALL)],
    "shaft end": [("Slice shaft", lambda V: V[:, 1] < 1.0)], "crank": [("Crank", lambda V: V[:, 1] < 26.0)],
    "piston": [("Piston", lambda V: V[:, 1] < 20.0), ("Piston damaged", lambda V: V[:, 1] < 20.0)], "cylinder": [("Barrel", lambda V: (V[:, 1] < 30) & (np.abs(V[:, 0]) < 54))],
    "intake valve": [("Intake valve", ALL)], "exhaust valve": [("Exhaust valve", ALL)], "runner": [("Runner", ALL)], "exhaust stub": [("Exhaust stub", ALL)],
    "outer film": [("Slice outer film", lambda V: V[:, 1] < 1.0)], "inner film": [("Slice inner film", lambda V: V[:, 1] < 1.0), ("Coke inner", ALL)],
    "journal bearing": [("Slice bearing", lambda V: V[:, 1] < 1.0)], "oil films": [("Oil films", lambda V: (V[:, 1] < 0.6) & (np.abs(V[:, 2]) < 8.0))],
    "coolant": [("Coolant", lambda V: V[:, 1] < 0.6)], "heat shield": [("Heat shield", ALL)],
    "actuator": [("Actuator", ALL)], "gauge": [("Gauge", lambda V: V[:, 2] > 66.0)], "coin": [("Coin", ALL)], "flap": [("Wastegate", lambda V: V[:, 2] < 6.0)], "wastegate": [("Wastegate", ALL)],
    "gauge and wastegate": [("Gauge", ALL), ("Wastegate", ALL)],
    "nozzle": [("Nozzle", ALL)], "compressor": [("Compressor housing", lambda V: (V[:, 1] < 30) & (V[:, 0] > -72))],
    "scroll": [("Compressor housing", lambda V: (V[:, 1] < 12) & (V[:, 2] > 30) & (V[:, 2] < 69))],
    "turbine": [("Turbine housing", lambda V: V[:, 1] < 12)],
    "turbocharger": [("Compressor housing", _front), ("Turbine housing", _front), ("Centre housing", _front)],
    "hot tank": [("Hot tank", lambda V: V[:, 0] > -140)], "cool tank": [("Cool tank", lambda V: V[:, 0] < 140)],
    "fins": [("Cooler fins", ALL)], "open tubes": [("Cooler fins", lambda V: (V[:, 2] > 150) & (V[:, 2] < 190) & (np.abs(V[:, 0]) < 56) & (V[:, 1] < 30))],
    "intercooler": [("Cooler fins", ALL), ("Hot tank", lambda V: V[:, 0] > -140), ("Cool tank", lambda V: V[:, 0] < 140)],
}


def inside(V, keep):
    """The points (metres, in the part's own frame) that a group takes: its rule reads millimetres."""
    return V[keep(V / (G.MM * G.SCALE))]


def group(st, name):
    return GROUPS[name]


@functools.lru_cache(maxsize=None)
def _own(name):
    return [(obj, inside(G.verts(obj), keep)) for obj, keep in GROUPS[name]]


def group_points(st, name, P=None) -> np.ndarray:
    P = P or pose(st)
    return np.concatenate([V @ P[o][:3, :3].T + P[o][:3, 3] for o, V in _own(name) if o in P])


# subject: (object, its axis in its own frame, the middle of its face and a point on its rim to follow, mm)
TURNS = {
    "compressor wheel": ("Compressor wheel", (1, 0, 0), (-38.0, 0, 0), (-28.0, 0.0, 25.4)),
    "turbine wheel": ("Turbine wheel", (1, 0, 0), (38.0, 0, 0), (34.0, 0.0, 22.8)),
    "shaft end": ("Slice shaft", (0, 1, 0), (0, -2.2, 0), (0, -4.0, 6.6)),
    "crank": ("Crank", (0, 1, 0), (0, 11.0, 0), (0, 11.0, 66.0)),
}


def true_rate(a, b, name, fps):
    """The turn the pose is asked for, in degrees a second about the part's own axis."""
    key = {"compressor wheel": "spin", "turbine wheel": "spin", "shaft end": "shaft", "crank": "crank"}[name]
    return (b[key] - a[key]) * fps


# ---------------------------------------------------------------- what sits on what

ANCHORS = ("bench",)
JOINTS = [dict(a=a, b=b) for a, b in [
    ("stand", "bench"), ("centre_housing", "stand"), ("turbine_housing", "centre_housing"), ("compressor_housing", "centre_housing"), ("heat_shield", "centre_housing"),
    ("coolant", "centre_housing"), ("oil", "centre_housing"), ("journal_bearing", "oil"), ("turbine_wheel", "oil"), ("compressor_wheel", "turbine_wheel"), ("oil_pipe", "centre_housing"),
    ("wastegate", "turbine_housing"), ("actuator_rod", "wastegate"), ("actuator_rod", "actuator"), ("actuator", "bracket"), ("bracket", "centre_housing"), ("hose", "actuator"), ("hose", "compressor_housing"),
    ("slice_housing", "bench"), ("slice_oil", "slice_housing"), ("slice_bearing", "slice_oil"), ("slice_shaft", "slice_oil"), ("coke", "slice_oil"),
    ("crankcase", "bench"), ("barrel", "crankcase"), ("head", "barrel"), ("intake_valve", "head"), ("exhaust_valve", "head"), ("piston", "barrel"), ("rod", "piston"), ("crank", "rod"), ("crank", "crankcase"),
    ("runner", "head"), ("exhaust_stub", "head"), ("nozzle", "runner"),
    ("hot_tank", "bench"), ("cool_tank", "bench"), ("cooler_tubes", "hot_tank"), ("cooler_tubes", "cool_tank"), ("cooler_fins", "cooler_tubes"), ("gauge", "compressor_housing"), ("coin_stand", "bench"), ("coin", "coin_stand")]]
# pairs whose surfaces may cross: a liquid in its passage, a pin in its hole, a press fit, a bolted flange, a pipe let into a wall
SEATS = {frozenset(p) for p in [
    ("compressor_wheel", "turbine_wheel"), ("oil", "centre_housing"), ("oil", "journal_bearing"), ("oil", "stand"), ("coolant", "centre_housing"), ("wastegate", "turbine_housing"), ("actuator_rod", "bracket"),
    ("actuator_rod", "actuator"), ("bracket", "centre_housing"), ("slice_oil", "slice_housing"), ("slice_oil", "coke"), ("coke", "slice_housing"), ("coke", "slice_bearing"), ("intake_valve", "head"), ("exhaust_valve", "head"),
    ("runner", "head"), ("exhaust_stub", "head"), ("nozzle", "runner"), ("piston", "rod"), ("gauge", "compressor_housing"), ("coin", "coin_stand")]}


def joints(st) -> list:
    return JOINTS
