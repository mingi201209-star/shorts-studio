"""EP.64 trailer sway, the model (pure numpy: the renderer, the timeline and the tests read the same numbers).

A car and a trailer on a flat road, seen from above (the model's frame: X along the road, Y to the left; sway_geom maps it to the
world). Four coordinates: the ball's position (X, Y), the car's heading psi1 and the trailer's psi2 (from +X, to the left). The car's
centre of mass sits C ahead of the ball, the trailer's D behind it, so the two bodies always meet at the ball (Lagrange's equations
in these coordinates; the ball carries no torque except the friction pads' when they are fitted).

Forces: each axle's tyres (the front and rear of the car, the trailer's one axle) push sideways against their slip angle, linear at
small angles (the cornering stiffnesses in sway_geom) and saturating at MU times the axle's load (tanh), less what braking uses (the
friction circle); the car's rear axle drives it at a set speed (cruise); brakes on the car's axles or on the trailer's alone; a side
force on the trailer's flank (a gust; the bow wave of a passing semi); the pads' friction torque at the ball.

The roll, for the crash only (no roll is coupled back before it): when the trailer's tyres push sideways harder than its weight times
its half track over its centre's height, it tips about its outer wheels, and gravity finishes it once its centre passes over them; it
lands on its side and slides. The coupler stops following its roll at COUPLER_ROLL: past that the trailer twists the car's tail with
it, and the car tips the same way.

Runs (each its own clock t, s; RUNS):
- "flip" (in the left lane): the box at the back wall, 60 mph, a gust at t = 0 starts a wiggle; every swing comes back bigger; at T_BRAKE the driver
  stands on the car's brakes and the trailer comes round; it rolls, and drags the car over. T_PEAK: frame 1.
- "front": the box in the front locker, a harder gust: the swings die out.
- "semi": the box in front, a semi passes at 72 mph and its bow wave shoves the trailer; "pads": the same with friction pads.
- "carbrake": the "semi" sway, then the car's brakes alone at its peak; "trailerbrake": the trailer's brakes alone instead.
- "turn": the box in front with the pads, a lane change: the trailer follows.
- "steady": nothing disturbs it (straight at 60 mph: the cutaways of the box, wherever it is drawn)."""
from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.trailer_sway import sway_geom as g

DT = 1.0 / 1200.0
SAVE = 1.0 / 240.0                               # (five steps; halving DT moves nothing by more than 0.2 degrees or 1 cm)
COUPLER_ROLL = math.radians(25.0)               # a ball coupler lets the trailer roll this far either way against the car
COUPLER_K, COUPLER_C = 6.0e4, 3.0e3              # N m per rad past it, N m s per rad: the coupler binding (the model's numbers)
TRIP_MU = 1.35                                   # the trailer sliding sideways: its tyres roll under and the rims dig in (the
TRIP_SLIP = (math.radians(8.0), math.radians(18.0))  # model's number for the roll only), from 8 to 18 degrees of slip
CAR_C = g.REAR_AXLE + g.HITCH_O                  # the car's centre of mass ahead of the ball
GUST_Y = -3.7                                    # where the side forces act on the trailer (its flank's middle, its frame)


def _car_loads(tongue_n: float) -> tuple[float, float]:
    """The car's front and rear axle loads (N) with the trailer's tongue load on the ball."""
    L, a, b, o = g.WHEELBASE, g.FRONT_AXLE, g.REAR_AXLE, g.HITCH_O
    w = g.CAR_M * g.GRAV
    front = w * b / L - tongue_n * o / L
    rear = w * a / L + tongue_n * (L + o) / L
    return front, rear


def tyre(alpha: float, c: float, fz: float, fx: float = 0.0) -> float:
    """One axle's side force (N, against the slip) at slip angle alpha with no other demand: c alpha at small angles, saturating
    at MU times its load (tanh). (axle() is the same with a longitudinal demand sharing the friction circle.)"""
    return axle(alpha, c, fz, fx)[1]


