"""EP.68 numbers (no Blender): why a trailer that breaks loose brakes itself. Everything the film shows moving is worked out here.

Frames:
- road: x across (+x to the right of travel), y along it (+y the way the traffic goes), z up from the road; our right lane centred on
  x = 0, the left lane on x = -LANE (wheel_world's interstate).
- rig: EP.62's (wheel_geom): x across, y forward with the trailer's rear doors at y = 0, z up. The tractor's own frame has its steer
  axle on the road at its origin (it sits at rig y = TRACTOR_Y when coupled).
- car: the CC0 sedan's (its reference point on the road between the axles, nose +y; flap_geom's EYE is the driver's eye in it).

The breakaway (clock tau, s; 0 when the kingpin leaves the fifth wheel's jaws). The tractor is moving into the left lane when its
fifth wheel lets the trailer go: it carries on into that lane (lurching ahead, 30,000 lb lighter) while the trailer runs on in ours.
1. The trailer's nose, no longer held up, swings down about its tandem until the landing gear's feet (cranked up, 0.30 m clear)
   meet the road (TAU_LAND, 0.25 s): a small bounce, then steel feet scraping the asphalt at 50 mph: sparks.
2. The feet's drag slows the trailer (A_COAST) while the tractor pulls away: the coiled air lines between them stretch until they
   tear (TAU_TEAR): the red emergency line first, the blue service line a moment later.
3. With its emergency line open to the air the trailer's brakes come on by themselves (49 CFR 393.43(d); CDL 6.2.4): the tandem's
   wheels lock (TAU_LOCK) and slide, smoking, laying black marks; the trailer now slows at A_SKID.
4. Our car, following in the right lane, sees the sparks and eases off, then brakes hard once the trailer's wheels lock.

The brake (one wheel end, CDL 5.1.8 and 5.1.14): a spring brake (a service chamber with a spring chamber piggybacked behind it)
pushes its rod out against the slack adjuster, which turns the S-cam, which spreads the shoes against the drum. Air in the service
chamber pushes the rod (the foot brake); in the spring chamber, air holds the power spring compressed (brakes off); let the air out
and the spring pushes the same rod (brakes on).

Units: SI; psi, mph and inches only where the narration or the dash says them."""
from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.wheel_off import wheel_geom as g
from benchmarks.wheel_off import wheel_model as wm

G = 9.81
MPH = wm.MPH
PSI = 6894.757
INCH = 0.0254
LANE = 3.66

# ------------------------------------------------------------------------------------------------ the rig (EP.62's 53 ft van)
L = g.TRAILER_L                                  # 16.154
KINGPIN_Y = g.KINGPIN_Y                          # 15.240
TRACTOR_Y = g.TRACTOR_Y                          # 21.090: the tractor's origin (steer axle) in the rig's frame, coupled
LG_Y = L - 3.60                                  # 12.554: the landing gear's legs (rig.trailer)
FEET_Z = 0.30                                    # the sand shoes' soles (cranked up) above the road, coupled
FEET_X = (-0.85, 0.85)                           # their centres across
FEET_HALF = (0.13, 0.13)                         # half the shoe across and along
TANDEM_Y = 0.5 * (g.AX_TRAILER[0] + g.AX_TRAILER[1])   # 3.6725: the tandem's middle (the nose swings down about it)
AXLES = tuple(sorted(g.AX_TRAILER))              # (3.05, 4.295): trailer2 (rear), trailer1 (front)
R_LOADED = wm.R_LOADED                           # 0.481
HUB_X = g.HUB_X                                  # 0.965
OUTER_C = HUB_X + g.RIM_C_OUT                    # 1.145: the outer tyre's centre plane (|x|)
INNER_C = HUB_X + g.RIM_C_IN                     # 0.810: the inner tyre's
TYRE_HALF_W = 0.1475
PITCH_LAND = math.atan2(FEET_Z, LG_Y - TANDEM_Y)  # 1.935 deg: the nose down on its feet
EMPTY_KG = 6100.0                                # an empty 53 ft van (13,500 lb)
CG_Y = 8.0                                       # its centre of mass (rig y), about mid-length
FEET_SHARE = (CG_Y - TANDEM_Y) / (LG_Y - TANDEM_Y)   # 0.487: the weight on the feet once the nose is down
MU_STEEL = 0.40                                  # steel shoes sliding on asphalt
MU_SKID = 0.70                                   # locked truck tyres sliding on dry asphalt (a common 0.65-0.75)
A_COAST = MU_STEEL * FEET_SHARE * G              # 1.91 m/s2: the feet's drag alone
A_SKID = (MU_STEEL * FEET_SHARE + MU_SKID * (1 - FEET_SHARE)) * G    # 5.43 m/s2: feet and locked tandem
A_SKID_UP = MU_SKID * (1 - FEET_SHARE) * G       # 3.52 m/s2: the locked tandem while the nose still rides the tractor's deck
I_PIVOT = EMPTY_KG * (L ** 2 / 12 + (CG_Y - TANDEM_Y) ** 2)          # about the tandem (a uniform box)
ALPHA_DROP = EMPTY_KG * G * (CG_Y - TANDEM_Y) / I_PIVOT              # 1.05 rad/s2: the nose's swing down, free
NOSE_LIFT = math.atan2(0.12, L - TANDEM_Y)       # 0.0096 rad: the nose rides up 12 cm on the fifth wheel's plate as the tractor slides
                                                 # out from under it (the front sill and the side rails hang 10 cm under the coupler
                                                 # plate: level, they ran through the fifth wheel; the second preview's check)
