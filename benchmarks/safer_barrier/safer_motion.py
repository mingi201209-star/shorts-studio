"""EP.45 a race car hitting the wall at full speed: the model behind every frame and claim (pure Python).

A stock car (generic: no markings) at about 180 mph (80 m/s) turns into the outside wall of a banked oval at 15 degrees. The wall
wears a SAFER barrier (Steel And Foam Energy Reduction; University of Nebraska-Lincoln, first used at Indianapolis in 2002): a skin
of four welded rectangular steel tubes in modules about 20 ft (6.1 m) long, standing about 2 ft (0.6 m) off the concrete wall on
blocks of closed-cell polystyrene foam. On a hit the steel skin bends back into the foam and spreads the load over several
modules, so the car stops moving toward the wall over a longer distance: a longer stop is a gentler one.

Here the hit's sideways speed (into the wall) is stopped by the car's crush alone against bare concrete, or by the car's crush plus
the barrier's give with SAFER. A half-sine pulse of force over the stopping distance gives the peak and the mean deceleration.

Time t is seconds from the moment of contact. Lengths in metres. The barrier's face is the plane y = 0 (the track on y < 0), x
along the wall in the car's direction, z up from the track at the wall."""
from __future__ import annotations

import math

G = 9.81
MPH = 0.44704
SPEED_MPH = 180.0
V = SPEED_MPH * MPH                      # 80.5 m/s
ANGLE_DEG = 15.0
CAR_L, CAR_W, CAR_H = 5.0, 1.95, 1.2     # a stock car (about 16.4 ft long, 6.4 ft wide)
CAR_MASS_KG = 1550.0                     # about 3,400 lb with its driver
CRUSH_M = 0.35                           # the car's own side crush in a hard hit
BARRIER_GIVE_M = 0.45                    # the steel skin's travel back into the foam (the stand-off is 0.6 m)
STANDOFF_M = 0.6
MODULE_M = 6.1                           # a module: 20 ft of tubes
SPREAD_M = 5.5                           # the bend reaches about a module either side of the hit
BANK_DEG = 12.0
SLIDE_DECEL = 0.7 * G                    # scraping along the wall afterwards
FRICTION_IMPULSE = 0.3                   # the wall's scrape takes 30% of the sideways change off the forward speed


def v_normal() -> float:
    return V * math.sin(math.radians(ANGLE_DEG))


def v_along() -> float:
    return V * math.cos(math.radians(ANGLE_DEG))


def stop_distance(safer: bool = True) -> float:
    return CRUSH_M + (BARRIER_GIVE_M if safer else 0.0)


def pulse_s(safer: bool = True) -> float:
    """Duration of the half-sine pulse that stops the sideways speed within the stopping distance."""
    return math.pi * stop_distance(safer) / (2.0 * v_normal())


def peak_g(safer: bool = True) -> float:
    return math.pi * v_normal() ** 2 / (4.0 * stop_distance(safer)) / G


def mean_g(safer: bool = True) -> float:
    return v_normal() ** 2 / (2.0 * stop_distance(safer)) / G


BARE_REBOUND_M = 0.3                     # off bare concrete the car bounces back off the wall


def into_wall(t: float, safer: bool = True) -> float:
    """How far the car's wall side has gone past the wall's resting face (m): negative before contact."""
    vn, tau, s = v_normal(), pulse_s(safer), stop_distance(safer)
    if t <= 0:
        return vn * t
    if t <= tau:
        return s * math.sin(math.pi * t / (2.0 * tau))
    if not safer:
        return s - BARE_REBOUND_M * (1.0 - math.exp(-(t - tau) / 0.06))
    return barrier_give(t) + (s - BARRIER_GIVE_M)


def barrier_give(t: float, safer: bool = True) -> float:
    """The steel skin's bend at the hit (m): it follows the car in, then springs most of the way back over half a second."""
    tau = pulse_s()
    if t <= 0 or not safer:
        return 0.0
    if t <= tau:
        return BARRIER_GIVE_M * math.sin(math.pi * t / (2.0 * tau)) ** 1.2
    return BARRIER_GIVE_M * (0.12 + 0.88 * math.exp(-(t - tau) / 0.18))


