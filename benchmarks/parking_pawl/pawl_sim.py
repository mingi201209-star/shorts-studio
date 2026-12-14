"""EP.65 model (pure numpy: the renderer, the timeline and the tests read the same numbers).

The street's one run ("roll", its own clock t, s): the red car stands parked at RED_Y until t = 0, when its pawl is shoved out; it
rolls straight down the 20 % grade (gravity less rolling resistance: nothing else holds it) and runs into the white car parked GAP
metres below. The crash is one dimension along the slope: the two bodies meet through a crush spring (stiff enough that the noses
fold CRUSH_RED + CRUSH_WHITE at their deepest, then hold almost all of it: RESTITUTION), the white car's locked tyres slide on the
asphalt once the push beats their grip; each car's body pitches on its springs with its own acceleration (the red one's nose dives,
the white one's squats), about the axle nearer the crush so no wheel arch closes on its tyre. Lamps and glass shards leave at the
first touch (their flights integrated here, with bounces).

The mechanism (pawl_geom's frame and conventions): the pawl's angle (0: in, up to PAWL_UP), the gear's angle and the cone's place
(its tip's u). The pawl never goes through the gear or the cone: gear_floor(beta) is the lowest angle at which its tooth clears the
gear's teeth (bisected on the outlines), cone_ceiling(tip) the highest the cone lets it reach; mechanism() settles the three: the
spring lifts the pawl as far as the cone lets it, the gear's teeth hold it up when they are under it, and a cone that cannot pass a
raised pawl stops against it (its rod's spring takes up the rest)."""
from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.parking_pawl import pawl_geom as g

DT = 1.0 / 2000.0
SAVE = 1.0 / 400.0
T_END = 11.0
MU_STATIC = 0.85
PITCH_W, PITCH_Z = 2 * math.pi * 1.25, 0.32      # the bodies' pitch on their springs (rad/s, damping ratio)
PITCH_K = {"red": 0.0013, "white": 0.0010}       # rad of pitch per m/s2 of the body's own acceleration (about 1 degree a g)
PITCH_MAX = math.radians(3.0)
BUMPER_H = 0.42                                  # the bumpers' height (the crush's line of action)


def contact_speed() -> float:
    return math.sqrt(2.0 * g.ROLL_ACC * g.GAP)


def t_contact() -> float:
    return math.sqrt(2.0 * g.GAP / g.ROLL_ACC)


def _k_crush() -> float:
    mu = g.CAR_M * g.CAR_M / (2 * g.CAR_M)
    d = g.CRUSH_RED + g.CRUSH_WHITE
    return mu * contact_speed() ** 2 / d ** 2


@functools.lru_cache(maxsize=None)
def table() -> dict:
    """The roll run sampled every SAVE s from t = -1 (parked) to T_END: the red car's distance down the slope from its parking
    place (s1, v1), the white car's from its own (s2, v2), the crush (each car's share), the contact force, both pitches."""
    K = _k_crush()
    th = g.THETA
    m = g.CAR_M
    gs, gc = g.GRAV * math.sin(th), g.GRAV * math.cos(th)
    s1 = v1 = s2 = v2 = 0.0
    p1 = w1 = p2 = w2 = 0.0
    dmax, dperm = 0.0, 0.0
    e2 = g.RESTITUTION ** 2
    rows = []
    t = -1.0
    n_save = int(round(SAVE / DT))
    k = 0
    while t <= T_END + 1e-9:
        # the crush between the red car's nose and the white car's tail (positive: overlapping undeformed bodies)
        d = s1 - s2 - g.GAP
        F = 0.0
        if d > 0.0:
            if d >= dmax:
                dmax = d
                dperm = dmax * (1.0 - e2)
                F = K * d
            elif d > dperm:
                F = K * dmax * (d - dperm) / max(dmax - dperm, 1e-9)
        if t < 0.0:
            a1 = 0.0
        else:
            a1 = gs - g.CRR * gc - F / m
        # the white car: in Park with its brake on, its tyres hold until the push beats their grip, then slide
        drive = gs + F / m
        if v2 > 1e-6:
            a2 = drive - g.MU_LOCKED * gc
        elif drive > MU_STATIC * gc:
            a2 = drive - g.MU_LOCKED * gc
        else:
            a2 = 0.0
            v2 = 0.0
        # the pitches (+: nose down), driven by each body's acceleration along the slope (+: downhill, its forward)
        f1 = -PITCH_K["red"] * a1 * PITCH_W ** 2
        f2 = -PITCH_K["white"] * a2 * PITCH_W ** 2
        b1 = f1 - PITCH_W ** 2 * p1 - 2 * PITCH_Z * PITCH_W * w1
        b2 = f2 - PITCH_W ** 2 * p2 - 2 * PITCH_Z * PITCH_W * w2
        if k % n_save == 0:
            rows.append((t, s1, v1, s2, v2, d, F, p1, p2, a1, a2, dmax))
        v1 += a1 * DT
        s1 += v1 * DT
        v2 = max(0.0, v2 + a2 * DT)
        s2 += v2 * DT
        w1 += b1 * DT
        p1 += w1 * DT
        w2 += b2 * DT
        p2 += w2 * DT
        p1 = max(-PITCH_MAX, min(PITCH_MAX, p1))
        p2 = max(-PITCH_MAX, min(PITCH_MAX, p2))
        t += DT
        k += 1
    A = np.array(rows)
    names = ("t", "s1", "v1", "s2", "v2", "overlap", "force", "pitch1", "pitch2", "a1", "a2", "crush_max")
    out = {n: A[:, i] for i, n in enumerate(names)}
    out["k"] = K
    return out


