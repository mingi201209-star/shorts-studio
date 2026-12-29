"""Shared garage props for EP.81+: what stands along the walls, with the things that make each one what it is.

EP.79's reviews said the boxes and drums were plain (sync_set.garage(): boxes and turned outlines). Here a tool chest has drawers in a
frame, rolled handles, a lock, rivets, stickers and castors that turn; a bench has boards on a welded frame, bolted down, and a vice; a drum
its hoops, its closing band with the bolt, its bungs; a tyre its grooves and its hollow inside.

- Every prop is a Kit: {material's key: [meshes]} in the prop's own real millimetres, standing on z = 0, its front toward -y (the lens's
  side), its middle at x = 0. Every body is a closed solid (params.solid_problems); nothing passes through anything else, and everything
  stands on something (params.floating): the tests hold both.
- garage_detail() sets them out where sync_set.garage() has its own, in metres and in the same form, {key: (V, F)}, so a renderer can
  take one for the other; garage_detail_materials() has a material for each key. No letters, no numbers on anything.

The geometry needs no Blender; the materials do (look.py), and so does build()."""

from __future__ import annotations

import math

import numpy as np

from benchmarks.detail import geom as G
from benchmarks.detail import params as P
from benchmarks.detail.params import LIFT
from benchmarks.muffler_drain.muffler_geom import join, moved, rot

BACK, LEFT, RIGHT, HIGH, ROOF = 4.30, -4.20, 7.90, 3.10, 2.75  # metres: the room, as sync_set has it


class Kit(dict):
    """{material's key: [meshes]} of one prop, millimetres."""

    def add(self, key, *meshes):
        self.setdefault(key, []).extend(meshes)
        return self

    def put(self, other, x=0.0, y=0.0, z=0.0, turn=0.0):
        """Another prop set down at x, y, z, turned `turn` degrees."""
        for key, meshes in other.items():
            self.add(key, *(_put(m, x, y, z, turn) for m in meshes))
        return self

    def meshes(self, scale: float = 1.0) -> dict:
        return {k: (lambda m: (m[0] * scale, m[1]))(join(*v)) for k, v in self.items()}

    def whole(self):
        """All of it as one mesh."""
        return join(*(m for v in self.values() for m in v))


# ---------------------------------------------------------------- the few shapes props are made of


def _put(mesh, x=0.0, y=0.0, z=0.0, turn=0.0):
    return moved(mesh, (x, y, z), rot("z", math.radians(turn)) if turn else None)


def _box(x0, y0, z0, x1, y1, z1, c=0.0):
    """A box with every edge cut by c: a bare one catches no light on its edges."""
    if c <= 0:
        return G.plate([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(0, 1, 2, 3)], z0, z1)
    c = min(c, 0.3 * min(x1 - x0, y1 - y0, z1 - z0))
    return G.plate([(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)], [tuple(range(8))], z0, z1, c)


def _front(points, faces, y0, y1, c=0.0):
    """A flat piece that faces the front: its outline in (x, z), from y0 to y1."""
    V, F = G.plate(points, faces, -y1, -y0, c)
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1), F


def _side(points, faces, x0, x1, c=0.0):
    """A profile in (y, z) drawn along x."""
    V, F = G.plate(points, faces, x0, x1, c)
    return V[:, [2, 0, 1]], F


def _strip(outer, inner):
    """(points, faces) of a bent sheet between two lines of points."""
    n = len(outer)
    return [*outer, *inner], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]


def _rod(a, b, r, n=8):
    return G._tube([a, b], r, n)[0]


def _way(points, step=12.0):
    """A smooth way through a few points whose first and last pieces stay straight, so that its ends stand square on what they meet."""
    return np.concatenate([[points[0]], G.hose_path(points[1:-1], step), [points[-1]]])


def _bent(points, r, n=8, step=12.0):
    """A bar bent through a few points."""
    return G._tube(_way(points, step), r, n)[0]


def _drawn(path, radii, n=10):
    """A round bar that gets thicker and thinner along its way."""
    (V, F), _ = G._tube(path, 1.0, n)
    C = np.repeat(np.asarray(path, float), n, 0)
    return C + (V - C) * np.repeat(np.asarray(radii, float), n)[:, None], F


def _weld(a, b, r=3.2, seed=0, pitch=None):
    """A weld bead from a to b, lying against what it joins: one round scale after another, none quite like the last."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    k = max(2, int(np.linalg.norm(b - a) / (pitch or 1.7 * r)))
    rng = np.random.default_rng(seed + int(abs(a).sum()))
    t = np.sort(np.concatenate([(np.arange(k) + 0.42) / k, (np.arange(k) + 0.96) / k]))
    radii = np.where(np.arange(2 * k) % 2 == 0, r, 0.80 * r) * rng.uniform(0.90, 1.0, 2 * k)
    return _drawn(a + (b - a) * np.concatenate([[0.0], t])[:, None], np.concatenate([[0.55 * r], radii]), 6)


def _dome(r, h, n=8):
    """A rivet's head on z = 0."""
    return G.Skin().rings(G._even(n), [(r, 0.0), (0.92 * r, 0.45 * h), (0.55 * r, 0.88 * h)]).bottom().top(h).mesh()


def _facing(mesh, x, y, z):
    """Something built upward (a rivet, a bolt's head) set on a face that looks to the front."""
    return moved(mesh, (x, y, z), rot("x", math.pi / 2))


def _head(d, turn=0.3):
    """A bolt's head for the back of the picture: a hexagon and its chamfer, 26 faces (geom.hex_bolt is for close-ups)."""
    S = P.size(d)
    six, ring = G._even(6), G._even(12)
    return G.Skin().ring(six, S.flats / math.sqrt(3), 0.0).ring(six, S.flats / math.sqrt(3), 0.80 * S.head).ring(ring, 0.475 * S.flats, S.head).bottom().top().mesh(turn=turn)


def _rounded(w, d, r, k=3):
    """A rectangle with round corners, w by d, about the origin."""
    q = np.linspace(0, math.pi / 2, k + 1)
    return [(sx * (w / 2 - r) + r * math.cos(a + turn), sy * (d / 2 - r) + r * math.sin(a + turn))
            for sx, sy, turn in ((1, 1, 0.0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 1.5 * math.pi)) for a in q]


def _patch(r, a0, a1, z0, z1, t=0.4, n=8):
    """Something thin lying on a round side: a sticker on a drum. Degrees; 270 looks to the front. (n sides that match the sides of what it
    lies on, or it cuts their corners.)"""
    q, z = np.radians(np.linspace(a0, a1, n + 1)), (z0, z1)
    skins = [np.array([(s * math.cos(a), s * math.sin(a), h) for a in q for h in z]) for s in (r + t, r)]
    return G._walled(*skins, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)])


# ---------------------------------------------------------------- castors, drawers, the tool chest


