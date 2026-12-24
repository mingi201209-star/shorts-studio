"""EP.74. What stands where at a film moment, and the fuel: read from the baked Mantaflow surfaces (fluid_cache/), never solved here.

No Blender import. A moment is a dict (tanker_timeline.frame_state): the truck's place on the road, its pitch and roll, which shell and
which walls it carries, and the fuel's own state: a bake and a (fractional) frame of it, or a level standing still."""

from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

from . import tanker_geom as G
from . import tanker_tank as K

CACHE = Path(__file__).with_name("fluid_cache")
MODES = ("bare", "baffled")
FINE = 2  # the drawn surface's grid is this many times finer than the committed field
GROW = 0.003  # the fuel reaches this far into the plate, so no sliver of air shows against the steel
SPIN_R = G.TYRE_R


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- the baked fuel


@functools.lru_cache(maxsize=None)
def bake(mode) -> dict:
    """The committed field: quantised signed distance, (frame, x, y, z), and what the bake wrote about itself."""
    with np.load(CACHE / f"{mode}.npz") as d:
        q = np.cumsum(d["field"], 0, dtype=np.uint8)
        return dict(q=q, origin=d["origin"].astype(float), voxel=float(d["voxel"]), band=float(d["band"]), levels=int(d["levels"]), com=d["com"], fps=int(d["fps"]),
                    note=json.loads((CACHE / f"{mode}.json").read_text()))


def bake_frames(mode) -> int:
    return len(bake(mode)["q"])


def field(mode, frame) -> np.ndarray:
    """Signed distance in voxels at a fractional frame of the bake (neighbouring frames mixed)."""
    b = bake(mode)
    f = min(max(float(frame), 0.0), len(b["q"]) - 1.0)
    i = min(int(f), len(b["q"]) - 2)
    w = f - i
    q = b["q"][i].astype(np.float32) * (1 - w) + b["q"][i + 1].astype(np.float32) * w
    return q * (2 * b["band"] / b["levels"]) - b["band"]


@functools.lru_cache(maxsize=None)
def front_height(mode) -> np.ndarray:
    """How much of the front head above the resting level is wet, for every baked frame (0..1)."""
    b = bake(mode)
    z = b["origin"][2] + b["voxel"] * np.arange(b["q"].shape[3])
    y = b["origin"][1] + b["voxel"] * np.arange(b["q"].shape[2])
    x = b["origin"][0] + b["voxel"] * np.arange(b["q"].shape[1])
    X, Z = np.meshgrid(x, z, indexing="ij")
    on = (K.ellipse(X, Z) < -0.05) & (X > K.CUT_X + 0.05) & (Z > K.level_z(K.FILL) + 0.05)
    j = (y > -0.32) & (y < -0.06)
    wet = b["q"][:, :, j] < b["levels"] / 2
    return wet.transpose(0, 2, 1, 3)[:, :, on].mean((1, 2))


@functools.lru_cache(maxsize=None)
def ceiling_share(mode, front=6.0, near=0.11) -> np.ndarray:
    """The share of the tank's front metres whose fuel touches the roof, for every baked frame (0..1): a slice of the length counts as
    soon as any of its cells within `near` of the plate overhead is wet. The crown over the still level is dry at rest, so this rests at 0."""
    b = bake(mode)
    x, y, z = (b["origin"][i] + b["voxel"] * np.arange(b["q"].shape[i + 1]) for i in range(3))
    X, Z = np.meshgrid(x, z, indexing="ij")
    roof = K.B * np.sqrt(np.clip(1 - (X / K.A) ** 2, 0, 1))
    on = (X > K.CUT_X + 0.05) & (X < 0.80) & (Z < roof - 0.02) & (Z > roof - near)
    wet = b["q"][:, :, (y > -front) & (y < 0)] < b["levels"] / 2
    return wet.transpose(0, 2, 1, 3)[:, :, on].any(2).mean(1)


def surface_spread(mode) -> np.ndarray:
    """The highest less the lowest point of the free surface along the tank, for every baked frame (m)."""
    b = bake(mode)
    i = int((0.2 - b["origin"][0]) / b["voxel"])
    wet = (b["q"][:, i] < b["levels"] / 2).sum(2) * b["voxel"]
    return np.quantile(wet, 0.95, axis=1) - np.quantile(wet, 0.05, axis=1)


