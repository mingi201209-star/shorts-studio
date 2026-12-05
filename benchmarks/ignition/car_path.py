"""EP.53 the car on the road (pure kinematics, in the key model's clock: the front wheels hit the bump at key_motion.BUMP_T).

- Both cars drive up the right lane at V (30 mph) and cross a ridge of patched asphalt across the lane (BUMP_Y). The body heaves and
  pitches as the front and then the rear wheels go over it (a damped bounce on the springs), and each wheel rides over the ridge.
- "weak" (the key turned to ACCESSORY on the bump, key_motion.gate()): the engine is off, the car coasts (no engine braking,
  ENGINE_OFF_DECEL), and with the power steering gone the driver cannot hold the lane: it drifts right, across the shoulder into the
  field toward a tree (DRIFT_*). The film cuts before it reaches the tree.
- "fixed": the key stays in RUN; the car drives straight on.
Coordinates: the road's (rural.py; the right lane's middle at XM, the field at x > 0, driving +y)."""
from __future__ import annotations

import math

from benchmarks.ignition import key_motion as km

MPH = 0.44704
V = 30 * MPH
XM = -3.3
BUMP_Y = 0.0                     # the ridge across the lane (the front wheels reach it at BUMP_T)
RIDGE_H, RIDGE_L = 0.06, 0.5     # its height and length along the road
WHEELBASE = 2.7                  # the CC0 sedan's (measured in the renderer; used only for the rear wheels' hit time here)
BOUNCE_HZ, BOUNCE_ZETA = 1.5, 0.3
HEAVE_M, PITCH_DEG = 0.035, 1.6
ENGINE_OFF_DECEL = 0.035 * 9.81
DRIFT_T0, DRIFT_T1 = 1.5, 6.5    # the drift: from the lane's middle out to DRIFT_X
DRIFT_X = 8.5
TREE = (XM + 11.0, 0.0)          # set from the drift's end (tree_place)


def _h(tau: float) -> float:
    if tau <= 0.0:
        return 0.0
    w = 2 * math.pi * BOUNCE_HZ
    return math.exp(-BOUNCE_ZETA * w * tau) * math.sin(w * tau)


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def speed(car: str, t: float) -> float:
    if car == "weak" and t > km.BUMP_T:
        return max(0.0, V - ENGINE_OFF_DECEL * (t - km.BUMP_T))
    return V


def front_y(car: str, t: float) -> float:
    """How far the front wheels are along the road (0 at the bump at BUMP_T)."""
    if car == "weak" and t > km.BUMP_T:
        dt = t - km.BUMP_T
        return BUMP_Y + V * dt - 0.5 * ENGINE_OFF_DECEL * dt * dt
    return BUMP_Y + V * (t - km.BUMP_T)


def lateral(car: str, t: float) -> tuple[float, float]:
    """(x of the car's middle, heading in radians, positive turning right) for the drift."""
    if car != "weak":
        return XM, 0.0
    u = (t - DRIFT_T0) / (DRIFT_T1 - DRIFT_T0)
    x = XM + DRIFT_X * _ease(u)
    # heading from the path's slope: dx/dy = (dx/du)/(dy/dt * dt/du)
    if 0.0 < u < 1.0:
        dxdu = DRIFT_X * 6 * u * (1 - u)
        dydu = max(0.3, speed(car, t)) * (DRIFT_T1 - DRIFT_T0)
        return x, math.atan2(dxdu, dydu)
    return x, 0.0


def state(car: str, t: float) -> dict:
    t = max(0.0, t)
    y = front_y(car, t)
    x, psi = lateral(car, t)
    tf = km.BUMP_T
    tr = tf + WHEELBASE / V
    heave = HEAVE_M * (_h(t - tf) + _h(t - tr))
    pitch = math.radians(PITCH_DEG) * (_h(t - tf) - 0.8 * _h(t - tr))       # nose up as the front goes over, down for the rear
    v = speed(car, t)
    dist = (y - front_y(car, 0.0))
    return {"t": t, "front_y": y, "x": x, "psi": psi, "speed": v, "heave": heave, "pitch": pitch, "dist": dist,
            "engine_on": not (car == "weak" and t >= km.summary("weak", "heavy")["turned_to_acc_t"]),
            "off_road": x > -1.4 + 0.9}


def ridge_lift(y_wheel: float) -> float:
    """A wheel's lift over the ridge (a smooth hump RIDGE_L long)."""
    u = (y_wheel - BUMP_Y) / RIDGE_L + 0.5
    if not 0.0 < u < 1.0:
        return 0.0
    return RIDGE_H * math.sin(math.pi * u) ** 2


def gate() -> dict:
    """The car's story: the weak car leaves the lane (and the road) only after the key turned; the fixed one stays in its lane."""
    turned = km.summary("weak", "heavy")["turned_to_acc_t"]
    problems = []
    first_out = next((k / 100 for k in range(0, 800) if lateral("weak", k / 100)[0] > XM + 0.3), None)
    if first_out is None or first_out < turned:
        problems.append(f"the weak car leaves its lane at {first_out} s, before the key turned at {turned} s")
    if not state("weak", 7.0)["off_road"]:
        problems.append("the weak car never leaves the road")
    if any(abs(lateral("fixed", k / 10)[0] - XM) > 1e-9 for k in range(80)):
        problems.append("the fixed car leaves its lane")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "key_turned_s": turned, "leaves_lane_s": first_out,
            "speed_at_6s_mph": round(speed("weak", 6.0) / MPH, 1)}


if __name__ == "__main__":
    print(gate())