def castor(h=130.0, r=50.0, w=34.0) -> Kit:
    """A swivelling castor under z = 0, its wheel's foot at z = -h: plate and bolts, swivel, fork, tyre on its hub, axle bolt and nut."""
    out, n, back = Kit(), 24, 22.0
    out.add("bright steel", _box(-45, -40, -6, 45, 40, 0, 1.2))
    down = rot("x", math.pi)
    out.add("bright steel", *(moved(_head(8), (x, y, -6 - LIFT), down) for x in (-32, 32) for y in (-28, 28)))
    top = -6 - LIFT - 14
    out.add("bright steel", G._solid([(24, top), (29, top + 3), (29, top + 10), (25, top + 14)], 20))
    yoke = top - LIFT
    out.add("bright steel", _box(-(w / 2 + 8), -24, yoke - 6, w / 2 + 8, 34, yoke, 1.0))
    axle = -h + r
    cheek = [(-22, yoke - 6 - LIFT), (32, yoke - 6 - LIFT), (back + 15, axle + 4), (back + 9, axle - 13), (back - 9, axle - 13), (back - 15, axle + 4)]
    for s in (1, -1):
        out.add("bright steel", _side(cheek, [tuple(range(6))], *sorted((s * (w / 2 + 4), s * (w / 2 + 8))), 0.8))
    rim, e = 0.62 * r, w / 2
    out.add("rubber", _put(G._turned(G._loop([(rim, -e + 4), (0.88 * r, -e + 1), (0.97 * r, -e + 4), (r, -e + 9), (r, e - 9), (0.97 * r, e - 4), (0.88 * r, e - 1), (rim, e - 4)], n), "x"), 0, back, axle))
    hub = [(13, -e - 4 + LIFT), (13, -e + 3), (rim - LIFT, -e + 7), (rim - LIFT, e - 7), (13, e - 3), (13, e + 4 - LIFT)]
    out.add("bright steel", _put(G._turned(G._solid(hub, n), "x"), 0, back, axle))
    out.add("bright steel", _put(G._turned(_head(10), "x"), e + 8 + LIFT, back, axle), _put(moved(G.hex_nut(10, thread="none", detail=0.25, axis="x"), R=rot("z", math.pi)), -e - 8 - LIFT, back, axle))
    return out


def _drawer(w, h, t=20.0) -> Kit:
    """A drawer's front, w by h, standing on z = 0, its back at y = t, with a rolled handle along its top."""
    out = Kit().add("chest", _box(-w / 2, 0, 0, w / 2, t, h, 2.2))
    z = h - 9.0
    lip = _strip([(-LIFT, z), (-15, z), (-19.6, z - 2.6), (-21, z - 8), (-19, z - 13)], [(-LIFT, z - 2.6), (-14, z - 2.6), (-16.8, z - 4.3), (-17.8, z - 8), (-16.4, z - 11.6)])
    return out.add("bright steel", _side(*lip, -w / 2 + 16, w / 2 - 16))


def _cabinet(w, d, z0, z1, openings, side=26.0, rivets=0.0) -> Kit:
    """A steel cabinet: its body, a frame on its front, a drawer in every opening (z from, z to), rivets down both sides every so many mm."""
    t = 18.0
    out = Kit().add("chest", _box(-w / 2, t, z0, w / 2, d, z1, 3.0))
    xs = (-w / 2, -w / 2 + side, w / 2 - side, w / 2)
    zs = [z0, *(v for o in openings for v in o), z1]
    pts = [(x, z) for z in zs for x in xs]
    cells = [(4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4) for i in range(len(zs) - 1) for j in range(3) if not (i % 2 and j == 1)]
    out.add("chest", _front(pts, cells, 0.0, t - LIFT, 1.2))
    for lo, hi in openings:
        out.put(_drawer(w - 2 * side - 5, hi - lo - 5, t - LIFT + 2), 0, -2, lo + 2.5)
    if rivets:
        for z in np.arange(z0 + 0.6 * rivets, z1 - 10, rivets):
            out.add("chest", *(_facing(_dome(4.2, 2.4), s * (w / 2 - side / 2), -LIFT, z) for s in (1, -1)))
    return out


def tool_chest(w=780.0, d=520.0) -> Kit:
    """A roller cabinet with a top chest on it."""
    out = _cabinet(w, d, 130.0, 960.0, [(158, 378), (392, 548), (562, 718), (732, 888)], rivets=74.0)
    top = Kit().put(_cabinet(w - 60, d - 40, 960.0 + LIFT, 1300.0, [(984, 1078), (1090, 1174), (1186, 1270)], 24.0))
    top.add("chest", _box(-w / 2 + 24, -6, 1300 + LIFT, w / 2 - 24, d - 34, 1350, 7.0))
    for x in (-190, 190):  # its draw latches
        top.add("bright steel", _box(x - 15, -5 - LIFT, 1273, x + 15, -LIFT, 1298, 1.2), _rod((x - 11, -7.6 - 2 * LIFT, 1284), (x + 11, -7.6 - 2 * LIFT, 1284), 2.6, 6))
    out.put(top, 0, 20, 0)
    # the lock, the handle it is pushed by, stickers (plain shapes)
    out.add("bright steel", _facing(G._solid([(13, 0.0), (13, 4.0), (11, 6.0)], 18), w / 2 - 90, -LIFT, 924), _front([(w / 2 - 91.5, 917), (w / 2 - 88.5, 917), (w / 2 - 88.5, 931), (w / 2 - 91.5, 931)], [(0, 1, 2, 3)], -7.2, -6 - 2 * LIFT))
    x, y0, y1, z = w / 2 + LIFT, 100.0, 420.0, 800.0
    for y in (y0, y1):
        out.add("bright steel", _put(G._turned(G._solid([(24, 0.0), (24, 4.0), (21, 6.0)], 18), "x"), x, y, z))
    out.add("bright steel", _bent([(x + 6 + LIFT, y0, z), (x + 34, y0, z), (x + 52, y0 + 20, z), (x + 52, y1 - 20, z), (x + 34, y1, z), (x + 6 + LIFT, y1, z)], 9.5, 10, 16.0))
    face = -2 - LIFT
    card = [(-250, 190), (-120, 184), (-117, 250), (-247, 256)]
    out.add("sticker a", _front(card, [(0, 1, 2, 3)], face - 0.4, face))
    out.add("sticker b", _front([(-245, 206), (-119, 200), (-118, 222), (-244, 228)], [(0, 1, 2, 3)], face - 0.8 - LIFT, face - 0.4 - LIFT))
    out.add("sticker c", _front([(200 + 34 * math.cos(a), 462 + 34 * math.sin(a)) for a in G._even(20)], [tuple(range(20))], face - 0.4, face))
    out.add("sticker b", _front([(-60, 640), (30, 632), (-10, 690)], [(0, 1, 2)], face - 0.4, face))
    for x in (-w / 2 + 60, w / 2 - 60):
        for y in (80, d - 90):
            out.put(castor(), x, y, 130 - LIFT)
    return out


