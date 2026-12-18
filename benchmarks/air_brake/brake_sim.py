"""EP.68 scenarios besides the breakaway (no Blender): the rig cruising, stopping and going in traffic, parking, an empty rig whose
spring brakes grab at speed (its trailer swings out), a rig pulling onto the shoulder on its warning, and the cutaways' rig rolling
slowly, braking to a stop (from the moment its shoes meet the drums) and pulling away again (once they have let go).

Each scenario gives, at its clock (s), the tractor's and the trailer's roots in the road's frame (4x4, as brake_geom's), how far their
wheels have turned, whether the trailer's wheels are locked, and the brake lamps / hazards. The breakaway itself ("break") is
brake_geom's; this module hands it through so the renderer asks one place."""
from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.air_brake import brake_geom as bg

V0 = bg.V0
LANE = bg.LANE
SHOULDER_X = 1.83 + 1.40                  # the right shoulder's middle-ish (wheel_world.X_RS is 1.83-4.88): the rig stops there
LOT_SPOT = (96.0, 380.0, math.radians(90.0))   # (x, y, heading): a stall in the lot (wheel_world.LOT), the rig facing +x


def _smooth(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _rz(a: float) -> np.ndarray:
    return np.array([[math.cos(a), -math.sin(a), 0.0], [math.sin(a), math.cos(a), 0.0], [0.0, 0.0, 1.0]])


def _M(R: np.ndarray, t) -> np.ndarray:
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, t
    return M


def coupled(x: float, y: float, heading: float) -> tuple[np.ndarray, np.ndarray]:
    """The trailer's and the tractor's roots for a straight, coupled rig whose rear doors' middle is at (x, y), heading + left."""
    R = _rz(heading)
    Mt = _M(R, (x, y, 0.0))
    Mc = _M(R, np.array((x, y, 0.0)) + R @ np.array((0.0, bg.TRACTOR_Y, 0.0)))
    return Mt, Mc


# ------------------------------------------------------------------------------------------------ cruise, traffic, pullover, park

def _integrate(acc, t: float, v0: float, t0: float = 0.0, dt: float = 1.0 / 240.0) -> tuple[float, float]:
    """Speed and travel at t from a speed profile acc(t) (m/s2), from t0 with v0 (clamped at 0)."""
    n = max(1, int(abs(t - t0) / dt))
    h = (t - t0) / n
    v, s = v0, 0.0
    for i in range(n):
        a = acc(t0 + (i + 0.5) * h)
        v2 = max(0.0, v + a * h)
        s += 0.5 * (v + v2) * h
        v = v2
    return v, s


TRAFFIC = {"v0": 4.0, "stop": 1.6, "release": 2.3, "go": 2.7}     # creeping at 9 mph, stopped by 1.6 s, the pedal let off at 2.3


def traffic_acc(t: float) -> float:
    if t < TRAFFIC["stop"]:
        return -TRAFFIC["v0"] / TRAFFIC["stop"]
    if t < TRAFFIC["go"]:
        return 0.0
    return 0.9


PULL = {"start": 0.0, "lane": (0.0, 4.5), "brake": (1.5, 2.2)}     # onto the shoulder over 4.5 s, braking from 1.5 s at 2.2 m/s2


def pull_acc(t: float) -> float:
    return -PULL["brake"][1] if t >= PULL["brake"][0] else 0.0


@functools.lru_cache(maxsize=4096)
def _pull_s(t: float) -> tuple[float, float]:
    return _integrate(pull_acc, t, V0 * 0.82)


@functools.lru_cache(maxsize=4096)
def _traffic_s(t: float) -> tuple[float, float]:
    return _integrate(traffic_acc, t, TRAFFIC["v0"])


# ------------------------------------------------------------------------------------------------ the cutaways' rig (rolling, stopping, going)

ROLL = {"v": 3.0, "decel": 4.0, "ramp": 0.35, "acc": 1.2, "go_ramp": 0.25}
# rolling at 6.7 mph; a firm stop (0.4 g) whose deceleration builds over 0.35 s as the shoes bite; pulling away at 0.12 g, its push
# building over a quarter second


def roll_stop_vs(t: float) -> tuple[float, float]:
    """Speed (m/s) and travel (m, 0 at t = 0) of the rig braking to a stop, its shoes meeting the drums at t = 0."""
    V, D, T = ROLL["v"], ROLL["decel"], ROLL["ramp"]
    if t <= 0.0:
        return V, V * t
    if t <= T:
        return V - D * t * t / (2 * T), V * t - D * t ** 3 / (6 * T)
    vT, sT = V - D * T / 2, V * T - D * T * T / 6
    tt = min(t - T, vT / D)
    return max(0.0, vT - D * (t - T)), sT + vT * tt - 0.5 * D * tt * tt


def roll_stop_time() -> float:
    """When the braking rig stands still (s after its shoes meet the drums)."""
    V, D, T = ROLL["v"], ROLL["decel"], ROLL["ramp"]
    return T + (V - D * T / 2) / D


def roll_go_vs(t: float) -> tuple[float, float]:
    """Speed and travel of the rig pulling away from a stand at t = 0 (still before), from where the braking rig stopped (so a
    stop and the pull-away after it are one drive: the road and the wheels carry on across the cut)."""
    A, T = ROLL["acc"], ROLL["go_ramp"]
    if t <= 0.0:
        return 0.0, 0.0
    if t <= T:
        return A * t * t / (2 * T), A * t ** 3 / (6 * T)
    vT, sT = A * T / 2, A * T * T / 6
    tt = t - T
    return vT + A * tt, sT + vT * tt + 0.5 * A * tt * tt


STOP_S = roll_stop_vs(roll_stop_time() + 1.0)[1]       # where the braking rig stands (m from its shoes' touch)


# ------------------------------------------------------------------------------------------------ the skid (the springs grab at speed)

SKID = {"grab": 0.0, "psi_max": math.radians(-30.0), "grow": 1.35, "tractor_decel": 2.4, "v0": V0}
EMPTY = True


def skid_psi(t: float) -> float:
    """The trailer's angle to the tractor (rad, + nose left): its locked tandem, light and sliding, lets the rear swing out to the
    left (the nose turns right about the kingpin); slow at first, then fast, then held by the hitch's angle."""
    if t <= SKID["grab"]:
        return 0.0
    u = (t - SKID["grab"]) / SKID["grow"]
    return SKID["psi_max"] * (1.0 - math.exp(-(u ** 2.4)))


def skid_tractor_y(t: float) -> float:
    if t <= 0.0:
        return V0 * t
    v = max(0.0, V0 - SKID["tractor_decel"] * t)
    tt = min(t, V0 / SKID["tractor_decel"])
    return V0 * tt - 0.5 * SKID["tractor_decel"] * tt * tt


def skid_roots(t: float) -> tuple[np.ndarray, np.ndarray]:
    """The tractor straight in the right lane, braking; the trailer about the kingpin (on the fifth wheel) at skid_psi."""
    yc = skid_tractor_y(t)
    Mc = _M(np.eye(3), (0.0, yc + bg.TRACTOR_Y, 0.0))
    king = np.array((0.0, yc + bg.TRACTOR_Y + 0.0 - (bg.TRACTOR_Y - bg.KINGPIN_Y), 0.0))   # the kingpin's road point (x, y)
    psi = skid_psi(t)
    R = _rz(psi)
    Mt = _M(R, king - R @ np.array((0.0, bg.KINGPIN_Y, 0.0)))
    return Mt, Mc


# ------------------------------------------------------------------------------------------------ one place for the renderer

def pose(scen: str, t: float) -> dict:
    """The rig in scenario scen at clock t: trailer and tractor roots (road), wheel rolls (rad), locked, lamps."""
    R = bg.R_LOADED
    if scen == "break":
        return {"trailer": bg.trailer_matrix(t), "tractor": bg.tractor_matrix(t), "roll_trailer": bg.trailer_roll(t),
                "roll_tractor": bg.tractor_roll(t), "locked": bg.locked(t), "brake_lamps": False, "hazard": False,
                "v_trailer": bg.trailer_v(t)}
    if scen == "cruise":
        y = V0 * t
        Mt, Mc = coupled(0.0, y, 0.0)
        return {"trailer": Mt, "tractor": Mc, "roll_trailer": y / R, "roll_tractor": y / R, "locked": False, "brake_lamps": False,
                "hazard": False, "v_trailer": V0}
    if scen == "traffic":
        v, s = _traffic_s(round(t, 4))
        Mt, Mc = coupled(0.0, s, 0.0)
        return {"trailer": Mt, "tractor": Mc, "roll_trailer": s / R, "roll_tractor": s / R, "locked": False,
                "brake_lamps": t < TRAFFIC["release"], "hazard": False, "v_trailer": v}
    if scen == "pullover":
        v, s = _pull_s(round(t, 4))
        x = SHOULDER_X * _smooth((t - PULL["lane"][0]) / (PULL["lane"][1] - PULL["lane"][0]))
        e = 0.05
        x2 = SHOULDER_X * _smooth((t + e - PULL["lane"][0]) / (PULL["lane"][1] - PULL["lane"][0]))
        _, s2 = _pull_s(round(t + e, 4))
        h = math.atan2(-(x2 - x), max(s2 - s, 1e-4)) if s2 > s else 0.0
        Mt, Mc = coupled(x, s, h)
        return {"trailer": Mt, "tractor": Mc, "roll_trailer": s / R, "roll_tractor": s / R, "locked": False,
                "brake_lamps": t >= PULL["brake"][0] and v > 0.05, "hazard": True, "v_trailer": v}
    if scen in ("roll", "roll_stop", "roll_go"):
        if scen == "roll":
            v, s = ROLL["v"], ROLL["v"] * t
        else:
            v, s = roll_stop_vs(t) if scen == "roll_stop" else roll_go_vs(t)
            s += STOP_S if scen == "roll_go" else 0.0
        Mt, Mc = coupled(0.0, s, 0.0)
        return {"trailer": Mt, "tractor": Mc, "roll_trailer": s / R, "roll_tractor": s / R, "locked": False, "brake_lamps": False,
                "hazard": False, "v_trailer": v}
    if scen == "park":
        x, y, h = LOT_SPOT
        Mt, Mc = coupled(x, y, h)
        return {"trailer": Mt, "tractor": Mc, "roll_trailer": 0.0, "roll_tractor": 0.0, "locked": False, "brake_lamps": False,
                "hazard": False, "v_trailer": 0.0}
    if scen == "skid":
        Mt, Mc = skid_roots(t)
        yc = skid_tractor_y(t)
        lock = t >= SKID["grab"]
        return {"trailer": Mt, "tractor": Mc, "roll_trailer": (min(t, SKID["grab"]) * V0) / R if lock else V0 * t / R,
                "roll_tractor": yc / R, "locked": lock, "brake_lamps": t >= 0.35, "hazard": False,
                "v_trailer": max(0.0, V0 - SKID["tractor_decel"] * max(t, 0.0))}
    raise ValueError(f"unknown scenario {scen!r}")


def point(M: np.ndarray, p) -> np.ndarray:
    return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]


