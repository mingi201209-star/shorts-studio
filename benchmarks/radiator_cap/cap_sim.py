"""EP.61 motion: the geyser (droplets, the jet's column, the steam), the bubbles, the ice and the crack in the engine's cut, the
antifreeze poured from the jug and the air through the radiator. Pure numpy and deterministic (seeded): the renderer, the gates and the
tests call the same functions for any time.

Times: t is seconds after the cap pops (the eruption) unless said otherwise; the renderer maps film time to these per shot."""
from __future__ import annotations

import math

import numpy as np

from benchmarks.radiator_cap import cap_geom as g

NECK_TOP = np.array((g.NECK_C[0], g.NECK_C[1], g.SEAT_Z + 0.002))
AXIS = np.array((g.JET_TILT[0], g.JET_TILT[1], 1.0)) / math.sqrt(1.0 + g.JET_TILT[0] ** 2 + g.JET_TILT[1] ** 2)
LAND_Z = 0.705                                   # droplets falling back below this have landed on the bay (hidden)
GVEC = np.array((0.0, 0.0, -g.GRAV))


def _basis(a):
    """Two unit vectors across the axis a."""
    t = np.array((1.0, 0.0, 0.0)) if abs(a[0]) < 0.9 else np.array((0.0, 1.0, 0.0))
    u = np.cross(a, t)
    u /= np.linalg.norm(u)
    return u, np.cross(a, u)


def _rate_grid(n: int = 4001):
    T = np.linspace(0.0, g.JET_FALL, n)
    r = np.array([g.jet_rate(x) for x in T])
    cdf = np.concatenate(([0.0], np.cumsum(0.5 * (r[1:] + r[:-1]) * np.diff(T))))
    return T, cdf / cdf[-1]


class Drops:
    """The droplets: launched over the eruption in proportion to its rate, inside a cone round the jet's axis, slowed by air (linear
    drag, a drop's terminal speed growing with its size) and pulled down; hidden once they fall back below LAND_Z."""

    def __init__(self, n: int = g.N_DROPS, seed: int = 61):
        rng = np.random.default_rng(seed)
        T, cdf = _rate_grid()
        u = (np.arange(n) + rng.uniform(0.0, 1.0, n)) / n
        self.t0 = np.interp(u, cdf, T)
        rate = np.array([g.jet_rate(x) for x in self.t0])
        th = g.JET_SPREAD * np.sqrt(rng.uniform(0.0, 1.0, n))
        ph = rng.uniform(0.0, 2 * math.pi, n)
        ua, va = _basis(AXIS)
        d = (np.cos(th)[:, None] * AXIS + (np.sin(th) * np.cos(ph))[:, None] * ua + (np.sin(th) * np.sin(ph))[:, None] * va)
        sp = g.JET_V[0] + (g.JET_V[1] - g.JET_V[0]) * rng.beta(2.2, 1.4, n)
        sp *= (0.55 + 0.45 * rate) * (1.0 - 0.25 * (th / g.JET_SPREAD) ** 2)
        self.v0 = d * sp[:, None]
        rr = g.NECK_RI * 0.8 * np.sqrt(rng.uniform(0.0, 1.0, n))
        pa = rng.uniform(0.0, 2 * math.pi, n)
        self.p0 = NECK_TOP + (rr * np.cos(pa))[:, None] * ua + (rr * np.sin(pa))[:, None] * va
        self.r = np.exp(rng.uniform(math.log(0.0016), math.log(0.0060), n))
        self.k = g.GRAV / (4.0 + 1500.0 * self.r)            # drag rate (1/s): g / terminal speed

    def at(self, t: float) -> dict:
        """The droplets in the air at t: centres, velocities, radii (arrays over the live ones)."""
        dt = t - self.t0
        live = dt > 0.0
        dt = np.where(live, dt, 0.0)
        k = self.k
        e = np.exp(-k * dt)
        p = self.p0 + self.v0 * ((1.0 - e) / k)[:, None] + GVEC * (dt / k - (1.0 - e) / k ** 2)[:, None]
        v = self.v0 * e[:, None] + GVEC * ((1.0 - e) / k)[:, None]
        over_bay = (np.abs(p[:, 0]) < 0.78) & (p[:, 1] < 1.92)   # over the bay they land on the engine; past the fender, the ground
        land = np.where(over_bay, LAND_Z, 0.01)
        live &= (p[:, 2] > land) | (v[:, 2] > 0.0)
        return {"p": p[live], "v": v[live], "r": self.r[live]}

    def top(self, t: float) -> float:
        a = self.at(t)
        return float(a["p"][:, 2].max()) if len(a["p"]) else float(NECK_TOP[2])