LIFT_T = 0.28                                    # s: the ride up (done before the fifth wheel reaches the side rail, about 0.3 s)
TAU_SWING = math.sqrt(2 * (PITCH_LAND + NOSE_LIFT) / ALPHA_DROP)      # 0.29 s: the nose's free swing down onto its feet
TRAILER_HALF = 1.30                              # m: the trailer's half width (its rails)
NOSE_GAP = 0.05                                  # m: the tractor's right side this far outside the trailer's left before the nose can
                                                 # drop: until then it rides the tractor's deck. Dropped at once (the first preview,
                                                 # 2026-12-18), it sank 0.4 m into the tractor's frame and drive tyres at the tear (J1)
TRACTOR_REAR_Y = 13.74                           # the tractor's rear (its flap bar) in the rig's frame, coupled
BOUNCE = 0.0045                                  # rad: the nose's hop off its feet (about 4 cm at the kingpin)

V0_MPH = 55.0
V0 = V0_MPH * MPH                                # 24.59 m/s: the rig (and the car behind it)
A_LURCH = 1.6                                    # m/s2: the bobtail tractor, suddenly light, lurching ahead (same throttle)
LANE_CHANGE = (-0.6, 2.6)                        # s: the tractor's swerve left (begun before the kingpin let go)
TRACTOR_END_X = -6.0                             # m: where it ends: the left shoulder (open road shows between it and the trailer)
TRACTOR_BRAKE = (2.2, 2.4)                       # s, m/s2: its driver brakes once he feels the trailer gone
HOSE_SLACK = 2.55                                # m: the coiled lines' stretch left once the gap starts opening (coils: 12 ft)
TEAR_LAG = 0.09                                  # s: the blue line goes this long after the red
LOCK_LAG = 0.22                                  # s: from the red line torn to the tandem's wheels locked (the relay emergency valve)

# ------------------------------------------------------------------------------------------------ our car (flap_geom's CC0 sedan)
EYE = (-0.36, 0.06, 1.10)                        # the driver's eye (car frame)
CAR_X = -LANE - 0.35                             # our car's line: just left of the left lane's middle (it was about to pass the
                                                 # truck: it sees the trailer's left side, its nose on the road, and the tractor
                                                 # swerving off to the left shoulder, open road between them)
