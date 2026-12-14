"""EP.63 hydrolock, the clocks (pure numpy: the renderer, the timeline and the tests read the same numbers).

The car's runs along the road (x = 0, +y), each on its own clock t (s):
- "fast": the cherry sedan at 35 mph (V0) hits the flood; t = 0 when its bumper meets the water's edge (EDGE_Y). The water's drag
  on its front (half rho Cd times its width times the depth at the bumper, times U squared) slows it hard; the engine dies at
  T_LOCK, when the water over the bumper reaches the intake; it coasts to a stop.
- "wade": at a walking pace (WADE_V, 3.6 mph) through the deep middle; t = 0 with its reference point at Y_WADE.
- "parked": at rest on the dry road before the water (the snorkel and the intake shots).

The water's surface round a moving car (wave): still at WATER_Z far off; against the bumper a crest about the stagnation head
(U^2 / 2 g, capped), running ahead of it; along the sides, behind the bumper, over the engine, a trough (the water drawn down as it
speeds round the car); a wake spreading back from the corners at the Kelvin-like angle (asin 1 / F in shallow water, F = U / sqrt(g d)
the depth Froude number). Built up over a quarter second as the car goes in.

The water it throws (spray, the "fast" run only): parcels shed from the bumper's face and the front tyres' outsides whenever the car
is fast in deep enough water, ballistic with air drag; the young ones from the bumper form a sheet (one surface: parcel i of the
bumper's row, shed at time j), the older ones and the tyres' are drops. Parcels that land back in the water or meet the car are gone.

The engine (studio): EP.61's section, its cylinder cut to 9.9:1 (hydro_geom), on its four-stroke clock (cap_geom.engine_pose), with
WATER_ML of water on its crown: the piston stops STOP_DZ short of the top while the crank goes on, so the rod is shortened by the
difference and buckles (a half sine: its bow (2 / pi) sqrt(L delta))."""
from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.hydrolock import hydro_geom as g

GRAV = g.GRAV
V0 = 15.6                                     # m/s: 35 mph into the flood
WADE_V = 1.6                                  # m/s: 3.6 mph, a walking pace (3-4 mph: Parkers, facts row 10)
Y_WADE = -24.0                                # the wading run's reference point at its t = 0: knee-deep water (0.22-0.36 m at
#                                               the nose over the shots), where its bow wave stays under the intake
Y_PARK = g.EDGE_Y - g.NOSE - 2.5              # parked 2.5 m short of the water
MASS = 1300.0
DRAG_K = 0.5 * 1000.0 * 0.9 * 1.55 / MASS     # 1/m per metre of depth: half rho Cd (0.9) times the front's width (1.55 m), over m
ROLL_K = 0.18                                 # m/s^2 per metre of depth: the tyres wading
T_LOCK = 0.50                                 # s after the bumper meets the water: the sheet it throws has buried the intake's mouth for
#                                               a quarter second, and the engine dies
DEAD = 1.3                                    # m/s^2: the dead engine (in gear) and the tyres wading, once it has died
DT = 0.001
T_MAX = 9.0


@functools.lru_cache(maxsize=None)
def _fast_table():
    """The fast run integrated once: t, y (the car's reference point), U, the bumper's depth."""
    n = int(T_MAX / DT) + 1
    t = np.arange(n) * DT
    y = np.zeros(n)
    u = np.zeros(n)
    y[0], u[0] = g.EDGE_Y - g.NOSE, V0
    for i in range(1, n):
        d = g.depth_at(y[i - 1] + g.NOSE)
        acc = -DRAG_K * d * u[i - 1] ** 2 - ROLL_K * d - 9.81 * g.road_slope(y[i - 1])
        if t[i] < T_LOCK:
            acc = -DRAG_K * d * u[i - 1] ** 2                         # (the driver still on the throttle: only the water's push)
        else:
            acc -= DEAD
        u[i] = max(0.0, u[i - 1] + acc * DT)
        y[i] = y[i - 1] + u[i] * DT
    return t, y, u


