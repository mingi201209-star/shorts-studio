"""EP.65 crash effects (Blender): what the runaway car's hit on the parked one throws off, all worked out once (pawl_sim.shards: the
lamps' lenses and the grille's and bumper's plastic flying with gravity and drag, bouncing on the slope and skidding to rest) so
every frame stands alone.

- Shards: small plates turning as they fly (clear headlamp lens, red tail-lamp lens, black plastic), drawn as one mesh per frame.
- Dust: a puff off the street where the bumpers meet (soft cards turned to the camera, rising a little and fading).

Part "fx" (not a solid: the clip check and the visibility rays leave them out). The helpers are EP.64's (sway_fx)."""
from __future__ import annotations

import math

import numpy as np

from benchmarks.doorhandle import door_real as R
from benchmarks.parking_pawl import pawl_geom as g
from benchmarks.parking_pawl import pawl_sim as ps
from benchmarks.trailer_sway import sway_fx as SF

KINDS = ("clear", "red", "black")
MATERIAL = {"clear": 0, "red": 1, "black": 2, "red_paint": 3, "white_paint": 4}    # a shard kind's material (KINDS order)
DUST = (0.70, 0.67, 0.62)


def build() -> dict:
    mats = [R.pbr("Shard lens", (0.85, 0.87, 0.9), 0.03, 0.0, Transmission_Weight=0.9, Coat_Weight=1.0, Coat_Roughness=0.0),
            R.pbr("Shard tail lens", (0.55, 0.02, 0.015), 0.06, 0.0, Transmission_Weight=0.6, Coat_Weight=1.0),
            R.pbr("Shard plastic", (0.025, 0.025, 0.027), 0.5, 0.0),
            R.pbr("Shard red paint", (0.45, 0.02, 0.02), 0.25, 0.0, Coat_Weight=1.0, Coat_Roughness=0.05),
            R.pbr("Shard white paint", (0.80, 0.80, 0.78), 0.25, 0.0, Coat_Weight=1.0, Coat_Roughness=0.05)]
    Fx = {"shards": SF._mesh_obj("FX shards", mats), "puffs": SF._mesh_obj("FX dust", [SF.puff_mat()])}
    Fx["shards"].visible_shadow = True
    Fx["tracks"] = ps.shards()
    Fx["puffs_b"] = _puffs()
    return Fx


def _puffs() -> list:
    """Dust kicked off the street under the bumpers at the first touch, and grit from the plastic (birth clock, place, velocity,
    radius at birth, growth, life, colour, opacity, seed, drag, rise)."""
    rng = np.random.default_rng(6501)
    t0 = ps.first_contact()
    a = ps.at(t0)
    y_meet = g.RED_Y - (a["s1"] + g.NOSE) * math.cos(g.THETA)        # about where the red car's nose is
    out = []
    for j in range(24):
        x = g.PARK_X + rng.uniform(-0.6, 1.5)           # (more of it out on the street side, where the opening looks from)
        y = y_meet + rng.uniform(-0.4, 0.4)
        z = g.road_z(y) + rng.uniform(0.15, 0.55)
        v = (rng.normal(0.6, 0.9), rng.normal(0, 0.6) - 0.6, rng.uniform(0.2, 0.9))
        out.append((t0 + rng.uniform(0.0, 0.12), (x, y, z), v, rng.uniform(0.14, 0.26), rng.uniform(0.30, 0.55),
                    rng.uniform(1.4, 2.4), DUST, rng.uniform(0.30, 0.48), float(rng.uniform(0, 100)), rng.uniform(1.5, 3.0),
                    rng.uniform(0.04, 0.12)))
    return out


def place(Fx, t: float | None, cam_loc) -> None:
    """The effects at the crash run's clock t (None: hidden)."""
    on = t is not None and t >= ps.first_contact() - 0.001
    for k in ("shards", "puffs"):
        Fx[k].hide_render = not on
    if not on:
        SF._set(Fx["shards"], [], [])
        SF._set(Fx["puffs"], [], [])
        return
    _place_shards(Fx, t)
    _place_puffs(Fx, t, np.asarray(cam_loc, float))


def _place_shards(Fx, t):
    V, F, FM = [], [], []
    from mathutils import Matrix, Vector
    for s in Fx["tracks"]:
        if t < s["t"][0]:
            continue
        j = min(int(np.searchsorted(s["t"], t)), len(s["t"]) - 1)
        p, a = s["p"][j], s["a"][j]
        shape, faces = SF._shard_shape(s["size"], s["seed"])
        R3 = np.array(Matrix.Rotation(a, 3, Vector(tuple(s["axis"]))))
        base = len(V)
        V += list(shape @ R3.T + p)
        F += [tuple(base + q for q in f) for f in faces]
        FM += [MATERIAL[s["kind"]]] * len(faces)
    SF._set(Fx["shards"], V, F, fmat=FM)


def _place_puffs(Fx, t, cam):
    B = Fx["puffs_b"]
    tb = np.array([b[0] for b in B])
    life = np.array([b[5] for b in B])
    a = t - tb
    live = np.flatnonzero((a > 0) & (a < life))
    if not len(live):
        SF._set(Fx["puffs"], [], [])
        return
    p0 = np.array([B[i][1] for i in live], float)
    v0 = np.array([B[i][2] for i in live], float)
    k = np.array([B[i][9] for i in live])
    rise = np.array([B[i][10] for i in live])
    aa = a[live]
    e = np.exp(-k * aa)
    p = p0 + v0 * ((1 - e) / k)[:, None]
    p[:, 2] += rise * aa
    r = np.array([B[i][3] for i in live]) + np.array([B[i][4] for i in live]) * np.sqrt(aa)
    u = aa / life[live]
    op = np.array([B[i][7] for i in live]) * np.clip(aa / 0.10, 0, 1) * (1 - u) ** 1.5
    floor = np.array([g.road_z(y) for y in p[:, 1]])
    p[:, 2] = np.maximum(p[:, 2], floor + 0.3 * r)
    V, F, C, S, UV = [], [], [], [], []
    for i in np.argsort(-np.linalg.norm(p - cam, axis=1)):
        d = p[i] - cam
        d /= np.linalg.norm(d)
        right = np.cross(d, (0.0, 0.0, 1.0))
        right /= np.linalg.norm(right) + 1e-9
        up = np.cross(right, d)
        sd = B[live[i]][8]
        ang = sd * 2.39996
        ca, sa = math.cos(ang), math.sin(ang)
        rr, uu = ca * right + sa * up, -sa * right + ca * up
        base = len(V)
        for cu, cv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            V.append(p[i] + r[i] * (cu * rr + cv * uu))
            UV.append(((cu + 1) / 2, (cv + 1) / 2))
        F.append((base, base + 1, base + 2, base + 3))
        col = B[live[i]][6]
        C += [(col[0], col[1], col[2], float(op[i]))] * 4
        S += [sd] * 4
    SF._set(Fx["puffs"], V, F, {"fx_col": ("CORNER", "FLOAT_COLOR", C), "fx_seed": ("CORNER", "FLOAT", S)}, uv=UV)
