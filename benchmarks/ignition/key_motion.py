"""EP.53 the GM ignition switch (2014 recall): how a heavy key ring turns the key out of "run" on a bump.

The model, in the plane of the key's face (looking along the steering column from the driver's seat; angles clockwise positive):
- The key turns about the column's axis. Its angle theta is 0 in RUN and -ACC_DEG in ACCESSORY (turning back, anticlockwise).
- The ring hangs from the key head's hole, R_HOLE from the axis; in RUN the head points out sideways (HEAD_RUN_DEG from straight up),
  on the driver's left, so the ring's weight pulls the key back toward ACCESSORY.
- The ring is a pendulum (a point mass M_RING on a link L_RING) on that hole: the column's vertical jolts (the car over a bump) make it
  heavier and swing it.
- The switch's detent: a spring pushes a plunger into a notch on the rotor; turning out of a notch means lifting the plunger over the
  bump between notches. Its torque is a sine between the two notches with amplitude HOLD (the most torque the detent can resist), plus
  a little friction.
Switches: "weak" (GM's 2002-2007 part, about 0.05 N m by GM's own later tests, below its own spec) and "fixed" (the replacement: a
stronger spring, inside the spec). Rings: "heavy" (a fob and a bunch of keys, 0.30 kg) and "light" (the key alone: the fob, 0.03 kg).
Road: steady small vibration, and one bump (the column's vertical acceleration a half-sine BUMP_G high, BUMP_S long, at BUMP_T)."""
from __future__ import annotations

import math
from functools import lru_cache

G = 9.81
ACC_DEG = 32.0                 # RUN -> ACCESSORY
HEAD_RUN_DEG = -78.0           # in RUN the hole sits this far round from straight up: anticlockwise, on the driver's left
R_HOLE = 0.032                 # the ring's hole from the column axis (m)
L_RING = 0.045                 # the ring's hang (hole to the bunch's centre)
I_KEY = 4.0e-6                 # key + rotor about the axis (kg m^2)
C_KEY = 6.0e-4                 # rotational damping (N m s)
FRICTION = 0.006               # the rotor's dry friction (N m)
SWITCHES = {"weak": 0.08, "fixed": 0.30}       # HOLD: the detent's peak torque (N m)
RINGS = {"heavy": 0.20, "light": 0.03}
BUMP_T, BUMP_S, BUMP_G = 1.0, 0.07, 2.6
SIDE_G = 1.2
T_END = 3.0
DT = 2.0e-5


def column_accel(t: float) -> float:
    """The column's vertical acceleration (m/s^2, up positive): a light road buzz, and the bump (up, then the rebound down)."""
    a = 0.25 * G * math.sin(2 * math.pi * 13.0 * t) * math.sin(2 * math.pi * 1.7 * t)
    if BUMP_T <= t < BUMP_T + BUMP_S:
        a += BUMP_G * G * math.sin(math.pi * (t - BUMP_T) / BUMP_S)
    elif BUMP_T + BUMP_S <= t < BUMP_T + 2.4 * BUMP_S:
        a -= 0.8 * G * math.sin(math.pi * (t - BUMP_T - BUMP_S) / (1.4 * BUMP_S))
    return a


def column_side(t: float) -> float:
    """The column's sideways acceleration in the key's plane (m/s^2): the bump also kicks the car sideways a little."""
    a = 0.12 * G * math.sin(2 * math.pi * 9.0 * t + 0.7) * math.sin(2 * math.pi * 1.3 * t)
    if BUMP_T <= t < BUMP_T + 1.6 * BUMP_S:
        a += SIDE_G * G * math.sin(math.pi * (t - BUMP_T) / (1.6 * BUMP_S))
    return a


def detent(theta: float, hold: float) -> float:
    """The detent's torque on the key (clockwise positive): notches at RUN (0) and ACCESSORY (-ACC), the hump halfway."""
    acc = math.radians(ACC_DEG)
    if theta > 0.0:
        return -hold * min(1.0, theta / (0.25 * acc)) - 40.0 * max(0.0, theta - 0.05)      # START is a spring-loaded stop
    if theta < -acc:
        return hold * min(1.0, (-acc - theta) / (0.25 * acc)) + 40.0 * max(0.0, -acc - 0.05 - theta)   # LOCK needs a push in
    return -hold * math.sin(2 * math.pi * theta / acc)