def column(t: float, n: int = 26) -> list:
    """The jet's unbroken column above the neck (rings: centre, radius), up to where it breaks into droplets; empty when weak."""
    rate = g.jet_rate(t)
    if rate < 0.03:
        return []
    hb = 0.06 + 0.24 * rate                                  # the break-up height (m): flashing coolant tears apart fast
    out = []
    ua, va = _basis(AXIS)
    for i in range(n):
        s = hb * i / (n - 1)
        wob = 0.004 * rate * (s / hb) * np.array((math.sin(37.0 * t + 21.0 * s), math.cos(29.0 * t + 17.0 * s)))
        c = NECK_TOP + AXIS * s + ua * wob[0] + va * wob[1]
        r = g.NECK_RI * (0.85 + 1.7 * (s / hb) ** 0.8) * (0.75 + 0.25 * rate) * (1.0 + 0.16 * math.sin(53.0 * t + 40.0 * s)
                                                                                + 0.08 * math.sin(91.0 * t + 97.0 * s))
        if i == n - 1:
            r *= 0.4
        out.append((c, r))
    return out


# ---------------------------------------------------------------- the steam
PUFF_DT = 0.085                     # a puff leaves the neck every PUFF_DT (s), the slots reused round-robin
PUFF_LIFE = 3.6
BREEZE = (-0.21, 0.13)              # the breeze (m/s, x and y): toward the car's left front, so the plume leans over the open bay


def steam_rate(te: float) -> float:
    """How much steam leaves the neck at te: with the jet, then dying away slowly (the hot coolant keeps boiling)."""
    if te < 0.0:
        return 0.0
    return max(g.jet_rate(te), 0.75 * math.exp(-te / g.STEAM_TAU))


def puffs(t: float, n_slots: int, seed: int = 7) -> list:
    """The steam puffs alive at t: (centre, radius, density 0..1, random). Each slot shows its latest puff. A puff is thrown up the
    jet fast and braked hard by the air (it billows out rather than rising as a column), then buoyancy lifts it slowly while the breeze
    bends the plume over; it swells and thins as it goes. Steam is clear where it leaves the neck and turns to white mist as it mixes
    with the air, so a puff fades in over its first 0.15 s (the liquid jet shows through at the neck)."""
    rng = np.random.default_rng(seed)
    jit = rng.uniform(-0.5, 0.5, (n_slots, 6))
    out = []
    period = n_slots * PUFF_DT
    ua, va = _basis(AXIS)
    for k in range(n_slots):
        if t < k * PUFF_DT:
            continue
        m = math.floor((t - k * PUFF_DT) / period)
        te = k * PUFF_DT + m * period
        age = t - te
        if age > PUFF_LIFE:
            continue
        s = steam_rate(te)
        if s < 0.02:
            continue
        j = jit[k]
        v0 = (1.5 + 3.6 * s) * (1.0 + 0.35 * j[0])            # up the jet (m/s), braked by the air (tau 0.24 s)
        tau = 0.24
        rise = v0 * tau * (1.0 - math.exp(-age / tau)) + 0.22 * age     # then buoyancy keeps it going, slowly
        spread = 0.30 * age ** 0.7 * (0.6 + 0.4 * s)             # it billows out sideways from the jet
        side = (ua * j[3] + va * j[4]) * 2.0 * spread
        drift = np.array((BREEZE[0], BREEZE[1], 0.0)) * age ** 1.3     # the breeze bends the plume over (it takes hold slowly)
        c = NECK_TOP + AXIS * rise + side + drift
        r = 0.045 + 0.40 * age ** 0.6 * (0.8 + 0.4 * s) * (1.0 + 0.25 * j[5])     # flashing coolant makes a lot of steam
        dens = s * math.exp(-age / 1.1) * min(1.0, age / 0.15) ** 1.5
        out.append((c, r, dens, float(j[5] + 0.5)))
    return out


