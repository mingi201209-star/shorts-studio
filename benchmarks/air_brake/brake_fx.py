"""EP.68 effects (Blender): the landing gear's sparks, the locked tandem's smoke and its black marks.

The breakaway's effects are worked out once, in the road's frame, from brake_geom's motion:
- sparks: torn from the sand shoes where they scrape the road (from the landing, while they touch), thrown at a fraction of the
  trailer's speed with a spread across and up; they fly with air drag and gravity, bounce on the asphalt, and die in a tyre they meet
  (the tandem stands in line behind the shoes) or when they cool.
- smoke: puffs from the rear of each locked tyre's patch (from the lock until the trailer stops), dragged a little along, rising and
  spreading. The puffs are summed into one density grid each frame (a soft-edged blob per puff, a cloudy noise of its own cutting it
  into wisps) and rendered as a real volume (OpenVDB), lit and shadowed by the sun like the rest of the world.
- marks: a black strip under each of the eight tyres from where it locked to where it is.

A spark is drawn as a thin glowing streak over the shutter, relative to the camera, and the streaks' object rides with the camera over
the shutter (keyed by the renderer), so a spark's blur is its motion relative to the camera and nothing more. The smoke and the marks
stay in the world (the camera's own motion blurs them)."""
from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.air_brake import brake_geom as bg


class _LazySF:
    """sway_fx (it needs Blender): imported on first use, so the numbers here can be checked without it."""
    def __getattr__(self, name):
        from benchmarks.trailer_sway import sway_fx
        return getattr(sway_fx, name)


SF = _LazySF()

GRAV = 9.81
SPARK_RATE = 1400.0                  # sparks a second from each shoe at full speed
SPARK_LIFE = (0.45, 1.30)            # s
SPARK_DRAG = 1.6                     # 1/s
SPARK_DT = 1.0 / 600.0
SPARK_R = 0.0045                     # the streak's radius (a hot spark's glow, wider than the grain itself)
SPARK_TRAIL = 0.018                  # s: a streak spans at least this much of the spark's flight (the opening's slow motion would
                                     # otherwise shrink them to dots)
SMOKE_RATE = 22.0                    # puffs a second from each locked pair of tyres (a dual's two plumes are one)
SMOKE_COL = (0.80, 0.80, 0.79)
SMOKE_DENS = 9.0                     # a puff's peak density for its opacity (1/m)
PUFF_SHAPE = (1.0, 1.55, 0.78)       # across, along the road, up: drawn out behind the tyre, squat
VOXEL = 0.04                         # the smoke grid's voxel (m)
TYRES = [(s * c, ya) for ya in bg.AXLES for s in (-1, 1) for c in (bg.INNER_C, bg.OUTER_C)]   # (x, y) of the tandem's eight tyres (rig)
DUALS = [(s * 0.5 * (bg.INNER_C + bg.OUTER_C), ya) for ya in bg.AXLES for s in (-1, 1)]      # the four duals' middles (rig)


def build() -> dict:
    """The effects' objects (empty until placed)."""
    Fx = {"sparks": SF._mesh_obj("FX sparks", [SF.spark_mat()]), "puffs": SF._mesh_obj("FX smoke", [SF.puff_mat()]),
          "marks": SF._mesh_obj("FX skid marks", [SF.mark_mat()])}
    Fx["sparks"]["part"] = "fx"
    Fx["puffs"]["part"] = "fx"
    Fx["marks"]["part"] = "fx"
    Fx["sparks"].visible_shadow = False
    Fx["puffs"].visible_shadow = False
    Fx["marks"].visible_shadow = False
    return Fx


# ------------------------------------------------------------------------------------------------ the sparks, simulated once

def _on_feet(tau: float) -> float:
    """How hard the shoes bear on the road (0 while the nose is up or hopping, 1 down and sliding fast)."""
    if tau < bg.TAU_LAND:
        return 0.0
    if bg.trailer_pitch(tau) < bg.PITCH_LAND - 0.0009:
        return 0.0
    return min(1.0, bg.trailer_v(tau) / bg.V0) ** 0.7


def _heading(tau: float) -> tuple[np.ndarray, np.ndarray]:
    ps = bg.trailer_yaw(tau)
    fwd = np.array((-math.sin(ps), math.cos(ps), 0.0))
    right = np.array((math.cos(ps), math.sin(ps), 0.0))
    return fwd, right


