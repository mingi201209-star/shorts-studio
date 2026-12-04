"""EP.50 a car hitting sand barrels: the model behind every frame and claim (pure Python).

The physics is the project's unit-tested sand-barrel model (road_safety/crash_cushion_motion.py): a 1,500 kg car at 25 m/s (56 mph)
drives straight into the middle of an array of sand-filled plastic barrels (an inertial crash cushion, the kind made by Fitch and
others). Each barrel's shell gives way as the nose pushes into it and the sand it holds has to be brought up to the car's speed: the
car hands its momentum to the sand, row by row. The front rows hold little sand and the back rows a lot (90 kg up to 640 kg a
barrel here), so the car is slowed gently first and harder deeper in. It stops in about 6.3 m, just short of the concrete pier the
array guards, where the same car hitting the bare pier would have about a metre of its own crumple zone to stop in.

Here time t is seconds from first contact (the model's own clock starts with the nose 8 m out); lengths in metres; the array's
first face is y = 0, the car's long axis along y (its nose +y), x across, z up."""
from __future__ import annotations

from functools import lru_cache

from benchmarks.road_safety import crash_cushion_motion as cc

ROWS = cc.ROWS
BARREL_D, BARREL_H, BARREL_PITCH, LATERAL_PITCH = cc.BARREL_D, cc.BARREL_HEIGHT, cc.BARREL_PITCH, cc.LATERAL_PITCH
ARRAY_END = cc.barrel_back(len(ROWS) - 1)            # 6.6 m
PIER_Y = ARRAY_END + 0.45                            # the concrete pier's face, just behind the last row
SPEED = cc.SPEED
MPH = 0.44704
DURATION = 2.4


@lru_cache(maxsize=1)
def states():
    return cc.simulate(cc.Scenario(duration=DURATION))


@lru_cache(maxsize=1)
def contact_t() -> float:
    return next(s.t for s in states() if s.nose >= 0.0)


@lru_cache(maxsize=1)
def particles():
    return cc.build_particles(states())


def state(t: float):
    """The car at time t from first contact (clamped to the simulated span)."""
    return cc.sample(states(), max(0.0, min(DURATION - 0.01, t + contact_t())))


def nose(t: float) -> float:
    return state(t).nose


def speed(t: float) -> float:
    return state(t).speed


def pitch(t: float) -> float:
    return state(t).pitch


def burst_times() -> list[float]:
    """When each row's shells give way, from first contact."""
    return [b - contact_t() for b in cc.burst_times(states())]


def particle_state(p, t: float):
    return cc.particle_state(p, t + contact_t())


def stop() -> dict:
    s = cc.stop_state(states())
    return {"t": s.t - contact_t(), "nose": s.nose}


def crush_fraction(t: float, row: int) -> float:
    return cc.crush_fraction(nose(t), row)


def barrels() -> list[dict]:
    return cc.barrels()


def fill_height(kg: float) -> float:
    return cc.fill_height_kg(kg)


def pile_radius(kg: float) -> float:
    return cc.pile_radius(kg)


def barrels_physics() -> dict:
    """The gate: the momentum the drawn sand carries matches what the car lost; the car stops inside the array, short of the pier;
    gentle first, harder deeper in; within the limits crash cushions are judged by (average deceleration, occupant impact speed)."""
    st = states()
    sm = cc.summary(st, "array")
    audit = cc.momentum_audit(st, particles())
    problems = []
    if not 0.9 <= audit["ratio"] <= 1.1:
        problems.append(f"the drawn sand carries {audit['ratio']:.2f} of the momentum the car lost")
    if not sm["stop_distance_m"] < ARRAY_END < PIER_Y:
        problems.append("the car does not stop inside the array, short of the pier")
    if not sm["mean_decel_first_third_g"] < sm["mean_decel_middle_third_g"]:
        problems.append("the car is not slowed harder deeper in")
    if sm["avg_decel_g"] > cc.AVG_DECEL_LIMIT_G or sm["oiv_mps"] > cc.OIV_LIMIT:
        problems.append("outside the crash-cushion limits")
    if cc.WALL_CRUSH * 5 > sm["stop_distance_m"]:
        problems.append("the stop is not several times longer than against the bare pier")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "summary": sm, "momentum": audit}
