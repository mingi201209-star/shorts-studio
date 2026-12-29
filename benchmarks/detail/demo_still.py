"""A still of what benchmarks/detail changes: a bench with a pedestal, its bearing and its bolts, and loose parts round it, drawn twice.

--before: with the grammar the films of EP.76-EP.79 use, called from their own modules (turbo_set.cast and machined, sync_set.brass and the
ramps of sync_set.temper, turbo_geom.hexagon, muffler_geom.ring, sweep and ball). --after: with geom.py and look.py. The pedestal, the
shaft, the hot ring, the bush and the bar are the very same meshes in both: there only the material differs. The bench, the lens, the light and
the film's own finish (realism.upgrade and render_frame: wear, bevels, rim and key lamps, focus, grade) are the same too.

  blender -b --factory-startup -t 2 -P benchmarks/detail/demo_still.py -- --after --views plate,cast --samples 24 --out DIR
  blender -b --factory-startup -t 2 -P benchmarks/detail/demo_still.py -- --before --views garage --out DIR
  python -m benchmarks.detail.demo_still --sheets DIR docs/evidence      (lays them side by side: detail-assets-before-after.jpg, -parts-garage.jpg)

Not a renderer of a film, and not named as one. --before needs turbo_assets' scans (python -m benchmarks.turbocharger.turbo_assets); --after
reads no file. pieces() is plain numbers: the tests check it for parts that hang in the air or go through each other."""

from __future__ import annotations

import argparse
import math
import sys
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from benchmarks.detail import geom as G  # noqa: E402
from benchmarks.detail import params as P  # noqa: E402
from benchmarks.muffler_drain import muffler_geom as MG  # noqa: E402
from benchmarks.turbocharger import turbo_geom as TG  # noqa: E402

rot, L = MG.rot, P.LIFT


@dataclass
class Piece:
    """One thing on the bench: its mesh in its own frame (mm), where that frame stands, the material of its faces."""

    name: str
    mesh: tuple
    mats: tuple
    at: tuple = (0.0, 0.0, 0.0)
    turn: np.ndarray = field(default_factory=lambda: np.eye(3))
    slots: list | None = None
    uv: list | None = None

    def placed(self) -> tuple:
        return np.asarray(self.mesh[0], float) @ self.turn.T + np.asarray(self.at, float), self.mesh[1]


# ---------------------------------------------------------------- the shapes that are the same in both pictures

BORE, CUT, DEEP, FOOT, TOE = (0.0, 44.0), 28.0, 20.0, 14.0, -62.0  # the pedestal's bore (x, z), the plane it is sawn off at, half its depth, its foot's height and end


def casting():
    """A pedestal for a bearing, cast in one piece and sawn off at x = CUT: (mesh, the faces the saw made)."""
    n, R = 96, 34.0
    q = 2 * math.pi * np.arange(n) / n
    d = np.stack([np.cos(q), np.sin(q)], 1)
    bore = G._clear(26.0 + L, n)
    pad = math.sqrt(R**2 - 9.0**2)  # the flat on its top that the screw stands on
    out = []
    for c, s in d:
        t = min([R] + ([pad / s] if s > 0 else []) + ([(CUT - BORE[0]) / c] if c > 1e-9 else []))
        if s < -1e-9:  # the web under the ring: straight down to the foot, flared into it
            low = (BORE[1] - FOOT) / -s
            t = min(max(t, min(low, (CUT / c) if c > 1e-9 else 1e9, (R / -c) if c < -1e-9 else 1e9)), low)
        out.append((BORE[0] + t * c, BORE[1] + t * s))
    out = np.array(out)
    for c in ((CUT, FOOT), (CUT, BORE[1] + math.sqrt(R**2 - CUT**2)), (-9.0, BORE[1] + pad), (9.0, BORE[1] + pad)):
        out[np.argmin(np.linalg.norm(out - c, axis=1))] = c  # (its true corners, where the rays from the bore's middle only come near them)
    x, z = out.T
    flare = np.where((x < 0) & (z < FOOT + 5.0) & (z > FOOT + 1e-6), 5.0 - np.sqrt(np.maximum(0.0, 25.0 - (FOOT + 5.0 - z) ** 2)), 0.0)
    out[:, 0] -= flare
    foot = np.flatnonzero(np.abs(out[:, 1] - FOOT) < 1e-6)  # where the web stands on the foot: one straight line, from the flare to the cut
    out[int(foot[0]), 0] -= 5.0
    pts = np.concatenate([out, d * bore + BORE, [(TOE, FOOT), (TOE, 0.0), (CUT, 0.0)]])
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(2 * n, 2 * n + 1, 2 * n + 2, *[int(i) for i in foot[::-1]])]
    V, F = G.plate(pts, faces, -DEEP, DEEP, 0.8)
    V = V[:, [0, 2, 1]] * (1.0, -1.0, 1.0)  # (drawn in x and z, carried along y)
    V, F = G._outward((V, F))
    cut = [k for k, f in enumerate(F) if np.all(np.abs(V[list(f), 0] - CUT) < 1e-6)]
    return (V, F), cut