def car_crush(t: float, safer: bool = True) -> float:
    return max(0.0, min(CRUSH_M, into_wall(t, safer) - barrier_give(t, safer))) if t > 0 else 0.0


def yaw_deg(t: float, safer: bool = True) -> float:
    """Heading toward the wall: 15 degrees in, swung parallel by the hit, then away as the car rides off the wall (further and
    faster off bare concrete, which throws the car back)."""
    tau = pulse_s(safer)
    if t <= 0:
        return ANGLE_DEG
    if t <= 3 * tau:
        return ANGLE_DEG * math.cos(math.pi * t / (6.0 * tau))
    return (-2.5 if safer else -9.0) * (1.0 - math.exp(-(t - 3 * tau) / (0.25 if safer else 0.12)))


def speed_along(t: float, safer: bool = True) -> float:
    tau = pulse_s(safer)
    dv = FRICTION_IMPULSE * v_normal()
    if t <= 0:
        return v_along()
    if t <= tau:
        return v_along() - dv * t / tau
    return max(0.0, v_along() - dv - SLIDE_DECEL * (t - tau))


def x_along(t: float, safer: bool = True) -> float:
    """The contact corner's distance along the wall from the point of contact (m)."""
    if t <= 0:
        return v_along() * t
    n = 40
    h = t / n
    return sum(speed_along((k + 0.5) * h, safer) for k in range(n)) * h


def deflection_params(t: float) -> tuple[float, float, float]:
    """(the bend at the hit, the x it is centred on, the corner's x now) for deflection_from()."""
    tau = pulse_s()
    return barrier_give(t), x_along(min(t, tau)), x_along(t)


def deflection_from(p: tuple[float, float, float], x: float) -> float:
    g, xc, xnow = p
    if g <= 0:
        return 0.0
    d = (x - xc) / SPREAD_M
    tail = math.exp(-((x - xnow) / SPREAD_M) ** 2) if xnow > xc else 0.0       # the car still leaning on the skin as it slides
    return max(g * math.exp(-d * d), 0.6 * g * tail if x <= xnow + SPREAD_M else 0.0)


def deflection_at(x: float, t: float) -> float:
    """The barrier's bend at a point x along the wall: largest at the hit, spreading over about two modules, and following the car's
    corner a little as it scrapes on."""
    return deflection_from(deflection_params(t), x)


def sparks_on(t: float) -> bool:
    return t > 0 and speed_along(t) > 5.0


def safer_physics() -> dict:
    problems = []
    if not 1.4 <= peak_g(False) / peak_g(True) <= 3.0:
        problems.append(f"SAFER lowers the peak only {peak_g(False) / peak_g(True):.2f}x")
    if BARRIER_GIVE_M >= STANDOFF_M:
        problems.append("the skin travels farther than its stand-off")
    if abs(into_wall(pulse_s()) - stop_distance()) > 1e-9:
        problems.append("the sideways stop does not end at the stopping distance")
    if not 50 <= peak_g(False) <= 140:
        problems.append(f"bare-wall peak {peak_g(False):.0f} g outside the 50-140 g of hard measured hits")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "speed_mph": SPEED_MPH, "angle_deg": ANGLE_DEG,
            "v_into_wall_mps": round(v_normal(), 2), "pulse_ms_concrete": round(1000 * pulse_s(False), 1), "pulse_ms_safer": round(1000 * pulse_s(True), 1),
            "peak_g_concrete": round(peak_g(False), 1), "peak_g_safer": round(peak_g(True), 1), "mean_g_concrete": round(mean_g(False), 1),
            "mean_g_safer": round(mean_g(True), 1)}


if __name__ == "__main__":
    import json
    print(json.dumps(safer_physics(), indent=1))
    for t in (-0.1, 0.0, 0.02, 0.06, 0.1, 0.3, 0.6):
        print(t, round(into_wall(t), 3), round(barrier_give(t), 3), round(yaw_deg(t), 2), round(x_along(t), 2), round(speed_along(t), 1))