def car(run: str, t: float) -> dict:
    """The car on a run at time t: its reference point's y and height, its speed, its pitch (rad, nose up +) and its wheels' turn."""
    if run == "fast":
        if t <= 0.0:
            y, u, acc = g.EDGE_Y - g.NOSE + V0 * t, V0, 0.0
        else:
            tt, yy, uu = _fast_table()
            y, u = float(np.interp(t, tt, yy)), float(np.interp(t, tt, uu))
            acc = (float(np.interp(t + 0.02, tt, uu)) - float(np.interp(t - 0.02, tt, uu))) / 0.04
    elif run == "wade":
        y, u, acc = Y_WADE + WADE_V * t, WADE_V, 0.0
    else:
        y, u, acc = Y_PARK, 0.0, 0.0
    zf, zr = g.road_z(y + g.FRONT_AXLE), g.road_z(y - g.REAR_AXLE)
    pitch = math.atan2(zf - zr, g.FRONT_AXLE + g.REAR_AXLE) + 0.0028 * acc         # the road's slope; the nose dives as it slows
    z = zr + (zf - zr) * g.REAR_AXLE / (g.FRONT_AXLE + g.REAR_AXLE)
    return {"y": y, "z": z, "u": u, "acc": acc, "pitch": pitch, "spin": distance(run, t) / g.TYRE_R,
            "depth": g.depth_at(y + g.NOSE)}


def distance(run: str, t: float) -> float:
    if run == "fast":
        if t <= 0.0:
            return V0 * t
        tt, yy, _ = _fast_table()
        return float(np.interp(t, tt, yy)) - (g.EDGE_Y - g.NOSE)
    if run == "wade":
        return WADE_V * t
    return 0.0


def stop_time() -> float:
    tt, _, uu = _fast_table()
    i = int(np.argmax(uu <= 0.0)) if np.any(uu <= 0.0) else len(uu) - 1
    return float(tt[i])


# ---------------------------------------------------------------- the water's surface

def wave_params(u: float, d: float, ramp: float = 1.0) -> dict:
    """The pattern's sizes for a car at speed u in water d deep at its bumper."""
    if d <= 0.02 or u <= 0.01:
        return {"ab": 0.0, "at": 0.0, "lc": 1.0, "cot": 1.0, "lr": 2.0, "lam": 1.0}
    f = u / math.sqrt(GRAV * d)
    head = u * u / (2 * GRAV)
    dk = min(1.0, d / 0.30) ** 0.5
    ab = min(head, 0.45) * dk * ramp
    at = 0.75 * min(head, 0.16) * dk * ramp
    return {"ab": ab, "at": at, "lc": 0.45 + 0.9 * min(f, 1.2), "cot": math.sqrt(max(f * f - 1.0, 0.0)) + 0.75,
            "lr": 1.2 + 1.6 * min(f, 3.0), "lam": max(0.35, 2 * math.pi * u * u / GRAV * 0.6), "f": f}


def wave_field(X, Y, yc: float, P: dict):
    """The surface's height over still water (m) at world X, Y for a car with its reference point at (0, yc) (pattern P)."""
    if P["ab"] <= 0.0 and P["at"] <= 0.0:
        return np.zeros(np.broadcast(X, Y).shape)
    a = g.NOSE - (np.asarray(Y) - yc)                                # back from the bumper (negative: ahead of it)
    r = np.maximum(np.abs(np.asarray(X)) - (g.HALF_W - 0.05), 0.0)  # out from the car's side
    ae = a - r * P["cot"]                                            # the pattern spreads back as it goes out
    ahead = P["ab"] * np.exp(np.minimum(ae, 0.0) / P["lc"])
    side = (P["ab"] * np.exp(-(np.maximum(ae, 0.0) / 0.22) ** 2) - P["at"] * np.exp(-((ae - 0.80) / 0.48) ** 2)
            + 0.35 * P["ab"] * np.sin(2 * math.pi * (ae - 0.25) / P["lam"]) * np.exp(-np.maximum(ae - 0.25, 0.0) / (1.5 * P["lam"]))
            * (ae > 0.25))
    eta = np.where(ae < 0.0, ahead, side)
    spread = np.exp(-r / P["lr"])
    behind = np.exp(-np.maximum(a - (g.NOSE + g.TAIL) - 2.0, 0.0) / 6.0)
    return eta * spread * behind