@functools.lru_cache(maxsize=None)
def sparks() -> dict:
    """Every spark's birth and path (road frame): birth time, a path sampled every SPARK_DT from its birth, the step it dies at."""
    rng = np.random.default_rng(68)
    r = bg._run()
    t_stop = float(r["t"][np.argmax((r["t"] > 0) & (r["vt"] <= 0.0))])
    births = []
    tau = bg.TAU_LAND
    while tau < t_stop:
        k = _on_feet(tau)
        if k > 0:
            for sx in bg.FEET_X:
                n = rng.poisson(SPARK_RATE * k * SPARK_DT * 4)
                for _ in range(n):
                    tb = tau + rng.uniform(0, 4 * SPARK_DT)
                    births.append((tb, sx))
        tau += 4 * SPARK_DT
    births.sort()
    n = len(births)
    tb = np.array([b[0] for b in births])
    sx = np.array([b[1] for b in births])
    life = rng.uniform(*SPARK_LIFE, n) * rng.choice([1.0, 0.55], n, p=[0.75, 0.25])
    steps = int(math.ceil(SPARK_LIFE[1] / SPARK_DT)) + 2
    P = np.zeros((n, steps, 3), np.float32)
    dead = np.full(n, steps - 1, np.int32)
    # births: the shoe's trailing edge, on the road
    p = np.zeros((n, 3))
    v = np.zeros((n, 3))
    vt = np.interp(tb, r["t"], r["vt"])
    for i in range(n):
        fwd, right = _heading(tb[i])
        q = bg.trailer_point(tb[i], (sx[i] + rng.uniform(-0.12, 0.12), bg.LG_Y - 0.12 + rng.uniform(-0.02, 0.04), bg.FEET_Z))
        p[i] = q
        out = np.sign(sx[i])
        v[i] = (fwd * vt[i] * rng.uniform(0.0, 0.45) + right * (rng.normal(0.0, 1.2) + out * rng.uniform(0.5, 4.5))
                + np.array((0.0, 0.0, rng.uniform(0.4, 3.2) * rng.choice([1.0, 0.35], p=[0.6, 0.4]))))
    p[:, 2] = 0.012
    tyre_x = np.array([x for x, _ in TYRES])
    tyre_y = np.array([y for _, y in TYRES])
    alive = np.ones(n, bool)
    hit_tyre = np.zeros(n, bool)
    x_grid = np.array([bg.trailer_x(q) for q in r["t"]])
    P[:, 0] = p
    for k in range(1, steps):
        t_now = tb + k * SPARK_DT
        v *= math.exp(-SPARK_DRAG * SPARK_DT)
        v[:, 2] -= GRAV * SPARK_DT
        p = p + v * SPARK_DT
        low = p[:, 2] < 0.004
        if np.any(low):
            p[low, 2] = 0.004 + (0.004 - p[low, 2]) * 0.3
            v[low, 2] = np.abs(v[low, 2]) * 0.38
            v[low, :2] *= 0.72
        # the tandem's tyres (where the trailer is at this instant): a spark inside one dies there
        ty = np.interp(t_now, r["t"], r["st"])
        tx = np.interp(t_now, r["t"], x_grid)
        hit = np.zeros(n, bool)
        for x0, y0 in zip(tyre_x, tyre_y):
            dx = np.abs(p[:, 0] - (tx + x0))
            dy = p[:, 1] - (ty + y0)
            dz = p[:, 2] - bg.R_LOADED
            hit |= (dx < bg.TYRE_HALF_W) & (dy * dy + dz * dz < bg.R_LOADED ** 2)
        newly = alive & hit
        dead[newly] = k
        hit_tyre |= newly
        alive &= ~hit
        P[:, k] = p
    life_steps = np.minimum(dead, np.ceil(life / SPARK_DT).astype(np.int32))
    return {"tb": tb, "P": P, "end": life_steps, "life": life_steps * SPARK_DT, "n": n,
            "hit": hit_tyre & (dead < np.ceil(life / SPARK_DT))}