FACE, GROOVE = -18.5, (-19.78, -18.46)  # where the bearing's face stands, and the shaft's groove in front of it


def shaft():
    """A stepped shaft along y, its near end faced, with a centre hole; a groove for the snap ring."""
    r = 12.46
    line = [(0.4, -44.2), (2.6, -48.0), (9.0, -48.0), (10.0, -47.0), (10.0, -28.4), (10.35, -27.6), (11.0, -27.2), (r - 0.6, -27.2), (r, -26.6)]
    line += [(r, GROOVE[0]), (11.90, GROOVE[0]), (11.90, GROOVE[1]), (r, GROOVE[1]), (r, 25.2), (r - 0.8, 26.0)]
    return G._turned(G._solid(line, 96), "y")


def hot_ring():
    return G._loop([(13.8, 0.0), (24.2, 0.0), (25.0, 0.8), (25.0, 8.2), (24.2, 9.0), (13.8, 9.0), (13.0, 8.2), (13.0, 0.8)], 120)


def bush():
    """A flanged bush, an oil groove round it."""
    return G._loop([(9.7, 0.0), (16.3, 0.0), (17.0, 0.7), (17.0, 3.6), (16.3, 4.3), (12.6, 4.3), (12.0, 4.9), (12.0, 13.0), (11.2, 13.7), (11.2, 15.3), (12.0, 16.0), (12.0, 25.2), (11.2, 26.0),
                    (9.7, 26.0), (9.0, 25.3), (9.0, 0.7)], 120)


def bar():
    """A piece of bar, sawn off: (mesh, the face the saw made)."""
    V, F = G._solid([(11.3, 0.0), (12.0, 0.7), (12.0, 23.75), (11.75, 24.0)], 96)
    return (V, F), [k for k, f in enumerate(F) if np.all(np.abs(np.asarray(V)[list(f), 2] - 24.0) < 1e-6)]


# ---------------------------------------------------------------- the parts, as they were drawn and as they are


def old_bolt(S, length=0.0):
    head = TG.hexagon(S.flats / math.sqrt(3), S.head, "z")
    return head if not length else MG.join(head, MG.lathe([(0.0, -length), (S.d / 2, -length), (S.d / 2, -L), (0.0, -L)], 32))


def old_cap(S):
    a = S.key / 2
    return MG.lathe([(0.0, 0.0), (S.cap / 2, 0.0), (S.cap / 2, S.d), (a, S.d), (a, S.d - S.sunk), (0.0, S.d - S.sunk)], 48)


def old_ring(r0, r1, t, n=72, z=0.0):
    return MG.ring([(r0, z), (r1, z), (r1, z + t), (r0, z + t)], n)


def old_balls(b, D, w, balls):
    pitch, r = (b + D) / 4, P.BALL_SHARE * (D - b) / 4
    ring = lambda s: MG.ring([((b if s < 0 else D) / 2, -w / 2), ((b if s < 0 else D) / 2, w / 2), (pitch + s * 0.62 * r, w / 2), *[(pitch + s * (r + L) * math.cos(q), -(r + L) * math.sin(q)) for q in np.linspace(-0.9, 0.9, 9)], (pitch + s * 0.62 * r, -w / 2)], 72)  # noqa: E731
    return MG.join(ring(-1), ring(1)), MG.join(*[MG.moved(MG.ball(r, 24, 15), (pitch * math.cos(a), pitch * math.sin(a), 0.0)) for a in 2 * math.pi * np.arange(balls) / balls])


def old_rollers(b, D, w, rollers):
    pitch, r = (b + D) / 4, P.ROLLER_SHARE * (D - b) / 4
    race = MG.join(old_ring(b / 2, pitch - r - L, w, 72, -w / 2), old_ring(G._clear(pitch + r + L, 72), D / 2, w, 72, -w / 2))
    roll = MG.lathe([(0.0, -0.42 * w), (r - 0.3, -0.42 * w), (r, -0.42 * w + 0.3), (r, 0.42 * w - 0.3), (r - 0.3, 0.42 * w), (0.0, 0.42 * w)], 24)
    return race, MG.join(*[MG.moved(roll, (pitch * math.cos(a), pitch * math.sin(a), 0.0)) for a in 2 * math.pi * np.arange(rollers) / rollers])


def old_spring(d, D, turns, tall):
    t = np.linspace(0, 1, 24 * turns)
    r = (D - d) / 2
    return MG.sweep(np.stack([r * np.cos(2 * math.pi * turns * t), r * np.sin(2 * math.pi * turns * t), d / 2 + (tall - d) * t], 1), d / 2, 8)


def old_clamp(d, w):
    """muffler_geom.clamp's kind: a band, a block on it, a bolt through the block."""
    r = G._clear(d / 2 + L, 48)
    band = old_ring(r, r + 1.0, w, 48, -w / 2)
    ear = MG.moved(MG.box((-3.4, 0.0, -0.36 * w), (3.4, 6.0, 0.36 * w), 1.0), (0.0, d / 2 + 1.0 + L, 0.0))
    return MG.join(band, ear, MG.moved(MG.moved(MG.lathe([(0.0, 0.0), (2.6, 0.0), (2.6, 3.0), (0.0, 3.0)], 6), R=rot("y", math.pi / 2)), (3.4 + L, d / 2 + 4.0, 0.0)))