if __name__ == "__main__":
    import json
    out = {}
    for sc, ts in (("cruise", (0, 1)), ("traffic", (0, 1.6, 2.3, 3.5)), ("pullover", (0, 2, 4.5, 7)), ("skid", (0, 0.8, 1.6, 2.4, 3.0))):
        rows = []
        for t in ts:
            p = pose(sc, t)
            rows.append({"t": t, "doors": [round(v, 2) for v in p["trailer"][:3, 3]], "tractor": [round(v, 2) for v in p["tractor"][:3, 3]],
                         "v": round(p["v_trailer"], 2)})
        out[sc] = rows
    out["skid_rear_x_at"] = {t: round(float(point(skid_roots(t)[0], (0, 0, 0))[0]), 2) for t in (1.0, 2.0, 3.0)}
    out["roll_stop"] = [(t, [round(v, 3) for v in roll_stop_vs(t)]) for t in (-0.5, 0.0, 0.2, 0.35, 0.6, 0.9, 1.2)]
    out["roll_stop_time"] = round(roll_stop_time(), 3)
    out["roll_go"] = [(t, [round(v, 3) for v in roll_go_vs(t)]) for t in (-0.2, 0.0, 0.1, 0.25, 0.5, 0.8)]
    print(json.dumps(out, indent=1))
