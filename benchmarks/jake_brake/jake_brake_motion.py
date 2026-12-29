"""EP.81. How one cylinder's parts move: every one a closed form of the crank's angle. No simulation, no random numbers.

theta is the crank's angle in degrees from the top of the compression stroke; 720 make one four-stroke cycle: 0-180 the power (here: the
empty) stroke, 180-360 exhaust, 360-540 intake, 540-720 compression. The camshaft turns at half of it. Lengths are the part's own
millimetres; x across the cylinder (the exhaust side is +x), y along the crankshaft (away from the lens), z up from the block's top face.

The sizes are typical of a 15-litre in-line six and nobody's drawing: the room left over the piston at the top, the brake's valve lift and
its angles are drawn larger than an engine has them, so that they can be seen (facts README, "What is drawn and not claimed")."""

from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.detail.params import LIFT

CYCLE = 720.0
BORE_R, CRANK_R, ROD = 68.5, 84.5, 262.0
PIN_DOWN = 85.0  # from the piston's crown to its pin
GAP = 16.0  # left between crown and head at the top
CRANK_Z = -(GAP + PIN_DOWN + ROD + CRANK_R)


def pin_z(theta):
    """The wrist pin's height."""
    a = np.radians(theta)
    return CRANK_Z + CRANK_R * np.cos(a) + np.sqrt(ROD ** 2 - (CRANK_R * np.sin(a)) ** 2)


def crown_z(theta):
    return pin_z(theta) + PIN_DOWN


def rod_lean(theta):
    """How far the rod leans (radians, + its foot toward +x)."""
    return np.arcsin(CRANK_R * np.sin(np.radians(theta)) / ROD)


def squeezed(theta):
    """0 with the piston at the bottom .. 1 at the top: how far the air above it is pressed together."""
    return (crown_z(theta) - crown_z(180.0)) / (crown_z(0.0) - crown_z(180.0))


# ---------------------------------------------------------------- valve lift

NORMAL, BRAKE = 12.0, 8.0  # how far a valve opens on its own lobe, and on the brake's
EXHAUST = (172.0, 270.0, 374.0)  # opens, stands highest, shuts: as the piston reaches the bottom of the power stroke, and shut again at the top
INTAKE = (346.0, 446.0, 552.0)
RELEASE = (706.0, 764.0, 838.0)  # the brake lobe's two bumps: at the top of compression,
PRECHARGE = (432.0, 484.0, 540.0)  # and on the intake stroke


def bump(theta, at, height):
    """One opening: up and down again on a smooth curve (its speed starts and ends at nothing)."""
    lo, top, hi = at
    t = np.mod(np.asarray(theta, float) - lo, CYCLE) + lo
    u = np.where(t < top, (t - lo) / (top - lo), (hi - t) / (hi - top))
    u = np.clip(u, 0.0, 1.0)
    return height * (1 - np.cos(np.pi * u)) / 2


def lift_exhaust(theta):
    return bump(theta, EXHAUST, NORMAL)


def lift_intake(theta):
    return bump(theta, INTAKE, NORMAL)


def lift_release(theta):
    return bump(theta, RELEASE, BRAKE)


def lift_precharge(theta):
    return bump(theta, PRECHARGE, 0.7 * BRAKE)


def lift_brake(theta):
    return lift_release(theta) + lift_precharge(theta)


# ---------------------------------------------------------------- rocker, roller, lobe

VALVE_X, VALVE_Y = 31.0, 31.0  # the four valves stand at (+-31, +-31); +x exhaust
SHAFT = np.array([94.0, 204.0])  # the rocker shaft's middle (x, z)
CAM = np.array([140.0, 163.5])  # the camshaft's
ARM = 46.0  # from the rocker shaft to a roller's middle
BASE_R, ROLLER_R, PAD_R = 28.0, 12.5, 12.0
BRIDGE_TOP, PIN_TOP = 190.0, 192.0  # what a rocker's nose rests on, shut: the bridge over two valves; the brake's pin through it
LIFTS = {"exhaust": lift_exhaust, "intake": lift_intake, "brake": lift_brake}
NOSE = {"exhaust": np.array([VALVE_X, BRIDGE_TOP + PAD_R + LIFT]), "intake": np.array([-VALVE_X, BRIDGE_TOP + PAD_R + LIFT]), "brake": np.array([VALVE_X, PIN_TOP + PAD_R + LIFT])}  # the nose's middle, shut


