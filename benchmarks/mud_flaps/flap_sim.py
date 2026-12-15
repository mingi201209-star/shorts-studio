"""EP.66 motion (no Blender): everything that moves, on the event's clock tau (s; 0 when the hero stone leaves the tread).

- The wheels roll: roll(tau) turns every wheel end (EP.62's convention: a left end's spin is rot_x(roll), a right one's rot_x(-roll)).
  ROLL0 puts the hero stone's seat in its groove at the patch's trailing edge at tau = 0.
- The hero stone: wedged in the outer left rear tyre's groove (it rides round with the tread; through the contact patch the tread
  is flattened on the road and the stone with it), let go at tau = 0 (flap_geom's release), free (road frame) until it meets the
  car's windshield at TAU_HIT, then it bounces up off the glass and the air drags it back over the roof.
- The tyre's flat: tread_lift(phi) is how far the flattened tread is lifted where the rigid tyre would sink into the road (a smooth
  max, so the tread runs into the flat without a kink); the renderer bends the hero end's two tyres with it.
- The glass: the crack grows from the contact (legs, branches, rings, the bullseye), the glass powder bursts out and streams up the
  windshield in the air the car pushes, a few flakes glint.
- The spray: stones the rear tyres let go of (any groove, any tyre), with their own release angles, kept clear of the rig's parts
  and of the car (only the hero meets it).
- The flaps: their centreline (rig frame y, z from the clamp down) in each state: hanging, blown back like a sail and fluttering,
  held by an anti-sail bracket, the slotted flap, falling off.
- The air: streamlines under the trailer into the flap (graphics), per flap state.

Scenarios: the hero's (65 mph, no flaps), "catch" (a slower rig, the flap hanging: the stone it throws meets the rubber), "sail"
(65 mph, the flap blown back: the stone goes under), "bracket", "slots" (65 mph: the stone meets the flap or its louvres)."""
from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.mud_flaps import flap_geom as fg
from benchmarks.wheel_off import wheel_geom as g
from benchmarks.wheel_off import wheel_model as wm

V = fg.V
G = fg.G
R_T, R_L = fg.R_TIRE, fg.R_LOADED

# ---------------------------------------------------------------- the tread and the roll

GC = fg.GROOVES[fg.HERO_GROOVE]                    # -0.024 (the tyre's own across-tread coordinate)
R_TREAD = fg.R_TREAD                               # 0.5069: the tread's face over the hero's groove
R_SEAT = fg.R_SEAT                                 # 0.5014: the stone's centre, in the groove
K_HERO = 7                                         # which zigzag the stone sits in (any)
TH_HERO = 2 * math.pi * (K_HERO + 0.25) / g.ZIG_N   # its angle on the tyre: the middle of a straight run of the zigzag
ROLL0 = (fg.PHI_REL - math.pi / 2 - TH_HERO) % (2 * math.pi)
PATCH_PHI = math.asin(fg.PATCH_HALF / R_T)          # 18.4 deg: the contact patch's half angle
END_ROOT = {"L": ((-fg.HUB_X, fg.AXLE, R_L), math.pi), "R": ((fg.HUB_X, fg.AXLE, R_L), 0.0)}


def roll(tau: float, v: float = V) -> float:
    return ROLL0 + v * tau / R_L


def zig(th):
    """wheel_geom.tyre_mesh's zigzag (a triangle wave, +-ZIG_A) at the tyre's angle th."""
    f = (np.asarray(th) * g.ZIG_N / (2 * math.pi)) % 1.0
    return g.ZIG_A * (2 * np.abs(f - 0.5) * 2 - 1)


def groove_w(th, gc: float = GC):
    return gc + zig(th) * np.sign(gc)


def tread_lift(phi):
    """How far the loaded tyre's tread is lifted at angle phi from straight down (rad): where the rigid tyre (radius R_T about
    an axle R_L up) would sink into the road its face is held on it (a smooth max of its height and the road's)."""
    z = R_L - R_T * np.cos(phi)
    k = fg.LIFT_K
    return 0.5 * (np.sqrt(z * z + k * k) - z)


def tyre_bend(V_local: np.ndarray, side: str, roll_a: float, flipped: bool, u0: float) -> np.ndarray:
    """A hero-end tyre's vertices (its own frame: x = w across, y, z in its plane) bent to its loaded flat at this roll: each
    point lifted by tread_lift at its angle (the tread band fully, the sidewall less toward the rim) and the sidewall pushed out a
    little where the tread is lifted (the bulge). Returns new local coordinates."""
    P = np.array(V_local, float)
    # the tyre's frame inside the end's spin frame: x' = u0 + (x or -x if flipped), y' = (y or -y), z' = z
    sgn = -1.0 if flipped else 1.0
    y_s, z_s = sgn * P[:, 1], P[:, 2]
    # into the end's root (spin = rot_x(+roll) on the left, rot_x(-roll) on the right)
    a = roll_a if side == "L" else -roll_a
    ca, sa = math.cos(a), math.sin(a)
    y_r = ca * y_s - sa * z_s
    z_r = sa * y_s + ca * z_s
    r = np.hypot(y_r, z_r)
    phi = np.arctan2(y_r, -z_r)                    # from straight down (either way: the flat is symmetric)
    lift = tread_lift(phi)
    band = np.clip((r - (R_T - 0.075)) / 0.050, 0.0, 1.0) ** 1.5      # the tread band 1, fading down the sidewall
    z_r = z_r + lift * band
    bulge = np.clip(1.0 - np.abs(r - (R_T - 0.095)) / 0.06, 0.0, 1.0) * lift * 0.55
    x_out = np.sign(P[:, 0]) * bulge                                   # outward from the tyre's centre plane
    # back to the tyre's frame
    y_s2 = ca * y_r + sa * z_r
    z_s2 = -sa * y_r + ca * z_r
    out = P.copy()
    out[:, 0] = P[:, 0] + x_out
    out[:, 1] = sgn * y_s2
    out[:, 2] = z_s2
    return out


# ---------------------------------------------------------------- small matrix helpers (4x4, numpy)

def _T(x, y, z):
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


def _Rx(a):
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4)
    M[1, 1], M[1, 2], M[2, 1], M[2, 2] = c, -s, s, c
    return M


def _Rz(a):
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4)
    M[0, 0], M[0, 1], M[1, 0], M[1, 1] = c, -s, s, c
    return M