def axle(alpha: float, c: float, fz: float, fx: float = 0.0) -> tuple[float, float]:
    """One axle's (longitudinal, side) force (N) for slip angle alpha and a longitudinal demand fx (brakes or drive): the side
    demand -c alpha and fx share the friction circle, their resultant saturating smoothly at MU fz in its own direction."""
    fy = -c * alpha
    mag = math.hypot(fx, fy)
    if mag < 1e-9:
        return 0.0, 0.0
    cap = g.MU * max(fz, 1e-6)
    k = cap * math.tanh(mag / cap) / mag
    return fx * k, fy * k


class Inputs:
    """What acts on a run: the box's place, the pads, the cruise speed, and four time profiles (callables of t)."""

    def __init__(self, box_y: float, pads: bool = False, speed: float = g.CRUISE, gust=None, steer=None, car_brake=None,
                 trailer_brake=None, cruise_off=None, hold_lane=False):
        self.box_y, self.pads, self.speed = box_y, pads, speed
        self.gust = gust or (lambda t: 0.0)                       # N, sideways on the trailer's flank (+Y: to the left)
        self.steer = steer or (lambda t: 0.0)                     # rad, the front wheels
        self.car_brake = car_brake or (lambda t: 0.0)             # g, the car's own deceleration demand
        self.trailer_brake = trailer_brake or (lambda t: 0.0)     # g, the trailer's brakes (of its weight)
        self.cruise_off = cruise_off if cruise_off is not None else math.inf   # the driver lifts off from here
        self.hold_lane = hold_lane                                # the rig's slow drift across the lane taken out (_hold_lane)


def _deriv(s: np.ndarray, t: float, P: dict, U: Inputs, roll: dict, info: dict | None = None) -> np.ndarray:
    X, Y, p1, p2, Xd, Yd, w1, w2 = s
    m1, I1, m2, I2, c, d = g.CAR_M, g.CAR_M * g.CAR_K ** 2, P["m"], P["I"], CAR_C, P["d"]
    u1 = np.array([math.cos(p1), math.sin(p1)]); n1 = np.array([-math.sin(p1), math.cos(p1)])
    u2 = np.array([math.cos(p2), math.sin(p2)]); n2 = np.array([-math.sin(p2), math.cos(p2)])
    hd = np.array([Xd, Yd])
    M = np.zeros((4, 4))
    M[0:2, 0:2] = (m1 + m2) * np.eye(2)
    M[0:2, 2] = M[2, 0:2] = m1 * c * n1
    M[0:2, 3] = M[3, 0:2] = -m2 * d * n2
    M[2, 2] = I1 + m1 * c * c
    M[3, 3] = I2 + m2 * d * d
    Q = np.zeros(4)
    Q[0:2] += m1 * c * w1 * w1 * u1 - m2 * d * w2 * w2 * u2

    def push(F, r, on_trailer):
        J = np.zeros((2, 4)); J[:, 0:2] = np.eye(2)
        if on_trailer:
            J[:, 3] = r * n2
        else:
            J[:, 2] = r * n1
        Q[:] += J.T @ F

    front_fz, rear_fz = P["car_loads"]
    trailer_fz = m2 * g.GRAV - P["tongue_N"]
    spd = float((hd + c * w1 * n1) @ u1)
    brake_car = U.car_brake(t) * m1 * g.GRAV
    braking = brake_car > 1.0 or U.trailer_brake(t) > 0.0
    drive = 0.0 if (braking or t >= U.cruise_off) else max(-1500.0, min(4500.0, 2500.0 * (U.speed - spd)))
    roll1, roll2 = roll["car"], roll["trailer"]
    # the car: front (steered) and rear axles
    dl = U.steer(t)
    uf = np.array([math.cos(p1 + dl), math.sin(p1 + dl)]); nf = np.array([-math.sin(p1 + dl), math.cos(p1 + dl)])
    lift1 = _lift(roll1)
    f_car = 0.0
    for r, C, fz, uu, nn, share, dr in ((CAR_C + g.FRONT_AXLE, g.CF, front_fz, uf, nf, 0.65, 0.0),
                                        (g.HITCH_O, g.CR, rear_fz, u1, n1, 0.35, drive)):
        v = hd + r * w1 * n1
        if lift1 > 0.0:                                               # tipping onto its side: the body starts to slide
            vel = v if float(np.linalg.norm(v)) > 0.05 else v + 1e-9
            push(-lift1 * g.MU_SLIDE * fz * vel / (np.linalg.norm(vel) + 0.3), r, False)
        if lift1 >= 1.0:
            continue
        vlong = float(v @ uu)
        fx = dr - share * brake_car * math.tanh(vlong / 0.5)
        alpha = math.atan2(float(v @ nn), max(0.5, abs(vlong)))
        fxa, fya = axle(alpha, C, fz * (1.0 - lift1), fx)
        f_car += fya
        push(fya * nn + fxa * uu, r, False)
    # the trailer's axle
    vt = hd - g.AXLE_E * w2 * n2
    lift2 = _lift(roll2)
    tb = U.trailer_brake(t) * m2 * g.GRAV
    vlong = float(vt @ u2)
    fx_t = -tb * math.tanh(vlong / 0.5)
    if lift2 > 0.0:
        push(-lift2 * g.MU_SLIDE * m2 * g.GRAV * vt / (np.linalg.norm(vt) + 0.3), -g.AXLE_E, True)
    alpha_t = math.atan2(float(vt @ n2), max(0.5, abs(vlong)))
    f_tr = 0.0
    if lift2 < 1.0:
        fxa, f_tr = axle(alpha_t, g.C3, trailer_fz * (1.0 - lift2), fx_t)
        push(f_tr * n2 + fxa * u2, -g.AXLE_E, True)
    if info is not None:
        info.update(f_car=f_car, f_tr=f_tr, slip_tr=alpha_t)
    # side force on the trailer's flank
    fg = U.gust(t)
    if fg:
        push(np.array([0.0, fg]), GUST_Y, True)
    # the pads' friction at the ball: against the trailer's swing relative to the car
    if U.pads:
        rel = w2 - w1
        tq = -g.PADS_TORQUE * math.tanh(rel / 0.01)
        Q[3] += tq
        Q[2] -= tq
    qdd = np.linalg.solve(M, Q)
    return np.array([Xd, Yd, w1, w2, *qdd])