# ---------------------------------------------------------------- the engine's cut: bubbles, ice, the crack
N_BUBBLE_SITES = 70


def bubbles(t: float, boil: float, flash: float = 0.0, seed: int = 11) -> list:
    """Bubbles on the cut plane of the jacket (y, z, radius), section coordinates. boil (0..1): how hard the coolant boils at the hot
    liner wall (bubbles grow on the wall, let go and rise, shrinking in the cooler coolant); flash (0..1): the whole jacket boiling at
    once (the cap gone)."""
    rng = np.random.default_rng(seed)
    out = []
    lo, hi = g.JACKET_Z
    w_in, w_out = g.LINER_RO, g.JACKET_RO
    if boil > 0.0:
        site_z = rng.uniform(lo + 0.006, hi - 0.012, N_BUBBLE_SITES)
        side = np.where(rng.uniform(0, 1, N_BUBBLE_SITES) < 0.5, -1.0, 1.0)
        freq = rng.uniform(1.4, 3.2, N_BUBBLE_SITES)
        ph0 = rng.uniform(0.0, 1.0, N_BUBBLE_SITES)
        thr = rng.uniform(0.0, 1.0, N_BUBBLE_SITES)
        rmax = rng.uniform(0.0014, 0.0036, N_BUBBLE_SITES)
        for i in range(N_BUBBLE_SITES):
            if thr[i] > boil:
                continue
            ph = (t * freq[i] + ph0[i]) % 1.0
            grow = min(1.0, ph / 0.35)                        # growing on the wall, then away
            if ph < 0.35:
                yy, zz = w_in + rmax[i] * grow, site_z[i]
                r = rmax[i] * grow
            else:
                q = (ph - 0.35) / 0.65
                zz = site_z[i] + q * (0.020 + 0.05 * boil)
                yy = w_in + rmax[i] + q * (w_out - w_in) * 0.45
                r = rmax[i] * (1.0 - q * (1.0 - 0.6 * boil))  # (cooler coolant shrinks it unless it boils hard)
            if zz + r > hi - 0.001 or r < 0.0003:
                continue
            out.append((side[i] * yy, zz, r))
    if flash > 0.0:
        N = 260
        n = int(N * flash)
        y = rng.uniform(w_in + 0.0015, w_out - 0.0015, N)[:n]
        z = rng.uniform(lo + 0.002, hi - 0.003, N)[:n]
        sd = np.where(rng.uniform(0, 1, N) < 0.5, -1.0, 1.0)[:n]
        r = rng.uniform(0.0012, 0.0042, N)[:n] * min(1.0, 0.3 + flash)
        rise = (t * rng.uniform(0.02, 0.06, N)[:n]) % (hi - lo)
        zz = lo + (z - lo + rise) % (hi - lo - 0.004) + 0.002
        for yy, z1, rr, s in zip(y, zz, r, sd):
            rr = min(rr, (w_out - w_in) / 2 - 0.0004, hi - 0.001 - z1)
            if rr > 0.0003:
                out.append((s * min(max(yy, w_in + rr + 0.0002), w_out - rr - 0.0002), z1, rr))
    return out


def ice_front(u: float) -> float:
    """The ice's inner edge (its distance from the bore's axis) as the jacket freezes from the outside wall in (u 0..1)."""
    u = min(max(u, 0.0), 1.0)
    return g.JACKET_RO - (g.JACKET_RO - g.LINER_RO) * (1.0 - (1.0 - u) ** 1.6)


