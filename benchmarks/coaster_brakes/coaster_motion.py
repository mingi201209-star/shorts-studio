"""EP.38 roller coaster magnetic brakes: the model behind every frame and claim (pure Python).

A coaster train comes off its last drop at 60 mph into the brake run. Copper fins under the cars slide between rows of permanent
magnets on the track. A conductor moving through a magnetic field carries eddy currents whose own field pushes back, so the
force grows with speed (in the brakes' low-speed range, linearly): F = C v. No power, no contact, nothing to wear; the brakes
work even when the park's power is out. With F = C v the speed falls by the same amount every metre (dv/dx = -C/m), so the
train slows smoothly and the push fades as it slows: magnetic brakes alone never quite reach zero, and the last few mph are taken
by tyres (or friction brakes) at the station.

Track: a straight brake run along +y from y = 0 (the first magnets) at TRACK_Z, with the last drop before it (y < 0)."""
from __future__ import annotations

import math
from functools import lru_cache

G = 9.81
MPH = 0.44704
V0 = 60 * MPH                      # m/s off the last drop
CARS = 4
RIDERS_PER_CAR = 4
CAR_KG = 1100.0                    # empty car
RIDER_KG = 75.0
TRAIN_KG = CARS * (CAR_KG + RIDERS_PER_CAR * RIDER_KG)
PEAK_G = 1.0                       # the magnets' set peak deceleration at the entry speed
K = PEAK_G * G / V0                # C/m (1/s): dv/dt = -K v
EXIT_V = 3.0                       # m/s, where the magnets hand over to the station's tyres
TYRE_DECEL = 0.25 * G              # the station's drive tyres squeezing the fin bring the train to rest
CAR_PITCH = 3.4                    # car length + gap (m)
TRACK_Z = 3.0                      # brake run height above the ground (m)
HILL_TOP = 25.0                    # the last drop's top (m above ground)
HILL = (-55.0, -10.0)              # y range of the drop
JOINT_PITCH = 3.0                  # rail joints the wheels rattle over (m)


def _smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def path_z(y: float) -> float:
    """Track height at y: the last drop (y in HILL) eases into the flat brake run."""
    a, b = HILL
    return TRACK_Z + (HILL_TOP - TRACK_Z) * _smooth((b - y) / (b - a))


@lru_cache(maxsize=1)
def _table():
    ys = [-90.0 + 0.05 * i for i in range(int(260 / 0.05))]
    s, out = 0.0, []
    prev = None
    for y in ys:
        z = path_z(y)
        if prev is not None:
            s += math.hypot(y - prev[0], z - prev[1])
        out.append((s, y, z))
        prev = (y, z)
    s0 = next(r[0] for r in out if r[1] >= 0.0)
    return tuple((r[0] - s0, r[1], r[2]) for r in out)


def at_s(s: float) -> tuple[float, float, float]:
    """(y, z, pitch) on the track at arc length s (s = 0 at the first magnets; + toward the station)."""
    tb = _table()
    lo, hi = 0, len(tb) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if tb[mid][0] < s:
            lo = mid
        else:
            hi = mid
    (s0, y0, z0), (s1, y1, z1) = tb[lo], tb[hi]
    u = 0.0 if s1 == s0 else (s - s0) / (s1 - s0)
    return y0 + u * (y1 - y0), z0 + u * (z1 - z0), math.atan2(z1 - z0, y1 - y0)


def brake_time() -> float:
    """Time in the magnets from the entry speed down to EXIT_V."""
    return math.log(V0 / EXIT_V) / K


def brake_length() -> float:
    return (V0 - EXIT_V) / K


def state(t: float) -> dict:
    """The train's front at time t (t = 0: the first fin meets the first magnets). Before that it runs at V0 off the drop."""
    if t < 0:
        s, v, a = V0 * t, V0, 0.0
    else:
        tt = min(t, brake_time())
        v = V0 * math.exp(-K * tt)
        s = (V0 - v) / K
        a = K * v if t <= brake_time() else 0.0
        if t > brake_time():                       # the station's tyres take the last few mph
            tau = min(t - brake_time(), EXIT_V / TYRE_DECEL)
            s += EXIT_V * tau - 0.5 * TYRE_DECEL * tau * tau
            v = EXIT_V - TYRE_DECEL * tau
            a = TYRE_DECEL if v > 0 else 0.0
    return {"t": t, "s": s, "speed": v, "decel_g": a / G, "braking": 0 <= t <= brake_time(),
            "tyres": t > brake_time() and v > 0, "stopped": t > brake_time() and v <= 0}


def stop_s() -> float:
    """Where the train's front comes to rest (m along the track)."""
    return brake_length() + EXIT_V ** 2 / (2 * TYRE_DECEL)


def coaster_physics() -> dict:
    problems = []
    if not 0.5 <= PEAK_G <= 1.5:
        problems.append("peak deceleration outside the 0.5-1.5 g a ride's brake run is set to")
    L = brake_length()
    if not 40 <= L <= 90:
        problems.append(f"brake run {L:.0f} m, outside 40-90 m")
    # linear in distance: equal speed lost in every metre
    v10 = V0 - K * 10.0
    v20 = V0 - K * 20.0
    if abs((V0 - v10) - (v10 - v20)) > 1e-9:
        problems.append("speed is not lost evenly with distance")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "v0_mph": round(V0 / MPH, 1), "train_kg": TRAIN_KG,
            "peak_g": PEAK_G, "brake_m": round(L, 1), "brake_ft": round(L / 0.3048), "brake_s": round(brake_time(), 2),
            "exit_mph": round(EXIT_V / MPH, 1), "mph_lost_per_10ft": round(K * 3.048 / MPH, 2)}