def toolbox(w=470.0, d=210.0) -> Kit:
    """A hand toolbox: body, lid with a sloped top, latches, a tube handle in its two brackets."""
    out = Kit().add("chest", _box(-w / 2, 0, 0, w / 2, d, 150, 3))
    out.add("chest", _side([(-3, 150 + LIFT), (d + 3, 150 + LIFT), (d + 3, 172), (d - 46, 204), (46, 204), (-3, 172)], [tuple(range(6))], -w / 2 - 3, w / 2 + 3, 2.0))
    for x in (-150, 150):
        out.add("bright steel", _box(x - 16, -4 - LIFT, 118, x + 16, -LIFT, 148, 1.0), _box(x - 11, -7 - 2 * LIFT, 128, x + 11, -4 - 2 * LIFT, 160, 0.8))
    for x in (-95, 95):
        out.add("bright steel", _box(x - 6, d / 2 - 14, 204 + LIFT, x + 6, d / 2 + 14, 232, 1.5))
    return out.add("rubber", _rod((-89 + LIFT, d / 2, 220), (89 - LIFT, d / 2, 220), 11, 12))


# ---------------------------------------------------------------- the workbench and its vice


def workbench(w=2340.0, d=680.0) -> Kit:
    """Six boards on a welded steel frame bolted to the floor: gussets, a shelf of boards below, a drawer cabinet hung under one end."""
    rng = np.random.default_rng(5)
    out, legs, under, over = Kit(), (-w / 2 + 80, 0.0, w / 2 - 80), 770.0, 820.0
    front, back = 35.0, d - 95.0
    for i, x in enumerate(legs):
        for y in (front, back):
            out.add("dark steel", _box(x - 65, y - 30, 0, x + 65, y + 100, 8, 1.5), _box(x - 35, y, 8 + LIFT, x + 35, y + 70, under - LIFT, 5.0))
        for dx in (-50, 50):
            out.add("bright steel", _put(G.washer(d=12, detail=0.35), x + dx, front - 14, 8 + LIFT), _put(_head(12), x + dx, front - 14, 10.5 + 2 * LIFT))
        out.add("dark steel", _weld((x - 32, front - 3.4, 8 + 3.4), (x + 32, front - 3.4, 8 + 3.4), 3.2, i), _weld((x - 30, front - 0.7, under), (x + 30, front - 0.7, under), 3.2, i + 9))  # (in the groove their cut edges make)
        for s in (1, -1):
            if (i, s) in ((0, -1), (2, 1), (0, 1)):  # (nothing beyond the ends; the drawers hang beside the first leg)
                continue
            out.add("dark steel", _front([(x + s * (35 + LIFT), under - LIFT), (x + s * 118, under - LIFT), (x + s * 118, under - 14), (x + s * 49, under - 84), (x + s * (35 + LIFT), under - 84)], [tuple(range(5))], front + 30, front + 36, 0.8))
            out.add("dark steel", _weld((x + s * (35 + 3.4), front + 26.5, under - 80), (x + s * (35 + 3.4), front + 26.5, under - 6), 3.0, i + 20))
        out.add("dark steel", _box(x - 20, front + 70 + LIFT, 160, x + 20, back - LIFT, 200, 2.5))  # what the shelf lies on
    for y in (front, back):
        out.add("dark steel", _box(-w / 2 + 20, y, under, w / 2 - 20, y + 70, over, 4.0))
    rails = (*legs, -w / 4, w / 4)
    for x in rails:
        out.add("dark steel", _box(x - 20, front + 70 + LIFT, under + 8, x + 20, back - LIFT, over, 2.5))
    wide = (d - 5 * 3.0) / 6
    for k in range(6):
        y, t = k * (wide + 3.0), 68.0 + float(rng.uniform(-0.5, 0.5))
        out.add("bench wood", _box(-w / 2 + float(rng.uniform(0, 8)), y, over + LIFT, w / 2 - float(rng.uniform(0, 8)), y + wide, over + t, 3.5))
        for x in rails:
            out.add("dark steel", _put(_dome(9.5, 3.2, 10), x + float(rng.uniform(-4, 4)), y + wide / 2, over + t + LIFT))
    for k in range(4):
        y = front + 76 + k * 118.0
        out.add("bench wood", _box(-w / 2 + 40, y, 200 + LIFT, w / 2 - 40, y + 114, 232 + float(rng.uniform(-1, 1)), 2.5))
    hung = _cabinet(560, 470, 548, under - LIFT, [(562, 652), (664, 754)], 20.0)
    return out.put(hung, -w / 2 + 80 + 35 + 290, front + 12, 0)


def vice() -> Kit:
    """An engineer's vice on its swivel base, jaws a finger's breadth open."""
    out = Kit().add("vice", G._solid([(86, 0), (88, 2), (88, 16), (86, 18), (57, 18), (51, 24), (51, 40)], 32))
    for a in (30, 150, 270):
        out.add("bright steel", _put(_head(12), 72 * math.cos(math.radians(a)), 72 * math.sin(math.radians(a)), 18 + LIFT))
    low, gap = 40 + LIFT, 30.0
    fixed = [(10, low), (74, low), (92, 74), (62, 112), (10, 112), (52, 172), (10, 172)]
    out.add("vice", _side(fixed, [(0, 1, 2, 3, 4), (4, 3, 5, 6)], -54, 54, 3.5))
    jaw = [(-98, 52), (-gap, 52), (-gap, 112), (-92, 112), (-106, 98), (-106, 64), (-gap, 172), (-80, 172)]
    out.add("vice", _side(jaw, [(0, 1, 2, 3, 4, 5), (3, 2, 6, 7)], -54, 54, 3.5))
    out.add("bright steel", _box(-30, -gap + LIFT, 60, 30, 10 - LIFT, 104, 2.0))  # the slide between them
    for y0, y1 in ((-gap + LIFT, -gap + 8), (2, 10 - LIFT)):
        out.add("bright steel", _box(-62, y0, 136, 62, y1, 171, 1.0))
    out.add("bright steel", _facing(G._solid([(15, 0.0), (15, 22.0), (19, 25.0), (19, 34.0)], 20), 0, -106 - LIFT, 81))
    bar = np.array([math.cos(0.38), 0.0, math.sin(0.38)])
    at = np.array([0.0, -106 - 34 - 6.5 - 2 * LIFT, 81.0])
    out.add("bright steel", _rod(at - 92 * bar, at + 92 * bar, 6.5, 10), _facing(G._solid([(19, 0.0), (19, 5.0), (15, 8.0)], 20), 0, at[1] - 6.5 - LIFT, 81))
    ball = G._ball(10.0, 12, 8)
    return out.add("bright steel", *(moved(ball, at + s * (92 + 10 + LIFT) * bar) for s in (1, -1)))


# ---------------------------------------------------------------- tyres and their rack


def tyre(r=315.0, half=105.0, detail=1.0, axis="z") -> tuple:
    """A tyre by its middle: hollow, with beads, a rim guard, four ribs and cut shoulders."""
    n = G._many(96, detail, 36, 4)
    q = G._even(n)
    lug = 1.0 - 0.020 * (np.arange(n) % 4 == 0)
    h = half
    side = [(0.600 * r, 0.70 * h), (0.615 * r, 0.84 * h), (0.680 * r, 0.93 * h), (0.775 * r, 1.00 * h), (0.850 * r, 0.985 * h), (0.862 * r, 1.005 * h), (0.885 * r, 0.985 * h), (0.925 * r, 0.93 * h)]
    skin = G.Skin()
    for a, b in side:
        skin.ring(q, a, -b)
    crown = [(0.972 * r * lug, 0.80 * h), (0.993 * r * lug, 0.60 * h), (0.972 * r, 0.57 * h), (0.972 * r, 0.50 * h), (0.997 * r, 0.47 * h), (r, 0.075 * h), (0.975 * r, 0.05 * h)]
    for a, b in crown:
        skin.ring(q, a, -b)
    for a, b in crown[::-1]:
        skin.ring(q, a, b)
    for a, b in side[::-1]:
        skin.ring(q, a, b)
    for a, b in ((0.640 * r, 0.72), (0.775 * r, 0.86), (0.900 * r, 0.72), (0.945 * r, 0.45), (0.945 * r, -0.45), (0.900 * r, -0.72), (0.775 * r, -0.86), (0.640 * r, -0.72)):
        skin.ring(q, a, b * h)
    return skin.round().mesh(axis)