# ---------------------------------------------------------------- where they stand

YAW = math.radians(-31.0)  # how the pedestal is turned on the bench: its front and its sawn end both seen
BLOCK = (3.0, 26.0)


def _frame(z, up=(0.0, 0.0, 1.0)):
    """The turn that puts a part's own axis (z) along a line and its y as near to `up` as that lets it."""
    z = np.asarray(z, float) / np.linalg.norm(z)
    y = np.asarray(up, float) - z * (np.asarray(up, float) @ z)
    y /= np.linalg.norm(y)
    return np.stack([np.cross(y, z), y, z], 1)


def lying(mesh, yaw: float, split: float = 0.0):
    """The turn and the height at which a bolt drawn along z lies on the bench: on its head's lowest edge and on its thread's end."""
    V = np.asarray(mesh[0], float)
    head = V[:, 2] >= split
    low = lambda t: V @ rot("y", math.pi / 2 + t).T  # noqa: E731
    a, b = -0.4, 0.4
    for _ in range(50):
        t = (a + b) / 2
        W = low(t)[:, 2]
        a, b = (a, t) if W[head].min() < W[~head].min() else (t, b)
    R = rot("z", yaw) @ rot("y", math.pi / 2 + t)
    return R, L - float((V @ R.T)[:, 2].min())


STEEL_HOSE = [(64.0, 74.0, 8.6), (72.0, 44.0, 6.3), (74.0, 14.0, 6.1), (66.0, -18.0, 6.1), (62.0, -48.0, 6.3), (68.0, -78.0, 8.6)]
NYLON_HOSE = [(-72.0, 88.0, 8.9), (-50.0, 89.0, 8.3), (-20.0, 94.0, 7.7), (16.0, 106.0, 7.7), (50.0, 128.0, 7.7), (72.0, 156.0, 7.7)]