def _smooth(p):
    for ax in range(3):
        a = np.concatenate([np.take(p, [0], ax), p, np.take(p, [-1], ax)], ax)
        n = p.shape[ax]
        p = 0.25 * np.take(a, range(n), ax) + 0.5 * np.take(a, range(1, n + 1), ax) + 0.25 * np.take(a, range(2, n + 2), ax)
    return p


def _resample(p, at, origin, h):
    """p on a new regular grid (axes at), trilinear, held at its edges."""
    for ax in range(3):
        u = np.clip((at[ax] - origin[ax]) / h, 0, p.shape[ax] - 1.001)
        i = u.astype(int)
        shape = [1, 1, 1]
        shape[ax] = -1
        w = (u - i).reshape(shape).astype(np.float32)
        p = np.take(p, i, ax) * (1 - w) + np.take(p, i + 1, ax) * w
    return p


@functools.lru_cache(maxsize=None)
def _fine_axes(y0, y1):
    h = 0.045 / FINE
    lo = np.array([K.CUT_X - 2.5 * h, max(y0, -K.LENGTH - K.HEAD) - 2 * h, -K.B - 2 * h])
    hi = np.array([K.A + 2 * h, min(y1 + 0.05, K.HEAD) + 2 * h, K.B + 2 * h])
    ax = tuple(lo[i] + h * np.arange(int(math.ceil((hi[i] - lo[i]) / h)) + 1) for i in range(3))
    X, Y, Z = np.meshgrid(*ax, indexing="ij")
    c = K.container(X, Y, Z) - np.where(X - K.CUT_X > h, GROW, 0.0)
    Y = Y - G.dish(0.05)(X, Z)  # (a compartment ends in the middle of its dished wall)
    c = np.maximum(c, np.maximum(y0 - Y, Y - y1) if y0 > -K.LENGTH - K.HEAD or y1 < K.HEAD else -1e3)
    return ax, h, c.astype(np.float32)


SHUT = 30.5  # the bare bake's frame from which its curling wave shuts air in under the roof
FILLED = 1.5 * 0.045  # (m) how deep in the fuel the filled air counts as lying: more than RIM, so no line is drawn round it


def _flood(air, seed):
    """The air (x, y, z) that hangs together with seed inside its own lengthwise section (one x): whole runs along y and z at a time."""
    got = air & seed
    while True:
        n = np.count_nonzero(got)
        for ax in (1, 2):
            at = np.arange(air.shape[ax], dtype=np.int16).reshape([-1 if d == ax else 1 for d in range(3)])
            for turn in (slice(None), slice(None, None, -1)):
                k = tuple(turn if d == ax else slice(None) for d in range(3))
                a, g = air[k], got[k]
                last = [np.maximum.accumulate(np.where(q, at, np.int16(-1)), ax) for q in (g, ~a)]
                got = (a & (last[0] > last[1]))[k]
        if np.count_nonzero(got) == n:
            return got


def shut_in(phi, y, c):
    """The air cells in the tank (phi over 0 where c is under 0) that no way inside their own section leads from to the tank's rear end,
    where the big empty space always is."""
    air = (phi >= 0) & (c < 0)
    return air & ~_flood(air, np.broadcast_to((y < -K.LENGTH + 0.6)[None, :, None], air.shape))


@functools.lru_cache(maxsize=512)
def _trapped(mode, frame):
    ax, h, c = _fine_axes(-99.0, 99.0)
    if mode == "bare" and frame > SHUT:
        phi = drawn_field(mode, frame, ax, h, c)[0][3:4]
    else:  # (nothing is filled up there, and two layers of points are a hundredth of the work)
        b = bake(mode)
        phi = _resample(_smooth(field(mode, frame)), (ax[0][3:4], ax[1], ax[2]), b["origin"], b["voxel"])
    return float(shut_in(phi, ax[1], c[3:4]).sum()) * h * h


def trapped_air(mode, frame) -> float:
    """The air (m2) that the drawn fuel shuts in on the pane of the cut: what no way in that plane leads from to the big empty space."""
    return _trapped(mode, round(float(frame), 2))


def _grown(on, n):
    """on and its neighbours up to n cells away."""
    for _ in range(n):
        out = on.copy()
        for ax in range(3):
            a, b = (tuple(q if d == ax else slice(None) for d in range(3)) for q in (slice(1, None), slice(None, -1)))
            out[a] |= on[b]
            out[b] |= on[a]
        on = out
    return on