def tyre_stack(count=3, seed=1, detail=0.42) -> Kit:
    """Tyres lying on each other, none quite over the next."""
    rng, out = np.random.default_rng(seed), Kit()
    for k in range(count):
        out.add("rubber", _put(tyre(detail=detail), *(float(v) for v in rng.uniform(-16, 16, 2)), 105.525 + k * (2 * 105.525 + LIFT), float(rng.uniform(0, 90))))
    return out


def tyre_rack(w=1500.0, d=480.0, tyres=6, detail=0.42) -> Kit:
    """A wheeled rack with two rows of tyres standing on round rails: square tube, welded, capped."""
    out, a = Kit(), 22.0
    posts, levels = (-w / 2, w / 2), (160.0, 860.0, 1484.0)
    for x in posts:
        for y in (a, d - a):
            out.add("rack paint", _box(x - a, y - a, 110, x + a, y + a, 1520, 3.0))
            out.add("rubber", _box(x - a - 1, y - a - 1, 1520 + LIFT, x + a + 1, y + a + 1, 1527, 2.0))
            out.put(castor(110 - LIFT, 40, 28), x, y, 110 - LIFT, 180 if x < 0 else 0)
        for z in levels:
            out.add("rack paint", _box(x - 18, 2 * a + LIFT, z - 18, x + 18, d - 2 * a - LIFT, z + 18, 2.5))
            for y, s in ((2 * a, 1), (d - 2 * a, -1)):
                out.add("rack paint", _weld((x - 16, y + s * 3.4, z + 18 + 3.4), (x + 16, y + s * 3.4, z + 18 + 3.4), 3.0, int(z)))
    reach, rail = 0.5 * d - 82.0, 17.0
    for z in levels[:2]:
        up = z + 18 + LIFT + rail
        for y in (82.0, d - 82.0):
            out.add("rack paint", _rod((-w / 2 - 14, y, up), (w / 2 + 14, y, up), rail, 14))
        seat = up + math.sqrt((315 + rail + LIFT) ** 2 - reach**2)
        for k in range(tyres):
            out.add("rubber", _put(moved(tyre(detail=detail, axis="x"), R=rot("x", 0.37 * k)), (k - (tyres - 1) / 2) * 238.0, d / 2, seat))
    return out


# ---------------------------------------------------------------- drums and cans


def drum(key="tin", r=290.0, h=880.0, band="bright steel", sticker="sticker a") -> Kit:
    """A steel drum: rolled chimes, two hoops, ribs, a sunk lid with its bungs, a closing band drawn tight by a bolt, its seam."""
    n = 48
    line = [(r - 6, 0), (r + 3, 0), (r + 6, 3), (r + 6, 12), (r, 18), (r, 52), (r + 4, 60), (r, 68)]
    hoops = (0.345 * h, 0.665 * h)
    for z in hoops:
        line += [(r, z - 24), (r + 8, z - 17), (r + 13, z - 7), (r + 13, z + 7), (r + 8, z + 17), (r, z + 24)]
    line += [(r, h - 68), (r + 4, h - 60), (r, h - 52), (r, h - 18), (r + 6, h - 12), (r + 6, h - 3), (r + 3, h), (r - 6, h), (r - 9, h - 17)]
    out = Kit().add(key, G._solid(line, n))
    lid = h - 17 + LIFT
    for x, y, a in ((165, -40, 36.0), (-170, 50, 21.0)):
        out.add("bright steel", _put(G._solid([(a, 0), (a, 3), (a - 3, 5)], 24), x, y, lid), _put(G.hex_bolt(8, 0, flats=1.15 * a, head=8.0, detail=0.35, turn=0.4), x, y, lid + 5 + LIFT))
    a, b = r + 6 + LIFT, r + 9
    out.add(band, G._loop([(a, h - 15), (b, h - 15), (b + 2, h - 10), (b + 2, h - 5), (b, h), (a, h)], n))
    y, z = -(b + 2) - 11, h - 7.5
    on = lambda x: -(b + 2) - LIFT + abs(x) * math.tan(math.pi / n)  # (the band's own side there)  # noqa: E731
    for x0, x1 in ((-26, -16), (16, 26)):
        out.add(band, G.plate([(x0, y - 11), (x1, y - 11), (x1, on(x1)), (x0, on(x0))], [(0, 1, 2, 3)], z - 8, z + 8, 1.2))
    out.add(band, _rod((-16 + LIFT, y - 1, z), (16 - LIFT, y - 1, z), 4.2, 8), _put(moved(G._turned(_head(8), "x"), R=rot("z", math.pi)), -26 - LIFT, y - 1, z), _put(G.hex_nut(8, thread="none", detail=0.25, axis="x"), 26 + LIFT, y - 1, z))
    s = math.radians(240)  # (one of its corners)
    for z0, z1 in ((72, hoops[0] - 28), (hoops[0] + 28, hoops[1] - 28), (hoops[1] + 28, h - 72)):
        c, q = (r + 2.4 + LIFT) * math.cos(s), (r + 2.4 + LIFT) * math.sin(s)
        out.add(key, _weld((c, q, z0), (c, q, z1), 2.3, 3, 11.0))
    if sticker:
        out.add(sticker, _patch(r + LIFT, 262.5, 300, hoops[0] + 62, hoops[0] + 202, 0.5, 5))
        out.add("sticker b", _patch(r + 0.5 + 2 * LIFT, 262.5, 300, hoops[0] + 78, hoops[0] + 108, 0.5, 5))
    return out


def paint_can(r=82.0, h=190.0, key="tin", bail=True) -> Kit:
    """A round can: rolled rims, a lid pressed into its groove, a wire handle hanging in its two ears."""
    out = Kit().add(key, G._solid([(r - 2, 0), (r + 2.5, 1), (r + 2.5, 5), (r, 8), (r, h - 9), (r + 2.6, h - 6), (r + 2.6, h - 1.5), (r + 1, h), (r - 4, h), (r - 6, h - 5), (r - 10, h - 5), (r - 12, h - 1.5), (0.6 * r, h - 1.5), (0.57 * r, h - 3)], 28))
    if bail:
        z = 0.80 * h
        for s in (1, -1):
            out.add("bright steel", _put(moved(_dome(8, 4), R=rot("y", s * math.pi / 2)), s * (r + LIFT), 0, z))
        q = np.linspace(0.0, math.pi, 11)
        w = r + 4 + 2 * LIFT + 2.0
        out.add("bright steel", G._tube([(w * math.cos(a), -(r + 5) * abs(math.sin(a)) ** 0.8, z - 0.52 * h * abs(math.sin(a))) for a in q], 1.7, 6)[0])
    return out


