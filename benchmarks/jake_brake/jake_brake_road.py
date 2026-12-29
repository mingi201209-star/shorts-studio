"""EP.81. The mountain grade: a 40-ton tractor with a box trailer rolling down it, the lens of the first and the last shot, and where the
x-ray panel with the engine stands over the hood.

The tractor and the wheels are EP.74's (benchmarks/tanker_baffles/tanker_geom), its highway's materials too; the trailer, the slope, the firs
and the ridges are this film's. Everything here is in metres: x to the truck's right, y forward, z up from the road. The upper half needs no
Blender (the timeline and the tests read it); the scenery's builder is at the end."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.tanker_baffles import tanker_geom as T

from . import jake_brake_geom as G
from . import jake_brake_mesh as M

GRADE = math.radians(3.6)  # the slope drawn: about 6 in 100 (a drawn slope, no measured road's)
ROAD_STEP = 0.112  # metres a frame the truck rolls: a wheel's holes stay well under half their spacing
TYRE_R = T.TYRE_R
HOLE_PITCH = 36.0  # degrees from one hole of a wheel's disc to the next
FOLLOW = 0.90  # the share of the truck's way the lens goes along with it (at 0.55 the truck's nose had left the picture by the middle of the first shot)
TILT = M.rot("x", -GRADE)

# ---------------------------------------------------------------- the trailer

TRAILER = (-0.10, -15.30)  # its front wall and its rear (y)
WIDE, LOW, HIGH = 1.295, 1.235, 4.11  # half its width, its floor, its roof
TRAILER_YS = (-12.40, -13.65)
SKIRT = (-4.10, -11.15)


def _box(lo, hi, c=0.0):
    return M.box(lo, hi, c)


def trailer_shell():
    """Walls, roof and rear frame: smooth sheets with a rounded edge at the front."""
    f, r = TRAILER
    ring = M.rounded([(-WIDE, r), (WIDE, r), (WIDE, f), (-WIDE, f)], 0.09, 5)
    return M.prism(ring, LOW + 0.13, HIGH - 0.075, axis="z")


def trailer_rails():
    """The rails along its floor and roof, the corner posts, and the upright posts its sheets are riveted to."""
    f, r = TRAILER
    ring = M.rounded([(-WIDE - 0.012, r - 0.01), (WIDE + 0.012, r - 0.01), (WIDE + 0.012, f + 0.012), (-WIDE - 0.012, f + 0.012)], 0.095, 5)
    out = [M.prism(ring, LOW, LOW + 0.13, c=0.006, axis="z"), M.prism(ring, HIGH - 0.075, HIGH, c=0.012, axis="z")]
    for s in (-1, 1):
        for y in np.arange(f - 0.62, r + 0.2, -0.61):
            out.append(_box((s * WIDE, y - 0.032, LOW + 0.13), (s * (WIDE + 0.011), y + 0.032, HIGH - 0.075)))
        for y in (r + 0.05, f - 0.16):
            out.append(_box((s * WIDE, y - 0.06, LOW + 0.13), (s * (WIDE + 0.013), y + 0.06, HIGH - 0.075)))
    for x in np.arange(-0.98, 1.0, 0.49):
        out.append(_box((x - 0.03, f, LOW + 0.13), (x + 0.03, f + 0.011, HIGH - 0.075)))
    return M.merge(*out)


def trailer_skirts():
    a, b = SKIRT
    return M.merge(*(_box((s * (WIDE - 0.05), b, 0.36), (s * (WIDE - 0.035), a, LOW)) for s in (-1, 1)), *(_box((s * (WIDE - 0.10), y - 0.02, 0.60), (s * (WIDE - 0.05), y + 0.02, LOW)) for s in (-1, 1) for y in np.arange(b + 0.4, a, 1.3)))


def trailer_frame():
    """What carries it: long rails, cross members, the bogie's slider, landing legs, the kingpin's plate."""
    f, r = TRAILER
    out = [_box((-WIDE + 0.03, y - 0.03, LOW - 0.10), (WIDE - 0.03, y + 0.03, LOW)) for y in np.arange(f - 0.5, r, -0.62)]
    out += [_box((s * 0.50 - 0.05, r + 0.5, LOW - 0.30), (s * 0.50 + 0.05, -10.6, LOW - 0.10), 0.006) for s in (-1, 1)]
    for y in TRAILER_YS:
        out += [_box((s * 0.46 - 0.05, y + 0.36, T.AXLE_Z - 0.02), (s * 0.46 + 0.05, y + 0.50, LOW - 0.29)) for s in (-1, 1)]
        out += [M.moved(M.turned([(0.0, T.AXLE_Z + 0.09), (0.12, T.AXLE_Z + 0.12), (0.13, LOW - 0.40), (0.10, LOW - 0.30), (0, LOW - 0.30)], 28), (s * 0.46, y, 0)) for s in (-1, 1)]
        out += [_box((s * 0.46 - 0.05, y - 0.05, T.AXLE_Z - 0.03), (s * 0.46 + 0.05, y + 0.42, T.AXLE_Z + 0.09)) for s in (-1, 1)]
    for s in (-1, 1):  # the landing legs, wound up
        out += [_box((s * 0.72 - 0.065, -3.115, 0.62), (s * 0.72 + 0.065, -2.985, LOW), 0.006), _box((s * 0.72 - 0.05, -3.10, 0.44), (s * 0.72 + 0.05, -3.0, 0.64)), _box((s * 0.72 - 0.13, -3.17, 0.425), (s * 0.72 + 0.13, -2.93, 0.445))]
    out += [_box((-0.72, -3.07, 0.86), (0.72, -3.03, 0.90)), _box((-0.60, -2.0, LOW - 0.016), (0.60, -0.5, LOW + 0.01)), _box((-0.95, r - 0.02, 0.55), (0.95, r + 0.06, 0.65), 0.008)]
    out += [_box((s * 0.62 - 0.03, r, 0.62), (s * 0.62 + 0.03, r + 0.05, LOW)) for s in (-1, 1)]
    return M.merge(*out)


def _tape(red):
    """The reflecting strips along the floor rail: red and white by turns."""
    f, r = TRAILER
    out = []
    for i, y in enumerate(np.arange(f - 0.35, r + 0.3, -0.30)):
        if (i // 1) % 7 < 4 and (i % 2 == 0) == red:
            out += [_box((s * (WIDE + 0.012), y - 0.14, LOW + 0.04), (s * (WIDE + 0.0135), y + 0.14, LOW + 0.09)) for s in (-1, 1)]
    return M.merge(*out)


def axles():
    """Beams, hubs and drums of all five."""
    out = []
    for y in T.DRIVE_YS + TRAILER_YS:
        out.append(T.tube([(-0.62, y, T.AXLE_Z), (0.62, y, T.AXLE_Z)], 0.0635, 20))
        for s in (-1, 1):
            out.append(T.tube([(s * 0.60, y, T.AXLE_Z), (s * (T.INNER_X + 0.125), y, T.AXLE_Z)], 0.044, 16))
            V, F = T.drum()
            out.append((V * (s, 1, 1) + (s * 0.625, y, T.AXLE_Z), F if s > 0 else [f[::-1] for f in F]))
    for y in T.DRIVE_YS:
        out.append(T.turned([(0.0, -0.18), (0.10, -0.17), (0.185, -0.08), (0.20, 0.0), (0.185, 0.08), (0.10, 0.17), (0.0, 0.18)], 32, (0.0, y, T.AXLE_Z), 1))
    y, z = T.STEER_Y, T.AXLE_Z
    out.append(T.tube([(-0.80, y, z), (-0.66, y, z - 0.02), (-0.45, y, z - 0.11), (0.45, y, z - 0.11), (0.66, y, z - 0.02), (0.80, y, z)], 0.050, 16))
    for s in (-1, 1):
        V, F = T.drum()
        out.append((V * (s, 0.93, 0.93) + (s * (T.STEER_X - 0.045), y, z), F if s > 0 else [f[::-1] for f in F]))
        out.append(T.tube([(s * 0.78, y, z), (s * (T.STEER_X + 0.03), y, z)], 0.045, 16))
    return T.merged(*out)


def springs():
    out = []
    for y in T.DRIVE_YS:
        for s in (-1, 1):
            out.append(T.turned([(0.075, T.AXLE_Z + 0.09), (0.085, T.AXLE_Z + 0.16), (0.115, T.AXLE_Z + 0.18), (0.128, T.AXLE_Z + 0.24), (0.120, T.AXLE_Z + 0.30), (0.100, T.AXLE_Z + 0.33), (0.100, 0.93)], 32, (s * 0.46, y, 0)))
    return T.merged(*out)


def twin_stacks():
    V, F = T.exhaust()
    return T.merged((V, F), (V * (-1, 1, 1), [tuple(f)[::-1] for f in F]))


# name: (geometry, material, sharp angle). The tractor's pieces are EP.74's own functions
BODY = {
    "Truck trailer walls": (trailer_shell, "trailer paint", 30), "Truck trailer rails": (trailer_rails, "trailer rail", 30), "Truck trailer skirts": (trailer_skirts, "trailer skirt", 30), "Truck trailer frame": (trailer_frame, "truck frame", 30),
    "Truck tape white": (lambda: _tape(False), "tape white", 30), "Truck tape red": (lambda: _tape(True), "tape red", 30),
    "Truck axles": (axles, "truck cast", 35), "Truck springs": (springs, "flap", 35), "Truck frame": (T.tractor_frame, "truck frame", 30), "Truck fifth wheel": (T.fifth_wheel, "truck cast", 30), "Truck grille bars": (T.grille_bars, "chrome", 40),
    "Truck bumper": (T.bumper, "chrome", 30), "Truck valance": (T.valance, "valance", 30), "Truck lamp bowls": (T.lamp_bowls, "reflector", 60), "Truck lamp bulbs": (T.lamp_bulbs, "bulb", 40), "Truck lamp rims": (T.lamp_rims, "grille", 30),
    "Truck visors": (T.visors, "seat", 35), "Truck mirrors": (T.mirrors, "gasket", 40), "Truck mirror glass": (T.mirror_glass, "mirror", 30), "Truck diesel tanks": (T.side_tanks, "alloy", 30), "Truck cab inside": (T.cab_inside, "trim", 35), "Truck seats": (T.seats, "seat", 35),
    "Truck door handles": (T.door_handles, "chrome", 40), "Truck wipers": (T.wipers, "gasket", 40), "Truck roof markers": (T.roof_lamps, "amber", 40), "Truck steps": (T.steps, "tread", 30), "Truck exhaust": (twin_stacks, "chrome", 40), "Truck cab guard": (T.cab_guard, "fitting", 30),
    "Truck drive fenders": (T.drive_fenders, "tread", 30), "Truck mud flaps": (lambda: T.mud_flaps((TRAILER_YS[1] - 0.60, T.DRIVE_YS[1] - 0.603)), "flap", 30),
}
CAB = (("paint", "paint"), ("glass", "glass"), ("gasket", "gasket"), ("grille", "grille"), ("lamp", "lamp_glass"), ("lampbox", "grille"), ("bezel", "chrome"), ("lines", "lines"), ("trim", "trim"))
WHEELS = {}
for _s, _n in ((-1, "left"), (1, "right")):
    WHEELS[f"steer {_n}"] = (_s * T.STEER_X, T.STEER_Y, _s, False)
    for _i, _y in enumerate(T.DRIVE_YS + TRAILER_YS):
        WHEELS[f"dual {_i + 1} {_n}"] = (_s * T.OUTER_X, _y, _s, True)
PIECES = (("tyre", "rubber"), ("rim", "alloy"), ("nuts", "chrome"))
TRUCK = tuple(BODY) + tuple(f"Truck cab {p}" for p, _ in CAB) + tuple(f"Truck wheel {k} {p}" for k in WHEELS for p, _ in PIECES)


# ---------------------------------------------------------------- places


def base(clock) -> np.ndarray:
    """The truck's own frame in the world, `clock` frames after frame 0 (before it: below 0): down the grade along +y."""
    m = np.eye(4)
    m[:3, :3] = TILT
    m[:3, 3] = TILT @ np.array([0.0, ROAD_STEP * clock, 0.0])
    return m