def ramp_in(run: str, t: float) -> float:
    if run == "fast":
        return min(1.0, max(0.0, t / 0.25))
    return 1.0


def surface(run: str, t: float, X, Y):
    """The water's height (world z) at X, Y at time t of a run."""
    c = car(run, t)
    P = wave_params(c["u"], c["depth"], ramp_in(run, t))
    return g.WATER_Z + wave_field(X, Y, c["y"], P)


def crest_z(run: str, t: float) -> float:
    """The water's height against the bumper's face (the intake's danger)."""
    c = car(run, t)
    P = wave_params(c["u"], c["depth"], ramp_in(run, t))
    return g.WATER_Z + P["ab"]


def bay_z(run: str, t: float) -> float:
    """The water's height along the car's side over the engine (0.8 m back from the bumper: the trough's bottom)."""
    c = car(run, t)
    P = wave_params(c["u"], c["depth"], ramp_in(run, t))
    return float(g.WATER_Z + wave_field(np.array([g.HALF_W]), np.array([c["y"] + g.NOSE - 0.80]), c["y"], P)[0])


# ---------------------------------------------------------------- the spray

N_ROW = 44                                    # parcels across the bumper's face per shedding step
SHED_DT = 1.0 / 240.0
SHEET_AGE = 0.20                              # s: the bumper's parcels hold together as a sheet this long (torn at its edge), then break up
SUB = 56                                      # drops per parcel (a dense cloud: rendered as points, most under a pixel)
LIFE = 2.2
AIR_K = 0.55                                  # 1/s: the drops' air drag (linear)
SHEET_PTS = 110                               # points per cell of the sheet (a curtain of drops, densest at the bumper)
STREAK = 0.0007                               # s: drops are drawn at least this long along their flight (they read as flying water)


def _hull_top(yl):
    """The car's height (m over its ground) along its length yl (its own frame): bumper, hood, windscreen, roof, deck."""
    return np.interp(yl, [-g.TAIL - 0.05, -g.TAIL + 0.25, -1.20, -0.85, 0.40, 0.82, 1.55, g.NOSE - 0.05, g.NOSE + 0.02],
                     [0.80, 0.95, 1.02, 1.24, 1.26, 0.90, 0.80, 0.62, 0.0])


def _shed(te: np.ndarray):
    """The car's state at the shedding times te (arrays): reference y, speed, bumper depth and the spray's strength."""
    tt, yy, uu = _fast_table()
    y = np.interp(te, tt, yy)
    u = np.interp(te, tt, uu)
    d = np.array([g.depth_at(v + g.NOSE) for v in y])
    s = np.clip((u - 2.5) / 9.0, 0.0, 1.0) * np.sqrt(np.clip(d / 0.22, 0.0, 1.0)) * np.clip(te / 0.06, 0.0, 1.0)
    return y, u, d, s


def _ballistic(p0, v0, tau):
    """Positions and velocities after tau of parcels from p0 at v0: gravity and linear air drag."""
    e = np.exp(-AIR_K * tau)[:, None]
    gv = np.array([0.0, 0.0, -GRAV])
    v = v0 * e + gv / AIR_K * (e - 1.0)
    p = p0 + v0 * (1.0 - e) / AIR_K + gv / AIR_K * (tau[:, None] - (1.0 - e) / AIR_K)
    return p, v