def oil_tin(w=170.0, d=92.0, h=245.0, key="tin grey", label="sticker c") -> Kit:
    """A flat oil tin: seamed top and bottom, a plain coloured field on its front, a strap handle, a screw cap on its neck."""
    out = Kit().add(key, G.plate(_rounded(w, d, 15), [tuple(range(16))], 5 + LIFT, h - 5 - LIFT))
    out.add(key, G.plate(_rounded(w + 5, d + 5, 17), [tuple(range(16))], 0, 5, 1.2), G.plate(_rounded(w + 5, d + 5, 17), [tuple(range(16))], h - 5, h, 1.2))
    y = -d / 2 - LIFT
    out.add(label, _front([(-w / 2 + 22, 48), (w / 2 - 22, 48), (w / 2 - 22, h - 52), (-w / 2 + 22, h - 52)], [(0, 1, 2, 3)], y - 0.5, y))
    out.add("sticker b", _front([(34 * math.cos(a), h / 2 + 6 + 34 * math.sin(a)) for a in G._even(24)], [tuple(range(24))], y - 1.0 - LIFT, y - 0.5 - LIFT))
    q = G._even(24)
    out.add(key, _put(G._solid([(15, 0), (15, 6)], 24), w / 2 - 36, 0, h + LIFT))
    cap = G.Skin().ring(q, 17.0, 0).ring(q, 17.0 - 0.9 * (np.arange(24) % 2), 1.5).ring(q, 17.0 - 0.9 * (np.arange(24) % 2), 13).ring(q, 14.5, 15).bottom().top().mesh()
    out.add("bright steel", _put(cap, w / 2 - 36, 0, h + 6 + 2 * LIFT))
    strap = [(-66, h + LIFT), (-60, h + 20), (-46, h + 27), (0, h + 27), (14, h + 20), (20, h + LIFT)]
    inner = [(-62, h + LIFT), (-57, h + 18), (-45, h + 24), (-1, h + 24), (11, h + 18), (16, h + LIFT)]
    return out.add(key, _front(*_strip(strap, inner), -9, 9))


def oiler(key="tin") -> Kit:
    """A bench oil can: round body, long thin spout, the thumb lever."""
    out = Kit().add(key, G._solid([(47, 0), (52, 3), (52, 40), (49, 50), (26, 78), (13, 88), (11, 98)], 28))
    out.add("bright steel", G._solid([(13, 98 + LIFT), (14, 100), (14, 108), (12, 110)], 16))
    path = _way([(0, 0, 110 + LIFT), (0, 0, 121), (24, 0, 162), (74, 0, 216), (112, 0, 246), (120, 0, 252)], 14.0)
    out.add("bright steel", _drawn(path, np.linspace(7.0, 2.2, len(path)), 10))
    lever = _strip([(-14 - LIFT, 107), (-46, 116), (-72, 104), (-84, 72)], [(-14 - LIFT, 103.5), (-45, 112), (-69, 101), (-80, 71)])
    return out.add("bright steel", _front(*lever, -8, 8))


# ---------------------------------------------------------------- cartons, crates, the shelves


def carton(w=300.0, d=300.0, h=240.0) -> Kit:
    """A closed carton: two flaps that do not quite meet, tape over the gap and down the front."""
    out, t = Kit().add("cardboard", _box(-w / 2, 0, 0, w / 2, d, h, 2.0)), 3.2
    z = h + LIFT
    out.add("cardboard", _box(-w / 2, 0.5, z, w / 2, d / 2 - 1.6, z + t, 0.9), _box(-w / 2 + 1, d / 2 + 1.6, z, w / 2 - 1, d - 0.5, z + t, 0.9))
    v = min(25.0, 0.2 * d)
    # (the flaps meet along x: the tape runs with them, and folds down both ends; one more strip across, down the front)
    out.add("tape", _box(-w / 2 + 2, d / 2 - v, z + t + LIFT, w / 2 - 2, d / 2 + v, z + t + 0.5))
    return out.add("tape", _box(-v, -0.5 - LIFT, h - min(75.0, 0.4 * h), v, -LIFT, h - 2.0))


def slat_crate(w=330.0, d=330.0, h=240.0, rows=3) -> Kit:
    """An open wooden crate: slats nailed round four posts, a floor."""
    out, t, a = Kit(), 11.0, 26.0
    inner = (-w / 2 + t + LIFT, t + LIFT, w / 2 - t - LIFT, d - t - LIFT)
    for x in (inner[0], inner[2] - a):
        for y in (inner[1], inner[3] - a):
            out.add("crate", _box(x, y, 0, x + a, y + a, h - 6, 1.5))
    tall = (h - 10.0 * (rows - 1)) / rows
    for k in range(rows):
        z = k * (tall + 10.0)
        out.add("crate", _box(-w / 2, 0, z, w / 2, t, z + tall, 1.6), _box(-w / 2, d - t, z, w / 2, d, z + tall, 1.6))
        out.add("crate", _box(-w / 2, t + LIFT, z, -w / 2 + t, d - t - LIFT, z + tall, 1.6), _box(w / 2 - t, t + LIFT, z, w / 2, d - t - LIFT, z + tall, 1.6))
        out.add("dark steel", *(_facing(_dome(3.4, 1.2, 6), x, -LIFT, z + f * tall) for x in (-w / 2 + t + 10, w / 2 - t - 10) for f in (0.28, 0.72)))
    return out.add("crate", _box(inner[0] + a + LIFT, inner[1], 0, inner[2] - a - LIFT, inner[3], 10, 1.2))


