"""EP.44 a rocket's fire hitting its own launch pad: the model behind every frame and claim (pure Python).

A heavy-lift rocket of NASA's SLS class on a launch pad like Kennedy's 39B (generic: no markings). The pad's sound suppression
system starts flowing about 20 s before liftoff (NASA): water pours onto the flame deflector, into the mobile launcher's flame hole
and onto its blast deck, about 400,000 gallons at liftoff (NASA). The core stage's four engines light about 6.4 s before T-0; the
two solid boosters light at T-0, and the rocket rises.

Rocket (NASA): core stage 8.4 m (27.6 ft) across and 64.6 m (212 ft) tall; boosters 3.7 m (12 ft) across and 54 m (177 ft) tall;
98 m (322 ft) in all; 8.8 million pounds of thrust at liftoff; about 2.6 million kg (5.75 million lb) at liftoff.

Time t is seconds from T-0 (booster ignition). Lengths in metres; the rocket's base at the launcher's deck is the origin, z up."""
from __future__ import annotations

import math

G = 9.81
LBF = 4.448222
LB = 0.45359237
THRUST_LIFTOFF_LBF = 8.8e6
MASS_LIFTOFF_LB = 5.75e6
CORE_D, CORE_H = 8.4, 64.6
SRB_D, SRB_H = 3.7, 54.0
STACK_H = 98.0
CORE_IGNITION_T = -6.4                 # the four RS-25s light first
WATER_START_T = -20.0                  # the sound suppression water flows from about T-20 s (NASA)
WATER_GALLONS = 400_000                # at liftoff (NASA)
DECK_Z = 0.0                           # the launcher's blast deck
DECK_ABOVE_PAD = 7.6                   # the launcher stands on its pedestals about 25 ft over the pad
THRUST_RISE_S = 0.25                   # the boosters' thrust builds in about a quarter of a second


def thrust_n(t: float) -> float:
    core = 0.0 if t < CORE_IGNITION_T else 2.0e6 * LBF * min(1.0, (t - CORE_IGNITION_T) / 3.0)
    srb = 0.0 if t < 0 else (THRUST_LIFTOFF_LBF - 2.0e6) * LBF * min(1.0, t / THRUST_RISE_S)
    return core + srb


def mass_kg() -> float:
    return MASS_LIFTOFF_LB * LB


def accel_liftoff() -> float:
    return THRUST_LIFTOFF_LBF * LBF / mass_kg() - G


def height(t: float) -> float:
    """The rocket's rise: held down until T-0, then (thrust/mass - g) once the boosters reach full thrust."""
    if t <= 0:
        return 0.0
    a = accel_liftoff()
    if t < THRUST_RISE_S:                    # rising thrust: only lifts once the thrust passes the weight
        return 0.0 if t * THRUST_LIFTOFF_LBF / THRUST_RISE_S < MASS_LIFTOFF_LB else 0.5 * a * (t - THRUST_RISE_S * MASS_LIFTOFF_LB / THRUST_LIFTOFF_LBF) ** 2
    t0 = THRUST_RISE_S * MASS_LIFTOFF_LB / THRUST_LIFTOFF_LBF
    return 0.5 * a * (t - t0) ** 2


def flame(t: float) -> float:
    """The exhaust's strength 0..1 at the deck: the core's flame, then the boosters' on T-0."""
    core = 0.0 if t < CORE_IGNITION_T else 0.3 * min(1.0, (t - CORE_IGNITION_T) / 1.5)
    srb = 0.0 if t < 0 else 0.7 * (1 - math.exp(-t / 0.12))
    return core + srb


def cloud_radius(t: float) -> float:
    """The steam cloud's reach from the flame trench's mouth (m): growing from the core's lighting, then fast once the boosters fire."""
    a = 0.0 if t < CORE_IGNITION_T else 14.0 * math.sqrt(max(0.0, t - CORE_IGNITION_T))
    b = 0.0 if t < 0 else 60.0 * (1 - math.exp(-t / 2.5))
    return a + b


def water_on(t: float) -> bool:
    return t >= WATER_START_T


def launch_physics() -> dict:
    problems = []
    twr = THRUST_LIFTOFF_LBF / MASS_LIFTOFF_LB
    if not 1.3 <= twr <= 1.7:
        problems.append(f"thrust-to-weight {twr:.2f} outside a heavy rocket's 1.3-1.7")
    if abs(CORE_H + 0 - 64.6) > 0.1 or abs(STACK_H - 98.0) > 0.1:
        problems.append("rocket sizes differ from NASA's")
    t_clear = next(k / 100 for k in range(1, 3000) if height(k / 100) >= 120.0)
    if not 5.0 <= t_clear <= 9.0:
        problems.append(f"clears a 120 m tower at T+{t_clear:.1f} s (SLS: about 7 s)")
    if height(-1.0) != 0.0 or height(0.05) != 0.0:
        problems.append("the rocket rises before the boosters can lift it")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "thrust_to_weight": round(twr, 2),
            "accel_g": round(accel_liftoff() / G, 2), "tower_clear_s": t_clear, "water_gallons": WATER_GALLONS}