CAR_NOSE = 1.926                                 # its nose ahead of its reference point
CAR_TYRE_R = 0.281
REACT = (0.65, 2.0)                              # s: it eases off at the sparks; brakes hard once the wheels lock (+ about 0.55 s)
CAR_DECEL = (2.6, 8.2)                           # m/s2: easing off (lift, a touch of brake), then hard (ABS)
PITCH_PER_G = math.radians(1.25)                 # the body's dive under braking, per g
EYE_TO_DOORS_AT_PEAK = 24.0                      # m: where the opening wants it (the trailer and the tractor both big enough)
YAW_SLIDE = math.radians(4.0)                    # the slide's turn, nose left (one shoe digs in harder): the nose into our lane


def _smooth(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _smoother(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


def _tau_drop() -> float:
    """When the trailer's nose leaves the tractor's deck: every point of the tractor's right side from its rear (its flap bar) up to
    the trailer's front wall is NOSE_GAP outside the trailer's left side. The tractor's heading counts (its rear swings right as it
    swerves left: the second preview found its right fender under the trailer's rails at the drop), and so does the trailer's own
    early drift and yaw. Before the lock and the landing the trailer rolls on at V0 and the tractor lurches at A_LURCH."""
    x_side = 1.32                                               # the tractor's fenders, flap bar and drive tyres (half width)
    ys = np.linspace(TRACTOR_REAR_Y, L + 0.05, 12) - TRACTOR_Y   # its right side, in its own frame, along the trailer's nose
    t = 0.0
    while t < 3.0:
        e = 0.01
        def tx(q):
            return TRACTOR_END_X * _smoother((q - LANE_CHANGE[0]) / (LANE_CHANGE[1] - LANE_CHANGE[0]))
        ps = math.atan2(-(tx(t + e) - tx(t - e)), 2 * e * (V0 + A_LURCH * max(t, 0.0)))   # the tractor's heading (+ left)
        gy = 0.5 * A_LURCH * max(t, 0.0) ** 2                                       # its way ahead of the trailer
        xt = -0.22 * _smooth((t - 0.3) / 1.5)                                       # the trailer's drift
        yt = math.radians(0.7) * _smooth(t / 0.9)                                   # and its yaw (nose left)
        px = tx(t) + x_side * math.cos(ps) - ys * math.sin(ps)                      # (road, the trailer's doors at y 0)
        py = TRACTOR_Y + gy + x_side * math.sin(ps) + ys * math.cos(ps)
        qx = math.cos(yt) * (px - xt) + math.sin(yt) * py                           # into the trailer's frame
        if np.all(qx <= -(TRAILER_HALF + NOSE_GAP)):
            return round(t, 4)
        t += 0.001
    raise ValueError("the tractor never clears the trailer")


TAU_DROP = _tau_drop()                           # about 0.93 s: the nose starts its swing
TAU_LAND = TAU_DROP + TAU_SWING                  # about 1.18 s: on its feet, the sparks begin


# ------------------------------------------------------------------------------------------------ the breakaway, integrated

DT = 1.0 / 960.0
T_MIN, T_MAX = -3.0, 9.0


@functools.lru_cache(maxsize=None)
def _run() -> dict:
    """The whole breakaway on a fine grid: the trailer's speed and travel, the tractor's, the hoses' stretch and the car's."""
    n = int(round((T_MAX - T_MIN) / DT)) + 1
    t = T_MIN + DT * np.arange(n)
    # the trailer: coasting on its feet from TAU_LAND, skidding from TAU_LOCK (found below from the tear)
    # first pass without the lock to find the tear
    def trailer_v(tau_lock):
        a = np.where(t < tau_lock, np.where(t < TAU_LAND, 0.0, A_COAST),
                     np.where(t < TAU_LAND, A_SKID_UP, A_SKID))      # (locked before the nose is down: the tandem alone skids)
        v = V0 - np.concatenate([[0.0], np.cumsum(0.5 * (a[1:] + a[:-1]) * DT)])
        return np.maximum(v, 0.0)

    def tractor_v():
        a = np.where(t < 0.0, 0.0, A_LURCH)
        a = np.where(t >= TRACTOR_BRAKE[0], -TRACTOR_BRAKE[1], a)
        v = V0 + np.concatenate([[0.0], np.cumsum(0.5 * (a[1:] + a[:-1]) * DT)])
        return np.maximum(v, 0.0)

    def travel(v):
        s = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] + v[:-1]) * DT)])
        return s - np.interp(0.0, t, s)                  # 0 at tau 0

    vt0 = trailer_v(1e9)
    vc = tractor_v()
    sc, st0 = travel(vc), travel(vt0)
    gap0 = sc - st0                                      # the kingpin's way out of the jaws (along the road)
    xs = np.array([tractor_x(q) for q in t])
    hose0 = np.hypot(gap0, xs)                           # (roughly: the coils' run grows with the tractor's way ahead and across)
    i_tear = int(np.argmax((t > 0) & (hose0 > HOSE_SLACK)))
    tau_tear = float(t[i_tear])
    tau_lock = tau_tear + LOCK_LAG
    vt = trailer_v(tau_lock)
    st = travel(vt)
    # the car: its speed and travel
    a_car = np.where(t < REACT[0], 0.0, np.where(t < tau_lock + 0.55, CAR_DECEL[0], CAR_DECEL[1]))
    # (a 0.15 s lag on the braking: the brakes and the body take a moment)
    a_lag = np.copy(a_car)
    for i in range(1, n):
        a_lag[i] = a_lag[i - 1] + (a_car[i] - a_lag[i - 1]) * min(1.0, DT / 0.15)
    vcar = np.maximum(V0 - np.concatenate([[0.0], np.cumsum(0.5 * (a_lag[1:] + a_lag[:-1]) * DT)]), 0.0)
    scar = travel(vcar)
    return {"t": t, "vt": vt, "st": st, "vc": vc, "sc": sc, "vcar": vcar, "scar": scar, "acar": a_lag, "tau_tear": tau_tear,
            "tau_lock": tau_lock}