def pieces(after: bool) -> list:
    """Everything on the bench (its top at z = 0), drawn the old way or the new one."""
    out = []
    add = lambda *a, **kw: out.append(Piece(*a, **kw))  # noqa: E731
    R = rot("z", YAW)
    on = lambda p: tuple(R @ np.asarray(p, float) + (*BLOCK, L))  # noqa: E731
    body, cut = casting()
    add("Pedestal", body, ("casting", "casting cut"), on((0, 0, 0)), R, [int(k in set(cut)) for k in range(len(body[1]))])
    # its bearing on the shaft, held by a snap ring
    y = FACE + 7.5
    if after:
        B = G.ball_bearing_parts(25.0, 52.0, 15.0, 8, axis="y")
        add("Bearing rings", G.join(B["inner"], B["outer"]), ("race",), on((0, y, BORE[1])), R)
        add("Bearing balls", B["balls"], ("ball",), on((0, y, BORE[1])), R)
        add("Bearing cage", B["cage"], ("cage",), on((0, y, BORE[1])), R)
        add("Snap ring", G.snap_ring(25.0, axis="y", turn=math.radians(-58.0)), ("snap ring",), on((0, FACE - L - 1.2, BORE[1])), R)
    else:
        rings, balls = old_balls(25.0, 52.0, 15.0, 8)
        lay = MG.rot("x", -math.pi / 2)
        add("Bearing rings", MG.moved(rings, R=lay), ("race",), on((0, y, BORE[1])), R)
        add("Bearing balls", MG.moved(balls, R=lay), ("ball",), on((0, y, BORE[1])), R)
        add("Snap ring", MG.moved(old_ring(11.94, 14.9, 1.2, 72), R=lay), ("snap ring",), on((0, FACE - L - 1.2, BORE[1])), R)
    add("Shaft", shaft(), ("shaft",), on((0, 0, BORE[1])), R)
    # two bolts in its foot, a screw on its top
    S = P.size(8)
    for k, (v, turn) in enumerate(((-10.4, 0.35), (10.4, -0.12))):
        z = FOOT + L
        add(f"Washer {k + 1}", G.washer(d=8) if after else old_ring(4.2, 8.0, 1.6), ("washer",), on((TOE + 11.0, v, z)), R)
        add(f"Bolt {k + 1}", G.hex_bolt(8, 0) if after else old_bolt(S), ("bolt",), on((TOE + 11.0, v, z + 1.6 + L)), R @ rot("z", turn))
    top = BORE[1] + math.sqrt(34.0**2 - 81.0) + L
    add("Spring washer", G.washer(d=8, kind="spring", rise=0.10) if after else old_ring(4.05, 7.4, 2.0), ("washer",), on((0, 0, top)), R @ rot("z", -0.62))
    add("Cap screw", G.socket_cap_screw(8, 0) if after else old_cap(S), ("cap screw",), on((0, 0, top + 2.0 + (0.10 if after else 0.0) + L)), R @ rot("z", 0.3))
    # loose on the bench
    add("Hot ring", hot_ring(), ("hot ring",), (-58.0, -34.0, L))
    add("Bush", bush(), ("bush",), (-13.0, -52.0, L))
    stub, sawn = bar()
    add("Bar", stub, ("bar", "bar cut"), (39.0, -8.0, L), rot("z", 0.5), [int(k in set(sawn)) for k in range(len(stub[1]))])
    if after:
        B = G.roller_bearing_parts(20.0, 47.0, 14.0, 13)
        add("Roller rings", G.join(B["inner"], B["outer"]), ("race",), (31.0, -52.0, 7.0 + L))
        add("Rollers", B["rollers"], ("roller",), (31.0, -52.0, 7.0 + L))
        add("Roller cage", B["cage"], ("cage",), (31.0, -52.0, 7.0 + L))
    else:
        rings, rolls = old_rollers(20.0, 47.0, 14.0, 13)
        add("Roller rings", rings, ("race",), (31.0, -52.0, 7.0 + L))
        add("Rollers", rolls, ("roller",), (31.0, -52.0, 7.0 + L))
    add("Spring", G.coil_spring(3.0, 23.0, 7.0, 44.0) if after else old_spring(3.0, 23.0, 5, 44.0), ("spring",), (-66.0, 6.0, L), rot("z", 0.8))
    big = G.hex_bolt(10, 42.0) if after else old_bolt(P.size(10), 42.0)
    turn, up = lying(big, math.radians(171.0))
    add("Loose bolt", big, ("bolt",), (-46.0, -78.0, up), turn)
    add("Loose washer", G.washer(d=10) if after else old_ring(5.25, 10.0, 2.0), ("washer",), (14.0, -88.0, L))
    # two hoses
    path = np.array(STEEL_HOSE)
    if after:
        H = G.braided_hose_parts(path, 12.0)
        path[:, 2] += L - min(float(np.asarray(H[k][0])[:, 2].min()) for k in H)
        H = G.braided_hose_parts(path, 12.0)
        add("Steel hose", H["hose"], ("steel braid",), uv=G.braided_hose_uv(path, 12.0))
        add("Steel hose fittings", H["fittings"], ("fitting",))
    else:
        line = G.hose_path(path, 2.0)
        ends = [MG.moved(MG.moved(MG.lathe([(0.0, L), (8.0, L), (8.0, 9.0), (4.4, 9.0), (4.4, 13.0), (0.0, 13.0)], 6), R=_frame(d)), c) for c, d in ((line[0], line[0] - line[1]), (line[-1], line[-1] - line[-2]))]
        up = L - min(float(np.asarray(m[0])[:, 2].min()) for m in (*ends, MG.sweep(line, 6.0, 24)))
        add("Steel hose", MG.sweep(line, 6.0, 24), ("rubber",), (0, 0, up))
        add("Steel hose fittings", MG.join(*ends), ("fitting",), (0, 0, up))
    path = np.array(NYLON_HOSE)
    line = G._hose_grid(path, 15.0, 1.0)[0]
    d = line[0] - line[1]  # (the clamp and the pipe sit square on its straight end)
    turn = _frame(d)
    hold = path[0] - 9.0 * d / np.linalg.norm(d)
    pipe = G._loop([(4.6, L), (5.9, L), (5.9, 21.4), (5.4, 22.0), (4.6, 22.0)], 48) if after else old_ring(4.6, 5.9, 22.0 - L, 48, L)
    if after:
        H = G.braided_hose_parts(path, 15.0, fittings=False)
        C = G.hose_clamp_parts(15.0, 9.0)
        parts = [("Nylon hose", H["hose"], ("nylon braid",), np.zeros(3), np.eye(3), G.braided_hose_uv(path, 15.0)), ("Clamp", G.join(C["band"], C["housing"]), ("band",), hold, turn, None), ("Clamp screw", C["screw"], ("washer",), hold, turn, None)]
    else:
        parts = [("Nylon hose", MG.sweep(line, 7.5, 28), ("rubber",), np.zeros(3), np.eye(3), None), ("Clamp", old_clamp(15.0, 9.0), ("band",), hold, turn, None)]
    parts.append(("Pipe", pipe, ("fitting",), path[0], turn, None))
    up = L - min(float((np.asarray(m[0]) @ r.T + c)[:, 2].min()) for _, m, _, c, r, _ in parts)
    for name, m, mats, c, r, uv in parts:
        add(name, m, mats, tuple(np.asarray(c) + (0, 0, up)), r, uv=uv)
    return out


# ---------------------------------------------------------------- the lens: what it looks at (mm), from where (degrees), how wide the picture is (mm)