def shelves(w=1900.0, d=500.0, h=2100.0, seed=77) -> Kit:
    """A bolted shelf of angle iron and folded trays, full of cartons, crates and cans."""
    rng, out = np.random.default_rng(seed), Kit()
    angle = [(0, 0), (40, 0), (40, 4), (4, 4), (4, 40), (0, 40)], [(0, 1, 2, 3), (0, 3, 4, 5)]
    for x, y, turn in ((-w / 2, 0, 0), (w / 2, 0, 90), (w / 2, d, 180), (-w / 2, d, 270)):
        out.add("dark steel", _put(G.plate(*angle, 0, h, 0.6), x, y, 0, turn))
    out.add("dark steel", _box(-20, 0, 0, 20, 4, h, 0.6), _box(-20, d - 4, 0, 20, d, h, 0.6))
    for z in (120.0, 560.0, 1000.0, 1440.0, 1880.0):
        for x0, x1 in ((-w / 2 + 4 + LIFT, -1.0), (1.0, w / 2 - 4 - LIFT)):
            out.add("dark steel", _box(x0, 4 + LIFT, z - 32, x1, d - 4 - LIFT, z, 2.0))
        for x in (-w / 2 + 22, 0.0, w / 2 - 22):
            out.add("bright steel", *(_facing(_head(8, turn=float(rng.uniform(0, 1))), x, -LIFT, z - 16 + s) for s in ((0,) if x else (-7.5, 7.5))))
        x, end = -w / 2 + 50, w / 2 - 50
        while x < end - 200:
            a, tall, kind = float(rng.uniform(165, 330)), float(rng.uniform(150, 330)), int(rng.integers(0, 7))
            a = min(a, end - x)
            if x < 0 < x + a:  # (over the joint between two trays: they are level)
                a = max(a, 40.0 - x)
            deep = float(rng.uniform(300, 400))
            top = min(tall, 300.0) if z < 1800 else tall
            y = 20 + float(rng.uniform(0, 45))
            if kind < 3:
                out.put(carton(a, deep, top), x + a / 2, y, z + LIFT)
            elif kind == 3:
                out.put(slat_crate(a, deep, min(top, 230.0), 3), x + a / 2, y, z + LIFT)
            elif kind < 6:
                r = min(90.0, a / 2 - 14)
                for yy, key in ((y + r + 8, "tin" if kind == 4 else "tin grey"), (y + 3 * r + 30, "tin grey")):
                    out.put(paint_can(r, min(top, 1.35 * r + 95), key), x + a / 2, yy, z + LIFT, float(rng.uniform(-50, 50)))
            else:
                out.put(oil_tin(min(170.0, a - 14), 92, 235, "tin grey" if rng.random() < 0.5 else "tin", "sticker c" if rng.random() < 0.5 else "sticker a"), x + a / 2, y + 60, z + LIFT, float(rng.uniform(-14, 14)))
            x += a + float(rng.uniform(18, 60))
    return out


def pallet(w=470.0, d=640.0) -> Kit:
    """A pallet: three bearers, boards nailed across them."""
    out = Kit().add("crate", *(_box(-w / 2, y - 45, 0, w / 2, y + 45, 95, 3.0) for y in (55, d / 2, d - 55)))
    k = 4
    wide = (w - 3 * 22.0) / k
    for i in range(k):
        x = -w / 2 + i * (wide + 22)
        out.add("crate", _box(x, 0, 95 + LIFT, x + wide, d, 115, 1.8))
        out.add("dark steel", *(_put(_dome(4, 1.4, 6), x + f * wide, y, 115 + LIFT) for f in (0.25, 0.75) for y in (55, d / 2, d - 55)))
    return out


# ---------------------------------------------------------------- hand tools, the jack


def spanner(long=250.0) -> Kit:
    """A combination spanner, hanging by its ring: its back at y = 0, its middle at the ring."""
    n, turn = 16, math.pi / 16
    ring = [(19 * math.cos(a), 19 * math.sin(a)) for a in G._even(n, turn)]
    hole = [(11 * math.cos(a), 11 * math.sin(a)) for a in G._even(n, turn)]
    pts, F = [*ring, *hole], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    low = sorted(range(n), key=lambda i: ring[i][1])[:2]
    a, b = sorted(low, key=lambda i: ring[i][0])
    s = -long + 40
    pts += [(-6.5, -34), (6.5, -34), (-7.5, s), (7.5, s), (-19, s - 14), (19, s - 14), (-8.5, s - 23), (8.5, s - 23), (-18, s - 43), (-9.5, s - 43), (18, s - 43), (9.5, s - 43)]
    k = 2 * n
    F += [(a, b, k + 1, k), (k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4), (k + 4, k + 5, k + 7, k + 6), (k + 4, k + 6, k + 9, k + 8), (k + 5, k + 10, k + 11, k + 7)]
    return Kit().add("bright steel", _front(pts, F, -8.0, 0.0, 1.0))


def hammer() -> Kit:
    """A ball pein hammer hanging by its head on two pegs: the head's middle at the origin, its back at y = 0."""
    out, y = Kit(), -17.0
    out.add("vice", _put(G._turned(G._solid([(13, -46), (16, -43), (16, -26), (11, -20), (12, 14), (9, 22), (13, 30), (14, 38), (9, 47)], 16), "x"), 0, y, 0))
    path = [(0, y, -12.5 - LIFT), (0, y, -60), (0, y, -150), (0, y, -230), (0, y, -290)]
    return out.add("bench wood", _drawn(path, [9, 8.5, 9, 13.5, 11.5], 10))


def screwdriver() -> Kit:
    """A screwdriver, handle up: the handle's top at the origin, its back at y = 0."""
    q = G._even(18)
    flute = 1.0 - 0.10 * (np.arange(18) % 3 == 0)
    skin = G.Skin().ring(q, 9.0, -96).ring(q, 13 * flute, -86).ring(q, 16 * flute, -60).ring(q, 16 * flute, -14).ring(q, 13, -4).ring(q, 8, 0).bottom().top()
    out = Kit().add("sticker a", _put(skin.mesh(), 0, -16.2, 0))
    return out.add("bright steel", _put(G._solid([(4.6, -236), (3.6, -226), (3.6, -110), (7.0, -104), (7.0, -96 - LIFT)], 10), 0, -16.2, 0))


def pliers() -> Kit:
    """Pliers hanging by their joint: their middle at the origin, their back at y = 0."""
    out = Kit().add("bright steel", _front([(-15, -10), (15, -10), (17, 12), (7, 58), (-7, 58), (-17, 12)], [tuple(range(6))], -13, 0, 1.6), _facing(_dome(7, 2.5, 12), 0, -13 - LIFT, 1))
    for s in (1, -1):
        out.add("sticker c", _drawn([(s * 9, -7, -10 - LIFT), (s * 9, -7, -17), (s * 14, -7, -36), (s * 21, -7, -74), (s * 20, -7, -112), (s * 15, -7, -136)], [5.0, 5.4, 6.4, 6.8, 6.6, 5.6], 8))
    return out


def handsaw() -> Kit:
    """A handsaw hanging by its grip: blade to the right."""
    out = Kit().add("bright steel", _front([(30, -46), (400, 10), (400, 48), (30, 60)], [(0, 1, 2, 3)], -7.5, -6.0))
    pts = [(-70, -52), (29.9, -52), (29.9, 62), (-56, 62), (-78, 20), (6, -26), (6, 34), (-34, 34), (-44, 10), (-40, -26)]
    F = [(0, 1, 5, 9), (1, 2, 6, 5), (2, 3, 7, 6), (3, 4, 8, 7), (4, 0, 9, 8)]
    return out.add("bench wood", _front(pts, F, -14, 0, 2.5))