def _at(key: str, tau: float) -> float:
    r = _run()
    return float(np.interp(tau, r["t"], r[key]))


@functools.lru_cache(maxsize=None)
def tau_tear() -> float:
    return _run()["tau_tear"]


@functools.lru_cache(maxsize=None)
def tau_lock() -> float:
    return _run()["tau_lock"]


@functools.lru_cache(maxsize=None)
def tau_peak() -> float:
    """Frame 1's clock: the wheels locked and smoking for a good half second, the sparks pouring, the tractor clear in the left lane."""
    return round(tau_lock() + 0.95, 4)


# --- the trailer

def trailer_y(tau: float) -> float:
    """The rear doors' road y (0 at tau 0)."""
    return _at("st", tau)


def trailer_v(tau: float) -> float:
    return _at("vt", tau)


def trailer_pitch(tau: float) -> float:
    """Nose down (rad, positive): the ride up on the fifth wheel's plate while the tractor slides out, the free swing about the tandem
    once it is clear, the landing on the feet, a hop, then the scrape's chatter."""
    if tau <= 0.0:
        return 0.0
    if tau <= TAU_DROP:
        return -NOSE_LIFT * _smooth(tau / LIFT_T)
    if tau < TAU_LAND:
        return -NOSE_LIFT + 0.5 * ALPHA_DROP * (tau - TAU_DROP) ** 2
    d = tau - TAU_LAND
    hop = BOUNCE * math.exp(-d / 0.10) * abs(math.sin(math.pi * d / 0.17))
    chatter = 0.00045 * math.sin(2 * math.pi * 13.0 * d) * min(1.0, d / 0.1) * min(1.0, trailer_v(tau) / 8.0)
    return PITCH_LAND - hop + chatter


def trailer_yaw(tau: float) -> float:
    """Rad, + nose to the left: the hoses' yank as the tractor pulls across, then the slide's slow turn."""
    if tau <= 0.0:
        return 0.0
    return math.radians(0.7) * _smooth(tau / 0.9) + YAW_SLIDE * _smooth((tau - TAU_LAND) / 2.4)


def trailer_x(tau: float) -> float:
    return -0.22 * _smooth((tau - 0.3) / 1.5) - 0.30 * _smooth((tau - tau_lock()) / 3.0)


