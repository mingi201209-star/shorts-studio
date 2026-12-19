"""EP.69 sparks (pure numpy, deterministic): the steel backing plate grinding on the iron disc throws a fan of sparks out of the caliper
where the disc leaves it.

Each spark k is born at k / RATE seconds on the spark clock (the shot's own clock: frame_state's "sclock", continuous across the loop
seam, so the last frame's sparks run on into the first frame's), at the trailing end of the plate's contact (the disc turns +phi, so
it leaves the caliper at PHI_C + BP_A, above the hub: the disc's face moves up there), on the inboard or the outboard friction face,
at a random radius on the pad's track. It leaves along the disc's motion at about the rim's speed (SPARK_V; the shot's spin is drawn
slower than the real wheel, as a slow-motion shot would, but the sparks keep their real speed), spread a little outward and away from
the face, then flies under gravity with air drag, cooling from white-yellow to orange to dull red, and dies after its life (0.12-0.45 s).
`intensity` in [0, 1] keeps that share of them (the first sparks of line 7 against the full fan of frame 1).

Positions are in the corner's world-axed frame (vane_set.CORNER at the origin): +x the car's front, +y outboard, +z up; the disc
frame maps to it as vane_set.DISC_TO_WORLD does (disc x -> x, disc y -> -z, disc z -> y)."""
from __future__ import annotations

import math

import numpy as np

from benchmarks.brake_vanes import vane_geom as G

RATE = 1500.0                   # sparks a second at full intensity
SPARK_V = 9.0                   # m/s: about the rim speed of a disc at 40 mph (the friction ring's middle, 0.125 m, at 72 rad/s)
LIFE = (0.12, 0.45)
DRAG = 3.0                      # 1/s
GRAVITY = 9.81
STREAK = 0.03                   # s of each spark's path drawn as its streak (a camera's shutter at 1/33 s)
EXIT = G.PHI_C + G.BP_A         # where the disc leaves the backing plate
HOT = np.array((1.0, 0.86, 0.55))
WARM = np.array((1.0, 0.42, 0.06))
COOL = np.array((0.55, 0.06, 0.0))


def _u(k: np.ndarray, salt: int) -> np.ndarray:
    """A uniform [0, 1) number per spark index and salt (a hash: the same spark is the same in every frame and every process)."""
    x = (k.astype(np.int64) * 2654435761 + salt * 40503) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 2246822519) & 0xFFFFFFFF
    x ^= x >> 13
    x = (x * 3266489917) & 0xFFFFFFFF
    x ^= x >> 16
    return x.astype(np.float64) / 4294967296.0


def _disc_to_world(x, y, z):
    return np.stack([x, z, -y], -1)


def births(ks: np.ndarray) -> dict:
    """Each spark's birth: position (world-axed corner frame), velocity, life."""
    th = G.FRONT.thick
    r = G.PAD_R0 + 0.004 + (G.PAD_R1 - G.PAD_R0 - 0.006) * _u(ks, 1)
    phi = EXIT + 0.02 * _u(ks, 2)
    face = _u(ks, 3) < 0.5                                         # inboard (z = 0) or outboard (z = thick) face
    zf = np.where(face, -0.0008, th + 0.0008)
    p = _disc_to_world(r * np.cos(phi), r * np.sin(phi), zf)
    tang = np.stack([-np.sin(phi), np.cos(phi), np.zeros_like(phi)], -1)          # the disc's motion (+phi), disc frame
    rad = np.stack([np.cos(phi), np.sin(phi), np.zeros_like(phi)], -1)
    ax = np.stack([np.zeros_like(phi), np.zeros_like(phi), np.where(face, -1.0, 1.0)], -1)
    sp = SPARK_V * (0.55 + 0.75 * _u(ks, 4))
    v = tang * sp[:, None] + rad * (0.6 + 1.8 * _u(ks, 5))[:, None] + ax * (0.2 + 1.2 * _u(ks, 6))[:, None]
    v = _disc_to_world(v[:, 0], v[:, 1], v[:, 2])
    life = LIFE[0] + (LIFE[1] - LIFE[0]) * _u(ks, 7) ** 1.5
    return {"p": p, "v": v, "life": life, "keep": _u(ks, 8)}


def position(b: dict, age: np.ndarray) -> np.ndarray:
    """Positions after `age` seconds (drag on the velocity, gravity on z), exact for linear drag."""
    a = np.asarray(age, float)
    e = (1.0 - np.exp(-DRAG * a)) / DRAG
    g = GRAVITY / DRAG
    out = b["p"] + b["v"] * e[..., None]
    out[..., 2] -= g * (a - e)
    return out


def colour(frac: np.ndarray) -> np.ndarray:
    """Hot white-yellow at birth, orange, then dull red as it dies (frac = age / life)."""
    f = np.clip(frac, 0.0, 1.0)[:, None]
    a = np.clip(f / 0.35, 0.0, 1.0)
    b = np.clip((f - 0.35) / 0.65, 0.0, 1.0)
    return (HOT * (1 - a) + WARM * a) * (1 - b) + COOL * b


def sparks(clock: float, intensity: float, n_pts: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """The sparks alive at `clock`: (streak points (m, n_pts, 3), colours (m, 3)). Nothing when intensity is 0."""
    if intensity <= 0.0:
        return np.zeros((0, n_pts, 3)), np.zeros((0, 3))
    k0 = int(math.floor((clock - LIFE[1]) * RATE)) - 1
    k1 = int(math.floor(clock * RATE))
    ks = np.arange(k0, k1 + 1)
    born = ks / RATE
    age = clock - born
    b = births(ks)
    alive = (age >= 0.0) & (age <= b["life"]) & (b["keep"] < intensity)
    if not alive.any():
        return np.zeros((0, n_pts, 3)), np.zeros((0, 3))
    b = {k: v[alive] for k, v in b.items()}
    age = age[alive]
    steps = np.linspace(-STREAK, 0.0, n_pts)
    ages = np.clip(age[:, None] + steps[None, :], 0.0, None)
    pts = position({"p": b["p"][:, None, :], "v": b["v"][:, None, :]}, ages)
    return pts, colour(age / b["life"])


def count(clock: float, intensity: float) -> int:
    return len(sparks(clock, intensity, 2)[0])