def tool_board(w=2240.0, h=900.0) -> Kit:
    """A board on the wall (its back at y = 0, its foot at z = 0) with tools on pegs."""
    out, face = Kit().add("board", _box(-w / 2, -26, 0, w / 2, 0, h, 3.0)), -26 - LIFT
    out.add("dark steel", *(_facing(_dome(7, 3, 8), x, face, z) for x in (-w / 2 + 30, 0, w / 2 - 30) for z in (30, h - 30)))
    peg = lambda x, z: _facing(G._solid([(3.0, 0.0), (3.0, 30.0), (4.4, 31.0), (4.4, 34.0)], 8), x, face, z)  # noqa: E731
    order = ("spanner", "hammer", "spanner", "pliers", "driver", "spanner", "driver", "spanner", "pliers")
    for row, z in enumerate((330.0, 760.0)):
        for i, x in enumerate(np.linspace(-w / 2 + 150, w / 2 - 520 * (row == 0) - 130, 9 - 2 * (row == 0))):
            kind = order[(2 * i + 5 * row) % len(order)]
            if kind == "spanner":
                out.put(spanner(190 + 12.0 * ((5 * i + 3 * row) % 9)), x, face, z).add("dark steel", peg(x, z + 11 * math.cos(math.pi / 16) - 3 - LIFT))
            elif kind == "hammer":
                out.put(hammer(), x, face, z).add("dark steel", *(peg(x + s * 20, z - 16.5 - 4.5) for s in (1, -1)))
            elif kind == "driver":
                out.put(screwdriver(), x, face, z).add("dark steel", *(peg(x + s * 11.5, z - 104.4) for s in (1, -1)))
            else:
                out.put(pliers(), x, face, z).add("dark steel", peg(x, z - 10 - 3 - LIFT))
    x, z = w / 2 - 480, 330.0
    out.put(handsaw(), x, face, z).add("dark steel", peg(x - 14, z + 34 - 3 - LIFT))
    return out


def trolley_jack() -> Kit:
    """A trolley jack, down: two side plates on their wheels, the arm with its saddle, the pump, the handle leaning back."""
    out = Kit()
    plate_ = [(-330, 42), (250, 30), (330, 60), (330, 118), (120, 128), (-330, 78)]
    for y0, y1 in ((-96, -88), (88, 96)):
        V, F = _front(plate_, [tuple(range(6))], y0, y1, 1.6)
        out.add("chest", (V, F))
        for x in (-250, -40, 150, 270):
            s = -1 if y0 < 0 else 1
            head = _head(12)
            out.add("bright steel", _facing(head, x, y0 - LIFT, 74) if s < 0 else moved(head, (x, y1 + LIFT, 74), rot("x", -math.pi / 2)))
    for x, r in ((-268, 36.0), (268, 30.0)):
        for s in (1, -1):
            wheel = G._turned(G._solid([(9, 100.0), (9, 104), (r - 2, 104), (r, 106), (r, 136), (r - 2, 138), (12, 138), (12, 141)], 24), "y")
            out.add("vice", _put(moved(wheel, R=rot("z", 0 if s > 0 else math.pi)), x, 0, r))
            out.add("bright steel", _put(moved(G._turned(G._solid([(8, 96 + LIFT), (8, 100 - LIFT)], 12), "y"), R=rot("z", 0 if s > 0 else math.pi)), x, 0, r))
    out.add("bright steel", _box(-86 + 250, -88 + LIFT, 62, 250, 88 - LIFT, 100, 4), _box(-320, -88 + LIFT, 52, -290, 88 - LIFT, 72, 3))
    out.add("chest", _side([(-34, 100 + LIFT), (34, 100 + LIFT), (30, 132), (-30, 132)], [(0, 1, 2, 3)], 170, 246, 3))
    out.add("chest", _box(-260, -30, 60, 164 - LIFT, 30, 112, 6))
    q = G._even(24)
    cup = G.Skin().ring(q, 30, 0).ring(q, 38, 6).ring(q, 38 - 5.0 * (np.arange(24) % 4 == 0), 16).ring(q, 31, 16).ring(q, 31, 10).bottom().top().mesh()
    out.add("vice", _put(cup, -210, 0, 112 + LIFT))
    out.add("chest", _box(190, -20, 132 + LIFT, 226, 20, 141, 2))
    base, tip = np.array([208.0, 0.0, 141 + LIFT]), np.array([720.0, 0.0, 780.0])
    way = (tip - base) / np.linalg.norm(tip - base)
    base[2] += 13.0 * way[0] + 0.2  # (it leans: its end stands on its lower rim)
    way = (tip - base) / np.linalg.norm(tip - base)
    out.add("bright steel", _rod(base, tip - 130 * way, 13.0, 12))
    return out.add("rubber", _rod(tip - 130 * way + LIFT * way, tip, 16.5, 12))


# ---------------------------------------------------------------- the room


def shutter(w=3580.0, h=2520.0, pitch=98.0) -> Kit:
    """A roller door, shut: slats hooked into each other, rails with their bolts, the hood, a lock and two handles. Its back at y = 0."""
    out, a = Kit(), np.linspace(0, math.pi, 7)
    for k in range(int(h / pitch)):
        z = 100.0 + pitch * k
        belly = [(-18 - 20 * math.sin(q), z + 41 - 41 * math.cos(q)) for q in a]
        outer = [*belly, (-16, z + pitch - LIFT)]
        inner = [(-12, z + 0.5 * (y_z[1] - z) + 0.5 * (y_z[1] - z)) for y_z in belly] + [(-12, z + pitch - LIFT)]
        out.add("shutter", _side(*_strip(outer, inner), -w / 2, w / 2))
    out.add("dark steel", _box(-w / 2, -50, 0, w / 2, -5, 100 - LIFT, 3))
    for s in (-1, 1):
        x0, x1 = sorted((s * (w / 2 + LIFT), s * (w / 2 + 62)))
        out.add("dark steel", _box(x0, -96, 0, x1, 0, 2600, 3))
        out.add("bright steel", *(_facing(_head(10), s * (w / 2 + 31), -96 - LIFT, z) for z in np.arange(320, 2560, 540.0)))
    out.add("shutter", _box(-w / 2 - 82, -320, 2600 + LIFT, w / 2 + 82, 0, 2890, 8))
    for x in (-860, 840):
        out.add("bright steel", *(_box(x + s * 70 - 14, -54 - LIFT, 42, x + s * 70 + 14, -50 - LIFT, 68, 1) for s in (1, -1)))
        out.add("bright steel", _bent([(x - 70, -54 - 2 * LIFT, 55), (x - 70, -84, 55), (x - 52, -98, 55), (x + 52, -98, 55), (x + 70, -84, 55), (x + 70, -54 - 2 * LIFT, 55)], 7, 8, 12))
    return out


def room() -> Kit:
    """The walls, the roof on its joists, posts let into the back wall with a pipe beside each. Millimetres, in place."""
    b, left, right, high, roof, t = (1000 * v for v in (BACK, LEFT, RIGHT, HIGH, ROOF, 0.16))
    out = Kit()
    out.add("wall", _box(left - t, b, 0, right + t, b + t, high), _box(left - t, 600, 0, left, b - LIFT, high), _box(right, 600, 0, right + t, b - LIFT, high))
    out.add("roof", _box(left - t, roof, high + LIFT, right + t, b + t, high + 140))
    out.add("roof", *(_box(x - 50, roof, high - 200, x + 50, b - LIFT, high, 4) for x in np.arange(left + 700, right, 1450)))
    for x in (left + 1550, 2020, right - 1700):
        out.add("wall post", _box(x - 110, b - 100, 0, x + 110, b - LIFT, high - 200 - LIFT, 10))
        y = b - 50
        out.add("dark steel", _rod((x + 200, y, 0), (x + 200, y, high - LIFT), 22, 14))
        for z in (420, 1330, 2240):  # its clips
            r = G._clear(22 + LIFT, 14)
            out.add("bright steel", _put(G._loop([(r, 0), (r + 3, 0), (r + 3, 26), (r, 26)], 14), x + 200, y, z), _box(x + 190, y + r + 3.0 + LIFT, z + 2, x + 210, b - LIFT, z + 24))
    return out