def trailer_pose(tau: float) -> dict:
    """The trailer's root in the road's frame: its rear doors' (x, y), its yaw (+ left), its pitch (nose down) about the tandem."""
    return {"x": trailer_x(tau), "y": trailer_y(tau), "yaw": trailer_yaw(tau), "pitch": trailer_pitch(tau), "v": trailer_v(tau)}


def trailer_matrix(tau: float) -> np.ndarray:
    """4x4: the trailer's root (rig frame) to the road. The nose swings down about the tandem's middle at axle height."""
    p = trailer_pose(tau)
    piv = np.array([0.0, TANDEM_Y, R_LOADED])
    th = p["pitch"]
    Rx = np.array([[1, 0, 0], [0, math.cos(th), math.sin(th)], [0, -math.sin(th), math.cos(th)]])   # nose (+y) down
    ps = p["yaw"]
    Rz = np.array([[math.cos(ps), -math.sin(ps), 0], [math.sin(ps), math.cos(ps), 0], [0, 0, 1]])
    R = Rz @ Rx
    # the pivot stays where it was (it is carried along the road)
    t_ = np.array([p["x"], p["y"], 0.0]) + Rz @ piv - R @ piv
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, t_
    return M


def trailer_point(tau: float, p_rig) -> np.ndarray:
    M = trailer_matrix(tau)
    return M[:3, :3] @ np.asarray(p_rig, float) + M[:3, 3]


# --- the tractor

def tractor_x(tau: float) -> float:
    a, b = LANE_CHANGE
    return TRACTOR_END_X * _smoother((tau - a) / (b - a))


def tractor_y(tau: float) -> float:
    """The tractor's origin's road y: coupled (TRACTOR_Y ahead of the doors) until 0, then its own way."""
    return TRACTOR_Y + _at("sc", tau)


def tractor_yaw(tau: float) -> float:
    """Its heading (+ left) from its path: d x / d y."""
    e = 0.02
    dx = tractor_x(tau + e) - tractor_x(tau - e)
    dy = tractor_y(tau + e) - tractor_y(tau - e)
    return math.atan2(-dx, max(dy, 1e-6))


def tractor_matrix(tau: float) -> np.ndarray:
    """4x4: the tractor's own frame to the road (before 0 it rides with the trailer's, as coupled)."""
    if tau < 0.0:
        M = np.eye(4)
        M[:3, 3] = (tractor_x(tau), tractor_y(tau), 0.0)
        ps = tractor_yaw(tau)
    else:
        M = np.eye(4)
        M[:3, 3] = (tractor_x(tau), tractor_y(tau), 0.0)
        ps = tractor_yaw(tau)
    M[:3, :3] = np.array([[math.cos(ps), -math.sin(ps), 0], [math.sin(ps), math.cos(ps), 0], [0, 0, 1]])
    return M


def gap(tau: float) -> float:
    """How far the tractor has gone ahead of where it was coupled (along the road)."""
    return tractor_y(tau) - (trailer_y(tau) + TRACTOR_Y)


# --- the car

def car_y(tau: float) -> float:
    """The car's reference point's road y."""
    return _at("scar", tau) - car_gap()


@functools.lru_cache(maxsize=None)
def car_gap() -> float:
    """Its reference point behind the trailer's doors at tau 0, chosen so the eye is EYE_TO_DOORS_AT_PEAK behind them at the peak."""
    tp = tau_peak()
    return _at("scar", tp) - trailer_y(tp) + EYE_TO_DOORS_AT_PEAK + EYE[1]


def car_pitch(tau: float) -> float:
    """Its nose down (rad) as it brakes (the body's dive)."""
    return PITCH_PER_G * _at("acar", tau) / G


def car_v(tau: float) -> float:
    return _at("vcar", tau)