def _lift(phi: float) -> float:
    """How much of a body's tyre grip is gone as it tips: none while its outer wheels still carry it (the inner ones are off the
    road but the outer ones hold the whole load), all of it as it lands on its side."""
    return min(1.0, max(0.0, (abs(phi) - math.radians(60.0)) / math.radians(25.0)))


def _side_force(s: np.ndarray, t: float, P: dict, U: Inputs, roll: dict) -> dict:
    """The car's and the trailer's tyre side forces (N, each in its body's +left direction) and the trailer's slip angle."""
    info: dict = {}
    _deriv(s, t, P, U, roll, info)
    return info


def _smooth(e0: float, e1: float, x: float) -> float:
    u = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return u * u * (3.0 - 2.0 * u)


def _tip(phi: float, om: float, f: float, m: float, h: float, half: float, ip: float, ext: float, land: float,
         dt: float) -> tuple[float, float]:
    """One body's roll (signed: + its top to its left) one step on: it stays on all its wheels until the tyres' side push f (N,
    +left) and the outside torque ext beat its weight's lever over its outer wheels; then it pivots about them, gravity pulling it
    back until its centre passes over them, and it lands on its side at land."""
    if phi == 0.0 and om == 0.0:
        free = -f * h + ext
        if abs(free) <= m * g.GRAV * half:
            return 0.0, 0.0
        side = math.copysign(1.0, free)
    else:
        side = math.copysign(1.0, phi if phi != 0.0 else om)
    a = abs(phi)
    torque = (side * -f * (h * math.cos(a) + half * math.sin(a)) - m * g.GRAV * (half * math.cos(a) - h * math.sin(a))
              + side * ext)
    om_s = side * om + torque / ip * dt
    a_new = a + om_s * dt
    if a_new <= 0.0:
        return 0.0, 0.0
    if a_new >= land:
        a_new, om_s = land, (-0.2 * om_s if om_s > 0.6 else 0.0)
    return side * a_new, side * om_s