VIEWS = {
    "plate": dict(at=(0.0, 2.0, 18.0), azim=-90.0, elev=38.0, wide=190.0, size=(540, 600), hero=("Pedestal", "Shaft", "Bush", "Hot ring", "Bar")),
    # the materials
    "cast": dict(at=(-23.0, 21.0, 62.0), azim=-105.0, elev=28.0, wide=46.0, hero=("Pedestal",)),
    "sawn": dict(at=(27.0, 11.6, 54.0), azim=-60.0, elev=24.0, wide=46.0, hero=("Pedestal",)),
    "turned": dict(at=(-20.0, -13.0, 44.0), azim=-100.0, elev=22.0, wide=34.0, hero=("Shaft",)),
    "temper": dict(at=(-58.0, -45.0, 9.0), azim=-90.0, elev=48.0, wide=42.0, hero=("Hot ring",)),
    "brass": dict(at=(-13.0, -54.0, 13.0), azim=-84.0, elev=30.0, wide=40.0, hero=("Bush",)),
    "bolt": dict(at=(-44.0, 46.0, 17.0), azim=-79.0, elev=38.0, wide=42.0, hero=("Bolt 1", "Bolt 2")),
    # the parts
    "bearing": dict(at=(2.0, 6.0, 48.0), azim=-112.0, elev=14.0, wide=62.0, hero=("Bearing rings", "Shaft")),
    "rollers": dict(at=(31.0, -54.0, 12.0), azim=-90.0, elev=42.0, wide=56.0, hero=("Roller rings",)),
    "thread": dict(at=(-14.0, -83.0, 7.0), azim=-90.0, elev=36.0, wide=38.0, hero=("Loose bolt",)),
    "socket": dict(at=(3.0, 25.0, 82.0), azim=-90.0, elev=44.0, wide=28.0, hero=("Cap screw",)),
    "braid": dict(at=(70.0, -30.0, 9.0), azim=-90.0, elev=46.0, wide=30.0, hero=("Steel hose",)),
    "clamp": dict(at=(-62.0, 88.0, 14.0), azim=-90.0, elev=30.0, wide=42.0, hero=("Clamp", "Pipe")),
}
CLOSE_UP, GARAGE = (270, 270), (540, 400)
LENS = 85.0


def eye(view: dict) -> np.ndarray:
    """Where the lens stands (mm)."""
    a, e = math.radians(view["azim"]), math.radians(view["elev"])
    far = view["wide"] * LENS / 36.0
    return np.array(view["at"]) + far * np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])


# ---------------------------------------------------------------- in Blender


def old_materials() -> dict:
    """The films' own: EP.79's rows where it has one (sync_set.materials), called with its numbers."""
    from benchmarks.synchronizer import sync_set as SS
    from benchmarks.turbocharger import turbo_set as TS
    from benchmarks.wheel_off import wheel_world as WW

    fine = (300.0, 60.0, 60.0)

    def ring():
        """sync_set.temper's three ramps, on a heat that rises toward the bore as its `deep` does on a cone."""
        mt = TS.machined("Old hot ring", (0.46, 0.46, 0.46), 0.20, fine)
        b = SS._steel_light(mt)
        x, y = WW._sep(mt, WW._co(mt))[:2]
        r = TS.M(mt, "SQRT", TS.M(mt, "ADD", TS.mul(mt, x, x), TS.mul(mt, y, y)))
        warm = WW._ramp(mt, r, 23.0 * P.UNIT, 14.0 * P.UNIT)
        col = b.inputs["Base Color"].links[0].from_socket
        for lo, hi, tone in ((0.05, 0.35, SS.STRAW), (0.35, 0.65, SS.BRONZE), (0.65, 1.0, SS.VIOLET)):
            col = WW._mix(mt, WW._ramp(mt, warm, lo, hi), col, tone)
        TS._l(mt, col, b.inputs["Base Color"])
        return mt

    m = TS.machined
    return {
        "casting": TS.cast("Old cast iron", (0.150, 0.142, 0.135), 0.60, 0.7, rust=0.20), "casting cut": m("Old sawn iron", SS.SAW["iron"], 0.32),
        "race": m("Old bearing steel", (0.60, 0.60, 0.605), 0.22, fine), "ball": m("Old ball", (0.66, 0.66, 0.66), 0.16), "roller": m("Old needle roller", (0.66, 0.66, 0.66), 0.16),
        "snap ring": m("Old spring steel", (0.125, 0.128, 0.136), 0.36), "shaft": m("Old shaft steel", (0.44, 0.44, 0.44), 0.36, (60.0, 240.0, 60.0)),
        "washer": m("Old zinc plate", (0.62, 0.60, 0.53), 0.38, (30.0, 30.0, 30.0)), "bolt": m("Old bolt steel", (0.52, 0.52, 0.525), 0.30), "cap screw": TS.cast("Old black steel", (0.030, 0.030, 0.031), 0.52, 0.6, bump=0.30),
        "hot ring": ring(), "bush": SS.oiled(SS.brass("Old brass", (0.72, 0.47, 0.165), 0.30), 0.4), "bar": m("Old bar steel", (0.23, 0.23, 0.232), 0.40), "bar cut": m("Old sawn steel", SS.SAW["gear"], 0.36),
        "spring": m("Old black oxide spring", (0.125, 0.128, 0.136), 0.36), "rubber": TS.rubber(), "fitting": m("Old steel", (0.44, 0.44, 0.44), 0.30, (240.0, 60.0, 60.0)), "band": m("Old stainless", (0.55, 0.52, 0.48), 0.32, (90.0, 90.0, 300.0)),
        "bench": SS.worn_paint("Old bench wood", (0.165, 0.105, 0.058), 0.8, 0.8),
    }