def _interp(name: str, t: float) -> float:
    T = table()
    return float(np.interp(t, T["t"], T[name]))


def crush(t: float) -> tuple[float, float]:
    """Each car's crush (m) at t: the red nose's and the white tail's, the deepest overlap so far split CRUSH_SHARE to the red
    car (the folded metal stays folded), and the overlap at t itself (the noses meet at t's overlap, never past it)."""
    T = table()
    dm = float(np.interp(t, T["t"], T["crush_max"]))
    return dm * g.CRUSH_SHARE, dm * (1.0 - g.CRUSH_SHARE)


def at(t: float) -> dict:
    """The run at clock t: both cars' distance down the slope from their places, speeds, crushes, pitches, the contact force,
    the red car's wheels' turn (rad; the white car's tyres slide locked)."""
    s1, s2 = _interp("s1", t), _interp("s2", t)
    c1, c2 = crush(t)
    return {"t": t, "s1": s1, "v1": _interp("v1", t), "s2": s2, "v2": _interp("v2", t), "crush_red": c1, "crush_white": c2,
            "overlap": _interp("overlap", t), "force": _interp("force", t), "pitch_red": _interp("pitch1", t),
            "pitch_white": _interp("pitch2", t), "spin_red": s1 / g.TYRE_R, "a1": _interp("a1", t)}


def first_contact() -> float:
    T = table()
    i = int(np.argmax(T["overlap"] > 0.0))
    return float(T["t"][i])


def deepest() -> float:
    """The clock of the first blow's deepest crush (the bodies at one speed: frame 1's moment)."""
    T = table()
    t0 = first_contact()
    w = (T["t"] >= t0) & (T["t"] <= t0 + 0.2)
    i = int(np.argmax(np.where(w, T["overlap"], -1.0)))
    return float(T["t"][i])


def gap_between(t: float) -> float:
    """How far the folded noses stand apart at t (m; negative: one inside the other): the bodies' distance less both crushes."""
    a = at(t)
    return -(a["overlap"]) + a["crush_red"] + a["crush_white"]


# ---------------------------------------------------------------- shards (the lamps' lenses and the glass), integrated once