def drawn_field(mode, frame, ax, h, c):
    """(the bake's signed distance in metres on the fine grid, the cells whose shut-in air was filled up or None). The bare bake's wave
    curls over from SHUT on and slides a bubble along under the roof: on the pane of the cut it was a dark hole with a bright edge."""
    b = bake(mode)
    phi = _resample(_smooth(field(mode, frame)), ax, b["origin"], b["voxel"]) * b["voxel"]
    if mode != "bare" or frame <= SHUT:
        return phi, None
    hole = shut_in(phi, ax[1], c)
    n = int(math.ceil(RIM / h))
    kept = _grown((phi >= 0) & (c < 0) & ~hole, n)
    near = hole | (_grown(hole, n) & ~kept)  # (what lies round the bubble too, or its edge would stay in the normals and the bright line)
    return np.where(near, np.minimum(phi, -FILLED), phi), near


ON_SKIN = ("foam", "depth", "rim", "seat")  # what the shader reads at each of the skin's points


def fuel_mesh(key) -> dict:
    """The fuel's surface at a moment, in the truck's frame. key (hashable): ("bare" | "baffled", frame, y0, y1) or
    ("still", ((y0, y1, height, tilt, kind), ...)): compartments at rest, their surface height over the tank's axis."""
    return _fuel_mesh(key)


@functools.lru_cache(maxsize=6)
def _fuel_mesh(key):
    if key[0] == "still":
        parts = [_surface(*_calm(*c), ends=c[:2]) | {"kind": c[4]} for c in key[1]]
    else:
        mode, frame, y0, y1 = key
        ax, h, c = _fine_axes(y0, y1)
        phi, filled = drawn_field(mode, frame, ax, h, c)
        parts = [_surface(phi, ax, h, c, filled, (y0, y1)) | {"kind": "regular"}]
    out, n = {k: [] for k in ("V", "N", "F", *ON_SKIN, "mat")}, 0
    for p in parts:
        for k in ("V", "N", *ON_SKIN):
            out[k].append(p[k])
        out["F"].append(p["F"] + n)
        out["mat"].append(np.full(len(p["F"]), 0 if p["kind"] == "regular" else 1))
        n += len(p["V"])
    out = {k: np.concatenate(v) for k, v in out.items()}
    out["V"] = out["V"] + (0, 0, G.TZ)
    return out


def _calm(y0, y1, height, tilt, kind):
    """Fuel at rest between two walls; tilt (radians) leans it forward."""
    ax, h, c = _fine_axes(y0, y1)
    X, Y, Z = np.meshgrid(*ax, indexing="ij")
    mid = (max(y0, -K.LENGTH) + min(y1, 0.0)) / 2
    return ((Z - height - (Y - mid) * math.tan(tilt)) * math.cos(tilt)).astype(np.float32), ax, h, c


SEAT = 20.0
RIM = 0.055  # how far (m) from the free surface its bright line on the pane fades out: wider than the baked voxel (0.045)


def _sample(p, at):
    """p at fractional cells (n, 3), trilinear."""
    i = np.clip(at.astype(int), 0, np.array(p.shape) - 2)
    w = np.clip(at - i, 0, 1)
    out = 0.0
    for q in ((a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)):
        k = np.prod([w[:, d] if q[d] else 1 - w[:, d] for d in range(3)], 0)
        out = out + k * p[i[:, 0] + q[0], i[:, 1] + q[1], i[:, 2] + q[2]]
    return out


def _steel(y, z, ends):
    """Distance-like function of the space the pane of the cut fills in its own plane: up to the plate, the heads and the near faces of the
    two walls that end this fuel (0.2 mm into them, so that no sliver of light stands between)."""
    dome = K.HEAD * np.sqrt(np.clip(1 - np.hypot(K.CUT_X / K.A, z / K.B) ** 2, 0, 1))
    out = np.maximum.reduce([K.ellipse(K.CUT_X, z), y - dome, -K.LENGTH - dome - y])
    y0, y1 = ends
    if y0 > -K.LENGTH - K.HEAD or y1 < K.HEAD:
        y = y - G.dish(0.05)(K.CUT_X, z)
        out = np.maximum(out, np.maximum(y0 - y, y - y1) + K.SHELL / 2)
    return out - 0.0002