def garage_props() -> list[tuple[str, Kit]]:
    """[(name, Kit)]: every prop set down in the places sync_set.garage() has it, millimetres."""
    b, out = 1000 * BACK, [("room", room())]
    put = lambda name, kit, x, y, z=0.0, turn=0.0: out.append((name, Kit().put(kit, x, y, z, turn)))  # noqa: E731
    put("shelves", shelves(), -3000, b - 604)  # (clear of the post in the wall behind)
    put("tool chest", tool_chest(), -1410, b - 620)
    x, y, top, under = 450.0, b - 740, 820 + 68.5 + LIFT, 233 + LIFT
    put("workbench", workbench(), x, y)
    put("vice", vice(), -390, y + 118, top)
    for name, kit, at, back, turn in (("red can", paint_can(56, 168, "tin"), 150, 480, -20), ("grey can", paint_can(46, 132, "tin grey"), 290, 500, -20), ("oiler", oiler("tin"), 540, 470, -20),
                                      ("oil tin", oil_tin(170, 92, 245, "tin grey"), 1282, 480, 25), ("can", paint_can(62, 172, "tin"), 1465, 500, -20), ("carton", carton(330, 250, 180), 800, 330, 0)):
        put(name, kit, at, y + back, top, turn)
    put("toolbox", toolbox(), -240, y + 180, under)
    put("carton below", carton(360, 340, 270), 460 + 60, y + 150, under)
    put("crate below", slat_crate(430, 360, 230), 1130, y + 140, under)
    put("tool board", tool_board(), x, b - LIFT, 1080)
    # the floor: tyres, drums, the jack, a tin, a locker
    put("tyres left", tyre_stack(3, 1), -950, b - 1020)
    put("tyres right", tyre_stack(4, 2), 6550, b - 1350)
    put("drum right", drum("tin"), 6950, b - 550, 0, 15)
    put("grey drum", drum("tin grey", sticker="sticker c"), 7560, b - 420, 0, -22.5)
    put("big oil tin", oil_tin(230, 140, 330, "tin grey"), -2020, b - 980, 0, 18)
    put("locker", _cabinet(370, 370, 0, 1620, [(60, 790), (830, 1560)], 22.0), 6290, b - 474)
    put("jack", trolley_jack(), 20, b - 1190)
    # the back wall's right half: the roller door, and what stands before it
    put("shutter", shutter(), 4210, b - LIFT)
    put("tyres middle", tyre_stack(5, 3), 2200, b - 800)
    put("drum middle", drum("tin", sticker="sticker c"), 2870, b - 500, 0, -7.5)
    put("green drum", drum("crate paint", sticker=None), 3500, b - 460, 0, 30)
    put("tyre rack", tyre_rack(), 4670, b - 840)
    put("pallet", pallet(), 5735, b - 780)
    on = 115 + 1.4 + 2 * LIFT  # (its boards and their nails)
    put("carton on it", carton(420, 560, 380), 5735, b - 750, on)
    put("carton on that", carton(350, 440, 310), 5720, b - 700, on + 380 + 3.2 + 0.5 + 2 * LIFT)
    return out


def garage_kit() -> Kit:
    """All of it as one Kit."""
    out = Kit()
    for _, kit in garage_props():
        out.put(kit)
    return out


def garage_detail() -> dict:
    """{key: (V, F)} in metres: the whole garage, in the form of sync_set.garage()."""
    return garage_kit().meshes(P.MM)


def garage_detail_materials() -> dict:
    """A material for every key of garage_detail() (Blender)."""
    from benchmarks.detail import look as L

    return {
        "wall": L.garage_wall(), "wall post": L.tyre_rack("Detail wall post", tone=(0.190, 0.186, 0.170), under=(0.110, 0.104, 0.094), rust=0.0, chip=0.45, rough=0.80, chip_mm=40.0),
        "roof": L.bench_wood("Detail roof timber", along="y", tone=(0.110, 0.086, 0.062), dark=(0.060, 0.045, 0.032), oil=0.2, board_mm=210.0, rough=0.85),
        "dark steel": L.tyre_rack("Detail dark steel", tone=(0.036, 0.037, 0.039), chip=0.60, edge_mm=3.6), "rack paint": L.tyre_rack(),
        "cardboard": L.cardboard(), "tape": L.oil_can_tin("Detail brown tape", tone=P.CARDBOARD.tape_tone, chip=0.0, rough=0.34, streak=0.0, scuff=0.2, dust=0.4),
        "crate": L.crate(), "crate paint": L.oil_can_tin("Detail drum paint", tone=(0.045, 0.070, 0.062)),
        "tin": L.oil_can_tin("Detail red tin", tone=(0.118, 0.043, 0.030)), "tin grey": L.oil_can_tin("Detail grey tin", tone=(0.165, 0.165, 0.157)),
        "chest": L.tool_chest_paint(), "vice": L.tool_chest_paint("Detail vice paint", tone=(0.042, 0.060, 0.070), chip=0.70, chip_mm=9.0, edge_mm=9.0),
        "bright steel": L.plated_steel("Detail hand tool steel", unit=P.MM, tone=(0.440, 0.440, 0.435), cloud_mm=11.0, dimple_mm=4.0, film_mm=38.0, edge_mm=2.0, dirt_mm=12.0),
        "bench wood": L.bench_wood(), "board": L.bench_wood("Detail tool board", tone=(0.185, 0.145, 0.098), dark=(0.120, 0.090, 0.058), oil=0.25, board_mm=700.0, knots=0.0, rough=0.82),
        "rubber": L.old_rubber(), "shutter": L.tyre_rack("Detail shutter paint", tone=(0.150, 0.158, 0.154), chip=0.42, chip_mm=22.0, edge_mm=3.6, streak=0.55, rust=0.6),
        "sticker a": L.tool_chest_paint("Detail sticker ochre", tone=(0.300, 0.175, 0.040), chip=0.35, chip_mm=6.0, under=(0.300, 0.290, 0.260), edge_mm=0.35, streak=0.25),
        "sticker b": L.tool_chest_paint("Detail sticker white", tone=(0.330, 0.325, 0.305), chip=0.35, chip_mm=6.0, under=(0.200, 0.190, 0.170), edge_mm=0.35, streak=0.25),
        "sticker c": L.tool_chest_paint("Detail sticker blue", tone=(0.032, 0.078, 0.135), chip=0.35, chip_mm=6.0, under=(0.300, 0.290, 0.260), edge_mm=0.35, streak=0.25),
    }


def build(part: str = "scenery", kit: Kit | None = None, materials: dict | None = None) -> list:
    """The garage (or one prop's Kit, whose middle is the scene's origin) as objects at their real size."""
    from benchmarks.detail import look as L

    mats = materials or garage_detail_materials()
    return [L.obj(f"Garage {key}", mesh, mats[key], unit=P.MM, part=part) for key, mesh in (kit or garage_kit()).meshes().items()]