SHARD_SOURCES = {
    # (car, its frame point, spread): the red car's headlamps and grille, the white car's tail lamps and bumper corners
    "red_head_r": ("red", (0.52, 1.87, 0.655), "clear"), "red_head_l": ("red", (-0.52, 1.87, 0.655), "clear"),
    "red_grille": ("red", (0.0, 1.90, 0.58), "black"),
    "white_tail_r": ("white", (0.52, -2.01, 0.655), "red"), "white_tail_l": ("white", (-0.52, -2.01, 0.655), "red"),
    "white_bumper": ("white", (0.0, -2.03, 0.42), "black"),
    # bigger pieces (bumper covers split at their corners, a tail lamp's housing): the ones that read on a phone
    # (painted the cars' colours, as most bumper covers are)
    "red_bumper_r": ("red", (0.62, 1.90, 0.42), "red_paint"), "red_bumper_l": ("red", (-0.62, 1.90, 0.42), "red_paint"),
    "white_bumper_r": ("white", (0.62, -2.03, 0.42), "white_paint"), "white_bumper_l": ("white", (-0.62, -2.03, 0.42), "white_paint"),
}
SHARD_N = {"clear": 26, "red": 26, "black": 16, "red_paint": 3, "white_paint": 3}
SHARD_SIZE = {"clear": (0.015, 0.040), "red": (0.015, 0.040), "black": (0.030, 0.060), "red_paint": (0.050, 0.100),
              "white_paint": (0.050, 0.100)}          # m: a plate's radius


def car_world(which: str, t: float):
    """The car's reference point and heading in the world at t (on the 20 % stretch: straight down the slope, facing -y)."""
    a = at(t)
    s = a["s1"] if which == "red" else a["s2"]
    y0 = g.RED_Y if which == "red" else g.WHITE_Y
    y = y0 - s * math.cos(g.THETA)
    return (g.PARK_X, y, g.road_z(y))


def to_world(which: str, t: float, p) -> tuple:
    """A point of the car's frame (nose +y, right +x) in the world: the car turned to face -y and pitched down the slope."""
    cx, cy, cz = car_world(which, t)
    x, y, z = p
    c, s = math.cos(g.THETA), math.sin(g.THETA)
    # the car's frame: turned half round (nose to -y), then pitched nose down by the grade
    yy, zz = y * c - z * (-s), y * (-s) + z * c          # pitch about x by -theta
    return (cx - x, cy - yy, cz + zz)