def car_matrix(tau: float) -> np.ndarray:
    th = car_pitch(tau)
    M = np.eye(4)
    M[:3, :3] = np.array([[1, 0, 0], [0, math.cos(th), math.sin(th)], [0, -math.sin(th), math.cos(th)]])
    piv = np.array([0.0, 0.0, 0.55])                      # it dives about a point near the middle, at the body's height
    M[:3, 3] = np.array([CAR_X, car_y(tau), 0.0]) + piv - M[:3, :3] @ piv
    return M


def eye_road(tau: float) -> np.ndarray:
    M = car_matrix(tau)
    return M[:3, :3] @ np.array(EYE) + M[:3, 3]


# --- the wheels

def trailer_roll(tau: float) -> float:
    """How far the trailer's wheels have turned (rad): rolling at the trailer's speed until they lock."""
    tl = tau_lock()
    return (trailer_y(min(tau, tl)) - trailer_y(-3.0)) / R_LOADED


def tractor_roll(tau: float) -> float:
    return (tractor_y(tau) - tractor_y(-3.0)) / R_LOADED


def car_roll(tau: float) -> float:
    return (car_y(tau) - car_y(-3.0)) / CAR_TYRE_R


def locked(tau: float) -> bool:
    return tau >= tau_lock() and trailer_v(tau) > 0.05


# ------------------------------------------------------------------------------------------------ the air lines between them

GLAD_TRAILER = {"red": (-0.78, L + 0.045, 1.42), "blue": (-0.56, L + 0.045, 1.42)}     # the gladhands on the front wall (rig)
LINE_TRACTOR = {"red": (-0.36, -4.47, 1.34), "blue": (-0.20, -4.47, 1.34)}            # where the coils leave the tractor (its frame)
COIL_R = 0.032                                   # the coil's radius (the cord wound on itself)
CORD_R = 0.0075                                  # the cord (3/8 in line in its jacket)


def hose_ends(tau: float, which: str) -> tuple[np.ndarray, np.ndarray]:
    """The line's two ends (road): at the trailer's gladhand and at the tractor."""
    a = trailer_point(tau, GLAD_TRAILER[which])
    Mt = tractor_matrix(tau)
    b = Mt[:3, :3] @ np.array(LINE_TRACTOR[which]) + Mt[:3, 3]
    return a, b


def torn_at(which: str) -> float:
    return tau_tear() + (TEAR_LAG if which == "blue" else 0.0)


def hose_state(tau: float, which: str) -> dict:
    """The line's state: "hang" (slack, coils sagging between them), "taut" (stretched), "torn" (s after it tore)."""
    a, b = hose_ends(tau, which)
    span = float(np.linalg.norm(b - a))
    tt = torn_at(which)
    if tau >= tt:
        return {"state": "torn", "dt": tau - tt, "span": span, "a": a, "b": b}
    rest = float(np.linalg.norm(np.array(LINE_TRACTOR[which]) + np.array([0, TRACTOR_Y, 0]) - np.array(GLAD_TRAILER[which])))
    k = min(1.0, max(0.0, (span - rest) / max(HOSE_SLACK + rest - rest, 1e-6)))
    return {"state": "taut" if k > 0.85 else "hang", "stretch": k, "span": span, "a": a, "b": b}


# ------------------------------------------------------------------------------------------------ the brake (one wheel end)
# The hero wheel end: the trailer's rear axle, left (wheel_set's "trailer2L": its frame's u outboard = rig -x). Rig frame values.