def _launch(te, rng_key: int):
    """The parcels shed at times te from the bumper's row (N_ROW each) and the two front tyres (4 each): start points and
    velocities, their across-the-row coordinate (s in -1..1, None for the tyres') and strengths."""
    y, u, d, s = _shed(te)
    k = len(te)
    rs = np.linspace(-1.0, 1.0, N_ROW)
    S_ = np.broadcast_to(rs, (k, N_ROW))
    U = u[:, None]
    st = s[:, None]
    zw = g.WATER_Z + np.array([wave_params(a, b, min(1.0, max(0.0, t / 0.25)))["ab"] for a, b, t in zip(u, d, te)])[:, None]
    p0 = np.stack([S_ * 0.76, np.broadcast_to(y[:, None] + g.NOSE + 0.03, (k, N_ROW)), np.broadcast_to(zw, (k, N_ROW))], -1)
    fing = 1.0 + 0.22 * np.sin(7.3 * S_ + 1.1) + 0.10 * np.sin(17.9 * S_ + 0.4)     # the sheet's rim: fingers, not a straight edge
    v0 = np.stack([U * (0.06 * S_ + 0.26 * S_ * np.abs(S_)), U + 0.0 * S_, U * (0.36 + 0.10 * (1 - S_ ** 2)) * fing], -1) * \
        np.sqrt(st)[..., None]
    v0[..., 1] = U * (0.95 - 0.10 * S_ ** 2)       # the bumper's face turns the water up (it keeps the car's speed): a wall in front,
    #                                                the corners throw it outward (up to about 3 m: over the roof, not over the trees)
    # the front tyres' outsides: rooster tails out to the sides
    ts = np.array([-1, -1, 1, 1], float)
    py = np.broadcast_to(y[:, None] + g.FRONT_AXLE + np.array([-0.05, 0.10, -0.05, 0.10]), (k, 4))
    pt = np.stack([np.broadcast_to(ts * (g.TRACK_X + 0.11), (k, 4)), py, np.broadcast_to(g.WATER_Z + 0.02, (k, 4))], -1)
    vt = np.stack([U * 0.34 * ts, U * 0.72 + 0.0 * ts, U * 0.30 + 0.0 * ts], -1) * np.sqrt(st)[..., None]
    vt[..., 1] = U * 0.72
    return p0, v0, S_, st, pt, vt