def outline() -> np.ndarray:
    """Points round the truck (its own metres): what the opening's framing is worked out from."""
    f, r = TRAILER
    P = [(s * (WIDE + 0.013), y, z) for s in (-1, 1) for y in (r, f) for z in (0.36, HIGH)]
    P += [(s * 1.12, y, z) for s in (-1, 1) for y, z in ((5.18, 0.42), (5.10, 1.10), (4.70, 1.75), (2.70, 2.10), (2.0, 2.95), (0.9, 3.05), (4.05, 0.0))]
    P += [(s * 1.27, y, z) for s in (-1, 1) for y in (*TRAILER_YS, *T.DRIVE_YS) for z in (0.0, 1.04)]
    return np.array(P)


AZ, EL, LENS = 47.0, 5.0, 62.0  # the opening's lens: degrees round from straight ahead of the truck toward its left side, degrees up from the road, its focal length
ROLL = 4.0
TRUCK_W, TRUCK_AT = 0.86, (0.505, 1010.0)  # the truck's width as a share of the picture's; the middle of its box (share of the width, pixel row)


def _view(loc, target, lens, roll):
    """(turn matrix whose rows are right, up, back; pixels a radian)."""
    d = np.subtract(target, loc)
    d = d / np.linalg.norm(d)
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    a = math.radians(roll)
    r, u = math.cos(a) * r + math.sin(a) * u, math.cos(a) * u - math.sin(a) * r
    return np.stack([r, u, -d]), 1080 * lens / 36.0