def new_materials() -> dict:
    from benchmarks.detail import look as K

    t, z = K.turned_steel, K.plated_steel
    iron = K.as_sawn(K.cast_iron("Detail pedestal iron", neighbours=True), tone=(0.40, 0.392, 0.378), across="z", facing="x", level_mm=CUT)
    race = dict(tone=(0.60, 0.60, 0.605), rough=0.29, feed_deep_mm=0.004, ring=0.18, neighbours=True)
    return {
        "casting": iron, "casting cut": iron, "race": t("Detail race steel", axis="z", **race), "race y": t("Detail race steel y", axis="y", **race),
        "ball": z("Detail ball steel", tone=(0.66, 0.66, 0.665), rough=0.13, cloud=0.03, film=0.10, edge=0.0, scuff=0.05), "roller": z("Detail roller steel", tone=(0.64, 0.64, 0.645), rough=0.17, cloud=0.05, film=0.12, scuff=0.10),
        "cage": K.aged_brass("Detail cage brass", axis="z", film=0.45, spot=0.35, edge_mm=0.35, aniso=0.0), "shaft": t("Detail shaft steel", axis="y", tone=(0.50, 0.50, 0.505), neighbours=True),
        "snap ring": z("Detail spring steel", tone=(0.115, 0.116, 0.122), film_tone=(0.050, 0.046, 0.040), rough=0.30), "spring": z("Detail spring wire", tone=(0.135, 0.136, 0.142), film_tone=(0.050, 0.046, 0.040), rough=0.28, edge=0.0),
        "washer": z("Detail zinc plate", tone=(0.460, 0.450, 0.415), film=0.22, neighbours=True), "bolt": z("Detail bolt steel", neighbours=True), "cap screw": z("Detail black oxide", tone=(0.050, 0.050, 0.052), film_tone=(0.030, 0.028, 0.026), neighbours=True),
        "fitting": z("Detail fitting steel", tone=(0.44, 0.436, 0.425), film=0.30), "band": z("Detail stainless band", tone=(0.53, 0.515, 0.49), cloud=0.12, film=0.30, edge_mm=0.30),
        "hot ring": K.tempered_steel("Detail hot ring", axis="z", span=(24.5, 13.2), peak=0.86), "bush": K.aged_brass("Detail bush brass", axis="z"),
        "bar": K.cast_iron("Detail bar skin", tone=(0.105, 0.100, 0.098), wave_deep_mm=0.05, grain_deep_mm=0.05, pit_share=0.06, rust=0.22, edge=0.45), "bar cut": K.sawn_steel("Detail bar cut", across="x"),
        "steel braid": K.braided_hose_material("Detail steel braid"), "nylon braid": K.braided_hose_material("Detail nylon braid", "nylon"), "bench": K.bench_wood("Detail bench top", unit=P.UNIT, joints=True),
    }