def _pane(V, F, phi, ax, h, ends):
    """The pane of the cut, flat and sharp to its very edge. The net gives a cell one vertex: where the pane meets a wall, the plate or the
    fuel's own surface that vertex stood up to a cell behind the pane, a slanted strip one cell wide along every edge. A wall is
    dished, so the strip stepped from one row of cells to the next: a band with blunt ends beside it. Here the edge's vertices go onto
    the pane's plane and onto the line where it really ends, and the skin behind gets vertices of its own there.
    Returns V, F and which vertices are the pane's."""
    pane = V[:, 0] < K.CUT_X + 0.5 * h - 1e-9  # (the one layer of cells the cut runs through)
    cell = np.floor((V[:, 1:] - (ax[1][0], ax[2][0])) / h + 1e-9).astype(int)
    j, k = (np.clip(cell[:, i], 0, phi.shape[i + 1] - 2) for i in (0, 1))
    first = phi[3]  # (the first layer of points inside the cut)
    lo = np.stack([ax[1][j], ax[2][k]], 1)

    def fuel_at(p):
        u = np.clip((p - lo[edge]) / h, -0.5, 1.5)
        a, b, q, r = (first[j[edge] + d, k[edge] + e] for d, e in ((0, 0), (1, 0), (0, 1), (1, 1)))
        return (a * (1 - u[:, 0]) + b * u[:, 0]) * (1 - u[:, 1]) + (q * (1 - u[:, 0]) + r * u[:, 0]) * u[:, 1]

    def steel_at(p):
        return _steel(p[:, 0], p[:, 1], ends)

    def onto(g, p, on):
        e = 1e-4
        v = g(p)
        d = np.stack([g(p + (e, 0)) - g(p - (e, 0)), g(p + (0, e)) - g(p - (0, e))], 1) / (2 * e)
        step = -(v / np.maximum((d**2).sum(1), 0.05))[:, None] * d
        return p + np.clip(step, -0.5 * h, 0.5 * h) * on[:, None]

    inner = np.stack([first[j + d, k + e] for d in (0, 1) for e in (0, 1)], 1)
    sides = np.stack([_steel(ax[1][j + d], ax[2][k + e], ends) for d in (0, 1) for e in (0, 1)], 1)
    crossed = lambda q: (q.min(1) < 0) & (q.max(1) >= 0)  # noqa: E731
    wet, held = crossed(inner), crossed(sides)
    edge = pane & (V[:, 0] > K.CUT_X + 1e-6)
    wet, held = wet[edge], held[edge]
    start = V[edge, 1:]
    p = start.copy()
    for _ in range(8):  # the nearer of the two lines ...
        a = fuel_at(p) >= steel_at(p)
        p = onto(fuel_at, p, a)
        p = onto(steel_at, p, ~a)
    corner = start.copy()
    for _ in range(12):  # ... and where they cross in this very cell, the corner itself
        corner = onto(steel_at, onto(fuel_at, corner, wet & held), wet & held)
    own = wet & held & (np.abs(corner - lo[edge] - h / 2) < 0.55 * h).all(1)
    p = np.where(own[:, None], corner, p)
    good = np.abs(p - start).max(1) < 1.5 * h
    p = np.where(good[:, None], p, start)
    V = V.copy()
    V[edge, 1:] = p
    V[pane, 0] = K.CUT_X
    # the skin behind the edge
    at = np.flatnonzero(edge)
    second = np.arange(len(V))
    second[at] = len(V) + np.arange(len(at))
    flat = pane[F].all(1)
    F = np.where(flat[:, None], F, second[F])
    return np.concatenate([V, V[at]]), F, np.concatenate([pane, np.zeros(len(at), bool)])