def crack(u: float) -> list:
    """The crack on the cut face (y, z), grown from the block's outer wall inward to the jacket (u 0..1)."""
    pts = [np.array(p) for p in g.CRACK]
    seg = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    want = min(max(u, 0.0), 1.0) * total
    out = [pts[0]]
    run = 0.0
    for a, b, s in zip(pts, pts[1:], seg):
        if run + s <= want:
            out.append(b)
            run += s
        else:
            if want > run:
                out.append(a + (b - a) * ((want - run) / s))
            break
    return out


# ---------------------------------------------------------------- the jug's pour and the air through the radiator
JUG_SPOUT = np.array((g.NECK_C[0] - 0.12, g.NECK_C[1] - 0.09, g.SEAT_Z + 0.21))   # from the neck's left: the prop rod stands on its right
POUR_VZ = -0.28                                  # the stream leaves the tipped jug's neck a little downward (m/s)
POUR_TARGET = np.array((g.NECK_C[0], g.NECK_C[1], g.SEAT_Z - 0.012))


def _pour_flight():
    dz = JUG_SPOUT[2] - POUR_TARGET[2]
    tf = (POUR_VZ + math.sqrt(POUR_VZ ** 2 + 2 * g.GRAV * dz)) / g.GRAV
    vh = (POUR_TARGET[:2] - JUG_SPOUT[:2]) / tf
    return tf, vh


def pour_dir() -> np.ndarray:
    """The jug's neck axis while it pours: along the stream's first velocity."""
    tf, vh = _pour_flight()
    d = np.array((vh[0], vh[1], POUR_VZ))
    return d / np.linalg.norm(d)


def pour(u: float, n: int = 22) -> list:
    """The antifreeze's stream from the jug's spout into the neck (rings: centre, radius); u (0..1) how far it has fallen."""
    if u <= 0.0:
        return []
    tf, vh = _pour_flight()
    out = []
    for i in range(n):
        s = tf * min(u, 1.0) * i / (n - 1)
        c = np.array((JUG_SPOUT[0] + vh[0] * s, JUG_SPOUT[1] + vh[1] * s, JUG_SPOUT[2] + POUR_VZ * s - 0.5 * g.GRAV * s * s))
        r = 0.0085 * (1.0 - 0.45 * s / tf) * (1.0 + 0.06 * math.sin(60.0 * s + 3.0 * u))
        out.append((c, r))
    return out


N_STREAKS = 70


AIR_IN, AIR_OUT = 0.85, 0.80                     # the streaks' path: this far ahead of the core, then this far on behind it


def air_path(s: float, x0: float, z0: float) -> np.ndarray:
    """A point on an air streak's path s m from its start: straight in (-y) through the grille to the core at the height it crosses
    it, then (the fan's air, warmed, with the hood up) back and up out of the bay over the engine."""
    if s <= AIR_IN:
        return np.array((x0, g.RAD_Y + AIR_IN - s, z0))
    d = s - AIR_IN
    return np.array((x0 * (1.0 + 0.35 * d), g.RAD_Y - 0.6 * d + 0.25 * d * d, z0 + 0.9 * d * d))


def air_streaks(t: float, seed: int = 5) -> list:
    """Air through the radiator: streaks (tail, head, warmth 0..1) rushing in from ahead of the car (+y) at 2.6 m/s, through the
    grille and the core, then up out of the open bay; cool (blue) until they cross the core, warm (orange) after it. Inside the nose
    they are drawn all the same: the camera sees them ahead of the car and rising out of the bay."""
    rng = np.random.default_rng(seed)
    x = rng.uniform(g.CORE["x0"] + 0.03, g.CORE["x1"] - 0.03, N_STREAKS)
    z = rng.uniform(g.CORE["z0"] + 0.03, g.CORE["z1"] - 0.03, N_STREAKS)
    ph = rng.uniform(0.0, 1.0, N_STREAKS)
    span = AIR_IN + AIR_OUT
    out = []
    for i in range(N_STREAKS):
        q = (t * 2.6 / span + ph[i]) % 1.0
        head = q * span
        tail = max(0.0, head - 0.11)
        warm = min(max((head - AIR_IN) / 0.06 + 0.5, 0.0), 1.0)
        out.append((air_path(tail, x[i], z[i]), air_path(head, x[i], z[i]), warm))
    return out