def rocked(which, lift):
    """How far a rocker turns (radians, + its roller up) to press its valve open by `lift`: its nose is round, so its lowest point stays under
    the nose's middle, and that middle goes down by just as much."""
    q = NOSE[which] - SHAFT
    b, rest = math.hypot(*q), math.atan2(q[1], -q[0])  # (the nose looks toward -x)
    return rest - np.arcsin((q[1] - np.asarray(lift, float)) / b)


def _turned(v, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([c * v[0] - s * v[1], s * v[0] + c * v[1]], -1)


@functools.lru_cache(maxsize=None)
def roller_rest() -> tuple:
    """The roller's middle with its lobe's plain round under it: ARM from the shaft, BASE_R + ROLLER_R from the cam (the upper of the two places)."""
    d = CAM - SHAFT
    L, r = math.hypot(*d), BASE_R + ROLLER_R + LIFT
    along = (ARM ** 2 - r ** 2 + L ** 2) / (2 * L)
    up = math.sqrt(ARM ** 2 - along ** 2)
    e = d / L
    return tuple(SHAFT + along * e + up * np.array([-e[1], e[0]]))


def roller_at(which, theta):
    """The roller's middle (x, z)."""
    return SHAFT + _turned(np.array(roller_rest()) - SHAFT, rocked(which, LIFTS[which](theta)))


def cam_turn(theta):
    """The camshaft's turn in radians (about +y, seen from the lens: clockwise)."""
    return np.radians(np.asarray(theta, float)) / 2


@functools.lru_cache(maxsize=None)
def lobe(which, n=720) -> np.ndarray:
    """A lobe's outline round the cam's middle (n, 2), at theta = 0's own turn: the line the roller's edge leaves when the lobe turns under it.
    The roller's middle is followed in the lobe's own frame, and the outline lies one roller's radius inside that path."""
    theta = np.arange(n) * CYCLE / n
    path = roller_at(which, theta) - CAM
    a = cam_turn(theta)
    c, s = np.cos(a), np.sin(a)
    P = np.stack([c * path[:, 0] - s * path[:, 1], s * path[:, 0] + c * path[:, 1]], 1)  # (turned back: the shaft turns clockwise seen from the lens)
    T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) / 2
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    N *= -np.sign((N * P).sum(1, keepdims=True))  # (inward)
    return P + (ROLLER_R + LIFT) * N


def hollow_radius(which, n=2880) -> float:
    """The tightest hollow the roller's middle goes through (mm): below the roller's own radius it could not follow the lobe."""
    theta = np.arange(n) * CYCLE / n
    path, a = roller_at(which, theta) - CAM, cam_turn(theta)
    c, s = np.cos(a), np.sin(a)
    P = np.stack([c * path[:, 0] - s * path[:, 1], s * path[:, 0] + c * path[:, 1]], 1)
    d1, d2 = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) / 2, np.roll(P, -1, 0) - 2 * P + np.roll(P, 1, 0)
    bend = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.linalg.norm(d1, axis=1) ** 3
    turn = np.sign(np.median(bend))
    worst = (bend * turn).min()
    return math.inf if worst >= 0 else -1.0 / worst


if __name__ == "__main__":
    for w in LIFTS:
        L = lobe(w)
        r = np.linalg.norm(L, axis=1)
        print(w, "lobe radius", r.min().round(2), r.max().round(2), "tightest hollow", round(hollow_radius(w), 1), "rock deg", np.degrees(rocked(w, np.array([0, LIFTS[w](np.arange(720)).max()]))).round(2))
        worst = 0
        for th in range(0, 720, 7):
            a = float(cam_turn(th))
            c, s = math.cos(a), math.sin(a)
            W = np.stack([c * L[:, 0] + s * L[:, 1], -s * L[:, 0] + c * L[:, 1]], 1) + CAM
            gap = np.linalg.norm(W - roller_at(w, th), axis=1).min() - ROLLER_R
            worst = max(worst, abs(gap - LIFT))
        print("   roller to lobe: off the wanted", LIFT, "by at most", round(worst, 4), "mm")
    print("crown", crown_z(np.array([0, 40, 90, 180])).round(1), "squeezed", squeezed(np.array([540, 630, 700, 720])).round(3), "release at 720:", lift_release(720.0).round(2), "brake at 0", lift_brake(0.0).round(2), "at 717.9", lift_brake(717.9).round(2))
    print("roller rest", np.round(roller_rest(), 2), "lift at 360: ex", lift_exhaust(360.0).round(2), "in", lift_intake(360.0).round(2))
