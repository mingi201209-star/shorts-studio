"""EP.62 wheel-off, on one clock: tau (seconds) is 0 when the dual pair clears the studs of the trailer's rear left wheel end.

Phases (the rig at 60 mph all along; the rig's frame is inertial, so everything here is in it and the renderer adds y = V * tau):
- tau <= T_TIGHT: all ten nuts tight.
- T_TIGHT .. T_SLIDE: the loosening, time-lapsed (hundreds of miles in three seconds of this clock): six nuts work loose and spin
  off the studs one by one (24 turns each at 1.5 mm a turn) and fly off; the other four back off part way.
- T_SLIDE .. 0: the four loose studs snap one after another (their outer ends ride out in the wheel with their nuts), the pair rides
  out to the loose nuts, and once the last stud lets go it is thrown off the studs and wobbles.
- tau >= 0: the pair's two wheels in flight (wheel_model.flight: the outer one hops, the inner one rolls), the bare hub sags a
  little on its axle.

A shed nut or stud end: released with the wheel's surface speed at the bolt circle plus a push outward, then ballistic, bouncing on
the road (which slides back at V under the rig's frame) and dragged back by it. Integrated once (1 ms steps) and looked up."""
from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.wheel_off import wheel_geom as g
from benchmarks.wheel_off import wheel_model as wm

V = wm.V
G = wm.G
SUBJECT = "trailer2L"                              # the rear axle's left wheel end
SUBJECT_C = (-g.HUB_X, g.AX_TRAILER[0], wm.R_LOADED)
SIDE = -1
GONE = (0, 2, 3, 5, 7, 8)                          # the nuts that spin off in the loosening
SNAP = (1, 4, 6, 9)                                # the studs that snap as the pair goes
T_TIGHT = -3.0
T_GONE = (-2.55, -2.20, -1.85, -1.50, -1.15, -0.80)   # when each of GONE leaves its stud's tip
TURNS_OFF = 1.4                                    # seconds of this clock a nut takes to spin from seated to the tip
T_SNAP = (-0.15, -0.115, -0.08, -0.05)
T_SLIDE = -0.12
T_FREE = T_SNAP[-1]                                # the last stud lets go
SLIDE = 0.072                                      # m: seated to clear of the studs' tips
LOOSE = 0.006                                      # m: how far the four last nuts have backed off before their studs snap
PITCH = 0.0015
NUT_TRAVEL = g.STUD_TIP - (2 * wm.DISC + 0.0005)   # from seated to off the tip
FRACTURE_U = 0.004                                 # where a snapped stud breaks (just past the drum's face)
TAU_MAX = 4.0


def roll(tau: float) -> float:
    """The rig's wheels' turn (rad) about their own outward axis, as a left-side wheel end's local spin (the right side's is the
    opposite sign): rolling forward at V."""
    return V * tau / wm.R_LOADED