def _roll_step(roll: dict, info: dict, hitch: float, m2: float, dt: float) -> None:
    """Both bodies' roll one step on. The trailer's tyres, once it slides sideways past TRIP_SLIP, roll under and their rims dig
    in (TRIP_MU for the roll); the coupler lets the trailer roll COUPLER_ROLL either way against the car, then binds and twists
    the car's tail with it (the part of the trailer's roll along the car's axis, cos of the hitch angle)."""
    trip = 1.0 + (TRIP_MU / g.MU - 1.0) * _smooth(TRIP_SLIP[0], TRIP_SLIP[1], abs(info["slip_tr"]))
    c = math.cos(hitch)
    rel = roll["trailer"] - roll["car"] * c
    over = abs(rel) - COUPLER_ROLL
    tc = 0.0
    if over > 0.0:
        tc = math.copysign(COUPLER_K * over, rel) + COUPLER_C * (roll["trailer_w"] - roll["car_w"] * c)
    roll["coupler"] = tc
    half2 = g.TRAILER_TRACK + g.TRAILER_TYRE_W / 2
    ip2 = m2 * (g.TRAILER_ROLL_K ** 2 + g.TRAILER_H ** 2 + half2 ** 2)
    roll["trailer"], roll["trailer_w"] = _tip(roll["trailer"], roll["trailer_w"], info["f_tr"] * trip, m2, g.TRAILER_H, half2,
                                              ip2, -tc, math.radians(88.0), dt)
    half1 = g.TRACK_X + 0.09
    ip1 = g.CAR_M * (g.CAR_ROLL_K ** 2 + g.CAR_H ** 2 + half1 ** 2)
    roll["car"], roll["car_w"] = _tip(roll["car"], roll["car_w"], info["f_car"], g.CAR_M, g.CAR_H, half1, ip1, tc * c,
                                      math.radians(90.0), dt)


def _gust(t0: float, f: float, dur: float):
    def gust(t):
        if t0 <= t <= t0 + dur:
            return f * math.sin(math.pi * (t - t0) / dur) ** 2
        return 0.0
    return gust


def _ramp(t0: float, level: float, rise: float = 0.35, t1: float = math.inf):
    def prof(t):
        if t < t0 or t > t1:
            return 0.0
        return level * min(1.0, (t - t0) / rise)
    return prof


def _semi_wave(t_pass: float):
    """The passing semi's air on the trailer's flank (+Y: the semi passes on the left, its bow wave pushes the trailer to the
    right, -Y, then the low pressure along its side draws it back): a shove as its nose comes by, a pull after."""
    def wave(t):
        x = t - t_pass
        return SEMI_PUSH * (-math.exp(-(x / 0.45) ** 2) + SEMI_PULL * math.exp(-((x - 1.3) / 0.7) ** 2))
    return wave


T_BRAKE = 8.3                                     # s on the flip run's clock: the driver stands on the car's brakes
T_FLIP_END = 13.5
T_SEMI = 1.0                                      # the semi's nose passes the trailer's flank
FLIP_GUST = 3000.0                                # N for half a second: the flip run's first nudge (a gust, a rut)
FRONT_GUST = 9000.0                               # the "front" run's nudge: three times as hard, so the dying swings show
SEMI_PUSH = 5500.0                                # N: the bow wave's peak on the flank (a semi close by in a crosswind; the
SEMI_PULL = 0.41                                  # the pull's peak against the shove's
#                                                   model's number)
T_REACT = 2.6                                     # s: the driver brakes (the car's, or the trailer's alone) in the semi's sway