def spray(t: float, shutter: float, seed: int = 7) -> dict:
    """The fast run's thrown water at time t: the sheet (verts (N_ROW, m, 3) on its grid, its faces) and the drops (centres, unit
    directions, half lengths, radii), each drop stretched along its motion by the shutter (s of the clock the frame's exposure
    lasts)."""
    out = {"sheet_v": np.zeros((0, 3)), "sheet_f": np.zeros((0, 4), int), "sheet_age": np.zeros(0), "c": np.zeros((0, 3)),
           "pc": np.zeros((0, 3)), "pr": np.zeros(0),
           "u": np.zeros((0, 3)),
           "hl": np.zeros(0), "r": np.zeros(0)}
    if t <= 0.0:
        return out
    n = int(min(t, LIFE) / SHED_DT)
    te = t - (np.arange(n) + 0.5) * SHED_DT                             # shedding times, newest first
    te = te[te > 0.0]
    if len(te) == 0:
        return out
    p0, v0, S_, st, pt, vt = _launch(te, seed)
    tau = t - te
    k = len(te)
    c_now = car("fast", t)
    # the sheet: the bumper's parcels younger than SHEET_AGE (and strong enough), on their mean paths
    young = (tau < SHEET_AGE) & (st[:, 0] > 0.05)
    m = int(young.sum())
    if m >= 2:
        P, _ = _ballistic(p0[young].reshape(-1, 3), v0[young].reshape(-1, 3), np.repeat(tau[young], N_ROW))
        P = P.reshape(m, N_ROW, 3)
        hidden = _inside_car(P.reshape(-1, 3), c_now, pad=0.0)
        idx = np.arange(m * N_ROW).reshape(m, N_ROW)
        F = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], -1)
        out["sheet_v"], out["sheet_f"] = P.reshape(-1, 3), F
        age = np.repeat((tau[young] / SHEET_AGE)[:, None], N_ROW, 1)          # 0 at the bumper, 1 at the sheet's torn edge
        out["sheet_age"] = np.where(hidden, 3.0, np.maximum(age, np.abs(np.broadcast_to(S_[0], (m, N_ROW))) ** 6).ravel())
        out["pc"], out["pr"] = _sheet_points(P, age, S_[0], hidden.reshape(m, N_ROW), c_now, seed)
    # the drops: the older bumper parcels (SUB each, scattered) and all the tyres'
    rng = np.random.default_rng(seed)
    old = ~young
    jit_b = rng.normal(0.0, 1.0, (k, N_ROW, SUB, 3))
    jit_t = rng.normal(0.0, 1.0, (k, 4, SUB, 3))
    rad_b = np.exp(rng.uniform(math.log(0.0008), math.log(0.0050), (k, N_ROW, SUB)))
    rad_t = np.exp(rng.uniform(math.log(0.0008), math.log(0.0045), (k, 4, SUB)))
    cs, us, hls, rs = [], [], [], []
    for p_, v_, jit, rad, mask in ((p0, v0, jit_b, rad_b, old), (pt, vt, jit_t, rad_t, np.ones(k, bool))):
        if not mask.any():
            continue
        nn = p_.shape[1]
        pp = np.repeat(p_[mask][:, :, None, :], SUB, 2).reshape(-1, 3)
        sp = np.linalg.norm(v_[mask], axis=-1, keepdims=True)
        jj = np.clip(jit[mask], -2.2, 2.2) * np.array([0.12, 0.09, 0.07])            # (less scatter up than across)
        vv = (np.repeat(v_[mask][:, :, None, :], SUB, 2) + np.repeat(sp[:, :, None, :], SUB, 2) * jj).reshape(-1, 3)
        ta = np.repeat(np.repeat(tau[mask][:, None], nn, 1)[:, :, None], SUB, 2).ravel()
        rr = rad[mask].reshape(-1)
        P, Vv = _ballistic(pp, vv, ta)
        alive = (P[:, 2] > g.WATER_Z - 0.02) & (np.linalg.norm(vv, axis=1) > 0.4)
        alive &= ~((P[:, 2] < g.WATER_Z + 0.07) & (Vv[:, 2] < 0.0))      # (landing: gone into the water, not lying on it as grit)
        if nn == N_ROW:                                              # (thinner in the middle: the corners throw the most)
            ws_ = np.repeat(np.repeat(np.broadcast_to(0.40 + 0.60 * S_[0] ** 2, (int(mask.sum()), nn))[:, :, None], SUB, 2), 1).ravel()
            alive &= rng.random(len(alive)) < ws_
        alive &= ~_inside_car(P, c_now)
        P, Vv, rr = P[alive], Vv[alive], rr[alive]
        spd = np.linalg.norm(Vv, axis=1)
        cs.append(P)
        us.append(Vv / np.maximum(spd, 1e-6)[:, None])
        hls.append(rr + 0.5 * spd * max(shutter, STREAK))
        rs.append(rr)
    if cs:
        out["c"], out["u"], out["hl"], out["r"] = np.concatenate(cs), np.concatenate(us), np.concatenate(hls), np.concatenate(rs)
    return out