@lru_cache(maxsize=None)
def simulate(switch: str, ring: str) -> tuple:
    hold, m = SWITCHES[switch], RINGS[ring]
    theta, om = 0.0, 0.0
    head0 = math.radians(HEAD_RUN_DEG)
    # the ring hangs at rest: its absolute angle beta (0 straight down, clockwise positive as seen by the driver)
    beta, bom = 0.0, 0.0
    rows = []
    n = int(T_END / DT)
    every = int((1 / 240.0) / DT)
    left = False
    for i in range(n + 1):
        t = i * DT
        g_eff = G + column_accel(t)
        psi = head0 + theta
        hx, hy = R_HOLE * math.sin(psi), R_HOLE * math.cos(psi)              # the hole (x right, y up)
        # the ring: pendulum on a moving pivot; force on the pivot along the link
        a_side = column_side(t)
        tension = m * max(0.0, g_eff * math.cos(beta) - a_side * math.sin(beta) + L_RING * bom * bom)
        fx, fy = tension * math.sin(beta), -tension * math.cos(beta)          # pulls the hole toward the ring
        tau_ring = -(hx * fy - hy * fx)                                       # clockwise positive
        tau = tau_ring + detent(theta, hold) - C_KEY * om
        if abs(om) > 1e-4:
            tau -= math.copysign(FRICTION, om)
        elif abs(tau) <= FRICTION:
            tau, om = 0.0, 0.0
        else:
            tau -= math.copysign(FRICTION, tau)
        al = tau / I_KEY
        # the pivot's acceleration (key turning), for the ring's swing
        ax = R_HOLE * (al * math.cos(psi) - om * om * math.sin(psi))
        ay = R_HOLE * (-al * math.sin(psi) - om * om * math.cos(psi))
        b_al = -(g_eff * math.sin(beta) + (ax + a_side) * math.cos(beta) + ay * math.sin(beta)) / L_RING - 2.5 * bom
        om += al * DT
        theta += om * DT
        bom += b_al * DT
        beta += bom * DT
        if theta < -0.5 * math.radians(ACC_DEG):
            left = True
        if i % every == 0:
            rows.append({"t": round(t, 5), "theta_deg": math.degrees(theta), "beta_deg": math.degrees(beta),
                         "ring_torque": tau_ring, "detent_torque": detent(theta, hold), "column_g": g_eff / G, "left_run": left})
    return tuple(rows)


def state(switch: str, ring: str, t: float) -> dict:
    rows = simulate(switch, ring)
    t = max(0.0, min(T_END, t))
    k = min(len(rows) - 2, int(t * 240.0))
    a, b = rows[k], rows[k + 1]
    u = (t - a["t"]) / max(1e-9, b["t"] - a["t"])
    out = {key: a[key] + (b[key] - a[key]) * u for key in ("theta_deg", "beta_deg", "ring_torque", "detent_torque", "column_g")}
    out["t"] = t
    out["left_run"] = a["left_run"]
    out["position"] = "ACC" if out["theta_deg"] < -0.5 * ACC_DEG else "RUN"
    return out


def summary(switch: str, ring: str) -> dict:
    rows = simulate(switch, ring)
    static = RINGS[ring] * G * R_HOLE * abs(math.sin(math.radians(HEAD_RUN_DEG)))
    turned = next((r["t"] for r in rows if r["theta_deg"] < -0.5 * ACC_DEG), None)
    return {"switch": switch, "ring": ring, "hold_nm": SWITCHES[switch], "ring_static_nm": round(static, 4),
            "peak_ring_torque_nm": round(max(abs(r["ring_torque"]) for r in rows), 4), "turned_to_acc_t": turned,
            "end_deg": round(rows[-1]["theta_deg"], 2), "min_deg": round(min(r["theta_deg"] for r in rows), 2)}


def gate() -> dict:
    """The story the film tells must be what the model does: the weak switch with the heavy ring turns to ACCESSORY on the bump (and
    stays there), not before it; the fixed switch with the same ring, and the weak one with a light ring, stay in RUN."""
    res = {f"{s}/{r}": summary(s, r) for s in SWITCHES for r in RINGS}
    problems = []
    w = res["weak/heavy"]
    if w["turned_to_acc_t"] is None or not BUMP_T <= w["turned_to_acc_t"] < BUMP_T + 0.4:
        problems.append(f"weak switch + heavy ring: turned at {w['turned_to_acc_t']} (should turn on the bump at {BUMP_T} s)")
    if abs(w["end_deg"] + ACC_DEG) > 3.0:
        problems.append(f"weak switch + heavy ring ends at {w['end_deg']} deg, not in ACCESSORY")
    for k in ("fixed/heavy", "weak/light", "fixed/light"):
        if res[k]["turned_to_acc_t"] is not None or res[k]["min_deg"] < -0.35 * ACC_DEG:
            problems.append(f"{k}: left RUN (min {res[k]['min_deg']} deg)")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cases": res}


if __name__ == "__main__":
    import json
    print(json.dumps(gate(), indent=1))