def run_inputs(run: str) -> tuple[Inputs, float]:
    """The run's inputs and its length (s)."""
    if run == "flip":
        return Inputs(g.BOX_BACK, gust=_gust(0.0, FLIP_GUST, 0.5), car_brake=_ramp(T_BRAKE, 0.80, 0.3)), T_FLIP_END
    if run == "front":
        return Inputs(g.BOX_FRONT, gust=_gust(0.0, FRONT_GUST, 0.5), hold_lane=True), 10.0
    if run == "back":
        return Inputs(g.BOX_BACK, gust=_gust(0.0, FLIP_GUST, 0.5)), 8.4
    if run == "semi":
        return Inputs(g.BOX_FRONT, gust=_semi_wave(T_SEMI), hold_lane=True), 7.0
    if run == "pads":
        return Inputs(g.BOX_FRONT, pads=True, gust=_semi_wave(T_SEMI), hold_lane=True), 7.0
    if run == "carbrake":
        return Inputs(g.BOX_FRONT, gust=_semi_wave(T_SEMI), car_brake=_ramp(T_REACT, 0.75, 0.3), hold_lane=True), 7.0
    if run == "trailerbrake":
        return Inputs(g.BOX_FRONT, gust=_semi_wave(T_SEMI), trailer_brake=_ramp(T_REACT, 0.30, 0.3), cruise_off=T_REACT,
                      hold_lane=True), 7.0
    if run == "steady":
        return Inputs(g.BOX_BACK), 8.0
    if run == "turn":
        def steer(t):                                              # a lane change to the left, 4 s (one lane over)
            if 0.5 <= t <= 4.5:
                return math.radians(0.30) * math.sin(2 * math.pi * (t - 0.5) / 4.0)
            return 0.0
        return Inputs(g.BOX_FRONT, pads=True, steer=steer), 7.0
    raise KeyError(run)


RUNS = ("flip", "front", "back", "semi", "pads", "carbrake", "trailerbrake", "turn", "steady")
RUN_X = {"flip": g.LEFT_LANE_X}                   # world x of a run's start line (the rest start in our right lane, x = 0)


def _cache_path(run: str):
    import hashlib
    import os
    from pathlib import Path
    here = Path(__file__).resolve().parent
    key = hashlib.sha256((here / "sway_sim.py").read_bytes() + (here / "sway_geom.py").read_bytes()).hexdigest()[:16]
    root = Path(os.environ.get("SWAY_CACHE", Path.home() / ".cache" / "ep64-sway"))
    return root / f"{run}-{key}.npz"


@functools.lru_cache(maxsize=None)
def table(run: str) -> dict:
    """table_uncached(run), kept on disk between processes (the renderer's jobs and the tests read the same runs)."""
    path = _cache_path(run)
    if path.exists():
        with np.load(path) as z:
            T = {k: z[k] for k in z.files}
    else:
        T = table_uncached(run)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp.npz")
        np.savez(tmp, **{k: v for k, v in T.items() if k != "props"})
        tmp.replace(path)
    T["props"] = dict(g.trailer_mass_props(run_inputs(run)[0].box_y))
    return T


