"""EP.48 a car hitting a security bollard: the model behind every frame and claim (pure Python).

A crash-rated security bollard is a steel pipe (here 273 mm, 10.75 in, with a 12.7 mm wall) filled with concrete and set deep in a
reinforced footing: most of it is under the pavement. Its rating comes from the ASTM F2656 crash test: an M50 bollard stops a
medium-duty truck of 15,000 lb (6,800 kg) at 50 mph (80 km/h) with its load bed going no more than 1 m (P1) past the bollard line.

So a car (the CC0 sedan, about 1,500 kg) at 30 mph carries about a tenth of the energy the bollard is built for: the car's front
folds around the post and the car stops; the bollard does not move. A narrow post bites deeper into a car's nose than a flat wall
does, so the crush is about 0.75 m, a half-sine of force over it.

Time t is seconds from the moment the bumper meets the bollard. Lengths in metres; the bollard stands at the origin; the car comes
from -y (its nose +y); z up from the pavement."""
from __future__ import annotations

import math

G = 9.81
MPH = 0.44704
SPEED_MPH = 30.0
V = SPEED_MPH * MPH                    # 13.4 m/s
CAR_KG = 1500.0
TRUCK_LB = 15000.0
TRUCK_KG = TRUCK_LB * 0.45359237       # 6,804 kg (ASTM F2656's medium-duty truck)
TRUCK_MPH = 50.0                       # the M50 rating
P1_M = 1.0                             # the best penetration rating: no more than 1 m past the line
CRUSH_M = 0.75                         # the car's nose folding around the post
POST_D = 0.273                         # 10.75 in pipe
POST_WALL = 0.0127
POST_ABOVE = 1.0                       # standing above the pavement
POST_BELOW = 1.2                       # the steel in the footing below
FOOTING_D = 1.2                        # the footing's depth (a deep-mount bollard)
POST_GIVE_M = 0.004                    # the bollard's own bend at the top under the car: a few millimetres


def ke(kg: float, mph: float) -> float:
    return 0.5 * kg * (mph * MPH) ** 2


def energy_ratio() -> float:
    return ke(CAR_KG, SPEED_MPH) / ke(TRUCK_KG, TRUCK_MPH)


def pulse_s() -> float:
    return math.pi * CRUSH_M / (2.0 * V)


def peak_g() -> float:
    return math.pi * V ** 2 / (4.0 * CRUSH_M) / G


def mean_g() -> float:
    return V ** 2 / (2.0 * CRUSH_M) / G


def travel(t: float) -> float:
    if t <= 0:
        return V * t
    tau = pulse_s()
    return CRUSH_M * math.sin(math.pi * min(t, tau) / (2.0 * tau))


def speed(t: float) -> float:
    if t <= 0:
        return V
    tau = pulse_s()
    return V * math.cos(math.pi * min(t, tau) / (2.0 * tau))


def crush(t: float) -> float:
    return max(0.0, travel(t))


def post_bend(t: float) -> float:
    """The top of the bollard gives a few millimetres under the peak force and springs back."""
    if t <= 0:
        return 0.0
    tau = pulse_s()
    return POST_GIVE_M * math.sin(math.pi * min(t, tau) / tau)


def pitch_deg(t: float) -> float:
    """The car's nose dives as it stops, then settles back."""
    if t <= 0:
        return 0.0
    tau = pulse_s()
    if t < tau:
        return -2.5 * math.sin(math.pi * t / tau)
    return -0.4 * math.exp(-(t - tau) / 0.2) * math.cos(12 * (t - tau))


def bollard_physics() -> dict:
    problems = []
    if not 0.05 <= energy_ratio() <= 0.15:
        problems.append(f"the car carries {energy_ratio():.2f} of the truck test's energy (claim: about a tenth)")
    if not abs(TRUCK_KG - 6800) < 10:
        problems.append("the test truck is not 15,000 lb")
    if POST_BELOW <= POST_ABOVE:
        problems.append("most of the bollard is not underground")
    if not 10 <= mean_g() <= 25:
        problems.append(f"the stop averages {mean_g():.0f} g")
    if POST_GIVE_M > 0.01:
        problems.append("the bollard moves visibly")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "speed_mph": SPEED_MPH, "pulse_ms": round(1000 * pulse_s(), 1),
            "peak_g": round(peak_g(), 1), "mean_g": round(mean_g(), 1), "energy_ratio": round(energy_ratio(), 3),
            "car_kj": round(ke(CAR_KG, SPEED_MPH) / 1000), "truck_kj": round(ke(TRUCK_KG, TRUCK_MPH) / 1000)}


if __name__ == "__main__":
    import json
    print(json.dumps(bollard_physics(), indent=1))