def _smooth(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def nut_backoff(k: int, tau: float) -> float:
    """How far nut k has backed off its seat (m) along its stud; None-like large values mean it has left the stud (see shed)."""
    if k in GONE:
        t_off = T_GONE[GONE.index(k)]
        t0 = t_off - TURNS_OFF
        return NUT_TRAVEL * _smooth((tau - t0) / TURNS_OFF) if tau < t_off else math.inf
    # the four that stay until the snap: loose by LOOSE late in the loosening
    return LOOSE * _smooth((tau - (T_TIGHT + 1.2)) / 1.4)


def nut_turn(k: int, tau: float) -> float:
    """Nut k's own turn (rad, counter-clockwise seen from outside = unscrewing) for its back-off."""
    b = nut_backoff(k, tau)
    return 0.0 if not math.isfinite(b) else 2 * math.pi * b / PITCH


def pair_offset(tau: float) -> dict:
    """While the pair is still on the studs: its slide outward along the axle (m) and its wobble (rad about the wheel end's
    vertical axis), both in the wheel end's local frame."""
    if tau < T_SLIDE:
        play = 0.0035 * _smooth((tau - (T_TIGHT + 1.0)) / 1.6)       # the loose nuts let it rock a little
        return {"slide": 0.0, "wobble": play * math.sin(roll(tau))}
    # until the last stud snaps it can only ride out to the backed-off nuts (it slid through them when it went the whole way from
    # T_SLIDE); then nothing holds it and it is thrown off, gathering speed (2.7 m/s by tau 0, between the two wheels' throws)
    ride = (LOOSE - 0.0015) * _smooth((tau - T_SLIDE) / (T_FREE - T_SLIDE))
    if tau < T_FREE:
        return {"slide": ride, "wobble": 0.0035 * math.sin(roll(tau))}
    u = (tau - T_FREE) / (0.0 - T_FREE)
    return {"slide": ride + (SLIDE - ride) * u * u, "wobble": (0.0035 + 0.05 * u * u) * math.sin(roll(tau))}


def snapped(k: int, tau: float) -> bool:
    return k in SNAP and tau >= T_SNAP[SNAP.index(k)]


def droop(tau: float) -> float:
    return -wm.AXLE_DROOP * _smooth(tau / 0.35) if tau > 0 else 0.0


# ---------------------------------------------------------------- the shed pieces

# the outer wheel's cup round the nuts, seated: its inside radius r at u (m out from the hub's flange face), from the disc's flat pad
# up its cone to the lip in the rim's well (wheel_geom.disc_profile's front face), then the rim's inside out to the outer flange
# (rim_profile less its 5 mm of steel). A shed nut bounces off it and leaves the cup outward: it cannot pass through the disc or rim
# (with one radius for the whole cup, a nut flung off its stud's tip went through the cone).
CUP_PROFILE = ((g.U_FACE, 0.174), (wm.DISC + 0.0155, 0.1855), (wm.DISC + 0.100, 0.2305), (wm.DISC + 0.128, 0.2305),
               (g.RIM_C_OUT - 0.030, g.R_BEAD - 0.051), (g.RIM_C_OUT + 0.050, g.R_BEAD - 0.015),
               (g.RIM_C_OUT + g.RIM_HALF - 0.028, g.R_BEAD - 0.005), (g.RIM_C_OUT + g.RIM_HALF, g.R_BEAD - 0.001))
PIECE_R = {"nut": 0.029, "end": 0.02}  # a piece's reach from where it is placed, any way it tumbles (the nut's washer and hex run
                                       # from 12.8 mm behind that point to 16.9 mm in front, 22.5 mm round), and 1 mm to spare
CUP_U = g.RIM_C_OUT + g.RIM_HALF + 0.012 + PIECE_R["nut"]     # past the outer flange: out of the cup
CUP_E = 0.3                           # restitution off the steel


def _cup(u: float, reach: float) -> tuple[float, float]:
    """The largest radius a piece's centre can have at u without its body (reach) touching the cup, and the wall's slope dr/du
    there. The cup only widens outward, so the narrowest place under the body is at its inner end."""
    us = [q[0] for q in CUP_PROFILE]
    rs = [q[1] for q in CUP_PROFILE]
    ui = u - reach
    r_in = float(np.interp(ui, us, rs))
    i = int(np.clip(np.searchsorted(us, ui) - 1, 0, len(us) - 2))
    slope = (rs[i + 1] - rs[i]) / (us[i + 1] - us[i]) if us[0] <= ui <= us[-1] else 0.0
    return r_in - reach - 0.001, slope


def _release_state(k: int, t_rel: float, kind: str) -> tuple[np.ndarray, np.ndarray, float]:
    """Where piece k (a nut or a stud end) leaves the wheel and how fast, in the rig's frame; its spin rate."""
    a = g.STUD_ANGLES[k] + roll(t_rel)                  # the stud's angle in the wheel's plane (local y, z), turned with the wheel
    u = g.STUD_TIP + 0.004 if kind == "nut" else FRACTURE_U + 0.03
    # local (u, y, z) -> rig frame for the left side (local x is the rig's -x; the end's local y is the rig's -y: Rz(pi))
    ly, lz = g.BC_R * math.cos(a), g.BC_R * math.sin(a)
    p = np.array([SUBJECT_C[0] - u, SUBJECT_C[1] - ly, SUBJECT_C[2] + lz])
    om = V / wm.R_LOADED
    # the wheel turns so its top moves forward (+y): the velocity of a point at (y, z) from the centre is om * (z, -y) in (y, z)
    vy, vz = om * (p[2] - SUBJECT_C[2]), -om * (p[1] - SUBJECT_C[1])
    rng = np.random.default_rng(1000 + k * 7 + (0 if kind == "nut" else 3))
    v = np.array([-(1.2 + 1.5 * rng.random()), vy * 0.85, vz * 0.85 + 0.8])
    return p, v, (14.0 + 8.0 * rng.random()) * (1 if k % 2 else -1)


@functools.lru_cache(maxsize=None)
def _piece_path(k: int, kind: str) -> tuple:
    """(times, positions, tumble angles) of a shed piece from its release to TAU_MAX."""
    t_rel = T_GONE[GONE.index(k)] if kind == "nut" else T_SNAP[SNAP.index(k)]
    p, v, spin = _release_state(k, t_rel, kind)
    dt = 0.001
    ts, ps, angs = [t_rel], [p.copy()], [0.0]
    ang, t = 0.0, t_rel
    r = 0.017 if kind == "nut" else 0.012
    while t < TAU_MAX:
        v[2] -= G * dt
        p = p + v * dt
        if t < T_SLIDE and SUBJECT_C[0] - p[0] < CUP_U:     # still in the outer wheel's cup: it bounces off the disc and the rim
            d = np.array([0.0, p[1] - SUBJECT_C[1], p[2] - SUBJECT_C[2]])
            rr = float(np.linalg.norm(d))
            r_max, slope = _cup(SUBJECT_C[0] - p[0], PIECE_R[kind])
            if rr > r_max:
                radial = d / rr
                p = p - radial * (rr - r_max)
                n = radial + np.array([slope, 0.0, 0.0])         # the wall's normal (into the steel): out, and back toward the hub
                n = n / float(np.linalg.norm(n))                 # where the cone leans (u runs along the rig's -x on the left side)
                vn = float(v @ n)
                if vn > 0.0:
                    v = v - (1.0 + CUP_E) * vn * n
        if p[2] < r:                                     # the road: it slides back at V under the rig's frame
            p[2] = r
            if v[2] < 0:
                v[2] = -0.35 * v[2] if v[2] < -0.6 else 0.0
            rel = v[1] + V                               # the piece's speed over the road
            v[1] -= np.sign(rel) * min(abs(rel), 0.55 * G * dt * 1.0 + abs(rel) * 0.012)
            v[0] *= 0.995
            spin *= 0.995
        ang += spin * dt
        t += dt
        ts.append(t)
        ps.append(p.copy())
        angs.append(ang)
    return np.asarray(ts), np.asarray(ps), np.asarray(angs)


def piece(k: int, kind: str, tau: float) -> dict | None:
    """A shed nut (kind "nut", k in GONE) or a snapped stud's end with its nut (kind "end", k in SNAP) at tau, in the rig's frame;
    None before it leaves or once it is far behind (more than 60 m)."""
    ts, ps, angs = _piece_path(k, kind)
    if tau < ts[0]:
        return None
    i = min(len(ts) - 1, int((tau - ts[0]) / 0.001))
    p = ps[i]
    if p[1] < SUBJECT_C[1] - 60.0:
        return None
    return {"p": tuple(float(x) for x in p), "tumble": float(angs[i])}


# ---------------------------------------------------------------- the pair

def wheel_state(which: int, tau: float) -> dict:
    """One wheel of the pair (0 outer, 1 inner) at tau >= 0 in the rig's frame: its centre (the wheel's own centre between its
    rim's flanges), spin (rad about its axis, the same sense as roll), lean (rad, the top out)."""
    f = wm.flight(max(tau, 0.0), which)
    u_rim = g.RIM_C_OUT if which == 0 else g.RIM_C_IN
    x = SUBJECT_C[0] - (u_rim + SLIDE) - (f["x"] - (wm.DUAL_SPACING / 2 * (1 if which == 0 else -1) + 0.05))
    return {"c": (x, SUBJECT_C[1] - f["y"], f["z"]), "spin": roll(0.0) + f["spin"], "lean": f["lean"], "yaw": f["yaw"]}


def landings(which: int, tau_max: float = TAU_MAX) -> list[float]:
    """The moments a wheel of the pair comes down on the road (for the dust and the thumps): the ends of wheel_model.flight's hops."""
    vz, t, out = wm.VZ0[which], wm.T_HOP[which], []
    while vz >= 0.25:
        t += 2 * vz / G
        if t > tau_max:
            break
        out.append(round(t, 3))
        vz *= wm.E_BOUNCE
    return out


def state(tau: float) -> dict:
    """Everything the renderer needs at tau (rig frame)."""
    nuts = {}
    for k in range(wm.STUDS):
        b = nut_backoff(k, tau)
        if k in SNAP and snapped(k, tau):
            nuts[k] = {"on": False, "piece": piece(k, "end", tau)}
        elif math.isfinite(b):
            nuts[k] = {"on": True, "backoff": b, "turn": nut_turn(k, tau)}
        else:
            nuts[k] = {"on": False, "piece": piece(k, "nut", tau)}
    out = {"tau": tau, "rig_y": V * tau, "roll": roll(tau), "nuts": nuts, "droop": droop(tau),
           "snapped": [k for k in SNAP if snapped(k, tau)]}
    if tau < 0:
        out["pair"] = {"attached": True, **pair_offset(tau)}
    else:
        out["pair"] = {"attached": False, "wheels": [wheel_state(0, tau), wheel_state(1, tau)]}
    return out


if __name__ == "__main__":
    import json
    for t in (-3.5, -2.0, -0.5, -0.1, 0.0, 0.1, 0.265, 0.6, 1.6):
        s = state(t)
        print(json.dumps({"tau": t, "nuts_on": [k for k, v in s["nuts"].items() if v["on"]],
                          "pieces": {k: v["piece"]["p"] if v.get("piece") else None for k, v in s["nuts"].items() if not v["on"]},
                          "pair": s["pair"]}, default=lambda x: round(x, 3)))
    print("landings", landings(0, 2.0), landings(1, 2.0))