HERO_AXLE_Y = AXLES[0]                           # 3.05
SIDE = -1                                        # the left side
CAM_C = (0.115, -0.068)                          # the S-cam's axis from the axle's (along y, along z): ahead and below
CAM_AXIS_R = math.hypot(*CAM_C)                  # 0.134
SLACK_ARM = 5.5 * INCH                           # 0.1397: the slack adjuster's arm (cam centre to the clevis pin)
CHAMBER_X = 0.315                                # |x| of the chamber's axis and the slack adjuster's arm (inboard of the beam)
CAM_X = (CHAMBER_X - 0.035, 0.8095)             # |x| along the camshaft: its splined end in the slack adjuster, the S-head
SPIDER_X = 0.646                                 # |x| of the spider's plate (on the axle's brake flange, the dust shield between)
SHOE_X = (0.704, 0.881)                          # |x| of the shoes' tables (7 in wide, inside the drum's braking surface)
DRUM_R = g.DRUM_R_IN                             # 0.2095
LINING_T = 0.0195                                # 3/4 in lining
TABLE_T = 0.006
WEB_T = 0.012
CLEARANCE = 0.0008                               # lining to drum, off
CONTACT_FRAC = 0.42                              # the share of the working stroke that takes up the clearance (the free stroke)
STROKE_MAX = 2.5 * INCH                          # 0.0635: the chamber's stroke
STROKE_WORK = 1.75 * INCH                        # 0.0445: a properly adjusted brake's applied stroke at 90-100 psi
ROD_ANGLE = 0.0                                  # the pushrod runs along -y (rearward), level
CLEVIS_REST = 0.10                               # rad: the slack arm leans this far forward of square to the rod at rest

# The chamber's own frame: w along its axis from its mounting face (w = 0) back into the cans (the rod comes out at w < 0 toward the
# slack adjuster); r out from the axis. Type 30/30 (about 9 in across, 14 in long).
CH_R = 0.112                                     # the cans' radius
CH_FACE_R = 0.086                                # the non-pressure housing's face
SERVICE_W = (0.0, 0.074, 0.112)                  # non-pressure housing | diaphragm's clamp ring | pressure housing's back (flange case)
SPRING_W = (0.120, 0.338)                        # the spring chamber (head): from its clamp to its back
SPRING_PISTON_W = (0.1295, 0.1925)               # the spring's piston: brakes on (spring out) | brakes off (air holds it back)
DIAPH_REST_W = 0.071                             # the service diaphragm at rest (against the flange case side)
DIAPH_T = 0.002                                  # the diaphragm's half thickness
ADAPTER_L = SPRING_PISTON_W[0] - (DIAPH_REST_W + DIAPH_T - 1.10 * STROKE_WORK)   # the spring piston's push rod: its tip meets
                                                 # the diaphragm's back once the piston has come 14 mm (0.1055)
SPRING_COILS = 4.25
SPRING_WIRE = 0.0118
SPRING_COIL_R = 0.082                            # the power spring's coil radius (to the wire's centre)


def chamber_origin_rig() -> np.ndarray:
    """The hero chamber's mounting face centre (rig): ahead of the axle, level with the clevis."""
    clevis = clevis_rig(0.0)
    return np.array([SIDE * CHAMBER_X, HERO_AXLE_Y + 0.215, clevis[2]])


def cam_axis_rig() -> np.ndarray:
    return np.array([0.0, HERO_AXLE_Y + CAM_C[0], R_LOADED + CAM_C[1]])


def slack_angle(stroke: float) -> float:
    """The slack arm's angle (rad, from straight up, + toward the rear) for a pushrod stroke out of the chamber."""
    return -CLEVIS_REST + stroke / SLACK_ARM


def clevis_rig(stroke: float) -> np.ndarray:
    a = slack_angle(stroke)
    c = cam_axis_rig()
    return np.array([SIDE * CHAMBER_X, c[1] - SLACK_ARM * math.sin(a), c[2] + SLACK_ARM * math.cos(a)])


def brake_state(service: float, spring_air: float, *, adjust: float = 1.0) -> dict:
    """The brake's pose from the air in its chambers (each 0..1 of full pressure):
    service: the service chamber's air (the foot brake); spring_air: the spring chamber's (1 holds the spring back: brakes off).
    The rod's stroke is the larger of the two pushes; the shoes touch the drum once it passes the clearance's share."""
    s_service = STROKE_WORK * min(1.0, max(0.0, service)) ** 0.7
    spring_out = 1.0 - min(1.0, max(0.0, spring_air))
    piston = SPRING_PISTON_W[1] - (SPRING_PISTON_W[1] - SPRING_PISTON_W[0]) * _smooth(spring_out)
    s_spring = max(0.0, DIAPH_REST_W + DIAPH_T - (piston - ADAPTER_L))   # the piston's rod pushes the diaphragm once it meets it
    stroke = max(s_service, s_spring) * adjust
    contact = CONTACT_FRAC * STROKE_WORK                     # the stroke that takes up the clearance
    press = max(0.0, (stroke - contact) / (STROKE_WORK - contact))
    gap = CLEARANCE * (1.0 - min(1.0, stroke / contact)) ** 2  # the shoes ease onto the drum (brake_parts' S-cam lifts them so)
    return {"stroke": stroke, "slack": slack_angle(stroke), "cam": stroke / SLACK_ARM, "shoe_gap": gap,
            "press": min(1.0, press), "diaphragm": DIAPH_REST_W - s_service, "piston": piston, "service_air": service,
            "spring_air": spring_air, "spring_len": SPRING_W[1] - 0.008 - piston}