def world():
    """A workshop by day, in a few nodes and no file: dim walls, a paned window on the left behind the bench, a smaller one on the right."""
    import bpy

    from benchmarks.wheel_off import wheel_world as WW

    w = bpy.data.worlds.new("Demo workshop")
    w.use_nodes = True
    nt = w.node_tree
    M = lambda op, a, b=None, clamp=False: WW._math(w, op, a, b, clamp)  # noqa: E731
    x, y, z = WW._sep(w, nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"])[:3]
    col = WW._mix(w, WW._ramp(w, z, -0.25, 0.75), (0.060, 0.052, 0.044), (0.150, 0.155, 0.165))
    for azim, (u0, u1, v0, v1), panes, tone in ((141.0, (-0.72, 0.75, 0.22, 1.30), (4.0, 3.2), (3.5, 3.42, 3.3)), (-8.0, (-0.45, 0.55, 0.30, 0.95), (4.0, 4.0), (1.7, 1.85, 2.1))):
        c, s = math.cos(math.radians(azim)), math.sin(math.radians(azim))
        far = M("ADD", M("MULTIPLY", x, c), M("MULTIPLY", y, s))
        near = M("MAXIMUM", far, 1e-3)
        u, v = M("DIVIDE", M("SUBTRACT", M("MULTIPLY", y, c), M("MULTIPLY", x, s)), near), M("DIVIDE", z, near)
        glass = M("GREATER_THAN", far, 0.02)
        for q, a, b, n in ((u, u0, u1, panes[0]), (v, v0, v1, panes[1])):
            glass = M("MULTIPLY", glass, M("MULTIPLY", M("GREATER_THAN", q, a), M("LESS_THAN", q, b)))
            glass = M("MULTIPLY", glass, M("GREATER_THAN", M("FRACT", M("MULTIPLY", M("SUBTRACT", q, a), n)), 0.07))
        col = WW._mix(w, glass, col, tone)
    nt.links.new(col, nt.nodes["Background"].inputs["Color"])
    return w


def bench_top(mt):
    """The bench: five boards, side by side."""
    import bpy

    me = bpy.data.meshes.new("Bench")
    me.from_pydata([(x * P.UNIT, y * P.UNIT, 0.0) for x, y in ((-520.0, -420.0), (520.0, -420.0), (520.0, 620.0), (-520.0, 620.0))], [], [(0, 1, 2, 3)])
    me.materials.append(mt)
    o = bpy.data.objects.new("Bench", me)
    o["part"] = "scenery"
    bpy.context.scene.collection.objects.link(o)
    return o


def build(after: bool, samples: int):
    """The bench in Blender: (scene, camera, objects by name, the film's finish)."""
    import bpy
    from mathutils import Matrix

    from benchmarks.realism import look as RL
    from benchmarks.realism import params as RP
    from benchmarks.wheel_off import wheel_set as WS

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.max_bounces, sc.cycles.glossy_bounces, sc.cycles.diffuse_bounces, sc.cycles.sample_clamp_indirect = 7, 4, 3, 5.0
    sc.world = world()
    objs = {}
    if after:
        from benchmarks.detail import look as K
        Mt = new_materials()
        for q in pieces(True):
            mats = [Mt["race y" if m == "race" and q.name.startswith("Bearing") else m] for m in q.mats]
            objs[q.name] = K.obj(q.name, q.mesh, mats, slots=q.slots, uv=q.uv)
    else:
        from benchmarks.turbocharger import turbo_set as TS
        Mt = old_materials()
        for q in pieces(False):
            objs[q.name] = TS.obj(q.name, np.asarray(q.mesh[0]) * P.UNIT, q.mesh[1], [Mt[m] for m in q.mats], "part", q.slots)
            objs[q.name].color = (0.0, 0.0, 0.0, 1.0)
    for q in pieces(after):
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = q.turn, np.asarray(q.at) * P.UNIT
        objs[q.name].matrix_world = Matrix(M.tolist())
    bench_top(Mt["bench"])
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 1.9, math.radians(3.0), (1.0, 0.955, 0.90)
    sun.matrix_world = Matrix(np.block([[_frame((-0.62, 0.52, 0.72)), np.zeros((3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]]).tolist())
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Lens", bpy.data.cameras.new("Lens"))
    cam.data.lens, cam.data.sensor_fit, cam.data.clip_start = LENS, "HORIZONTAL", 0.01
    sc.collection.objects.link(cam)
    sc.camera = cam
    # the films' own finish, with EP.79's numbers (render_sync_film.DAYLIGHT); samples as asked for, as its --probe does
    R = replace(RP.QUALITY, samples=0, still_samples=0, bevel_mm=0.6 * P.SCALE, world_light=1.0, world_seen=0.92, key_w=14.0, rim_w=61.0, exposure=0.08, motion_blur=False)
    return sc, cam, objs, RL.upgrade(sc, cam, list(objs.values()), R=R, world="keep")


def look_at(sc, cam, view: dict):
    from mathutils import Matrix

    here = eye(view)
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = _frame(here - np.array(view["at"])), here * P.UNIT
    cam.matrix_world = Matrix(M.tolist())
    sc.render.resolution_x, sc.render.resolution_y = view.get("size", CLOSE_UP)


def garage(after: bool, samples: int):
    """EP.79's garage or this package's, seen from its own floor, nearer than a film goes: (scene, camera)."""
    import bpy
    from mathutils import Matrix

    from benchmarks.wheel_off import wheel_set as WS

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    WS.render_setup(sc, samples)
    sc.cycles.max_bounces = 6
    from benchmarks.synchronizer import sync_set as SS
    if after:
        from benchmarks.detail import props as D
        D.build()
    else:
        SS.build_yard(None)
    me = bpy.data.meshes.new("Floor")
    me.from_pydata([(-12.0, -14.0, 0.0), (12.0, -14.0, 0.0), (12.0, 5.0, 0.0), (-12.0, 5.0, 0.0)], [], [(0, 1, 2, 3)])
    me.materials.append(SS.floor())
    sc.collection.objects.link(bpy.data.objects.new("Floor", me))
    w = bpy.data.worlds.new("Demo sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value, w.node_tree.nodes["Background"].inputs["Strength"].default_value = (0.42, 0.47, 0.55, 1.0), 2.1
    sc.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 4.2, math.radians(0.6), (1.0, 0.95, 0.88)
    sun.rotation_euler = (math.radians(66.0), 0.0, math.radians(-34.0))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Lens", bpy.data.cameras.new("Lens"))
    cam.data.lens, cam.data.clip_start = 40.0, 0.02
    here, there = np.array([-0.15, 0.15, 1.40]), np.array([-0.30, 4.0, 0.86])
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = _frame(here - there), here
    cam.matrix_world = Matrix(M.tolist())
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = GARAGE
    return sc, cam


def render(after: bool, views: list, samples: int, out: Path, scale: int = 100) -> dict:
    """Renders the views one after the other to out/<before|after>-<view>.png, at scale per cent; returns the seconds each took."""
    import bpy

    from benchmarks.realism import look as RL

    out.mkdir(parents=True, exist_ok=True)
    name, took = "after" if after else "before", {}
    if "garage" in views:
        sc, _ = garage(after, samples)
        sc.render.resolution_percentage = scale
        sc.render.filepath = str(out / f"{name}-garage.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        took["garage"] = round(time.time() - t, 1)
    bench = [v for v in views if v != "garage"]
    if bench:
        sc, cam, objs, S = build(after, samples)
        sc.render.resolution_percentage = scale
        faces = sum(len(o.data.polygons) for o in objs.values())
        print(f"DEMO {name}: {len(objs)} parts, {faces} faces, bevels on {len(S.report['bevel'])}")
        for v in bench:
            view = VIEWS[v]
            look_at(sc, cam, view)
            sc.cycles.samples = samples
            rec = RL.render_frame(S, lambda f: look_at(sc, cam, view), 0, 60.0, hero=[objs[n] for n in view["hero"]], path=out / f"{name}-{v}.png", drift=False)
            took[v] = rec["render_seconds"]
    print("DEMO seconds", took)
    return took


# ---------------------------------------------------------------- the sheet (Pillow, outside Blender)

INK, PAPER, FONT = (238, 238, 236), (24, 24, 25), ROOT / "assets/fonts/InterDisplay-Black.otf"


def sheet(src: Path, dst: Path, rows, limit: int = 400_000, wide: int = 1080):
    """Lays pictures side by side, each row a list of (title, picture's name); writes a JPEG under `limit` bytes and returns its size."""
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype(str(FONT), 17)
    strips, bar = [], 28
    for row in rows:
        im = [Image.open(src / f"{n}.png").convert("RGB") for _, n in row]
        w = wide // len(im)
        im = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) if i.width != w else i for i in im]
        s = Image.new("RGB", (wide, bar + max(i.height for i in im)), PAPER)
        d = ImageDraw.Draw(s)
        for k, (i, (title, _)) in enumerate(zip(im, row)):
            s.paste(i, (k * w, bar))
            d.text((k * w + 8, 4), title, font=font, fill=INK)
        strips.append(s)
    out = Image.new("RGB", (wide, sum(s.height for s in strips)), PAPER)
    y = 0
    for s in strips:
        out.paste(s, (0, y))
        y += s.height
    dst.parent.mkdir(parents=True, exist_ok=True)
    for q in range(90, 50, -3):
        out.save(dst, quality=q, optimize=True)
        if dst.stat().st_size <= limit:
            break
    return dst.stat().st_size


MATERIALS = (("cast", "cast iron"), ("sawn", "sawn face"), ("turned", "turned steel"), ("temper", "temper colours"), ("brass", "aged brass"), ("bolt", "bolt, washer"))
PARTS = (("bearing", "ball bearing"), ("rollers", "roller bearing"), ("thread", "thread"), ("socket", "cap screw"), ("braid", "steel hose"), ("clamp", "clamp, nylon hose"))
SHEETS = {"detail-assets-before-after.jpg": ("plate", MATERIALS), "detail-assets-parts-garage.jpg": ("garage", PARTS)}  # the wide pair, then the close-ups


def sheets(src: Path, dst: Path) -> dict:
    """Both sheets of the guide from the pictures in src: {file: bytes}."""
    out = {}
    for name, (wide, close) in SHEETS.items():
        rows = [[("BEFORE   as EP.76-79 draw it", f"before-{wide}"), ("AFTER   benchmarks/detail", f"after-{wide}")]]
        rows += [[(f"{t}: {w}", f"{w}-{v}") for v, t in pair for w in ("before", "after")] for pair in zip(close[::2], close[1::2])]
        out[name] = sheet(src, dst / name, rows)
    return out


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    which = a.add_mutually_exclusive_group(required=True)
    which.add_argument("--before", action="store_true")
    which.add_argument("--after", action="store_true")
    which.add_argument("--sheets", nargs=2, type=Path, metavar=("DIR", "TO"), help="no Blender: the pictures in DIR side by side, as two JPEGs in TO")
    a.add_argument("--views", default="plate", help=f"some of {', '.join(VIEWS)}, garage; or all")
    a.add_argument("--samples", type=int, default=24)
    a.add_argument("--scale", type=int, default=100, help="per cent of the picture's size, for a quick look")
    a.add_argument("--out", type=Path, default=Path("out"))
    a = a.parse_args(argv)
    if a.sheets:
        print(sheets(*a.sheets))
        return
    views = list(VIEWS) if a.views == "all" else a.views.split(",")
    wrong = [v for v in views if v not in VIEWS and v != "garage"]
    if wrong:
        raise SystemExit(f"no such view: {', '.join(wrong)}")
    render(a.after, views, a.samples, a.out.resolve(), a.scale)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