def _spark_at(S: dict, idx: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Positions of sparks idx at ages a (s), interpolated along their paths."""
    f = np.clip(a / SPARK_DT, 0.0, S["P"].shape[1] - 1.001)
    k = np.floor(f).astype(np.int64)
    w = (f - k)[:, None]
    return S["P"][idx, k] * (1 - w) + S["P"][idx, k + 1] * w


def place_sparks(o, tau_sh: tuple[float, float], cam_sh: tuple[np.ndarray, np.ndarray], cam_c: np.ndarray, on: bool = True) -> int:
    """The streaks live over this shutter (clock tau_sh), each from its place at the shutter's start to its place at the end, both
    relative to the camera and put back at the camera's centre: the object rides with the camera (the renderer keys it)."""
    if not on:
        SF._set(o, [], [])
        o.hide_render = True
        return 0
    S = sparks()
    t0, t1 = float(tau_sh[0]), float(tau_sh[1])
    tm = 0.5 * (t0 + t1)
    a_m = tm - S["tb"]
    live = np.flatnonzero((a_m > 0.0) & (a_m < S["life"]))
    if not len(live):
        SF._set(o, [], [])
        o.hide_render = True
        return 0
    o.hide_render = False
    span = max(t1 - t0, SPARK_TRAIL)
    c0, c1 = np.asarray(cam_sh[0], float), np.asarray(cam_sh[1], float)
    ca = c1 + (c0 - c1) * (span / (t1 - t0)) if t1 - t0 > 1e-6 else c0      # the camera at the tail's time (straight back)
    a0 = np.maximum(t1 - span - S["tb"][live], 0.0)
    a1 = np.minimum(t1 - S["tb"][live], S["life"][live])
    q = _spark_at(S, live, a0) - ca + np.asarray(cam_c)
    p = _spark_at(S, live, np.maximum(a1, a0 + 1e-4)) - c1 + np.asarray(cam_c)
    u = a_m[live] / S["life"][live]
    d = p - q
    L = np.linalg.norm(d, axis=1)
    short = L < 1e-4
    d[short] = (0.0, 0.0, 1.0)
    L[short] = 1e-3
    d /= L[:, None]
    up = np.where(np.abs(d[:, 2:3]) < 0.9, np.array((0.0, 0.0, 1.0)), np.array((1.0, 0.0, 0.0)))
    n1 = np.cross(d, up)
    n1 /= np.linalg.norm(n1, axis=1)[:, None]
    n2 = np.cross(d, n1)
    m = len(live)
    ang = np.array((0.0, 2.094, 4.189))
    ring = (np.cos(ang)[None, :, None] * n1[:, None, :] + np.sin(ang)[None, :, None] * n2[:, None, :]) * SPARK_R
    V = np.concatenate([q[:, None, :] + ring, p[:, None, :] + ring], axis=1).reshape(-1, 3)
    base = (np.arange(m) * 6)[:, None]
    F = np.concatenate([base + np.array((0, 1, 4, 3)), base + np.array((1, 2, 5, 4)), base + np.array((2, 0, 3, 5))], axis=1).reshape(-1, 4)
    heat = np.clip(1.0 - u, 0.0, 1.0)
    col = np.stack([np.ones(m), 0.50 + 0.45 * heat, 0.12 + 0.62 * heat * heat, heat ** 1.4], axis=1)
    C = np.repeat(col, 12, axis=0)
    SF._set(o, V, F, {"fx_col": ("CORNER", "FLOAT_COLOR", C)})
    return m


# ------------------------------------------------------------------------------------------------ the smoke and the marks

@functools.lru_cache(maxsize=None)
def smoke() -> list:
    """Puffs from each locked tyre: (birth, p0, v0, r0, growth, life, colour, opacity, seed, drag, rise)."""
    rng = np.random.default_rng(681)
    r = bg._run()
    t_stop = float(r["t"][np.argmax((r["t"] > 0) & (r["vt"] <= 0.0))])
    out = []
    tau = bg.tau_lock() + 0.03
    dt = 1.0 / SMOKE_RATE
    while tau < t_stop + 0.2:
        vt = bg.trailer_v(tau)
        k = min(1.0, vt / 10.0)
        fwd, right = _heading(tau)
        for x, y in DUALS:
            if rng.random() > 0.35 + 0.65 * k:
                continue
            tb = tau + rng.uniform(0, dt)
            c = bg.trailer_point(tb, (x + rng.uniform(-0.20, 0.20), y - 0.30 - rng.uniform(0.0, 0.18), 0.0))
            c[2] = rng.uniform(0.08, 0.28)
            v0 = fwd * vt * rng.uniform(0.15, 0.55) + right * (np.sign(x) * rng.uniform(0.2, 1.4) + rng.normal(0, 0.4))
            v0 = v0 + np.array((0.0, 0.0, rng.uniform(0.2, 0.9)))
            out.append((tb, c, v0, rng.uniform(0.18, 0.30), rng.uniform(0.50, 0.80), rng.uniform(1.6, 3.2),
                        tuple(np.array(SMOKE_COL) * rng.uniform(0.92, 1.04)), rng.uniform(0.22, 0.42) * (0.5 + 0.5 * k),
                        rng.uniform(0, 100), rng.uniform(1.2, 2.0), rng.uniform(0.15, 0.45)))
        tau += dt
    return out


def place_smoke(o, tau: float, cam: np.ndarray, on: bool = True, gain: float = 1.0) -> int:
    if not on:
        SF._set(o, [], [])
        o.hide_render = True
        return 0
    B = smoke()
    live, p, rr, op, _ = _puffs_live(tau, gain)
    if not len(live):
        SF._set(o, [], [])
        o.hide_render = True
        return 0
    o.hide_render = False
    V, F, C, Sd, UV = [], [], [], [], []
    cam = np.asarray(cam, float)
    for i in np.argsort(-np.linalg.norm(p - cam, axis=1)):
        d = p[i] - cam
        d /= np.linalg.norm(d)
        right = np.cross(d, (0.0, 0.0, 1.0))
        right /= np.linalg.norm(right) + 1e-9
        up = np.cross(right, d)
        sd = B[live[i]][8]
        ang = sd * 2.39996
        ca, sa = math.cos(ang), math.sin(ang)
        r1, u1 = ca * right + sa * up, -sa * right + ca * up
        base = len(V)
        for cu, cv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            V.append(p[i] + rr[i] * (cu * r1 + cv * u1))
            UV.append(((cu + 1) / 2, (cv + 1) / 2))
        F.append((base, base + 1, base + 2, base + 3))
        col = B[live[i]][6]
        C += [(col[0], col[1], col[2], float(op[i]))] * 4
        Sd += [sd] * 4
    SF._set(o, V, F, {"fx_col": ("CORNER", "FLOAT_COLOR", C), "fx_seed": ("CORNER", "FLOAT", Sd)}, uv=UV)
    return len(live)


def _puffs_live(tau: float, gain: float = 1.0):
    """The puffs alive at tau: centres, radii, opacities, headings (the trailer's at each one's birth), seeds."""
    B = smoke()
    tb = np.array([b[0] for b in B])
    life = np.array([b[5] for b in B])
    a = tau - tb
    live = np.flatnonzero((a > 0) & (a < life))
    if not len(live):
        return live, None, None, None, None
    p0 = np.array([B[i][1] for i in live], float)
    v0 = np.array([B[i][2] for i in live], float)
    k = np.array([B[i][9] for i in live])
    rise = np.array([B[i][10] for i in live])
    aa = a[live]
    e = np.exp(-k * aa)
    p = p0 + v0 * ((1 - e) / k)[:, None]
    p[:, 2] += rise * aa
    rr = np.array([B[i][3] for i in live]) + np.array([B[i][4] for i in live]) * np.sqrt(aa)
    u = aa / life[live]
    op = gain * np.array([B[i][7] for i in live]) * np.clip(aa / 0.10, 0, 1) * (1 - u) ** 1.6
    p[:, 2] = np.maximum(p[:, 2], 0.42 * rr * PUFF_SHAPE[2])
    yaw = np.array([bg.trailer_yaw(float(t)) for t in tb[live]])
    return live, p, rr, op, yaw


# --- the smoke's density grid (numpy: no Blender needed)

@functools.lru_cache(maxsize=1)
def _lattice() -> np.ndarray:
    return np.random.default_rng(6801).random((64, 64, 64)).astype(np.float32)


def _vnoise(P: np.ndarray) -> np.ndarray:
    """Value noise (0..1) at points P (..., 3) in lattice units (a 64-cell period): smooth, cheap, repeatable."""
    L = _lattice()
    f = np.floor(P)
    t = P - f
    t = t * t * (3.0 - 2.0 * t)
    i = f.astype(np.int64) & 63
    j = (i + 1) & 63
    x0, y0, z0 = i[..., 0], i[..., 1], i[..., 2]
    x1, y1, z1 = j[..., 0], j[..., 1], j[..., 2]
    tx, ty, tz = t[..., 0], t[..., 1], t[..., 2]
    c00 = L[x0, y0, z0] * (1 - tx) + L[x1, y0, z0] * tx
    c10 = L[x0, y1, z0] * (1 - tx) + L[x1, y1, z0] * tx
    c01 = L[x0, y0, z1] * (1 - tx) + L[x1, y0, z1] * tx
    c11 = L[x0, y1, z1] * (1 - tx) + L[x1, y1, z1] * tx
    return (c00 * (1 - ty) + c10 * ty) * (1 - tz) + (c01 * (1 - ty) + c11 * ty) * tz


def _fbm(P: np.ndarray, octaves: int = 4) -> np.ndarray:
    s = np.zeros(P.shape[:-1], np.float32)
    a, tot = 1.0, 0.0
    for o in range(octaves):
        s += a * _vnoise(P * (2.0 ** o) + 17.3 * o)
        tot += a
        a *= 0.55
    return s / tot


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smoke_grid(tau: float, gain: float = 1.0, voxel: float = VOXEL):
    """The smoke's density on a grid at tau (road frame): (array [i, j, k] = x, y, z, the first voxel's index, live puffs), or None.
    Each puff: an ellipsoid (PUFF_SHAPE times its radius, turned to the trailer's heading at its birth) whose density falls smoothly to
    nothing at its skin, cut into wisps by a noise in its own frame (it moves and grows with the puff)."""
    live, p, rr, op, yaw = _puffs_live(tau, gain)
    if not len(live):
        return None
    B = smoke()
    sx, sy, sz = PUFF_SHAPE
    half = np.stack([rr * max(sx, sy), rr * max(sx, sy), rr * sz], axis=1)
    i0 = np.floor((p - half).min(axis=0) / voxel).astype(np.int64) - 1
    i1 = np.ceil((p + half).max(axis=0) / voxel).astype(np.int64) + 2
    shape = tuple(int(v) for v in (i1 - i0))
    D = np.zeros(shape, np.float32)
    for j in range(len(live)):
        a = np.maximum(np.floor((p[j] - half[j]) / voxel).astype(np.int64) - i0, 0)
        b = np.minimum(np.ceil((p[j] + half[j]) / voxel).astype(np.int64) - i0 + 1, shape)
        if np.any(b <= a):
            continue
        xs, ys, zs = ((np.arange(a[k], b[k]) + i0[k]) * voxel - p[j][k] for k in range(3))
        X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
        c, s_ = math.cos(yaw[j]), math.sin(yaw[j])
        q = np.stack([(c * X + s_ * Y) / (rr[j] * sx), (-s_ * X + c * Y) / (rr[j] * sy), Z / (rr[j] * sz)], axis=-1)
        rad = np.sqrt((q * q).sum(axis=-1))
        fall = _smoothstep(0.98, 0.15, rad)
        seed = B[live[j]][8]
        wisp = _smoothstep(0.36, 0.68, _fbm(q * 1.9 + np.array((seed, 1.7 * seed, 2.9 * seed))))
        D[a[0]:b[0], a[1]:b[1], a[2]:b[2]] += (SMOKE_DENS * op[j]) * fall * wisp
    return D, i0, int(len(live))


MARK_W = 0.23                         # a truck tyre's print across


def place_marks(o, tau: float, on: bool = True) -> int:
    """A black strip under each locked tyre from where it locked to where it is now (fading in over the first metres)."""
    tl = bg.tau_lock()
    if not on or tau <= tl + 0.02:
        SF._set(o, [], [])
        o.hide_render = True
        return 0
    o.hide_render = False
    ts = np.linspace(tl, tau, max(3, int((tau - tl) * 40) + 2))
    V, F, Cc = [], [], []
    for x, y in TYRES:
        P = np.array([bg.trailer_point(q, (x, y, 0.0)) for q in ts])
        d = np.gradient(P, axis=0)
        d[:, 2] = 0.0
        n = np.stack([-d[:, 1], d[:, 0], np.zeros(len(d))], axis=1)
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        b0 = len(V)
        for i in range(len(P)):
            c = P[i].copy()
            c[2] = 0.0035
            V += [c - n[i] * MARK_W / 2, c + n[i] * MARK_W / 2]
            age = ts[i] - tl
            a = 0.62 * min(1.0, age / 0.25) * min(1.0, (tau - ts[i]) / 0.03 + 0.3)
            Cc.append(a)
        for i in range(len(P) - 1):
            F.append((b0 + 2 * i, b0 + 2 * i + 1, b0 + 2 * i + 3, b0 + 2 * i + 2))
    alpha = []
    for f in F:
        for q in f:
            alpha.append((0.0, 0.0, 0.0, Cc[q // 2]))
    SF._set(o, V, F, {"fx_col": ("CORNER", "FLOAT_COLOR", alpha)})
    return len(TYRES)


if __name__ == "__main__":
    import json
    import time
    t0 = time.time()
    S = sparks()
    tp = bg.tau_peak()
    a = tp - S["tb"]
    live = (a > 0) & (a < S["life"])
    print(json.dumps({"sparks": int(S["n"]), "live_at_peak": int(live.sum()), "mean_life": round(float(S["life"].mean()), 3),
                      "died_in_tyres": int(S["hit"].sum()), "puffs": len(smoke()),
                      "seconds": round(time.time() - t0, 1)}))