def _axis_angle(ax, a):
    ax = np.asarray(ax, float)
    ax = ax / (np.linalg.norm(ax) + 1e-12)
    x, y, z = ax
    c, s, C = math.cos(a), math.sin(a), 1 - math.cos(a)
    M = np.eye(4)
    M[:3, :3] = [[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                 [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                 [z * x * C - y * s, z * y * C + x * s, c + z * z * C]]
    return M


def end_matrix(side: str = "L", axle: float = fg.AXLE) -> np.ndarray:
    (x, _y, z), rz = END_ROOT[side]
    return _T(x, axle, z) @ _Rz(rz)


# ---------------------------------------------------------------- the hero stone

STONE_SEMI = (0.0080, 0.0042, 0.0045)              # its half sizes: along its groove, across it, out of it (m)
GROOVE_SLOPE = 4 * g.ZIG_A * g.ZIG_N / (2 * math.pi) / R_SEAT     # dw/ds along the zigzag's straight run (+ at frac 0.25, gc < 0)


def seat_local(th: float = TH_HERO, gc: float = GC, r: float = R_SEAT) -> np.ndarray:
    """The stone in its groove: its frame inside the wheel end's spin frame (columns: along the groove, across, out; the centre)."""
    w = float(groove_w(th, gc))
    c = np.array([fg.TYRE_U + w, r * math.cos(th), r * math.sin(th)])
    out = np.array([0.0, math.cos(th), math.sin(th)])
    circ = np.array([0.0, -math.sin(th), math.cos(th)])
    f = (th * g.ZIG_N / (2 * math.pi)) % 1.0
    slope = GROOVE_SLOPE * (1.0 if f < 0.5 else -1.0) * -np.sign(gc)      # the groove's run in +u per metre round
    along = circ + np.array([slope, 0.0, 0.0])
    along /= np.linalg.norm(along)
    across = np.cross(out, along)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = along, across, out, c
    return M


SEAT = seat_local()


def _flatten(M: np.ndarray, side: str = "L") -> np.ndarray:
    """A seat's rig-frame matrix carried through the tyre's flat: lifted with the tread there and turned level with it."""
    end = end_matrix(side)
    c_end = np.linalg.inv(end) @ M[:, 3]
    phi = math.atan2(c_end[1], -c_end[2])
    lift = float(tread_lift(phi))
    if lift <= 1e-7:
        return M
    out = M.copy()
    out[2, 3] += lift
    # turn it by the share of its angle the flat takes out (all of it inside the patch, none 8 deg past it)
    k = float(np.clip(1.0 - (abs(phi) - PATCH_PHI) / math.radians(8.0), 0.0, 1.0))
    R = _Rx(phi * k if side == "L" else -phi * k)                       # about the axle's line (x), back toward level
    c = out[:3, 3].copy()
    out = _T(*c) @ R @ _T(*(-c)) @ out
    return out


def hero_seat_rig(tau: float, v: float = V) -> np.ndarray:
    """The hero stone's matrix (rig frame) while it rides in its groove (tau < 0)."""
    M = end_matrix("L") @ _Rx(roll(tau, v)) @ SEAT
    return _flatten(M, "L")


REL_RIG = hero_seat_rig(0.0)
REL_POINT = tuple(REL_RIG[:3, 3])                  # where it is let go (rig = road frame at tau 0)
SPIN_AXIS = np.array([0.35, 1.0, 0.25])            # its tumble once free (rig/road frame)
SPIN_RATE = 2 * math.pi * 24.0                     # rad/s: 24 turns a second


def _flight_road(dt: float, psi: float = fg.PSI_HERO, p0=REL_POINT) -> np.ndarray:
    vy, vz = fg.release_velocity(psi)[1:]
    return np.array([p0[0], p0[1] + vy * dt, p0[2] + vz * dt - 0.5 * G * dt * dt])


# the hit: the stone's centre at the glass, in the car's frame; then the bounce
N_GLASS = np.array(fg.WS_NORMAL)
E_X = np.array([1.0, 0.0, 0.0])
E_UP = np.cross(E_X, N_GLASS)                       # up the glass toward the roof: (0, -0.684, 0.729)
CONTACT_CAR = np.array([fg.EYE[0] + fg.CONTACT_CX, fg.ws_y(fg.CONTACT_Z), fg.CONTACT_Z])   # the glass point it strikes
E_N, E_T = 0.30, 0.70                              # the bounce: normal restitution, tangential kept
DRAG_K = 0.5 * 1.2 * 0.50 * math.pi * fg.STONE_R ** 2 / (2650.0 * 4 / 3 * math.pi * fg.STONE_R ** 3)   # 1/m: 0.5 rho Cd A / m


def car_to_road(p, tau: float) -> np.ndarray:
    return np.array([p[0] + fg.CAR_X, p[1] + fg.car_y(tau), p[2]])


def road_to_car(p, tau: float) -> np.ndarray:
    return np.array([p[0] - fg.CAR_X, p[1] - fg.car_y(tau), p[2]])


def _hit_velocity_car() -> np.ndarray:
    v_road = np.array([0.0, fg.release_velocity(fg.PSI_HERO)[1], fg.release_velocity(fg.PSI_HERO)[2] - G * fg.TAU_HIT])
    return v_road - np.array([0.0, V, 0.0])


V_IN_CAR = _hit_velocity_car()                      # (0, -28.2, -5.4): what the glass meets


def _bounce(v):
    vn = float(v @ N_GLASS)
    vt = v - vn * N_GLASS
    return E_T * vt - E_N * vn * N_GLASS


V_OUT_CAR = _bounce(V_IN_CAR)                       # (0, -2.1, 12.8): up off the glass


def _ricochet_table(T: float = 0.6, n: int = 1200):
    """The bounced stone (road frame), dragged by still air: its path from the hit, integrated once."""
    dt = T / n
    p = car_to_road(CONTACT_CAR + fg.STONE_R * N_GLASS, fg.TAU_HIT)
    v = V_OUT_CAR + np.array([0.0, V, 0.0])
    ts, ps = [0.0], [p.copy()]
    for _ in range(n):
        for _sub in range(4):
            h = dt / 4
            a = -DRAG_K * np.linalg.norm(v) * v + np.array([0.0, 0.0, -G])
            v = v + a * h
            p = p + v * h
        ts.append(ts[-1] + dt)
        ps.append(p.copy())
    return np.array(ts), np.array(ps)


_RIC_T, _RIC_P = _ricochet_table()


TAU_CAP = -(2 * math.pi + PATCH_PHI + fg.PHI_REL) * R_L / V      # -0.1148 s: its groove reaches it at the patch's front edge,
CAP_BLEND = 0.004                                                 # one turn before the release; the groove takes it in 4 ms


def _lying(v: float = V) -> np.ndarray:
    """The hero on the road before the pickup (road frame): where its groove will meet it, level, resting on its lowest point."""
    M = _T(0.0, v * TAU_CAP * V / v, 0.0) @ hero_seat_rig(TAU_CAP * V / v, v)
    out = M.copy()
    out[2, 3] = STONE_SEMI[2] + 0.0002
    return out


def _quat(R: np.ndarray) -> np.ndarray:
    """A rotation matrix's unit quaternion (w, x, y, z)."""
    t = np.trace(R)
    if t > 0:
        k = math.sqrt(t + 1.0) * 2
        q = [0.25 * k, (R[2, 1] - R[1, 2]) / k, (R[0, 2] - R[2, 0]) / k, (R[1, 0] - R[0, 1]) / k]
    else:
        i = int(np.argmax(np.diag(R)))
        j, m = (i + 1) % 3, (i + 2) % 3
        k = math.sqrt(1.0 + R[i, i] - R[j, j] - R[m, m]) * 2
        q = [0.0] * 4
        q[0] = (R[m, j] - R[j, m]) / k
        q[1 + i] = 0.25 * k
        q[1 + j] = (R[j, i] + R[i, j]) / k
        q[1 + m] = (R[m, i] + R[i, m]) / k
    q = np.array(q)
    return q / np.linalg.norm(q)


def _quat_mat(q: np.ndarray) -> np.ndarray:
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _blend(A: np.ndarray, B: np.ndarray, u: float) -> np.ndarray:
    """A to B (rigid 4x4s): the place straight, the turn along the shortest arc (slerp)."""
    u = float(np.clip(u, 0.0, 1.0))
    qa, qb = _quat(A[:3, :3]), _quat(B[:3, :3])
    if qa @ qb < 0:
        qb = -qb
    c = float(np.clip(qa @ qb, -1.0, 1.0))
    th = math.acos(c)
    q = qa if th < 1e-6 else (math.sin((1 - u) * th) * qa + math.sin(u * th) * qb) / math.sin(th)
    out = np.eye(4)
    out[:3, :3] = _quat_mat(q / np.linalg.norm(q))
    out[:3, 3] = A[:3, 3] + (B[:3, 3] - A[:3, 3]) * u
    return out


def hero(tau: float, v: float = V) -> dict:
    """The hero stone at tau: its phase and its road-frame matrix (4x4). road: lying where the tyre will pick it up; groove: riding
    in the tread; free: thrown; bounced."""
    tc = TAU_CAP * V / v
    if tau < tc:
        return {"phase": "road", "M": _lying(v)}
    if tau < 0.0:
        M = _T(0.0, v * tau, 0.0) @ hero_seat_rig(tau, v)
        if tau < tc + CAP_BLEND * V / v:
            u = (tau - tc) / (CAP_BLEND * V / v)
            M = _blend(_lying(v), M, u * u * (3 - 2 * u))
        return {"phase": "groove", "M": M}
    if tau < fg.TAU_HIT:
        p = _flight_road(tau)
        R = _axis_angle(SPIN_AXIS, SPIN_RATE * tau) @ REL_RIG
        M = R.copy()
        M[:3, 3] = p
        return {"phase": "free", "M": M}
    d = tau - fg.TAU_HIT
    p = np.array([np.interp(d, _RIC_T, _RIC_P[:, k]) for k in range(3)])
    R = _axis_angle(SPIN_AXIS * np.array([1.0, -1.0, 1.0]), SPIN_RATE * fg.TAU_HIT - 0.6 * SPIN_RATE * d) @ REL_RIG
    M = R.copy()
    M[:3, 3] = p
    return {"phase": "bounced", "M": M}


# ---------------------------------------------------------------- the crack and the powder (car frame, on the glass)

def glass_point(u: float, w: float, lift: float = 0.0) -> np.ndarray:
    """A point on the windshield's outer face: u across (+x), w up the glass from the contact, lift out along its normal."""
    return CONTACT_CAR + u * E_X + w * E_UP + lift * N_GLASS


CRACK_T = 0.003                                    # s (clock): the star runs out at once (a glass crack runs at ~1.5 km/s): there at the bounce


def crack_growth(tau: float) -> float:
    """0 before the hit; then the share of each line's length that has run (fast at first, then creeping out)."""
    d = tau - fg.TAU_HIT
    if d <= 0:
        return 0.0
    return float(min(1.0, (d / CRACK_T) ** 0.5))


def crack_lines(seed: int = 66) -> list[dict]:
    """The crack's lines in the glass (u, w) with each point's run from the contact (m along the line, where it starts), widths:
    9 legs (jagged, 35-80 mm), branches off them, 3 part rings round the bullseye."""
    rng = np.random.default_rng(seed)
    lines = []
    n_leg = 9
    base = rng.uniform(0, 2 * math.pi)
    for k in range(n_leg):
        a = base + 2 * math.pi * k / n_leg + rng.uniform(-0.25, 0.25)
        L = rng.uniform(0.035, 0.080)
        pts = [(0.0035 * math.cos(a), 0.0035 * math.sin(a))]
        run = [0.0]
        ang = a
        while run[-1] < L:
            step = rng.uniform(0.002, 0.005)
            ang += rng.normal(0.0, 0.32)
            ang = a + max(-0.5, min(0.5, ang - a))
            u, w = pts[-1]
            pts.append((u + step * math.cos(ang), w + step * math.sin(ang)))
            run.append(run[-1] + step)
        width = rng.uniform(0.00035, 0.0006)
        lines.append({"pts": pts, "run": run, "start": 0.0, "width": width, "kind": "leg"})
        for _b in range(int(rng.integers(1, 3))):
            j = int(rng.integers(2, max(3, len(pts) - 2)))
            ba = ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.0)
            bl = rng.uniform(0.008, 0.024)
            bp = [pts[j]]
            br = [0.0]
            bang = ba
            while br[-1] < bl:
                step = rng.uniform(0.0015, 0.004)
                bang += rng.normal(0.0, 0.35)
                u, w = bp[-1]
                bp.append((u + step * math.cos(bang), w + step * math.sin(bang)))
                br.append(br[-1] + step)
            lines.append({"pts": bp, "run": br, "start": run[j], "width": width * 0.7, "kind": "branch"})
    for k, rad in enumerate((0.0075, 0.0125, 0.019)):
        a0 = rng.uniform(0, 2 * math.pi)
        span = rng.uniform(1.2, 2.6)
        n = max(6, int(span * rad / 0.0018))
        pts, run = [], []
        for j in range(n + 1):
            a = a0 + span * j / n
            rr = rad * (1 + rng.normal(0, 0.06))
            pts.append((rr * math.cos(a), rr * math.sin(a)))
            run.append(0.0 if not run else run[-1] + math.dist(pts[-1], pts[-2]))
        lines.append({"pts": pts, "run": run, "start": rad * 1.15, "width": 0.0003, "kind": "ring"})
    return lines


CRACK = crack_lines()
CRACK_REACH = max(ln["start"] + ln["run"][-1] for ln in CRACK)      # the longest run from the contact


def crack_visible(tau: float) -> float:
    """How far (m of run from the contact) the crack has got by tau."""
    return crack_growth(tau) * CRACK_REACH


POWDER_N, FLAKE_N = 240, 26
AIR_UP = 13.0                                      # m/s: the air streaming up the windshield (the car's own wind, slowed at the glass)


def _powder_seed(seed: int = 7):
    rng = np.random.default_rng(seed)
    n = POWDER_N + FLAKE_N
    a = rng.uniform(0, 2 * math.pi, n)
    sp = rng.uniform(0.4, 3.2, n) * np.where(np.arange(n) < POWDER_N, 1.0, 0.6)
    vn = rng.uniform(0.3, 2.6, n)
    v0 = (np.cos(a)[:, None] * sp[:, None] * E_X + np.sin(a)[:, None] * sp[:, None] * E_UP + vn[:, None] * N_GLASS)
    size = np.where(np.arange(n) < POWDER_N, rng.uniform(0.00018, 0.0006, n), rng.uniform(0.0012, 0.0028, n))
    relax = np.where(np.arange(n) < POWDER_N, rng.uniform(0.002, 0.005, n), rng.uniform(0.010, 0.025, n))
    delay = rng.uniform(0.0, 0.0012, n)
    spin = rng.normal(0, 1, (n, 3))
    return {"v0": v0, "size": size, "relax": relax, "delay": delay, "spin": spin, "n": n}


POWDER = _powder_seed()


def powder(tau: float) -> dict:
    """The glass powder and flakes (car frame): (positions, sizes, alive) at tau."""
    d = tau - fg.TAU_HIT - POWDER["delay"]
    alive = d > 0
    d = np.maximum(d, 0.0)
    tr = POWDER["relax"]
    air = AIR_UP * E_UP
    k = tr * (1 - np.exp(-d / tr))
    lift = 0.0006 + 1.05 * POWDER["size"]                  # (each grain clear of the glass and the crack by its own size)
    P = CONTACT_CAR + (POWDER["v0"] - air) * k[:, None] + air * d[:, None] + lift[:, None] * N_GLASS
    return {"p": P, "size": POWDER["size"], "alive": alive, "spin": POWDER["spin"] * d[:, None] * 300.0,
            "flake": np.arange(POWDER["n"]) >= POWDER_N}


# ---------------------------------------------------------------- the spray (other stones the rear tyres let go of)

RIG_BOXES = [  # rig-frame boxes a spray stone must not pass through (the rear guard, its struts, the slider's hangers)
    ((-1.10, 0.16, 0.42), (1.10, 0.26, 0.53)), ((-0.62, 0.17, 0.53), (-0.54, 0.25, 1.10)), ((0.54, 0.17, 0.53), (0.62, 0.25, 1.10)),
    ((-0.60, 0.25, 0.95), (-0.56, 0.75, 1.10)), ((0.56, 0.25, 0.95), (0.60, 0.75, 1.10)),
    ((-1.30, fg.FLAP_Y - 0.05, 0.86), (1.30, fg.FLAP_Y + 0.05, 1.10)),
]


def _in_box(p, box, r):
    lo, hi = box
    return all(lo[i] - r <= p[i] <= hi[i] + r for i in range(3))


def spray(seed: int = 3, t0: float = -1.4, t1: float = 1.6, rate: float = 14.0, car: bool = True, v: float = V) -> list[dict]:
    """Stones the rear axle's four tyres let go of between t0 and t1 (a gravelly stretch), each: release time, tyre, groove, psi,
    size, its path (road frame) until it rests. Kept: those that stay clear of the rig's parts and (car=True) of the car: its
    body as it comes, its tyres' tracks where they rest."""
    rng = np.random.default_rng(seed)
    out = []
    t = t0
    tracks = [fg.CAR_X - fg.CAR_WHEEL_X, fg.CAR_X + fg.CAR_WHEEL_X]
    while t < t1:
        t += rng.exponential(1.0 / rate)
        side = rng.choice([-1, 1])
        outer = rng.random() < 0.6
        gi = int(rng.integers(0, 4))
        cpl = fg.HUB_X + (fg.TYRE_U if outer else -fg.TYRE_U + 2 * (wm.DISC + 0.0001))
        x = side * (cpl + fg.GROOVES[gi] * (1 if outer else -1))
        psi = math.radians(rng.uniform(5.0, 21.0))
        size = rng.uniform(0.0035, 0.0085)
        p0 = (x, v * t + fg.AXLE + fg.REL_Y, fg.REL_Z)
        vy, vz = v * (1 - math.cos(psi)), v * math.sin(psi)
        # flight, one bounce, then a slide to rest (road frame)
        tl = (vz + math.sqrt(vz * vz + 2 * G * (p0[2] - size))) / G
        land = (x, p0[1] + vy * tl, size)
        vy2, vz2 = vy * 0.6, vz * 0.22
        tl2 = 2 * vz2 / G
        land2 = (x + rng.normal(0, 0.02), land[1] + vy2 * tl2, size)
        slide = 0.05 + 0.25 * rng.random()
        st = {"t": t, "x": x, "psi": psi, "size": size, "p0": p0, "v": (vy, vz), "tl": tl, "land": land, "v2": (vy2, vz2),
              "tl2": tl2, "land2": land2, "slide": slide, "seed": int(rng.integers(0, 1 << 30)), "side": int(side), "outer": bool(outer)}
        ok = True
        for dt in np.linspace(0.0, tl, 40):
            p = (x, p0[1] + vy * dt, p0[2] + vz * dt - 0.5 * G * dt * dt)
            prig = (p[0], p[1] - v * (t + dt), p[2])
            if any(_in_box(prig, b, size) for b in RIG_BOXES):
                ok = False
                break
            if car:
                pc = road_to_car(p, t + dt)
                if abs(pc[0]) < fg.CAR_HALF_W + 0.05 and fg.CAR_TAIL - 0.05 < pc[1] < fg.CAR_NOSE + 0.05 and pc[2] < 1.40:
                    ok = False
                    break
        if ok and car:
            rest_x = land2[0]
            if any(abs(rest_x - tx) < 0.16 for tx in tracks):
                ok = False
        if ok:
            out.append(st)
    return out


def spray_pos(st: dict, tau: float) -> tuple[np.ndarray, bool]:
    """A spray stone's road-frame position at tau (and whether it exists yet)."""
    d = tau - st["t"]
    if d < 0:
        return None, False
    x, p0 = st["x"], st["p0"]
    vy, vz = st["v"]
    if d < st["tl"]:
        return np.array([x, p0[1] + vy * d, p0[2] + vz * d - 0.5 * G * d * d]), True
    d -= st["tl"]
    vy2, vz2 = st["v2"]
    L = st["land"]
    if d < st["tl2"]:
        f = d / st["tl2"]
        return np.array([L[0] + (st["land2"][0] - L[0]) * f, L[1] + vy2 * d, st["size"] + vz2 * d - 0.5 * G * d * d]), True
    d -= st["tl2"]
    L2 = st["land2"]
    s = st["slide"] * (1 - math.exp(-d / 0.08))
    return np.array([L2[0], L2[1] + s, st["size"]]), True


# ---------------------------------------------------------------- the flaps

FLAP_SEGS = 40                                      # points down the centreline


def sail_theta(v: float) -> float:
    """How far back the air blows a plain flap at speed v (rad): SAIL_DEG at 65 mph, with the dynamic pressure (v^2) below it, a
    flap's own weight holding it near straight at low speed."""
    q = (v / V) ** 2
    return math.atan(math.tan(math.radians(fg.SAIL_DEG)) * q)


def flap_curve(state: str, tau: float, side: int = -1, v: float = V, k: float = 1.0) -> np.ndarray:
    """The flap's centreline (rig frame: rows of (y, z)) from its clamp down, in a state:
    hang: straight down (a breath of sway); sail: blown back (the bend mostly near the clamp, the flutter growing down it);
    bracket: held by the anti-sail bracket (its lower edge barely lifts); slots: the louvred flap (the air passes: a few degrees);
    k blends from hanging (0) to the state (1)."""
    s = np.linspace(0.0, fg.FLAP_L, FLAP_SEGS + 1)
    ph = 0.7 if side < 0 else 2.1
    if state == "hang":
        th = np.full_like(s, math.radians(1.5) + math.radians(1.2) * math.sin(2 * math.pi * 1.1 * tau + ph))
    elif state == "sail":
        t_max = sail_theta(v)
        bend = 1 - np.exp(-s / 0.07)
        flut = math.radians(fg.FLUTTER_DEG) * (np.sin(2 * math.pi * 5.3 * tau - 9.0 * s + ph) * (0.35 + 0.65 * s / fg.FLAP_L))
        th = t_max * bend + flut + math.radians(6.0) * (s / fg.FLAP_L) ** 3 * math.sin(2 * math.pi * 7.9 * tau + ph)
    elif state == "bracket":
        th = math.radians(fg.BRACKET_DEG) * (s / fg.FLAP_L) ** 2 + math.radians(1.0) * (s / fg.FLAP_L) ** 2 * \
            math.sin(2 * math.pi * 6.0 * tau + ph)
    elif state == "slots":
        th = math.radians(5.0) * (1 - np.exp(-s / 0.1)) + math.radians(0.8) * math.sin(2 * math.pi * 4.4 * tau + ph) * s / fg.FLAP_L
    else:
        raise ValueError(state)
    hang = math.radians(1.5)
    th = hang + (th - hang) * k
    ds = s[1] - s[0]
    y = fg.FLAP_Y - fg.FLAP_T / 2 - np.concatenate([[0.0], np.cumsum(np.sin(0.5 * (th[1:] + th[:-1])) * ds)])
    z = fg.FLAP_TOP - np.concatenate([[0.0], np.cumsum(np.cos(0.5 * (th[1:] + th[:-1])) * ds)])
    return np.stack([y, z, th], 1)


def flap_to_rig(xsn, curve: np.ndarray, side: int) -> np.ndarray:
    """Points in flap space (x across from its middle, mirrored on the left; s down from the clamp line; n out of the front face)
    laid on a centreline (flap_curve's rows): the rig-frame points. Above the clamp line (s < 0) the rubber is held straight."""
    P = np.asarray(xsn, float).reshape(-1, 3)
    x, s, n = P[:, 0], P[:, 1], P[:, 2]
    S_ = np.linspace(0.0, fg.FLAP_L, len(curve))
    yc = np.interp(s, S_, curve[:, 0])
    zc = np.interp(s, S_, curve[:, 1])
    th = np.interp(s, S_, curve[:, 2])
    above = s < 0
    yc = np.where(above, curve[0, 0], yc)
    zc = np.where(above, curve[0, 1] - s, zc)
    th = np.where(above, 0.0, th)
    below = s > fg.FLAP_L
    if below.any():
        te = curve[-1, 2]
        yc = np.where(below, curve[-1, 0] - (s - fg.FLAP_L) * math.sin(te), yc)
        zc = np.where(below, curve[-1, 1] - (s - fg.FLAP_L) * math.cos(te), zc)
    X = side * fg.FLAP_X + x * side
    return np.stack([X, yc + n * np.cos(th), zc - n * np.sin(th)], 1)


def louvre_faces(curve: np.ndarray, side: int) -> list[tuple]:
    """Each louvre's lower face (the one a stone from the tyres meets) in the rig's (y, z): its two ends and its outward normal."""
    a = math.radians(fg.SLAT_DEG)
    d = np.array([math.sin(a), -math.cos(a)])               # (ds, dn): down and back along a louvre
    p = np.array([math.cos(a), math.sin(a)]) * fg.SLAT_T     # across it, to its lower face
    out = []
    for z in fg.slat_zs():
        f = np.array([fg.FLAP_TOP - z, fg.FLAP_T / 2])
        A, B = f + p, f + p + d * fg.SLAT_CHORD
        P = flap_to_rig([[0.0, A[0], A[1]], [0.0, B[0], B[1]]], curve, side)[:, 1:]
        t = P[1] - P[0]
        nrm = np.array([-t[1], t[0]]) / np.linalg.norm(t)
        if nrm[0] < 0:                                       # (toward the tyres and down)
            nrm = -nrm
        out.append((P[0], P[1], nrm))
    return out


def _seg_dist(q, a, b):
    ab = b - a
    u = float(np.clip(np.dot(q - a, ab) / (ab @ ab), 0.0, 1.0))
    return float(np.linalg.norm(q - (a + u * ab))), u


def stone_meets_slots(psi: float, v: float = V, x: float = fg.HERO_X, t_rel: float = 0.0, rad: float = fg.STONE_R + 0.001):
    """A stone thrown at the slotted flap: when and where its centre comes within rad of a louvre's lower face (or None)."""
    side = -1 if x < 0 else 1
    if not (fg.FLAP_X - fg.FLAP_W / 2 + 0.05 < abs(x) < fg.FLAP_X + fg.FLAP_W / 2 - 0.05):
        return None
    p0 = (fg.AXLE + fg.REL_Y, fg.REL_Z)
    vb, vz = v * math.cos(psi), v * math.sin(psi)

    def q_at(dt):
        return np.array([p0[0] - vb * dt, p0[1] + vz * dt - 0.5 * G * dt * dt])
    prev = 0.0
    for k in range(1, 800):
        dt = k * 0.00025
        q = q_at(dt)
        if q[1] < 0:
            return None
        c = flap_curve("slots", t_rel + dt, side, v)
        for j, (a, b, nrm) in enumerate(louvre_faces(c, side)):
            d, u = _seg_dist(q, a, b)
            if d < rad and np.dot(q - a, nrm) > 0:
                lo, hi = prev, dt                            # (refined: where its centre is rad + 2 mm off that louvre)
                for _ in range(16):
                    mid = 0.5 * (lo + hi)
                    a2, b2, _n = louvre_faces(flap_curve("slots", t_rel + mid, side, v), side)[j]
                    if _seg_dist(q_at(mid), a2, b2)[0] > rad + 0.002:
                        lo = mid
                    else:
                        hi = mid
                    a, b, nrm = a2, b2, _n
                qq = q_at(lo)
                return {"t": t_rel + lo, "y": float(qq[0]), "z": float(qq[1]), "louvre": j, "normal": nrm.tolist()}
        if q[0] < float(c[:, 0].min()) - 0.1:
            return None
        prev = dt
    return None


FLAP_STATE = {"catch": "hang", "bracket": "bracket", "slots": "slots", "sail": "sail"}
SCEN_PSI = {"catch": math.radians(17.0), "bracket": fg.PSI_HERO, "slots": math.radians(32.0), "sail": fg.PSI_HERO}
DROP_V = {"hang": (0.9, -0.6), "bracket": (0.9, -0.6), "slots": (0.9, -6.0)}    # (along the face's normal, down): a dead drop
SKID = 12.0                                         # m/s^2: a stone tumbling on the road slows this fast (road frame)


def _drop_table(scen: str, x: float = fg.HERO_X, psi: float | None = None, t0: float = 0.0, rad: float = fg.STONE_R,
                T: float = 3.0, n: int = 1500):
    """A stone thrown at a flap (scenario scen; its rig's speed; let go at t0 from its groove at x): its road-frame centre against
    the clock and its phase (0 flying, 1 dropping after the flap, 2 on the road), until T after t0. Without a hit (the sail lets
    it under), its flight runs to the road. Returns (times, points, phases, hit)."""
    v = SCENARIOS[scen]["v"]
    psi = SCEN_PSI[scen] if psi is None else psi
    state = FLAP_STATE[scen]
    if state == "slots":
        hit = stone_meets_slots(psi, v, x, t0, rad + 0.001)
    else:
        hit = stone_meets_flap(state, psi, v, x, t0, rad + 0.001)
        if hit is not None and not (fg.FLAP_X - fg.FLAP_W / 2 - rad < abs(x) < fg.FLAP_X + fg.FLAP_W / 2 + rad):
            hit = None
    p0 = np.array([x, fg.AXLE + fg.REL_Y, fg.REL_Z])
    vr = np.array([0.0, -v * math.cos(psi), v * math.sin(psi)])        # rig frame
    ts = np.linspace(t0, t0 + T, n)
    P, ph = [], []
    rest_z = STONE_SEMI[2] + 0.0002
    land = None
    for t in ts:
        d = t - t0
        if hit is None or t < hit["t"]:
            q = p0 + vr * d + np.array([0.0, 0.0, -0.5 * G * d * d])
            if q[2] > rest_z and land is None:
                P.append(q + np.array([0.0, v * t, 0.0]))
                ph.append(0)
                continue
            if land is None:
                land = (t, q.copy(), vr + np.array([0.0, 0.0, -G * d]))
        elif land is None:
            dh = t - hit["t"]
            c = flap_curve(state, hit["t"], -1 if x < 0 else 1, v)
            nrm = np.array(hit["normal"]) if "normal" in hit else np.array([math.cos(c[min(hit["seg"], len(c) - 1), 2]),
                                                                            -math.sin(c[min(hit["seg"], len(c) - 1), 2])])
            a, b = DROP_V[state]
            v1 = np.array([0.0, a * nrm[0], a * nrm[1] + b])
            q0 = np.array([x, hit["y"], hit["z"]])
            q = q0 + v1 * dh + np.array([0.0, 0.0, -0.5 * G * dh * dh])
            if q[2] > rest_z:
                P.append(q + np.array([0.0, v * t, 0.0]))
                ph.append(1)
                continue
            land = (t, q.copy(), v1 + np.array([0.0, 0.0, -G * dh]))
        tl, ql, vl = land
        dl = t - tl
        vy0 = vl[1] + v                                     # road frame
        tstop = max(vy0, 0.0) / SKID
        dd = min(dl, tstop)
        yr = ql[1] + v * tl + vy0 * dd - 0.5 * SKID * dd * dd
        P.append(np.array([x, yr, rest_z]))
        ph.append(2)
    return ts, np.array(P), np.array(ph), hit


_DROPS: dict = {}


def flap_stone(scen: str, tau: float) -> dict:
    """The scenario's thrown stone at tau (road frame 4x4): riding its groove before 0 (the rig's speed), then thrown at the flap.
    phase: groove, free, drop, road."""
    v = SCENARIOS[scen]["v"]
    if tau < 0.0:
        return {"phase": "groove", "M": _T(0.0, v * tau, 0.0) @ hero_seat_rig(tau, v)}
    if scen not in _DROPS:
        _DROPS[scen] = _drop_table(scen)
    ts, P, ph, hit = _DROPS[scen]
    k = int(np.clip(np.searchsorted(ts, tau), 1, len(ts) - 1))
    f = (tau - ts[k - 1]) / (ts[k] - ts[k - 1])
    p = P[k - 1] + (P[k] - P[k - 1]) * f
    phase = ("free", "drop", "road")[int(ph[k])]
    t_spin = tau if hit is None else min(tau, hit["t"]) + 0.25 * max(0.0, tau - hit["t"])
    R = _axis_angle(SPIN_AXIS, SPIN_RATE * t_spin * v / V) @ REL_RIG
    M = R.copy()
    M[:3, 3] = p
    return {"phase": phase, "M": M, "hit": hit}


def flap_bottom_edge(state: str, tau: float, side: int = -1, v: float = V) -> tuple[float, float]:
    c = flap_curve(state, tau, side, v)
    return float(c[-1, 0]), float(c[-1, 1])


def stone_meets_flap(state: str, psi: float, v: float = V, x: float = fg.HERO_X, t_rel: float = 0.0, rad: float = fg.STONE_R):
    """A stone let go at t_rel (psi, rig speed v): when (clock) and where (rig y, z) its surface first meets the flap's front
    face, or None if it passes under. The flap moves (its flutter): checked on the clock."""
    p0 = (x, fg.AXLE + fg.REL_Y, fg.REL_Z)
    vb, vz = v * math.cos(psi), v * math.sin(psi)
    prev = 0.0
    for k in range(1, 400):
        dt = k * 0.0005
        best = _face_near(state, psi, v, x, t_rel, dt)
        if best[1] < rad and best[0] < rad + 0.01:
            lo, hi = prev, dt                                # (the step is 13 mm at 65 mph: find where it is rad + 2 mm off)
            for _ in range(16):
                mid = 0.5 * (lo + hi)
                if _face_near(state, psi, v, x, t_rel, mid)[1] > rad + 0.002:
                    lo = mid
                else:
                    hi = mid
            b = _face_near(state, psi, v, x, t_rel, lo)
            return {"t": t_rel + lo, "y": p0[1] - vb * lo, "z": p0[2] + vz * lo - 0.5 * G * lo * lo, "seg": b[2]}
        if best[3] < -0.05:
            return None
        prev = dt
    return None


def _face_near(state: str, psi: float, v: float, x: float, t_rel: float, dt: float) -> tuple:
    """The stone's centre dt after release against the flap's face then: (distance to the nearest face segment, signed distance
    (+: in front, toward the tyres), that segment, how far it is in front of the face's rearmost point)."""
    p0 = (x, fg.AXLE + fg.REL_Y, fg.REL_Z)
    vb, vz = v * math.cos(psi), v * math.sin(psi)
    if True:
        y, z = p0[1] - vb * dt, p0[2] + vz * dt - 0.5 * G * dt * dt
        c = flap_curve(state, t_rel + dt, -1 if x < 0 else 1, v)
        # the face toward the tyres: the centreline + half the thickness along its normal (+y, -z rotated by theta)
        fy = c[:, 0] + fg.FLAP_T / 2 * np.cos(c[:, 2])
        fz = c[:, 1] - fg.FLAP_T / 2 * np.sin(c[:, 2])
        # the nearest face segment to the stone's centre and its signed distance (+: in front of the face)
        best = None
        for j in range(len(fy) - 1):
            a = np.array([fy[j], fz[j]])
            b = np.array([fy[j + 1], fz[j + 1]])
            ab = b - a
            u = float(np.clip(np.dot(np.array([y, z]) - a, ab) / (ab @ ab), 0.0, 1.0))
            q = a + u * ab
            nrm = np.array([ab[1], -ab[0]]) / (np.linalg.norm(ab) + 1e-12)       # (+y-ish: toward the tyres)
            if nrm[0] < 0:
                nrm = -nrm
            d = float(np.dot(np.array([y, z]) - q, nrm))
            dist = float(np.linalg.norm(np.array([y, z]) - q))
            if best is None or dist < best[0]:
                best = (dist, d, j, u)
        return best[0], best[1], best[2], y - float(np.min(fy))


# ---------------------------------------------------------------- the scenarios (each shot names one)

SCENARIOS = {
    "hero": {"v": V, "flap": None},                               # the rig that lost its flaps; the hero stone meets the car
    "catch": {"v": 13.4, "flap": "hang"},                         # a slower rig (30 mph): the flap hangs and catches its stone
    "sail": {"v": V, "flap": "sail"},                             # 65 mph: the flap blown back, its stone goes under
    "bracket": {"v": V, "flap": "bracket"},
    "slots": {"v": V, "flap": "slots"},
}
PSI_CATCH = SCEN_PSI["catch"]
PSI_SAIL = SCEN_PSI["sail"]
PSI_SLOTS = SCEN_PSI["slots"]


def numbers() -> dict:
    hit_hang = stone_meets_flap("hang", PSI_CATCH, SCENARIOS["catch"]["v"])
    hit_sail = stone_meets_flap("sail", PSI_SAIL, V)
    edge = flap_bottom_edge("sail", 0.03)
    return {"roll0": round(ROLL0, 5), "rel_point": [round(v, 4) for v in REL_POINT],
            "v_in_car": [round(v, 2) for v in V_IN_CAR], "v_out_car": [round(v, 2) for v in V_OUT_CAR],
            "crack_reach_mm": round(CRACK_REACH * 1000, 1), "spray_kept": len(spray()),
            "catch_hit": None if hit_hang is None else {k: round(v, 4) for k, v in hit_hang.items()},
            "sail_hit": None if hit_sail is None else {k: round(v, 4) for k, v in hit_sail.items()},
            "sail_edge": [round(v, 3) for v in edge], "sail_deg_65": round(math.degrees(sail_theta(V)), 1),
            "sail_deg_30": round(math.degrees(sail_theta(13.4)), 1), "tau_cap": round(TAU_CAP, 4),
            "slots_hit": stone_meets_slots(PSI_SLOTS, V), "bracket_hit": stone_meets_flap("bracket", fg.PSI_HERO, V)}


if __name__ == "__main__":
    import json
    print(json.dumps(numbers(), indent=1))


# ---------------------------------------------------------------- the flap dropped into place (line 4), torn off (line 9)

def flap_swing(curve: np.ndarray, a: float) -> np.ndarray:
    """The centreline turned a further a (rad, + = its bottom back) about the clamp line: the same rows, re-laid."""
    th = curve[:, 2] + a
    ds = fg.FLAP_L / (len(curve) - 1)
    y = curve[0, 0] - np.concatenate([[0.0], np.cumsum(np.sin(0.5 * (th[1:] + th[:-1])) * ds)])
    z = curve[0, 1] - np.concatenate([[0.0], np.cumsum(np.cos(0.5 * (th[1:] + th[:-1])) * ds)])
    return np.stack([y, z, th], 1)


SWING_DEG, SWING_DECAY, SWING_HZ = 62.0, 0.42, 0.68   # let go 62 deg back, it falls and rocks to rest (a 0.8 m slab: 0.68 Hz)


def swing_angle(dt: float) -> float:
    """The dropped flap's extra angle dt after it is let go (rad)."""
    if dt <= 0:
        return math.radians(SWING_DEG)
    return math.radians(SWING_DEG) * math.exp(-dt / SWING_DECAY) * math.cos(2 * math.pi * SWING_HZ * dt)


TEAR_TAU = 0.35                                      # line 9: the left flap tears off at its clamp (the stub stays)
TEAR_S = 0.095                                       # the tear's mean depth below the clamp line (stub_xsn: 6-13 cm)
TEAR_DRAG = 12.0                                     # m/s^2: in the tyres' wake the air takes it back (face-on in open air: ~40)
TEAR_UP = 0.5                                        # m/s: the air under its face lifts it a little as it goes
TEAR_PITCH, TEAR_ROLL = -12.0, 1.0                   # rad/s: it flips end over end once (bottom back, over the top) and rolls a little
SLAP_S = 0.07                                        # s: from its edge touching the road to lying flat (it slaps down)
SLIDE_DECEL = 12.0                                   # m/s^2: then it skids (rubber on asphalt) and the trailer pulls away from it
SLIDE_YAW = 1.5                                      # rad/s: it turns slowly as it skids


@functools.lru_cache(maxsize=None)
def _torn_body(side: int = -1):
    """The torn piece at the tear (both faces, a grid; rig frame, its pose then: the sail at TEAR_TAU), its centroid, its mean
    angle from straight down there (rad)."""
    c0 = flap_curve("sail", TEAR_TAU, side, V)
    xs = np.linspace(-fg.FLAP_W / 2, fg.FLAP_W / 2, 9)
    ss = np.linspace(TEAR_S + 0.03, fg.FLAP_L, 15)
    X, S_, N = np.meshgrid(xs, ss, (-fg.FLAP_T / 2, fg.FLAP_T / 2))
    Q = flap_to_rig(np.stack([X.ravel(), S_.ravel(), N.ravel()], 1), c0, side)
    th = float(np.interp(ss, np.linspace(0.0, fg.FLAP_L, len(c0)), c0[:, 2]).mean())
    return Q, Q.mean(0), th


def _torn_rot(pitch: float, roll: float, yaw: float, side: int) -> np.ndarray:
    return (_Rz(yaw) @ _Rx(pitch) @ _axis_angle(np.array([0.0, 1.0, 0.0]), -side * roll))[:3, :3]


def _torn_flight(t: float, side: int):
    Q, C0, _ = _torn_body(side)
    R = _torn_rot(TEAR_PITCH * t, TEAR_ROLL * t, 0.0, side)
    p = C0 + np.array([0.0, -0.5 * TEAR_DRAG * t * t, TEAR_UP * t - 0.5 * G * t * t])
    return R, p


@functools.lru_cache(maxsize=None)
def torn_landing(side: int = -1) -> float:
    """When the torn flap's lowest point first reaches the road (s after the tear)."""
    Q, C0, _ = _torn_body(side)
    for t in np.arange(0.0, 1.5, 0.001):
        R, p = _torn_flight(float(t), side)
        if ((Q - C0) @ R.T + p)[:, 2].min() <= 0.004:
            return float(t)
    raise ValueError("the torn flap never lands")


def torn_motion(dt: float, side: int = -1) -> np.ndarray:
    """The torn flap's rigid motion (rig frame) dt after it tears, applied to it as it was then (the sail at TEAR_TAU): flung back
    and lifted a little by the air, it flips end over end once and rolls a little as it falls; its edge meets the road and it slaps
    down flat; then it skids, turning slowly, while the trailer pulls away from it (in the rig's frame it slides back faster and
    faster). About its centroid, so it tumbles rather than swinging round its torn edge."""
    Q, C0, th0 = _torn_body(side)
    tl_ = torn_landing(side)
    if dt <= tl_:
        R, p = _torn_flight(max(dt, 0.0), side)
    else:
        u = dt - tl_
        a_l = TEAR_PITCH * tl_                                      # its pitch as it lands; flat at th0 - a = 90 or 270 deg
        flat = th0 - math.radians(90.0) - math.pi * round((th0 - a_l - math.radians(90.0)) / math.pi)
        k = min(1.0, u / SLAP_S) ** 2                               # it falls flat faster and faster, and stops on the road
        R = _torn_rot(a_l + (flat - a_l) * k, TEAR_ROLL * tl_ * (1.0 - k), side * SLIDE_YAW * u, side)
        vy = -TEAR_DRAG * tl_
        y = C0[1] - 0.5 * TEAR_DRAG * tl_ * tl_ + vy * u - 0.5 * SLIDE_DECEL * u * u
        p = np.array([C0[0], y, 0.0])
        p[2] = 0.004 - ((Q - C0) @ R.T)[:, 2].min()                 # its lowest point on the road
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = p - R @ C0
    return M


# ---------------------------------------------------------------- the air (drawn: streaks the dashes run along)

def _face_rows(curve: np.ndarray, side: int, off: float, s0: float) -> np.ndarray:
    """Points off the flap's front face (off out of it) from s0 down to its bottom edge, then round under it (rig y, z)."""
    S_ = np.linspace(0.0, fg.FLAP_L, len(curve))
    ss = np.linspace(s0, fg.FLAP_L, 12)
    P = flap_to_rig(np.stack([np.zeros_like(ss), ss, np.full_like(ss, fg.FLAP_T / 2 + off)], 1), curve, side)[:, 1:]
    th = float(np.interp(fg.FLAP_L, S_, curve[:, 2]))
    yb, zb = P[-1]
    tail = []
    for k, a in enumerate(np.linspace(0.0, math.pi / 2 + th, 6)[1:]):     # round its bottom edge, off by off
        tail.append((yb - off * math.sin(a) * 1.0 - (fg.FLAP_T + off) * (1 - math.cos(a)) * math.sin(th),
                     zb - off * math.sin(a) * 0.9))
    return np.vstack([P, np.array(tail)])


def _smooth_line(P, iters: int = 3, step: float = 0.012) -> np.ndarray:
    """A streamline's corners cut (Chaikin, its ends kept) and its points spread evenly along it (step m apart)."""
    P = np.asarray(P, float)
    for _ in range(iters):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        Q.append(P[-1])
        P = np.array(Q)
    run = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = max(2, int(run[-1] / step) + 1)
    u = np.linspace(0.0, run[-1], n)
    return np.stack([np.interp(u, run, P[:, i]) for i in range(P.shape[1])], 1)


def air_lines(kind: str, tau: float, sides=(-1,)) -> list[np.ndarray]:
    """Streamlines (rig frame) for the drawn air: "sail" (it comes back behind the tyres, presses on the plain flap's face, runs
    down it and out under its bottom edge), "slots" (straight through the louvred flap's gaps, turned down 42 deg)."""
    out = []
    for side in sides:
        xs = side * fg.FLAP_X + side * np.array([-0.18, 0.0, 0.18])
        if kind == "sail":
            c = flap_curve("sail", tau, side, V)
            for j, x in enumerate(xs):
                for k, s0 in enumerate((0.12, 0.34, 0.56)):
                    off = 0.045 + 0.025 * k
                    zf = float(np.interp(s0, np.linspace(0, fg.FLAP_L, len(c)), c[:, 1]))
                    yf = float(np.interp(s0, np.linspace(0, fg.FLAP_L, len(c)), c[:, 0]))
                    lead = [(2.62 - 0.08 * j, zf + 0.10), (2.38, zf + 0.04), (yf + 0.16, zf + 0.01)]
                    face = _face_rows(c, side, off, s0 + 0.04)
                    yb, zb = face[-1]
                    back = [(yb - 0.35, max(0.06, zb - 0.06)), (yb - 0.9, max(0.08, zb - 0.02)), (yb - 1.6, zb + 0.08)]
                    yz = np.vstack([lead, face, back])
                    out.append(_smooth_line(np.column_stack([np.full(len(yz), x), yz])))
        elif kind == "slots":
            c = flap_curve("slots", tau, side, V)
            a = math.radians(fg.SLAT_DEG)
            zs = fg.slat_zs()
            for j, x in enumerate(xs):
                for k in (2, 5, 8, 11):
                    s_m = fg.FLAP_TOP - zs[k] + fg.SLAT_PITCH / 2 + 0.0015
                    ts = np.linspace(-0.05, fg.SLAT_CHORD + 0.03, 8)
                    flap_pts = np.stack([np.full_like(ts, x * side - fg.FLAP_X), s_m + ts * math.sin(a),
                                         fg.FLAP_T / 2 - ts * math.cos(a)], 1)
                    flap_pts[:, 0] = (x - side * fg.FLAP_X) * side
                    P = flap_to_rig(flap_pts, c, side)
                    p_in = P[0]
                    lead = np.array([[x, 2.62 - 0.07 * (k % 3), p_in[2] + 0.07], [x, 2.36, p_in[2] + 0.02]])
                    last = P[-1]
                    d = (P[-1] - P[-2]) / np.linalg.norm(P[-1] - P[-2])
                    back = [last + d * 0.12, last + np.array([0.0, -0.55, -0.14]), last + np.array([0.0, -1.3, -0.20])]
                    back = [np.array([b[0], b[1], max(0.05, b[2])]) for b in back]
                    out.append(_smooth_line(np.vstack([lead, P, back])))
        else:
            raise ValueError(kind)
    return out
