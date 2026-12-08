"""EP.55 an accelerator pedal whose pad can slide off and jam (a simple model, not a reconstruction of any carmaker's part).

The pedal: an arm hanging from a pivot under the dash, with a long metal pad clipped over its lower half. Above the pad, the lower
dash trim ends in a lip. A foot pushes the pad (and the arm) forward through PEDAL_TRAVEL_DEG; a return spring brings it back.

A hard push also shoves the pad up along the arm: the shear is SHEAR_RATIO of the foot's force. The pad's clips hold it with
RETENTION_N; a dry pad holds, a pad fitted with soap (its leftover film) holds far less, a riveted pad cannot move. Once the shear
beats the hold, the pad slides up at SLIDE_RATE until its top edge reaches the trim's lip (SLIDE_TO_LIP). Pushed in under the lip
with the pedal down, the pad wedges there: when the foot lifts, the spring cannot pull the pedal back past the lip, so the pedal stays
pressed (about 95% of its travel).

The truck: the drive motors' torque follows the pedal, except that the brake pedal cuts drive torque, even when both pedals are
pressed; then the brakes stop the truck as if the accelerator were up (the recall report's own statement). Rows at 240 Hz.

Cases (the foot pushes hard at PRESS_T and lifts at LIFT_T): "dry", "soapy", "riveted"."""
from __future__ import annotations

from functools import lru_cache

PRESS_T = 0.25
LIFT_T = 1.25
T_END = 3.0
DT = 1.0 / 2400

PEDAL_TRAVEL_DEG = 7.0
PUSH_N = 380.0                       # a hard push
PUSH_RISE_S = 0.15
SHEAR_RATIO = 0.33                   # the share of the push that shoves the pad up its arm
RETENTION_N = {"dry": 420.0, "soapy": 55.0, "riveted": 2500.0}
SLIDE_RATE = 0.12                    # m/s, the pad sliding up once it lets go
SLIDE_TO_LIP = 0.045                 # m, from its seat to the trim's lip
STUCK_FRAC = 0.95                    # the wedged pad holds the pedal at this share of its travel
PEDAL_RATE = 1.0 / 0.12              # travel per second when pushed or released (full travel in 0.12 s)

# the truck
MASS = 3100.0                        # kg
DRIVE_N_MAX = 14500.0                # N at the wheels, full pedal, at low speed
BRAKE_DECEL = 7.8                    # m/s^2 with the brake pedal down
DRAG_N = 400.0


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


@lru_cache(maxsize=None)
def simulate(case: str) -> list[dict]:
    hold = RETENTION_N[case]
    slide, travel, wedged = 0.0, 0.0, False
    rows, t, k = [], 0.0, 0
    every = int(round(1.0 / 240 / DT))
    while t <= T_END + 1e-9:
        force = PUSH_N * _ease((t - PRESS_T) / PUSH_RISE_S) if PRESS_T <= t < LIFT_T else 0.0
        if force > 0:
            travel = min(1.0, travel + PEDAL_RATE * DT)
        else:
            floor = STUCK_FRAC if wedged else 0.0
            travel = max(floor, travel - PEDAL_RATE * DT)
        if force * SHEAR_RATIO > hold and slide < SLIDE_TO_LIP:
            slide = min(SLIDE_TO_LIP, slide + SLIDE_RATE * DT)
        if slide >= SLIDE_TO_LIP - 1e-9 and travel > STUCK_FRAC:
            wedged = True
        if k % every == 0:
            rows.append({"t": round(t, 5), "force_n": round(force, 1), "travel": round(travel, 4), "pedal_deg": round(PEDAL_TRAVEL_DEG * travel, 3),
                         "slide_m": round(slide, 5), "wedged": wedged, "pressed": force > 0, "lifted": t >= LIFT_T})
        t += DT
        k += 1
    return rows


def state(case: str, t: float) -> dict:
    rows = simulate(case)
    i = min(len(rows) - 1, max(0, int(round(t * 240))))
    return dict(rows[i], case=case, t=t, retention_n=RETENTION_N[case])


def drive_torque_frac(accel_travel: float, brake: bool) -> float:
    """The motors' share of full torque: the brake pedal cuts it, whatever the accelerator does."""
    return 0.0 if brake else max(0.0, min(1.0, accel_travel))


def stop(v0: float, accel_travel: float, dt: float = 1e-3) -> dict:
    """From v0 m/s, the brake pressed at t=0 with the accelerator held at accel_travel: the time and distance to a stop."""
    v, x, t = v0, 0.0, 0.0
    while v > 0:
        f = DRIVE_N_MAX * drive_torque_frac(accel_travel, True) - DRAG_N
        a = f / MASS - BRAKE_DECEL
        v = max(0.0, v + a * dt)
        x += v * dt
        t += dt
    return {"seconds": round(t, 3), "metres": round(x, 2)}


def drive(t: float, v0: float, brake_t: float | None) -> dict:
    """The truck's run for the road shots: steady at v0, the brake down at brake_t (accelerator stuck down) to a stop."""
    if brake_t is None or t < brake_t:
        return {"v": v0, "x": v0 * t, "brake": False, "torque": drive_torque_frac(STUCK_FRAC if brake_t is not None else 0.3, False)}
    tb = t - brake_t
    ts = v0 / BRAKE_DECEL
    tb_ = min(tb, ts)
    x = v0 * brake_t + v0 * tb_ - 0.5 * BRAKE_DECEL * tb_ ** 2
    return {"v": max(0.0, v0 - BRAKE_DECEL * tb), "x": x, "brake": True, "torque": 0.0}


def summary(case: str) -> dict:
    rows = simulate(case)
    end = rows[-1]
    return {"case": case, "retention_n": RETENTION_N[case], "shear_n": round(PUSH_N * SHEAR_RATIO, 1), "slide_m": end["slide_m"],
            "wedged": end["wedged"], "travel_after_lift": end["travel"]}


def gate() -> dict:
    s = {c: summary(c) for c in RETENTION_N}
    problems = []
    if s["dry"]["wedged"] or s["dry"]["travel_after_lift"] > 0.01:
        problems.append("a dry pad must hold, and the pedal must come back when the foot lifts")
    if not s["soapy"]["wedged"] or s["soapy"]["travel_after_lift"] < 0.9:
        problems.append("a soapy pad must slide up, wedge under the trim and hold the pedal down")
    if s["riveted"]["slide_m"] > 0:
        problems.append("a riveted pad must not move")
    a, b = stop(17.9, 0.0), stop(17.9, STUCK_FRAC)
    if abs(a["metres"] - b["metres"]) > 0.05:
        problems.append("with the brake down, a stuck accelerator must not lengthen the stop")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cases": s, "stop_from_40mph": {"pedal_up": a, "pedal_stuck": b}}


if __name__ == "__main__":
    import json
    print(json.dumps(gate(), indent=1))