def pixels(cam, P) -> np.ndarray:
    R, k = _view(cam["loc"], cam["target"], cam["lens"], cam.get("roll", 0.0))
    q = (np.asarray(P, float) - np.asarray(cam["loc"], float)) @ R.T
    return np.stack([540 + k * q[:, 0] / -q[:, 2], 960 - k * q[:, 1] / -q[:, 2]], 1)


@functools.lru_cache(maxsize=None)
def camera() -> dict:
    """The opening's camera at frame 0: found so that the truck is as wide, and stands where, TRUCK_W and TRUCK_AT say."""
    a, e = math.radians(AZ), math.radians(EL)
    d = TILT @ np.array([-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    P = outline() @ TILT.T
    mid = (P.min(0) + P.max(0)) / 2
    far, aim = 26.0, mid.copy()
    cam = {}
    for _ in range(60):
        cam = dict(loc=aim + far * d, target=aim, lens=LENS, fstop=0.0, roll=ROLL)
        S = pixels(cam, P)
        lo, hi = S.min(0), S.max(0)
        far *= ((hi[0] - lo[0]) / (1080 * TRUCK_W)) ** 0.9
        R, k = _view(cam["loc"], cam["target"], LENS, ROLL)
        off = ((lo + hi) / 2 - (1080 * TRUCK_AT[0], TRUCK_AT[1])) * far / k
        aim = aim + 0.9 * (off[0] * R[0] - off[1] * R[1])
    return dict(loc=tuple(round(float(v), 6) for v in cam["loc"]), target=tuple(round(float(v), 6) for v in cam["target"]), lens=LENS, fstop=0.0, roll=ROLL)


def follow(clock) -> np.ndarray:
    """How far the lens has gone along the road."""
    return TILT @ np.array([0.0, FOLLOW * ROAD_STEP * clock, 0.0])


PANEL_W, PANEL_AT = 0.86, (540.0, 622.0)  # the x-ray panel's width as a share of the picture's, the pixel its middle is seen at
HOOD = ((-0.42, 3.72), (0.42, 3.72))  # where its two struts stand on the hood (x, y)


@functools.lru_cache(maxsize=None)
def panel() -> np.ndarray:
    """The panel's frame in the truck's own (its millimetres to the truck's metres): square to the lens, over the hood, as deep in the picture as the hood is."""
    cam = camera()
    R, k = _view(cam["loc"], cam["target"], cam["lens"], cam["roll"])
    loc = np.asarray(cam["loc"])
    hood = TILT @ np.array([0.0, HOOD[0][1], 2.0])
    deep = float(-(R @ (hood - loc))[2]) - 0.6
    w, z0, z1 = G.PANEL
    s = 1080 * PANEL_W * deep / k / (2 * (w + 12.0))
    x, y = (PANEL_AT[0] - 540) / k * deep, (960 - PANEL_AT[1]) / k * deep
    m = np.eye(4)
    m[:3, :3] = np.stack([R[0], -R[2], R[1]], 1) * s  # (its x is the picture's right, its y away from the lens, its z the picture's up)
    m[:3, 3] = loc + x * R[0] + y * R[1] - deep * R[2] - m[:3, :3] @ np.array([0.0, 0.0, (z0 + z1) / 2])
    return np.linalg.inv(base(0)) @ m


def struts():
    """Two rods from the panel's lower frame down onto the hood (the truck's own metres)."""
    B = panel()
    out = []
    for (x, y), px in zip(HOOD, (-470.0, -330.0)):
        top = (B @ np.array([px, 30.0, G.PANEL[1] - 8.0, 1.0]))[:3]
        foot = np.array([x, y, float(T.top_skin(abs(x), y)) - 0.002])
        out.append(M.tube([foot, top], 0.022, 12))
        n = (top - foot) / np.linalg.norm(top - foot)
        out.append(M.moved(M.turned([(0, 0.0), (0.075, 0.0), (0.075, 0.014), (0.03, 0.03), (0, 0.03)], 24), foot))
    return M.merge(*out)


# ---------------------------------------------------------------- the scenery (Blender)

RAIL_X = 4.62
PAVED_LEFT = -11.58  # the paving's far edge on the lens's side (EP.74's highway)
SLOPE_X = 6.6  # where the ground falls away beside the road
YS = (-95.0, 60.0)


def ground_z(x, y):
    """Shoulder, then a wooded slope falling into the valley."""
    x = np.asarray(x, float)
    d = np.clip(x - SLOPE_X, 0, None)
    return -0.03 * np.clip(x - 4.35, 0, 2.2) - 0.52 * d + 0.0018 * d ** 2 + 0.5 * np.sin(np.asarray(y, float) * 0.11 + x * 0.05) * np.clip(d / 12, 0, 1)


def near_side_z(x, y):
    """The lens's own side: a level verge with a shallow ditch, and the mountain going up only behind the lens."""
    d = np.clip(PAVED_LEFT - np.asarray(x, float), 0, None)
    return -0.03 * np.clip(d, 0, 1.5) - 0.22 * np.exp(-(((d - 4.2) / 1.9) ** 2)) + 0.05 * np.sin(np.asarray(y, float) * 0.9 + d) * np.clip(d / 3, 0, 1) + 0.35 * np.clip(d - 24.0, 0, None) ** 1.15


def fir(seed, n=9000):
    """A fir 1 m high: a trunk and whorls of drooping boughs made of small needle sprays. (points, faces, which of three materials)"""
    rng = np.random.default_rng(seed)
    V, F = M.turned([(0.016, -0.03), (0.011, 0.4), (0.004, 0.97), (0, 0.98)], 7)
    V, F, C = [np.asarray(V)], [tuple(f) for f in F], [0] * len(F)
    count = len(V[0])
    whorls = np.linspace(0.10, 0.985, 26)
    k = rng.choice(len(whorls), n, p=(1.04 - whorls) ** 1.15 / ((1.04 - whorls) ** 1.15).sum())
    h = whorls[k]
    long = 0.215 * (1 - h) ** 0.82 + 0.012
    arms = 7 + (whorls * 0).astype(int)
    turn = rng.uniform(0, 6.283, len(whorls))[k] + rng.integers(0, 9, n) * (6.283 / 9) + rng.normal(0, 0.10, n)
    lean = 1 + 0.22 * np.sin(turn * 2 + seed) + rng.normal(0, 0.08, n)
    r = long * lean * rng.random(n) ** 0.55
    z = h - 0.34 * r * (1 + r / np.maximum(long, 1e-3) * 0.55) + rng.normal(0, 0.006, n)
    P = np.stack([r * np.cos(turn), r * np.sin(turn), z], 1)
    out = np.stack([np.cos(turn), np.sin(turn), np.full(n, -0.30)], 1)
    side = np.stack([-np.sin(turn), np.cos(turn), rng.normal(0, 0.35, n)], 1)
    a, b = 0.017 * rng.uniform(0.6, 1.5, (n, 1)), 0.0075 * rng.uniform(0.6, 1.5, (n, 1))
    droop = rng.normal(0, 0.25, (n, 1)) * np.array([0, 0, 1.0])
    X = np.stack([P - a * out, P + b * side, P + a * (out + droop), P - b * side], 1).reshape(-1, 3)
    F += [(count + 4 * i, count + 4 * i + 1, count + 4 * i + 2, count + 4 * i + 3) for i in range(n)]
    C += [1 + int(v) for v in rng.random(n) < 0.45 + 0.3 * (r < 0.5 * long)]
    del arms
    return np.concatenate([*V, X]), F, C


def build_scenery(Mt) -> list:
    """The highway, its rail, the slope with its firs and the ridges behind, tilted by the grade (the ridges are not)."""
    import bpy
    from mathutils import Matrix

    from benchmarks.doorhandle import door_real as R
    from benchmarks.tanker_baffles import tanker_road as TR
    from benchmarks.wheel_off import wheel_world as WW

    tilted, level = [], []
    tilted.append(WW.rects_obj("Highway", [(TR.PAVED[0], TR.PAVED[1], -240.0, 130.0)], 0.0, [TR.pavement()], "scenery"))
    mt = TR.verge_mat()
    ys = np.concatenate([np.linspace(-240, YS[0] - 4, 12), np.linspace(YS[0], YS[1], 90), np.linspace(YS[1] + 5, 130, 8)])
    for i, x in enumerate((np.concatenate([np.linspace(TR.PAVED[1], 12, 20), np.linspace(13, 60, 24), np.linspace(66, 150, 10)]), np.concatenate([np.linspace(-150, -40, 8), np.linspace(-38, TR.PAVED[0], 44)]))):
        X, Y = np.meshgrid(x, ys)
        Z = ground_z(X, Y) if i == 0 else near_side_z(X, Y)
        tilted.append(WW.grid_obj(f"Verge {i}", X, Y, Z - 0.004, [mt], "scenery"))
    TR.guardrail({"galv": Mt["galv"]}, tilted, RAIL_X, -120.0, 70.0)
    grass = []
    TR.tufts(grass)
    for o in grass:
        if not -96.0 <= o.location.y <= 60.0:
            bpy.data.objects.remove(o)
        else:
            tilted.append(o)
    leaves = [TR.haze(R.pbr("Fir bark", (0.052, 0.040, 0.031), 0.9), 2600.0), TR.leaf("Fir needles in the sun", (0.026, 0.044, 0.021)), TR.leaf("Fir needles in shade", (0.014, 0.024, 0.014))]
    src = []
    for seed in (4, 9, 17, 23):
        V, F, C = fir(seed)
        o = WW.quads_obj(f"Fir {seed}", V, F, leaves, "scenery", fmat=C, smooth=False)
        o.location = (0, -5000.0, -400.0)
        src.append(o)
        level.append(o)
    rng = np.random.default_rng(81)
    for i in range(330):
        x, y = 9.5 + 95.0 * rng.random() ** 1.25, rng.uniform(-150.0, 40.0)
        h = rng.uniform(9.0, 19.0) * (0.85 if x < 16 else 1.0)
        o = bpy.data.objects.new(f"Slope fir {i}", src[int(rng.integers(0, 4))].data)
        bpy.context.collection.objects.link(o)
        w = h * rng.uniform(0.85, 1.2)
        at = TILT @ np.array([x, y, float(ground_z(x, y)) - 0.2])
        o.matrix_basis = Matrix.Translation(at.tolist()) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Diagonal((w, w, h, 1.0))
        o["part"] = "scenery"
        level.append(o)
    hill = TR.haze(TR._hill_mat(), 9000.0)  # (clear mountain air: at 3600 the far ridge was a pale, smooth dome)
    for far, high, seed in ((420.0, 62.0, 2), (1150.0, 235.0, 9), (2900.0, 640.0, 5)):
        g = np.random.default_rng(seed)
        ys, ts = np.linspace(-5200, 1600, 260), np.linspace(0, 1, 16)
        ph = g.uniform(0, 6.28, 9)
        ridge = sum(np.sin(ys / lam + p) * a for lam, p, a in zip((900, 520, 300, 170, 95, 60, 41, 27, 17), ph, (1, 0.8, 0.55, 0.40, 0.24, 0.14, 0.09, 0.05, 0.03)))
        ridge = high * (0.70 + 0.21 * ridge)
        Yy, Tt = np.meshgrid(ys, ts, indexing="ij")
        wob = 0.06 * np.sin(Yy / 90 + 5 * Tt) + 0.04 * np.sin(Yy / 37 + 9 * Tt)
        Z = ridge[:, None] * np.clip(np.sin(Tt * math.pi / 2) ** 1.25 * (1 + wob * (1 - Tt)), 0, None) - 70.0
        level.append(WW.grid_obj(f"Ridge {seed}", far + 0.55 * far * Tt, Yy, Z, [hill], "scenery"))
    m = np.eye(4)
    m[:3, :3] = TILT
    for o in tilted:
        o.matrix_world = Matrix(m.tolist()) @ o.matrix_basis
    return tilted + level