def _surface(phi, ax, h, c, filled=None, ends=(-99.0, 99.0)):
    s = np.maximum(phi, c)
    V, F = K.nets(s, (ax[0][0], ax[1][0], ax[2][0]), h)
    if not len(V):
        return dict(V=V, F=F, N=V, **{k: np.zeros(0) for k in ON_SKIN})
    V, F, pane = _pane(V, F, phi, ax, h, ends)
    at = np.stack([(V[:, i] - ax[i][0]) / h for i in range(3)], 1)
    i = np.clip(np.round(at).astype(int), 2, np.array(s.shape) - 3)
    t = tuple(i.T)

    def step(a, d, q, t=t):
        j = [t[0], t[1], t[2]]
        j[d] = j[d] + q
        return a[tuple(j)]
    # (the skin's own slope is read two cells in from the pane: nearer than that the pane's own distance leans into it)
    deep = (np.where(pane, t[0], np.maximum(t[0], 5)), t[1], t[2])
    N = np.stack([step(s, d, 1, deep) - step(s, d, -1, deep) + 0.5 * (step(s, d, 2, deep) - step(s, d, -2, deep)) for d in range(3)], 1)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    N[pane] = (-1.0, 0.0, 0.0)  # the pane of the cut is flat to its very edge
    # torn, thin or tightly curved surface froths: the second difference of the fuel's own field
    lap = sum(step(phi, d, 2) + step(phi, d, -2) - 2 * phi[t] for d in range(3)) / (4 * h)
    free = (phi[t] > c[t] - 0.6 * h)
    foam = np.clip(np.abs(lap) * 1.5 - 0.12, 0, 1) * free
    wet = phi < 0
    top = np.where(wet.any(2), ax[2][wet.shape[2] - 1 - np.argmax(wet[:, :, ::-1], 2)], ax[2][0])
    for ax_, m in ((1, 21), (0, 9), (1, 21)):  # (light comes down from the side too: no step in the tone under a wave's hanging lip)
        k = np.pad(top, [(m // 2, m // 2) if a == ax_ else (0, 0) for a in (0, 1)], mode="edge").cumsum(ax_)
        k = np.concatenate([np.zeros_like(np.take(k, [0], ax_)), k], ax_)
        top = (np.take(k, range(m, k.shape[ax_]), ax_) - np.take(k, range(0, k.shape[ax_] - m), ax_)) / m
    depth = np.clip(top[t[0], t[1]] - V[:, 2], 0, 2)
    # the bright line a liquid draws where its surface climbs the clear pane of the cut: the distance is read at the vertex itself, not at
    # its nearest cell, and the band is over two cells wide, so every vertex along the line has its share of it and the line has no teeth
    off = np.abs(_sample(phi, at))
    rim = np.clip(1 - off / RIM, 0, 1) ** 2 * np.clip(1.5 - np.abs(V[:, 0] - K.CUT_X) / 0.03, 0, 1)
    if filled is not None:  # (no froth and no line where air was filled up)
        dry = ~filled[t]
        foam, rim = foam * dry, rim * dry
    # where the fuel lies against the plate: no air between them, so the light must find no skin there. (The shader asks for over a half;
    # the pane's edge itself has none, so the high value ends the skin within half a millimetre of it, not half a cell away)
    seat = SEAT * ((_sample(c, at) > -0.4 * h) & (V[:, 0] > K.CUT_X + 0.6 * h))
    return dict(V=V, F=F, N=N, foam=foam, depth=depth, rim=rim, seat=seat)


# ---------------------------------------------------------------- the pose


def T(t=(0, 0, 0), R=None):
    m = np.eye(4)
    m[:3, 3] = t
    if R is not None:
        m[:3, :3] = R
    return m


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


PIVOT = np.array([0.0, sum(G.TRAILER_YS) / 2, 0.9])  # the trailer nods over its own axles ...
HITCH = np.array([0.0, -1.27, 1.20])  # ... and the tractor, hung on the kingpin, nods about the fifth wheel's trunnion
TRAILER_NOD = 0.13  # of the tractor's: it is long, and most of its load stands on its own axles
TIP_X = G.OUTER_X + G.TYRE_W / 2 - 0.012  # it rolls over the outer shoulder of the right-hand tyres


def root(st):
    """The road's frame to the truck's: along the road, and over on its right-hand tyres by roll."""
    m = T((0, st["truck_y"], 0))
    if st["roll"]:
        m = m @ T((TIP_X, 0, G.LIFT - _lowest(round(st["roll"], 6), round(st["spin"], 6)))) @ T(R=ry(st["roll"])) @ T((-TIP_X, 0, 0))
    return m


@functools.lru_cache(maxsize=None)
def _lowest(roll, spin) -> float:
    """The lowest point of the right-hand tyres when the truck is over by roll, their wheels turned by spin (the shoulders are round, and
    their lugs and grooves move that point by 0.2 mm as they come round: as much as the seat's own gap)."""
    turn = (ry(roll) @ rx(-spin)).T
    return min(float((_points(f"Wheel {k} tyre") @ turn + ry(roll) @ (x - TIP_X, y, G.AXLE_Z))[:, 2].min()) for k, (x, y, side, dual) in G.WHEELS.items() if side > 0 and dual)


def sprung(st):
    """The trailer on its springs."""
    return root(st) @ T(PIVOT) @ T(R=rx(-TRAILER_NOD * st["pitch"])) @ T(-PIVOT)


def tractor(st):
    """The tractor on its springs: its nose goes down by pitch, its rear end hangs on the trailer's kingpin."""
    return sprung(st) @ T(HITCH) @ T(R=rx(-(1 - TRAILER_NOD) * st["pitch"])) @ T(-HITCH)


CUT_ONLY = ("Barrel cut", "Front head cut", "Rear head cut", "Weld seams cut", "Ring stiffeners cut", "Overturn rails cut")
FULL_ONLY = ("Barrel", "Front head", "Rear head", "Weld seams", "Ring stiffeners", "Overturn rails", "Vapour line")
SPRUNG = ("Hatches", "Walkway", "Ladder", "Trailer frame", "Saddle bolts", "Landing gear", "Outlet valves", "Trailer fenders", "Mud flaps", "Marker lamps", "Fifth wheel", "Air lines")
TRACTOR = ("Tractor frame", "Grille bars", "Bumper", "Valance", "Mirrors", "Mirror glass", "Diesel tanks", "Cab steps", "Exhaust stack", "Cab guard", "Drive fenders", "Drive mud flaps",
           "Cab paint", "Cab glass", "Cab gasket", "Cab grille", "Cab lamp", "Cab lampbox", "Cab bezel", "Cab lines", "Cab trim", "Cab inside", "Cab seats", "Cab visors", "Lamp bowls", "Lamp bulbs", "Lamp rims",
           "Door handles", "Wipers", "Roof markers")
UNSPRUNG = ("Axles", "Springs")


def walls_in(st) -> tuple:
    """The walls this truck carries: none, all perforated, or perforated with solid ones between the compartments."""
    if st["walls"] == "none" or st["shell"] == "full":
        return ()
    if st["walls"] == "baffled":
        return tuple(f"Baffle {k}" for k in range(1, K.BAYS))
    return tuple(f"Bulkhead {k}" if k in K.SOLID else f"Baffle {k}" for k in range(1, K.BAYS))


def pose(st) -> dict:
    """{object: its 4x4 matrix in the world} for everything on the truck that is shown."""
    r, s = root(st), sprung(st)
    out = {n: s for n in SPRUNG + (CUT_ONLY if st["shell"] == "cut" else FULL_ONLY) + walls_in(st)}
    out.update({n + " bores": s for n in walls_in(st) if n.startswith("Baffle")})
    cab = tractor(st)
    out.update({n: cab for n in TRACTOR} | {n: r for n in UNSPRUNG})
    for key, (x, y, _, _) in G.WHEELS.items():
        m = r @ T((x, y, G.AXLE_Z), rx(-st["spin"]))
        out.update({f"Wheel {key} {piece}": m for piece in ("tyre", "rim", "lug nuts")})
    if st["fuel"]:
        out["Fuel"] = s
    return out


# ---------------------------------------------------------------- what the claims are measured on


@functools.lru_cache(maxsize=None)
def _points(name) -> np.ndarray:
    make = {"Cab paint": lambda: G.cab()["paint"][0], "Barrel cut": lambda: G.barrel(True)[0], "Barrel": lambda: G.barrel(False)[0], "Front head cut": lambda: G.head(True, True)[0],
            "Front head": lambda: G.head(True, False)[0], "Hatches": lambda: G.hatches()[0], "Trailer frame": lambda: G.trailer_frame()[0], "Weld seams cut": lambda: G.beads(True)[0]}
    if name.startswith("Baffle"):
        return G.wall(int(name[-1]), True)[0]
    if name.startswith("Bulkhead"):
        return G.wall(int(name[-1]), False)[0]
    if name.startswith("Wheel"):
        _, key, piece = name.split(" ", 1)[0], name.split(" ", 1)[1].rsplit(" ", 1)[0], "tyre"
        x, y, side, dual = G.WHEELS[key]
        return G.wheel_pieces(dual)[piece][0] * (side, 1, 1)
    return make[name]()


def _y(lo, hi):
    return ((1, lo, hi),)


ALL = ()
BAY = K.LENGTH / K.BAYS
# {subject: ((object, limits in the object's own frame as (axis, from, to)), ...)}
GROUPS = {
    "tanker": (("Cab paint", ALL), ("Barrel cut", ALL), ("Barrel", ALL)),
    "front fuel": (("Fuel", _y(-2.8, 0.3)),),
    "truck front": (("Cab paint", ALL), ("Barrel cut", _y(-1.6, 0.1)), ("Barrel", _y(-1.6, 0.1))),
    "cab": (("Cab paint", ALL),),
    "empty bore": (("Barrel cut", _y(-6.8, -2.2)),),
    "wave": (("Fuel", _y(-4.6, 0.3)),),
    "slam": (("Fuel", _y(-1.5, 0.3)),),
    "front wall": (("Front head cut", ALL),),
    "fuel": (("Fuel", ALL),),
    "near fuel": (("Fuel", _y(-3.9, 0.3)),),
    "warm fuel": (("Fuel", _y(-1.75, -0.05)),),
    "gap": (("Barrel cut", ((1, -3.0, 0.0), (2, G.TZ + 0.60, G.TZ + 1.0))),),
    "bay fuel": (("Fuel", _y(-2 * BAY - 0.9, -BAY + 0.9)),),
    "bays": (("Fuel", _y(-2.25 * BAY, 0.3)),),
    "low opening": (("Baffle 1", ((0, K.CUT_X, 0.36), (2, G.TZ - 0.90, G.TZ - 0.50))),),
    "wall one": (("Baffle 1", ALL),), "wall two": (("Baffle 2", ALL),), "wall three": (("Baffle 3", ALL),),
    "solid wall": (("Bulkhead 2", ALL),),
    "hatches": (("Hatches", ALL),), "near hatch": (("Hatches", _y(-5.3, -4.4)),),
    "petrol side": (("Fuel", _y(-2 * BAY, -2 * BAY + 1.2)),), "diesel side": (("Fuel", _y(-2 * BAY - 1.2, -2 * BAY)),),
    "diesel edge": (("Fuel", _y(-2 * BAY - 0.7, -2 * BAY)),),
    "left wheels": tuple((f"Wheel dual {k} left tyre", ALL) for k in (3, 4)),
}


def group(st, name) -> list:
    shown = pose(st)
    return [(o, lim) for o, lim in GROUPS[name] if o in shown]


def inside(V, limits):
    on = np.ones(len(V), bool)
    for ax, lo, hi in limits:
        on &= (V[:, ax] >= lo) & (V[:, ax] <= hi)
    return V[on]


@functools.lru_cache(maxsize=None)
def _cells():
    """The solver field's own grid and which of its cells lie in the sawn tank."""
    b = bake("bare")
    ax = [b["origin"][i] + b["voxel"] * np.arange(b["q"].shape[i + 1]) for i in range(3)]
    X, Y, Z = np.meshgrid(*ax, indexing="ij")
    return ax, K.container(X, Y, Z) < 0


@functools.lru_cache(maxsize=64)
def fuel_cloud(key) -> np.ndarray:
    """The fuel's outline without its smooth skin: the lowest and highest wet cell of every column (within a cell, 4.5 cm, of the mesh the
    renderer measures, at a hundredth of its cost)."""
    (x, y, z), tank = _cells()
    out = []
    for part in key[1] if key[0] == "still" else (key,):
        if key[0] == "still":
            y0, y1, height, tilt, _ = part
            mid = (max(y0, -K.LENGTH) + min(y1, 0.0)) / 2
            wet = z[None, None] < (height + (y - mid) * math.tan(tilt))[None, :, None]
        else:
            mode, frame, y0, y1 = part
            wet = field(mode, frame) < 0
        wet = wet & tank & ((y >= y0) & (y <= y1))[None, :, None]
        i, j = np.nonzero(wet.any(2))
        for k in (np.argmax(wet, 2), wet.shape[2] - 1 - np.argmax(wet[:, :, ::-1], 2)):
            out.append(np.stack([x[i], y[j], z[k[i, j]] + G.TZ], 1))
    return np.concatenate(out)


def group_points(st, name) -> np.ndarray:
    """The subject's world points, from the geometry alone."""
    P, out = pose(st), []
    for o, lim in group(st, name):
        V = inside(fuel_cloud(st["fuel"]) if o == "Fuel" else _points(o), lim)
        if len(V):
            out.append(V @ P[o][:3, :3].T + P[o][:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3))


def gap_centre(st) -> np.ndarray:
    """The middle of the empty strip in the pane of the cut, between the resting fuel and the roof (the ring lies on it)."""
    top = K.B * math.sqrt(1 - (K.CUT_X / K.A) ** 2)
    return (sprung(st) @ (K.CUT_X, -1.55, G.TZ + (K.level_z(st["level"]) + top) / 2, 1.0))[:3]


# ---------------------------------------------------------------- seats and clearances


def _j(a, b, clearance=0.0, why=""):
    return dict(a=a, b=b, clearance=clearance, why=why)


ANCHORS = ("road",)
WHEEL_PARTS = tuple("wheel_" + k.replace(" ", "_") for k in G.WHEELS)
JOINTS = [
    *[_j(w, "road") for w in WHEEL_PARTS if "right" in w], *[_j(w, "axles") for w in WHEEL_PARTS],
    _j("axles", "springs"), _j("springs", "tractor_frame"), _j("springs", "trailer_frame"), _j("tank", "trailer_frame"), _j("trailer_frame", "fifth_wheel"), _j("fifth_wheel", "tractor_frame"),
    _j("baffles", "tank"), _j("bulkheads", "tank"), _j("hatches", "tank"), _j("overturn_rails", "tank"), _j("walkway", "tank"), _j("vapour_line", "tank"), _j("ladder", "tank"), _j("landing_gear", "tank"),
    _j("valves", "tank"), _j("saddle_bolts", "trailer_frame"), _j("trailer_fenders", "trailer_frame"), _j("lamps", "trailer_frame"), _j("cab", "tractor_frame"), _j("bumper", "tractor_frame"),
    _j("mirrors", "cab"), _j("side_tanks", "tractor_frame"), _j("steps", "side_tanks"), _j("exhaust", "tractor_frame"), _j("cab_guard", "tractor_frame"), _j("air_lines", "cab_guard"), _j("air_lines", "tank"),
    _j("drive_fenders", "tractor_frame"), _j("mud_flaps", "trailer_fenders"), _j("mud_flaps", "drive_fenders"),
]
# pressed, welded, bolted or strapped together, or sliding one in the other (the springs' tops in the frame's cups)
SEATS = {frozenset((j["a"], j["b"])) for j in JOINTS if "road" not in (j["a"], j["b"])} | {
    frozenset(p) for p in [("vapour_line", "hatches"), ("cab_guard", "exhaust"), ("steps", "cab"), ("side_tanks", "cab"), ("exhaust", "cab"), ("cab_guard", "cab"), ("axles", "tractor_frame")]}


def joints(st) -> list:
    """The seats that hold at this moment (a truck going over keeps its right-hand tyres on the road only)."""
    if st["roll"]:  # the duals' shoulders carry it; the narrower steer tyre hangs off its axle
        return [j for j in JOINTS if (j["a"], j["b"]) != ("wheel_steer_right", "road")]
    return JOINTS + [_j(w, "road") for w in WHEEL_PARTS if "left" in w]


# ---------------------------------------------------------------- the physics gate


def tanker_physics() -> dict:
    """The set-up's own numbers, and that the bakes show what the film says they show."""
    p, d = [], {}
    d["gallons"] = round(K.gallons())
    if not 9000 <= K.gallons() <= 9500:
        p.append(f"{K.gallons():.0f} gallons is not a petrol trailer's 9,000-9,500")
    d["still_level_share"] = round(float((math.asin(K.level_z(K.FILL) / K.B) + K.level_z(K.FILL) / K.B * math.sqrt(1 - (K.level_z(K.FILL) / K.B) ** 2)) / math.pi + 0.5), 3)
    for m in MODES:
        n = bake(m)["note"]
        d[m] = {"frames": bake_frames(m), "resolution": n["resolution_max"], "bake_seconds": n["bake_seconds"], "volume_share_raw": n.get("volume_share_raw")}
    # through the bare tank's first wave: under a longer hard stop the fuel leaks forward through the holes and both tanks end up leaning alike
    a, b = 14, 44
    bare, held = front_height("bare"), front_height("baffled")
    d["front_wall_wet_max"] = {"bare": round(float(bare[a:b].max()), 2), "baffled": round(float(held[a:b].max()), 2)}
    if bare[a:b].max() < 0.6:
        p.append("the bare tank's wave never climbs the front head")
    shift = {m: float((bake(m)["com"][a:b, 1].max() - bake(m)["com"][0, 1])) for m in MODES}
    d["fuel_shift_m"] = {k: round(v, 2) for k, v in shift.items()}
    if shift["baffled"] > 0.75 * shift["bare"]:
        p.append(f"the walls hold back too little: the fuel's middle moves {shift['baffled']:.2f} m, {shift['bare']:.2f} m without them")
    return dict(status="FAIL" if p else "PASS", problems=p, **d)
