"""EP.39 skyscraper tuned mass damper: the model behind every frame and claim (pure Python).

A supertall tower's first sway mode is a mass on a spring (modal mass M, period T_B, 1 % damping). Near the top hangs a steel ball
(TMD_KG, like Taipei 101's 660 t damper) on cables, a pendulum tuned to swing at almost the tower's own period, with hydraulic
dampers under it. Typhoon gusts push the tower at its own period (the worst case). The ball lags a quarter of a cycle behind the
tower, so its cables pull the tower back each time it leans, and the dampers turn the motion into heat.

Steady state at the forcing frequency, solved exactly (2 degrees of freedom, complex amplitudes). The tuning and the dampers follow
Den Hartog's optimum for the mass ratio."""
from __future__ import annotations

import cmath
import math
from functools import lru_cache

G = 9.81
T_B = 6.8                          # s, the tower's first sway period (Taipei 101: about 7 s)
M_B = 2.6e8                        # kg, modal mass of that sway mode
ZETA_B = 0.01                      # the tower's own damping
TMD_KG = 660e3                     # the ball
MU = TMD_KG / M_B
F_OPT = 1.0 / (1.0 + MU)           # Den Hartog: tuning ratio
ZETA_D = math.sqrt(3 * MU / (8 * (1 + MU) ** 3))
BALL_SWING = 1.0                   # m, the ball's swing in the storm shown (a record typhoon moved Taipei 101's about 1 m)
BALL_R = 2.75                      # m (5.5 m across)
CABLE_L = G * (T_B / F_OPT / (2 * math.pi)) ** 2      # pendulum length that swings at the tuned period


@lru_cache(maxsize=4096)
def response(with_tmd: bool = True, ratio: float = 1.0) -> dict:
    """Complex steady-state amplitudes per unit force at ratio x the tower's own frequency: tower x_b and ball x_d (absolute)."""
    wb = 2 * math.pi / T_B
    kb, cb = M_B * wb ** 2, 2 * ZETA_B * M_B * wb
    w = wb * ratio
    if not with_tmd:
        xb = 1.0 / (kb - M_B * w * w + 1j * cb * w)
        return {"xb": xb, "xd": 0j}
    wd = F_OPT * wb
    kd, cd = TMD_KG * wd ** 2, 2 * ZETA_D * TMD_KG * wd
    a11 = kb + kd - M_B * w * w + 1j * (cb + cd) * w
    a12 = -(kd + 1j * cd * w)
    a22 = kd - TMD_KG * w * w + 1j * cd * w
    det = a11 * a22 - a12 * a12
    xb = a22 / det
    xd = -a12 / det
    return {"xb": xb, "xd": xd}


def force_amp() -> float:
    """Gust force amplitude that swings the ball BALL_SWING relative to the tower."""
    r = response(True)
    return BALL_SWING / abs(r["xd"] - r["xb"])


def reduction() -> float:
    """How much smaller the tower's sway is with the ball than without it, for gusts exactly at its own period (the best case)."""
    return 1.0 - abs(response(True)["xb"]) / abs(response(False)["xb"])


def reduction_broadband() -> float:
    """The same for real gusts, spread over all frequencies (flat spectrum from 0.5 to 1.5 x the tower's frequency): RMS sway."""
    rs = [0.5 + i * 0.0005 for i in range(2001)]
    a = sum(abs(response(True, round(r, 4))["xb"]) ** 2 for r in rs)
    b = sum(abs(response(False, round(r, 4))["xb"]) ** 2 for r in rs)
    return 1.0 - math.sqrt(a / b)


def state(t: float) -> dict:
    """Tower top sway and the ball's swing (m, + = east) at time t in the storm (steady state)."""
    wb = 2 * math.pi / T_B
    f = force_amp()
    r = response(True)
    e = cmath.exp(1j * wb * t)
    xb = (f * r["xb"] * e).real
    xd = (f * r["xd"] * e).real
    return {"t": t, "tower": xb, "ball": xd, "ball_rel": xd - xb, "tower_no_tmd": (f * response(False)["xb"] * e).real}


def damper_physics() -> dict:
    problems = []
    red = reduction_broadband()
    if not 0.3 <= red <= 0.5:
        problems.append(f"sway cut {red:.0%} in a real (broadband) storm, outside the 30-50 % reported for such dampers")
    lag = cmath.phase(response(True)["xd"] - response(True)["xb"]) - cmath.phase(response(True)["xb"])
    lag = (math.degrees(lag) + 360) % 360
    if not 60 <= lag <= 120 and not 240 <= lag <= 300:
        problems.append(f"the ball is {lag:.0f} degrees out of step with the tower, not about a quarter cycle")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "mass_ratio": round(MU, 5), "sway_cut_broadband": round(red, 3), "sway_cut_at_resonance": round(reduction(), 3),
            "tower_amp_m": round(force_amp() * abs(response(True)["xb"]), 3), "tower_amp_no_tmd_m": round(force_amp() * abs(response(False)["xb"]), 3),
            "ball_swing_m": BALL_SWING, "cable_m": round(CABLE_L, 2), "lag_deg": round(lag)}
