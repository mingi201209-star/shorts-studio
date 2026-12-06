"""EP.54 an electric door latch, its 12-volt battery and the cable release (a simple model, not a reconstruction of any carmaker's part).

The latch: a fork bolt (a rotating claw) closed around the striker pin on the door pillar, held shut by a pawl. A spring holds the
pawl in the fork's notch. To open, the pawl must be lifted PAWL_OPEN_DEG; then the door seal's squeeze pushes the door out and the
fork spins free.

Two ways to lift the pawl:
- "electric": the outside handle is only a switch. Pressing it closes a microswitch, and the latch's small motor pulls the pawl
  through a worm gear. The motor runs off the 12-volt battery: its torque goes as (V_load - V_STALL), where V_load is the battery's
  voltage under the motor's current (open-circuit voltage from its charge, less the current times its internal resistance, which
  climbs as the charge falls). Below the pawl spring's torque the motor stalls; the pawl twitches and falls back.
- "cable": a steel cable pulled by hand lifts the pawl directly; no power needed.

Cases: "healthy" (electric, charge 85%), "flat" (electric, charge 12%), "cable" (charge 12%, the release pulled).
Each case runs from t=0; the handle is pressed (or the cable pulled) at PRESS_T. Rows at 240 Hz."""
from __future__ import annotations

import math
from functools import lru_cache

PRESS_T = 0.30
T_END = 2.6
DT = 1e-4

# the battery: a small 12-volt lead-acid
SOC = {"healthy": 0.85, "flat": 0.12, "cable": 0.12}
V_FULL, V_EMPTY = 12.70, 11.60                 # open-circuit volts at full and empty charge
R_INT_FULL = 0.012                            # ohms at full charge; it climbs as the charge falls
R_HARNESS = 0.035                             # the wiring to the door
I_MOTOR_STALL = 18.0                          # amps the latch motor draws at stall, at 12 V
V_STALL = 10.6                                # the motor turns the pawl only above this loaded voltage ("cold start" of the gear train)

# the pawl
PAWL_OPEN_DEG = 22.0                          # lift needed to free the fork
PAWL_SPRING = 0.10                            # N m to hold the pawl down (at zero lift), rising with lift
PAWL_SPRING_RATE = 0.004                      # N m per degree
I_PAWL = 4.0e-5                               # kg m^2 (pawl plus the gear train seen at the pawl)
C_PAWL = 2.0e-3                               # N m s
K_MOTOR = 0.35                                # N m at the pawl per volt above V_STALL

# the cable release
CABLE_PULL_N = 45.0                           # the hand's pull on the cable
CABLE_ARM = 0.012                             # m, the cable's lever on the pawl
CABLE_TRAVEL_S = 0.30                         # the pull ramps up over this long

# the door: once the fork lets go, the seal pushes it out, then it swings on its hinges
POP_DEG = 2.2                                 # the seal's push
FORK_SPIN_DEG = 70.0
SWING_DEG = 38.0                              # a hand swings the door this far (the last shots)


def r_int(soc: float) -> float:
    return R_INT_FULL * (1.0 + 9.0 * (1.0 - soc) ** 3)


def v_open(soc: float) -> float:
    return V_EMPTY + (V_FULL - V_EMPTY) * soc


def v_loaded(soc: float) -> float:
    """The voltage at the motor while it pulls (at stall current, the worst case: the start of the pull)."""
    r = r_int(soc) + R_HARNESS
    i = I_MOTOR_STALL * v_open(soc) / 12.0
    return v_open(soc) - i * r


def warning_lamp(soc: float) -> bool:
    """The car warns on the battery's RESTING voltage (below 12.0 V). The latch fails on its LOADED voltage first."""
    return False if v_open(soc) >= 12.0 else soc < 0.05


@lru_cache(maxsize=None)
def simulate(case: str) -> list[dict]:
    soc = SOC[case]
    vl = v_loaded(soc)
    th, om = 0.0, 0.0                          # pawl lift (deg) and its rate (deg/s)
    released_t = None
    rows, t, k = [], 0.0, 0
    every = int(round(1.0 / 240 / DT))
    while t <= T_END + 1e-9:
        spring = -(PAWL_SPRING + PAWL_SPRING_RATE * th)
        drive = 0.0
        if t >= PRESS_T and released_t is None:
            if case == "cable":
                drive = CABLE_PULL_N * CABLE_ARM * min(1.0, (t - PRESS_T) / CABLE_TRAVEL_S)
            elif t < PRESS_T + 0.5:                                    # the latch's controller drives the motor for 0.5 s at most
                drive = K_MOTOR * max(0.0, vl - V_STALL) * (1.0 if th < PAWL_OPEN_DEG + 4 else 0.0)
                if vl < V_STALL + 0.05:                                # stalled: the gear train only twitches the pawl
                    drive = (PAWL_SPRING + 0.02) * (1.0 if t - PRESS_T < 0.06 else 0.0)
        tq = spring + drive
        if th <= 0.0 and tq < 0.0:
            th, om = 0.0, 0.0
            tq = 0.0
        alpha = math.degrees(tq / I_PAWL) - C_PAWL / I_PAWL * om
        om += alpha * DT
        th = max(0.0, th + om * DT)
        if released_t is None and th >= PAWL_OPEN_DEG:
            released_t = t
        if k % every == 0:
            if released_t is not None:
                u = min(1.0, (t - released_t) / 0.12)
                fork = FORK_SPIN_DEG * u * u * (3 - 2 * u)
                pop = POP_DEG * min(1.0, (t - released_t) / 0.08)
            else:
                fork, pop = 0.0, 0.0
            rows.append({"t": round(t, 5), "pawl_deg": round(th, 3), "fork_deg": round(fork, 3), "door_deg": round(pop, 3),
                         "released": released_t is not None, "motor_on": case != "cable" and PRESS_T <= t < PRESS_T + 0.5 and released_t is None,
                         "pressed": t >= PRESS_T})
        t += DT
        k += 1
    return rows


def state(case: str, t: float) -> dict:
    rows = simulate(case)
    i = min(len(rows) - 1, max(0, int(round(t * 240))))
    r = dict(rows[i])
    soc = SOC[case]
    r.update(case=case, t=t, soc=soc, v_open=round(v_open(soc), 3), v_loaded=round(v_loaded(soc), 3), warning=warning_lamp(soc))
    return r


def summary(case: str) -> dict:
    rows = simulate(case)
    rel = next((r["t"] for r in rows if r["released"]), None)
    return {"case": case, "soc": SOC[case], "v_open": round(v_open(SOC[case]), 2), "v_loaded": round(v_loaded(SOC[case]), 2),
            "warning_lamp": warning_lamp(SOC[case]), "released_at_s": rel,
            "pawl_max_deg": max(r["pawl_deg"] for r in rows)}


def gate() -> dict:
    s = {c: summary(c) for c in SOC}
    problems = []
    if s["healthy"]["released_at_s"] is None or s["healthy"]["released_at_s"] - PRESS_T > 0.3:
        problems.append("a healthy battery must open the latch within 0.3 s of the press")
    if s["flat"]["released_at_s"] is not None:
        problems.append("a flat battery must not open the latch")
    if s["flat"]["pawl_max_deg"] >= PAWL_OPEN_DEG:
        problems.append("the flat battery's pawl must stay short of open")
    if s["flat"]["warning_lamp"]:
        problems.append("the flat case is the one with no warning: its resting voltage must look fine")
    if s["cable"]["released_at_s"] is None:
        problems.append("the cable must open the latch with no power")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cases": s}


if __name__ == "__main__":
    import json
    print(json.dumps(gate(), indent=1))