def _sheet_points(P, age, s_row, hidden, c_now, seed: int):
    """The sheet as a curtain of drops: points spread over each cell of its grid (P: (m, N_ROW, 3), newest row first), as many a
    cell wherever it holds together (densest at the bumper, where its cells are small), thinning toward its torn rim, which is
    ragged (each column tears at its own age), scattered across the sheet by a few cm (more as it ages). Radii 1-4 mm."""
    rng = np.random.default_rng(seed + 101)
    m, n = P.shape[:2]
    a_q = 0.5 * (age[:-1, :-1] + age[1:, 1:])
    s_q = 0.5 * (s_row[:-1] + s_row[1:])[None, :]
    tear = 0.62 + 0.22 * np.sin(13.1 * s_q + 0.7) + 0.12 * np.sin(29.3 * s_q + 2.1)         # each column's own tearing age
    w = np.clip((tear - a_q) / 0.30, 0.0, 1.0) ** 0.7 * np.clip((1.0 - np.abs(s_q)) / 0.12, 0.0, 1.0)
    w = np.where(hidden[:-1, :-1] | hidden[1:, 1:], 0.0, w)
    cnt = rng.poisson(SHEET_PTS * w).ravel()
    tot = int(cnt.sum())
    if tot == 0:
        return np.zeros((0, 3)), np.zeros(0)
    cell = np.repeat(np.arange(cnt.size), cnt)
    i, j = np.divmod(cell, n - 1)
    u, v = rng.random(tot)[:, None], rng.random(tot)[:, None]
    p00, p01, p10, p11 = P[i, j], P[i, j + 1], P[i + 1, j], P[i + 1, j + 1]
    X = (1 - u) * ((1 - v) * p00 + v * p01) + u * ((1 - v) * p10 + v * p11)
    nrm = np.cross(p01 - p00, p10 - p00)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    ai = a_q.ravel()[cell]
    X = X + nrm * rng.normal(0.0, 1.0, (tot, 1)) * (0.010 + 0.05 * ai[:, None]) + rng.normal(0.0, 0.006, (tot, 3))
    keep = (X[:, 2] > g.WATER_Z - 0.01) & ~_inside_car(X, c_now)
    r = np.exp(rng.uniform(math.log(0.0010), math.log(0.0040), tot))
    return X[keep], r[keep]


def _car_frame(P, c):
    """World points into the car's frame (x across, y along from its reference point, z over its ground), pitch ignored."""
    return np.stack([P[:, 0], P[:, 1] - c["y"], P[:, 2] - c["z"]], -1)


def _inside_car(P, c, pad: float = 0.03):
    L = _car_frame(P, c)
    return (np.abs(L[:, 0]) < g.HALF_W + pad) & (L[:, 1] > -g.TAIL - pad) & (L[:, 1] < g.NOSE + pad) & \
        (L[:, 2] < _hull_top(L[:, 1]) + pad)


def _clear_of_car(P, c, keep_shape: bool = False):
    """The sheet's points pushed up out of the car's hull (water flowing over the hood rides on it, 3 cm up)."""
    L = _car_frame(P, c)
    inside = (np.abs(L[:, 0]) < g.HALF_W + 0.03) & (L[:, 1] > -g.TAIL) & (L[:, 1] < g.NOSE + 0.03)
    top = _hull_top(L[:, 1]) + 0.03
    P = P.copy()
    P[:, 2] = np.where(inside & (L[:, 2] < top), c["z"] + top, P[:, 2])
    return P


# ---------------------------------------------------------------- the engine

A_BORE = g.A_BORE
WATER_H = g.WATER_ML * 1e-6 / A_BORE          # the water's layer on the crown (m): 11.5 mm
ROD_BEAM = (0.16, 0.84)                       # the rod's shank: between the eyes (fractions of its length from the pin)