@functools.lru_cache(maxsize=None)
def shards() -> list[dict]:
    """Every shard's flight from the first touch: born on its lamp with the car's own speed and a burst outwards (up, sideways and
    back along the crush), flying with gravity and a little drag, bouncing on the street (its slope) and skidding to rest."""
    rng = np.random.default_rng(65)
    t0 = first_contact()
    out = []
    dirn = np.array((0.0, -math.cos(g.THETA), -math.sin(g.THETA)))   # downhill (the cars' travel)
    for key, (car, p, kind) in sorted(SHARD_SOURCES.items()):
        v_car = at(t0 + 0.02)["v1" if car == "red" else "v2"]
        for j in range(SHARD_N[kind] // (2 if kind == "black" else 1)):
            tb = t0 + rng.uniform(0.0, 0.05)
            q = np.array(to_world(car, tb, (p[0] + rng.normal(0, 0.06), p[1], p[2] + rng.normal(0, 0.03))))
            side = np.array((rng.normal(0, 1.4) + (-0.8 if p[0] > 0 else 0.8), 0.0, 0.0))
            up = np.array((0.0, 0.0, rng.uniform(0.6, 2.6)))
            back = -dirn * rng.uniform(-1.2, 1.6)
            v = dirn * v_car * rng.uniform(0.55, 1.0) + side + up + back
            out.append({"t0": tb, "p0": q, "v0": v, "size": float(rng.uniform(*SHARD_SIZE[kind])),
                        "kind": kind, "seed": int(rng.integers(0, 1 << 30)), "axis": rng.normal(0, 1, 3), "spin": rng.uniform(10, 34)})
    # integrate all together (240 Hz), bouncing on the street's surface (z = road_z(y): the shards stay over the road)
    dt = 1.0 / 240.0
    for s in out:
        ts, P, A = [s["t0"]], [s["p0"].copy()], [0.0]
        p, v, a, w = s["p0"].copy(), s["v0"].copy(), 0.0, s["spin"]
        t = s["t0"]
        rest = False
        while t < T_END:
            if not rest:
                v = v * math.exp(-0.3 * dt)
                v[2] -= g.GRAV * dt
                p = p + v * dt
                hz = g.road_z(p[1]) + 0.004
                if p[2] < hz:
                    p[2] = hz
                    if abs(v[2]) > 0.9:
                        v = v * np.array((0.5, 0.5, -0.28))
                        w *= 0.5
                    else:
                        v[2] = 0.0
                        v[:2] *= math.exp(-7.0 * dt)
                        w *= math.exp(-7.0 * dt)
                        if np.linalg.norm(v[:2]) < 0.05:
                            rest = True
                a += w * dt
            t += dt
            ts.append(t)
            P.append(p.copy())
            A.append(a)
        s["t"], s["p"], s["a"] = np.array(ts), np.array(P), np.array(A)
        s["axis"] = s["axis"] / np.linalg.norm(s["axis"])
    return out


# ---------------------------------------------------------------- the mechanism

def _tooth_outline(n_arc: int = 5) -> np.ndarray:
    """The pawl's tooth (in, angle 0), as a closed outline in (u, v): its sides straight down from the arm's underside, its tip's
    corners rounded 0.8 mm."""
    h, r = g.TOOTH_HALF, 0.0008
    top, tip = g.LEVER_V[0] + 0.001, g.TOOTH_TIP_V
    pts = [(-h, top)]
    for k in range(n_arc + 1):
        a = math.pi + k / n_arc * math.pi / 2
        pts.append((-h + r + r * math.cos(a), tip + r + r * math.sin(a)))
    for k in range(n_arc + 1):
        a = 1.5 * math.pi + k / n_arc * math.pi / 2
        pts.append((h - r + r * math.cos(a), tip + r + r * math.sin(a)))
    pts.append((h, top))
    return np.array(pts)


TOOTH = _tooth_outline()


def _dense(P: np.ndarray, step: float = 0.0004) -> np.ndarray:
    out = []
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        k = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        for j in range(k):
            out.append(a + (b - a) * j / k)
    return np.array(out)


TOOTH_DENSE = _dense(TOOTH)


def _polar(P: np.ndarray):
    """(r, psi) of points (u, v): psi from +v towards -u."""
    return np.hypot(P[:, 0], P[:, 1]), np.arctan2(-P[:, 0], P[:, 1])


def gear_solid(P: np.ndarray, beta: float, margin: float = 0.0) -> np.ndarray:
    """Which points (u, v) lie inside the gear turned by beta (grown by margin): inside the tips' circle and not in a notch."""
    r, psi = _polar(P)
    rel = psi - beta
    k = np.round(rel / g.PITCH)
    dpsi = rel - k * g.PITCH                              # the angle from the nearest notch's centre line
    across = np.abs(r * np.sin(dpsi))
    along = r * np.cos(dpsi)
    gh = np.array([g.gap_half(x) for x in along])
    in_notch = (along > g.R_ROOT + margin) & (across < gh - margin)
    return (r < g.R_TIP + margin) & ~in_notch


def tooth_at(alpha: float) -> np.ndarray:
    """The tooth's dense outline with the pawl at angle alpha."""
    c, s = math.cos(alpha), math.sin(alpha)
    d = TOOTH_DENSE - np.array(g.PIVOT)
    return np.array(g.PIVOT) + np.stack([d[:, 0] * c - d[:, 1] * s, d[:, 0] * s + d[:, 1] * c], 1)


def _gear_edge(beta: float) -> np.ndarray:
    """The gear's outline near the top (the notches within 50 degrees of straight up), densely, turned by beta."""
    pts = []
    for k in range(-3, 4):
        c = beta + k * g.PITCH
        for side in (-1, 1):
            for r in np.linspace(g.R_ROOT, g.R_TIP, 26):
                w = g.gap_half(r)
                ang = c + side * math.asin(min(1.0, w / r))
                pts.append((-r * math.sin(ang), r * math.cos(ang)))
        for a in np.linspace(-1, 1, 15):                   # the notch's floor
            w = g.GAP_HALF_ROOT * a
            ang = c + math.asin(w / g.R_ROOT)
            pts.append((-g.R_ROOT * math.sin(ang), g.R_ROOT * math.cos(ang)))
        a0 = c + math.asin(g.GAP_HALF_TIP / g.R_TIP)
        a1 = c + g.PITCH - math.asin(g.GAP_HALF_TIP / g.R_TIP)
        for ang in np.linspace(a0, a1, 30):                # the tooth's top land
            pts.append((-g.R_TIP * math.sin(ang), g.R_TIP * math.cos(ang)))
    return np.array(pts)


def _inside_poly(P: np.ndarray, poly: np.ndarray) -> np.ndarray:
    x, y = P[:, 0][:, None], P[:, 1][:, None]
    x0, y0 = poly[:, 0][None, :], poly[:, 1][None, :]
    x1, y1 = np.roll(poly[:, 0], -1)[None, :], np.roll(poly[:, 1], -1)[None, :]
    cond = (y0 > y) != (y1 > y)
    xi = x0 + (y - y0) * (x1 - x0) / np.where(np.abs(y1 - y0) < 1e-15, 1e-15, y1 - y0)
    return (np.sum(cond & (x < xi), axis=1) % 2) == 1


def clash(alpha: float, beta: float, margin: float = 0.00012) -> bool:
    """Whether the pawl's tooth at alpha touches the gear at beta (within margin)."""
    T = tooth_at(alpha)
    if gear_solid(T, beta, margin).any():
        return True
    c, s = math.cos(alpha), math.sin(alpha)
    poly = np.array(g.PIVOT) + (TOOTH - np.array(g.PIVOT)) @ np.array([[c, s], [-s, c]])
    return bool(_inside_poly(_gear_edge(beta), poly).any())


@functools.lru_cache(maxsize=4096)
def _gear_floor(beta_q: int) -> float:
    beta = beta_q * 1e-5
    if not clash(0.0, beta):
        return 0.0
    lo, hi = 0.0, g.PAWL_UP + math.radians(4.0)
    if clash(hi, beta):
        raise ValueError(f"the pawl cannot clear the gear at beta {beta:.4f}")
    for _ in range(34):
        mid = 0.5 * (lo + hi)
        if clash(mid, beta):
            lo = mid
        else:
            hi = mid
    return hi


def gear_floor(beta: float) -> float:
    """The lowest pawl angle (rad) at which its tooth clears the gear turned by beta."""
    return _gear_floor(int(round(beta / 1e-5)))


def _heel_points(alpha: float) -> np.ndarray:
    """The heel's top (where the cone bears), with the pawl at alpha."""
    us = np.linspace(g.HEEL_U[0], g.HEEL_U[1], 45)
    P = np.stack([us, np.full_like(us, g.HEEL_TOP)], 1)
    c, s = math.cos(alpha), math.sin(alpha)
    d = P - np.array(g.PIVOT)
    return np.array(g.PIVOT) + np.stack([d[:, 0] * c - d[:, 1] * s, d[:, 0] * s + d[:, 1] * c], 1)


def cone_radius(xi):
    """The cone's radius at xi behind its tip (0 ahead of it)."""
    xi = np.asarray(xi, np.float64)
    taper = g.CONE_R0 + (g.CONE_R1 - g.CONE_R0) * np.clip(xi / g.CONE_L, 0.0, 1.0)
    out = np.where(xi < 0.0, 0.0, np.where(xi <= g.CONE_L + g.CONE_BODY, taper, g.ROD_R))
    return out


def cone_clear(alpha: float, tip: float, margin: float = 0.0003) -> bool:
    H = _heel_points(alpha)
    under = g.ROD_V - cone_radius(H[:, 0] - tip)
    has = cone_radius(H[:, 0] - tip) > 0.0
    return bool(np.all(~has | (H[:, 1] < under - margin)))


CEIL_STEP = math.radians(0.25)


@functools.lru_cache(maxsize=4096)
def _cone_ceiling(tip_q: int) -> float:
    """The pawl rising from below meets the cone first where its heel first touches it: scanned upward (not a bisection: lifting,
    the heel's end swings back under the cone's nose and out ahead of it again, so a pawl clear at the top need not be clear on
    the way up; the renders' clip check caught the cone in the heel)."""
    tip = tip_q * 1e-5
    lo = -math.radians(2.0)
    if not cone_clear(lo, tip):
        raise ValueError(f"the cone at {tip:.4f} leaves the pawl no room")
    a = lo
    while a < g.PAWL_UP:
        b = min(g.PAWL_UP, a + CEIL_STEP)
        if not cone_clear(b, tip):
            for _ in range(30):                            # the first touch between a (clear) and b
                mid = 0.5 * (a + b)
                if cone_clear(mid, tip):
                    a = mid
                else:
                    b = mid
            return a
        a = b
    return g.PAWL_UP


def cone_ceiling(tip: float) -> float:
    """The highest pawl angle the cone (its tip at u = tip) allows (PAWL_UP when it is clear of the heel)."""
    return _cone_ceiling(int(round(tip / 1e-5)))


def cone_stop(alpha: float) -> float:
    """How far in (the smallest tip u) the cone can come over a pawl held at alpha."""
    if cone_ceiling(g.ROD_TIP_IN) >= alpha - 1e-9:
        return g.ROD_TIP_IN
    lo, hi = g.ROD_TIP_IN, g.ROD_TIP_OUT
    for _ in range(34):
        mid = 0.5 * (lo + hi)
        if cone_ceiling(mid) >= alpha - 1e-9:
            hi = mid
        else:
            lo = mid
    return hi


@functools.lru_cache(maxsize=8192)
def _clear_above(beta_q: int, alpha_q: int) -> float:
    beta, alpha = beta_q * 1e-5, alpha_q * 1e-5
    if not clash(alpha, beta):
        return alpha
    a = alpha
    while a < g.PAWL_UP + math.radians(4.0):
        b = a + CEIL_STEP
        if not clash(b, beta):
            for _ in range(30):
                mid = 0.5 * (a + b)
                if clash(mid, beta):
                    a = mid
                else:
                    b = mid
            return b
        a = b
    raise ValueError(f"the pawl cannot clear the gear at beta {beta:.4f} above {math.degrees(alpha):.2f} deg")


def clear_above(beta: float, alpha: float) -> float:
    """The lowest pawl angle at or above alpha at which its tooth clears the gear turned by beta. gear_floor is the lowest clear
    angle, but not every angle above it is clear: with a notch passing a little off centre, a tooth held part way in swings
    sideways as it lifts (it turns about its pin) into the notch's flank, which shoves it on up (EP.65's F2, frames 697 and 720)."""
    return _clear_above(int(round(beta / 1e-5)), int(round(alpha / 1e-5)))


def mechanism(beta: float, rod: float, free: float = 1.0) -> dict:
    """The pawl, gear and cone settled: beta the gear's angle, rod the cone's commanded tip (u). The spring lifts the pawl as far as
    the cone lets it; the gear's teeth hold it up when they are under its tooth; a cone that cannot pass the raised pawl stops on it.
    free < 1 holds the pawl that fraction of the way down from the cone's limit (the binding slider of the recall: 0 = as the cone
    allows)."""
    floor = gear_floor(beta)
    ceil = cone_ceiling(rod)
    want = min(g.PAWL_UP, ceil)
    if floor > want + 1e-9:
        alpha = floor
        tip = max(rod, cone_stop(alpha))
    else:
        alpha = want
        tip = rod
    if alpha > 1e-9:
        lifted = clear_above(beta, alpha)
        if lifted > alpha + 1e-9:
            alpha = lifted
            tip = max(rod, cone_stop(alpha))
    return {"alpha": alpha, "beta": beta, "tip": tip, "rod_cmd": rod, "floor": floor, "ceiling": ceil,
            "loaded": abs(beta) >= g.flank_clear() - 1e-4 and alpha < math.radians(1.0)}


def tooth_depth(alpha: float) -> float:
    """How deep (m) the pawl's tooth tip sits below the gear's tip circle at alpha (negative: above it)."""
    T = tooth_at(alpha)
    return float(g.R_TIP - T[:, 1].min())


def bound_tip(depth: float) -> float:
    """The cone's tip (u) that holds the pawl with its tooth `depth` m into the notch (the slider binding partway)."""
    lo, hi = g.ROD_TIP_IN, g.ROD_TIP_OUT
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if tooth_depth(min(g.PAWL_UP, cone_ceiling(mid))) >= depth:
            lo = mid
        else:
            hi = mid
    return lo
