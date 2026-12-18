"""EP.68: the two coiled air lines between the tractor and the trailer (red: emergency / supply, blue: service), as geometry.

Each line is a coiled cord (bg.CORD_R) wound on a coil of radius bg.COIL_R, from the trailer's gladhand on its front wall
(bg.GLAD_TRAILER, the trailer's frame) to where it leaves the tractor (bg.LINE_TRACTOR, the tractor's frame).

- hanging: the coil pack (TURNS turns, closed to about two cords' pitch) sags between its ends in a shallow arc;
- stretched (the breakaway, the tractor pulling away): the arc straightens, the turns open, the coil thins a little;
- torn: the line parts at the middle; each half springs back toward its own end (closing its turns) and droops under its weight.

Everything here is numpy and in the trailer's frame (the renderer parents the meshes to the trailer: they ride its motion blur).
"""
from __future__ import annotations

import math

import numpy as np

from benchmarks.air_brake import brake_geom as bg

TURNS = 44                                        # the coil pack's turns (a 12 ft cord on a 2.5 in coil)
PITCH_MIN = 2.1 * bg.CORD_R                       # closed turns
PER_TURN = 12                                     # centre-line points a turn
RING = 6                                          # the cord's sides
RECOIL = 0.055                                    # s: a torn half's spring-back (e-folding)
DROOP = 0.35                                      # s: a torn half's free end falls to hanging in about this
GLAD = {"r": 0.034, "l": 0.075}                   # the gladhand couplers (on the trailer's wall; on the line's end)


def _unit(v):
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-9 else v * 0.0


def _rmf(P):
    """Rotation-minimising frames (T, N, B) along a polyline."""
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
    ref = np.array([0.0, 0.0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N = [_unit(np.cross(T[0], ref))]
    for i in range(1, len(P)):
        v = N[-1] - T[i] * np.dot(N[-1], T[i])
        N.append(_unit(v) if np.linalg.norm(v) > 1e-9 else N[-1])
    N = np.array(N)
    return T, N, np.cross(T, N)


def _resample(P, n):
    """n points evenly along a polyline (by arc length); also its length."""
    d = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.linspace(0.0, d[-1], n)
    return np.stack([np.interp(s, d, P[:, k]) for k in range(3)], axis=1), float(d[-1])


def _arc(a, b, length, down, n=64):
    """A hanging arc from a to b of about this length (a parabola's sag in the down direction), as a polyline."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    span = float(np.linalg.norm(b - a))
    sag = math.sqrt(max(0.0, 0.375 * span * max(0.0, length - span))) + 0.012
    t = np.linspace(0.0, 1.0, n)[:, None]
    return a + t * (b - a) + 4.0 * sag * t * (1 - t) * np.asarray(down, float)


def _half(anchor, toward, length, dt, down, n=40):
    """A torn half from its anchor: out toward the break, its length springing back, its free end swinging down."""
    anchor = np.asarray(anchor, float)
    u = _unit(np.asarray(toward, float) - anchor)
    d = np.asarray(down, float)
    u = _unit(u - d * min(0.0, float(np.dot(u, d))))           # (no further up than level)
    th = 0.5 * math.pi * min(1.0, (dt / DROOP) ** 2) * 0.82     # the free end's swing below level
    end_dir = _unit(math.cos(th) * u + math.sin(th) * d)
    mid = anchor + 0.5 * length * u
    t = np.linspace(0.0, 1.0, n)[:, None]
    end = anchor + length * end_dir
    return (1 - t) ** 2 * anchor + 2 * (1 - t) * t * mid + t ** 2 * end


def _coil(C, turns, radius):
    """The cord's centre line: a helix of this many turns about the polyline C."""
    n = max(8, int(turns * PER_TURN) + 1)
    C, _ = _resample(C, n)
    T, N, B = _rmf(C)
    a = np.linspace(0.0, 2.0 * math.pi * turns, n)
    return C + radius * (np.cos(a)[:, None] * N + np.sin(a)[:, None] * B)


def tube(P, r, ring=RING, caps=True):
    T, N, B = _rmf(P)
    ang = np.linspace(0.0, 2 * math.pi, ring, endpoint=False)
    V = P[:, None, :] + r * (np.cos(ang)[None, :, None] * N[:, None, :] + np.sin(ang)[None, :, None] * B[:, None, :])
    m, L = ring, len(P)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(L - 1) for j in range(m)]
    if caps:
        F += [tuple(range(m))[::-1], tuple((L - 1) * m + j for j in range(m))]
    return V.reshape(-1, 3), F


def cylinder(p, axis, r, length, sides=16):
    p, ax = np.asarray(p, float), _unit(axis)
    return tube(np.stack([p, p + length * ax]), r, sides)


def rest_length() -> float:
    return TURNS * PITCH_MIN


def line(a, b, down, dt: float | None, span_at_tear: float | None = None) -> list[tuple[np.ndarray, list]]:
    """One line's meshes (vertices, faces) in the trailer's frame: a the trailer's gladhand, b where it leaves the tractor, down
    the gravity's direction in that frame; dt None (whole) or the seconds since it tore."""
    a, b, down = np.asarray(a, float), np.asarray(b, float), _unit(down)
    span = float(np.linalg.norm(b - a))
    L0 = rest_length()
    out = []
    if dt is None:
        length = max(L0, span)
        k = min(1.0, max(0.0, (span - L0) / max(bg.HOSE_SLACK, 1e-6)))
        C = _arc(a, b, length, down)
        out.append(tube(_coil(C, TURNS, bg.COIL_R * (1.0 - 0.3 * k)), bg.CORD_R))
        out.append(cylinder(b, a - b, GLAD["r"] * 0.55, GLAD["l"] * 0.8))      # the line's end fitting at the tractor
    else:
        s0 = max(L0, span_at_tear if span_at_tear is not None else span)
        h0, h_rest = 0.5 * s0, 0.5 * L0 * 0.9
        h = h_rest + (h0 - h_rest) * math.exp(-max(0.0, dt) / RECOIL)
        k = min(1.0, max(0.0, (2 * h - L0) / max(bg.HOSE_SLACK, 1e-6)))
        for anchor, other in ((a, b), (b, a)):
            C = _half(anchor, other, h, dt, down)
            out.append(tube(_coil(C, 0.5 * TURNS, bg.COIL_R * (1.0 - 0.3 * k)), bg.CORD_R))
        out.append(cylinder(b, a - b, GLAD["r"] * 0.55, GLAD["l"] * 0.8))
    return out


def merge(parts):
    V, F, o = [], [], 0
    for v, f in parts:
        V.append(np.asarray(v, float))
        F += [tuple(i + o for i in face) for face in f]
        o += len(v)
    return np.concatenate(V), F