def engine(cycle: float, water: float = 0.0, locked: bool = False) -> dict:
    """The section at a point of its cycle (cap_geom.engine_pose) with `water` (0..1 of WATER_ML) on the crown. Locked: the water
    fills the space over the piston before the top, so the piston stops there (STOP_DZ) and the crank's further travel shortens the
    rod (delta), bowing it sideways (bow, m) in the cut's plane."""
    p = dict(g.cg.engine_pose(cycle))
    E = g.cg.ENG
    p["delta"], p["bow"] = 0.0, 0.0
    if locked:
        pin_stop = E["pin_z_tdc"] + g.STOP_DZ
        if p["pin_z"] > pin_stop:
            cy, cz = p["crank_pin"]
            chord = math.hypot(cy, pin_stop - cz)
            p["delta"] = max(0.0, E["rod_l"] - chord)
            p["pin_z"] = pin_stop
            p["piston_dz"] = g.STOP_DZ
            p["rod_tilt"] = math.atan2(cy, pin_stop - cz)
            beam = E["rod_l"] * (ROD_BEAM[1] - ROD_BEAM[0])
            p["bow"] = 2.0 / math.pi * math.sqrt(beam * p["delta"])
    p["water_h"] = WATER_H * water
    return p


def lock_cycle() -> float:
    """The cycle point (0..1, 0 = top dead centre firing) where the piston first meets the water on its compression stroke."""
    E = g.cg.ENG
    pin_stop = E["pin_z_tdc"] + g.STOP_DZ
    for c in np.linspace(0.75, 1.0, 5001):
        if g.cg.engine_pose(c)["pin_z"] >= pin_stop:
            return float(c)
    return 1.0


def rod_bend(V: np.ndarray, delta: float, bow: float) -> np.ndarray:
    """The rod's verts (its own frame: the pin's eye at the origin, the big end's at (0, 0, -l); y across in the cut's plane) bent:
    the shank shortened by delta and bowed by a half sine (+y), the eyes kept round (the big one moved up by delta)."""
    l = g.cg.ENG["rod_l"]
    z0, z1 = -ROD_BEAM[0] * l, -ROD_BEAM[1] * l
    V = np.array(V, float)
    z = V[:, 2]
    u = np.clip((z0 - z) / (z0 - z1), 0.0, 1.0)                       # 0 at the shank's top, 1 at its foot
    V[:, 1] = V[:, 1] + bow * np.sin(math.pi * u)
    V[:, 2] = z + delta * u
    return V


# ---------------------------------------------------------------- the straw

def straw_line(push: float, n: int = 61):
    """A drinking straw (STRAW: 21 cm) pushed end to end: push 0..1. Up to 0.35 it only bows (a half sine growing to 4 % shorter),
    then the bow gathers into a crease at its middle (two halves folding to 40 degrees). Returns its centreline (n, 3) in its own frame (its foot at the
    origin, up +z, bowing +y) and the top's drop (m)."""
    L = g.STRAW["l"]
    s = np.linspace(0.0, 1.0, n)
    push = min(1.0, max(0.0, push))
    if push <= 0.35:
        sh = 0.04 * (push / 0.35) ** 1.5 * L
        a = 2.0 / math.pi * math.sqrt(L * sh)
        z = s * (L - sh)
        y = a * np.sin(math.pi * s)
        return np.stack([np.zeros(n), y, z], -1), sh
    k = (push - 0.35) / 0.65
    drop = L * (0.04 + (1.0 - math.cos(math.radians(40.0)) - 0.04) * k)          # on to two halves folded 40 degrees
    a = 2.0 / math.pi * math.sqrt(L * drop)
    y_bow, z_bow = a * np.sin(math.pi * s), s * (L - drop)
    h = 0.5 * L
    ang = math.acos(1.0 - drop / L)
    yk, zk = h * math.sin(ang), h * math.cos(ang)
    y_k = np.where(s <= 0.5, s / 0.5 * yk, (1 - s) / 0.5 * yk) - 0.004 * np.exp(-((s - 0.5) / 0.03) ** 2) * k
    z_k = np.where(s <= 0.5, s / 0.5 * zk, zk + (s - 0.5) / 0.5 * zk)
    w = k ** 0.7                                                       # (the bow gathers into the crease)
    return np.stack([np.zeros(n), (1 - w) * y_bow + w * y_k, (1 - w) * z_bow + w * z_k], -1), drop