def _hold_lane(T: dict, box_y: float, speed: float) -> None:
    """The driver's part, idealised: a shove leaves the rig a few degrees off the lane's heading, and with the wheel held it would
    drift across the road; a driver steers that out over a few seconds. Here the slow part is taken out of the poses instead of
    steered: the car's heading and the sideways place of its centre of mass, each averaged over one cycle of the sway (centred:
    the swings average out exactly), are turned and moved back to the lane. The swings themselves, the hitch angle and every
    force, are the model's with the wheel held (a driver steering in the loop changes them: the guides' advice is not to)."""
    w = int(round(1.0 / (linear_sway(box_y, speed)["hz"] * SAVE)))

    def slow(v):
        return np.convolve(np.pad(v, (w // 2, w - 1 - w // 2), mode="edge"), np.ones(w) / w, mode="valid")
    p1 = T["p1"]
    xc, yc = T["X"] + CAR_C * np.cos(p1), T["Y"] + CAR_C * np.sin(p1)
    phi, drift = slow(p1), slow(yc)
    c, s = np.cos(phi), np.sin(phi)
    dx, dy = T["X"] - xc, T["Y"] - yc                       # the ball from the car's centre, turned back by phi about it
    T["X"] = xc + c * dx + s * dy
    T["Y"] = yc - s * dx + c * dy - drift
    T["p1"] = p1 - phi
    T["p2"] = T["p2"] - phi


def table_uncached(run: str) -> dict:
    """The run integrated once (RK4, DT), saved every SAVE seconds: t, the ball (X, Y), both headings and rates, both rolls, the
    hitch angle, the speed, the brakes, the side forces."""
    U, t_end = run_inputs(run)
    P = dict(g.trailer_mass_props(U.box_y))
    P["car_loads"] = _car_loads(max(0.0, P["tongue_N"]))
    s = np.array([0.0, 0.0, 0.0, 0.0, U.speed, 0.0, 0.0, 0.0])
    roll = {"car": 0.0, "car_w": 0.0, "trailer": 0.0, "trailer_w": 0.0, "m_trailer": P["m"]}
    out = {k: [] for k in ("t", "X", "Y", "p1", "p2", "w1", "w2", "roll1", "roll2", "speed", "f_car", "f_tr", "car_brake",
                           "trailer_brake", "Xd", "Yd", "slip_tr", "coupler")}
    n = int(round(t_end / DT))
    every = int(round(SAVE / DT))
    info = _side_force(s, 0.0, P, U, roll)
    for i in range(n + 1):
        t = i * DT
        if i % every == 0:
            out["t"].append(t)
            for k, v in zip(("X", "Y", "p1", "p2", "Xd", "Yd", "w1", "w2"), s):
                out[k].append(float(v))
            out["roll1"].append(roll["car"]); out["roll2"].append(roll["trailer"])
            u1 = np.array([math.cos(s[2]), math.sin(s[2])]); n1 = np.array([-math.sin(s[2]), math.cos(s[2])])
            out["speed"].append(float((s[4:6] + CAR_C * s[6] * n1) @ u1))
            out["f_car"].append(info["f_car"]); out["f_tr"].append(info["f_tr"]); out["slip_tr"].append(info["slip_tr"])
            out["coupler"].append(roll.get("coupler", 0.0))
            out["car_brake"].append(U.car_brake(t)); out["trailer_brake"].append(U.trailer_brake(t))
        if i == n:
            break
        k1 = _deriv(s, t, P, U, roll)
        k2 = _deriv(s + 0.5 * DT * k1, t + 0.5 * DT, P, U, roll)
        k3 = _deriv(s + 0.5 * DT * k2, t + 0.5 * DT, P, U, roll)
        k4 = _deriv(s + DT * k3, t + DT, P, U, roll)
        s = s + DT / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
        info = _side_force(s, t + DT, P, U, roll)
        _roll_step(roll, info, float(s[2] - s[3]), P["m"], DT)
    T = {k: np.asarray(v) for k, v in out.items()}
    if U.hold_lane:
        _hold_lane(T, U.box_y, U.speed)
    T["hitch"] = T["p1"] - T["p2"]
    # the distance each body's wheels have rolled (their spin): the car's centre of mass, the trailer's axle
    n1 = np.stack([-np.sin(T["p1"]), np.cos(T["p1"])], 1)
    n2 = np.stack([-np.sin(T["p2"]), np.cos(T["p2"])], 1)
    hd = np.stack([T["Xd"], T["Yd"]], 1)
    v1 = np.linalg.norm(hd + CAR_C * T["w1"][:, None] * n1, axis=1)
    v2 = np.linalg.norm(hd - g.AXLE_E * T["w2"][:, None] * n2, axis=1)
    T["dist1"] = np.concatenate([[0.0], np.cumsum(0.5 * (v1[1:] + v1[:-1]) * SAVE)])
    T["dist2"] = np.concatenate([[0.0], np.cumsum(0.5 * (v2[1:] + v2[:-1]) * SAVE)])
    T["props"] = P
    return T


def at(run: str, t: float) -> dict:
    """The run's state at t (linear between saved steps): world poses of the car (its origin: the centre of mass on the road) and
    the trailer (its frame: the ball), the hitch angle (deg), both rolls (deg), the speed and the brakes."""
    T = table(run)
    t = min(max(t, 0.0), float(T["t"][-1]))
    i = min(int(t / SAVE + 1e-9), len(T["t"]) - 2)
    f = (t - T["t"][i]) / SAVE
    v = {k: float(T[k][i] * (1 - f) + T[k][i + 1] * f) for k in ("X", "Y", "p1", "p2", "roll1", "roll2", "speed", "w1", "w2",
                                                                  "car_brake", "trailer_brake", "Xd", "Yd", "f_car", "f_tr", "slip_tr", "coupler", "dist1",
                                                                  "dist2")}
    x0 = RUN_X.get(run, 0.0)
    ball = (x0 - v["Y"], v["X"])                                    # world (x, y)
    cx = x0 - (v["Y"] + CAR_C * math.sin(v["p1"]))
    cy = v["X"] + CAR_C * math.cos(v["p1"])
    return {"t": t, "ball": ball, "car_xy": (cx, cy), "car_yaw": v["p1"], "trailer_yaw": v["p2"],
            "hitch_deg": math.degrees(v["p1"] - v["p2"]), "car_roll": v["roll1"], "trailer_roll": v["roll2"],
            "speed": v["speed"], "car_brake": v["car_brake"], "trailer_brake": v["trailer_brake"], "w2": v["w2"], "w1": v["w1"],
            "f_car": v["f_car"], "f_tr": v["f_tr"], "slip_tr": v["slip_tr"], "coupler": v["coupler"], "dist1": v["dist1"],
            "dist2": v["dist2"]}


def linear_sway(box_y: float, speed: float) -> dict:
    """The sway mode of steady straight running at a speed (m/s; no pads, no inputs), from the model's own equations linearised
    numerically: its frequency (Hz), and how big each swing is against the one before (a swing: half a cycle) and each cycle."""
    U = Inputs(box_y, speed=speed)
    P = dict(g.trailer_mass_props(box_y))
    P["car_loads"] = _car_loads(max(0.0, P["tongue_N"]))
    roll = {"car": 0.0, "car_w": 0.0, "trailer": 0.0, "trailer_w": 0.0}
    s0 = np.array([0.0, 0.0, 0.0, 0.0, speed, 0.0, 0.0, 0.0])
    J = np.zeros((8, 8))
    for i in range(8):
        e = np.zeros(8); e[i] = 1e-6
        J[:, i] = (_deriv(s0 + e, 0.0, P, U, roll) - _deriv(s0 - e, 0.0, P, U, roll)) / 2e-6
    osc = [z for z in np.linalg.eigvals(J) if abs(z.imag) > 0.5]
    z = max(osc, key=lambda z: z.real)
    half = math.pi / abs(z.imag)
    return {"hz": abs(z.imag) / (2 * math.pi), "per_swing": math.exp(z.real * half), "per_cycle": math.exp(z.real * 2 * half),
            "sigma": z.real}


def critical_speed(box_y: float) -> float:
    """The speed (m/s) above which the sway grows: the sway mode's damping crosses zero."""
    lo, hi = 10.0, 60.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if linear_sway(box_y, mid)["sigma"] > 0 else (mid, hi)
    return 0.5 * (lo + hi)


def swing_peaks(run: str, t0: float = 0.6, t1: float | None = None) -> list[tuple[float, float]]:
    """The hitch angle's turning points (t, degrees) between t0 and t1: the swings, one each way."""
    T = table(run)
    h = np.degrees(T["hitch"])
    t = T["t"]
    t1 = t[-1] if t1 is None else t1
    out = []
    for i in range(1, len(t) - 1):
        if t0 <= t[i] <= t1 and abs(h[i]) > 0.05 and ((h[i] > h[i - 1] and h[i] >= h[i + 1]) or (h[i] < h[i - 1] and h[i] <= h[i + 1])):
            out.append((float(t[i]), float(h[i])))
    return out


def growth_per_swing(run: str, t0: float = 0.6, t1: float | None = None) -> float:
    """The ratio of one swing's size to the one before (mean over the run's swings between t0 and t1)."""
    pk = swing_peaks(run, t0, t1)
    r = [abs(b[1]) / abs(a[1]) for a, b in zip(pk, pk[1:]) if abs(a[1]) > 0.2]
    return float(np.exp(np.mean(np.log(r)))) if r else float("nan")