# ------------------------------------------------------------------------------------------------ the dash's air gauge

GAUGE_MAX = 150.0                                # psi
GAUGE_SWEEP = math.radians(270.0)                # the needle's sweep from 0 to 150
GOVERNOR = (100.0, 125.0)                        # cut-in, cut-out (CDL 5.1.2)
LOW_AIR = 55.0                                   # the warning (CDL 5.1.11): on before the tanks fall below 55 psi
WARN_ON = 60.0                                   # where our gauge's light comes on (it must be on before 55)


def needle_angle(psi: float) -> float:
    """Clockwise from the zero mark (rad)."""
    return GAUGE_SWEEP * min(1.0, max(0.0, psi / GAUGE_MAX))


def pump_up(t: float, t0: float = 0.0, p0: float = 92.0) -> float:
    """The compressor filling the tanks to the governor's cut-out (psi), then holding."""
    return min(GOVERNOR[1], p0 + (GOVERNOR[1] - p0) * _smooth((t - t0) / 2.2))


def leak_down(t: float, t0: float = 0.0, p0: float = 120.0, rate: float = 38.0) -> float:
    """A torn line: the pressure falling (psi), fast at first."""
    if t <= t0:
        return p0
    return max(0.0, p0 * math.exp(-(t - t0) * rate / p0))


# ------------------------------------------------------------------------------------------------ checks (no Blender)

def summary() -> dict:
    tp = tau_peak()
    e = eye_road(tp)
    ty = trailer_y(tp)
    tr0 = trailer_y(0.0)
    stop = next((q for q in np.arange(0.0, T_MAX, 0.01) if trailer_v(q) <= 0.0), None)
    rel = clevis_rig(0.0) - cam_axis_rig()
    return {"tau_land": round(TAU_LAND, 3), "tau_tear": round(tau_tear(), 3), "tau_lock": round(tau_lock(), 3), "tau_peak": tp,
            "a_coast": round(A_COAST, 2), "a_skid": round(A_SKID, 2), "pitch_land_deg": round(math.degrees(PITCH_LAND), 3),
            "trailer_v_at_lock_mph": round(trailer_v(tau_lock()) / MPH, 1), "trailer_stops_at": None if stop is None else round(float(stop), 2),
            "gap_at_peak_m": round(gap(tp), 2), "tractor_x_at_peak": round(tractor_x(tp), 2),
            "eye_to_doors_at_peak": round(float(ty - e[1]), 2), "car_gap_m": round(car_gap(), 2),
            "following_s": round((car_gap() - CAR_NOSE) / V0, 2), "car_v_at_peak_mph": round(car_v(tp) / MPH, 1),
            "min_eye_to_doors": round(min(float(trailer_y(q) - eye_road(q)[1]) for q in np.arange(0.0, 7.0, 0.02)), 2),
            "slack_arm_len": round(float(np.hypot(rel[1], rel[2])), 4), "slack_rest_deg": round(math.degrees(slack_angle(0.0)), 2),
            "cam_turn_deg_full": round(math.degrees(STROKE_WORK / SLACK_ARM), 1), "trailer_travel_to_stop": round(float(trailer_y(8.0) - tr0), 1)}


if __name__ == "__main__":
    import json
    print(json.dumps(summary(), indent=1))
