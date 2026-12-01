"""EP.42 space junk hitting the space station: the model behind every frame and claim (pure Python).

A 1 cm aluminium fragment (1.4 g) hits a station module at 10 km/s (about 22,000 mph, the order of an average orbital-debris
impact in low orbit). The module's skin is guarded by a Whipple shield: a thin aluminium "bumper" sheet (2 mm) held 10 cm off the
pressure wall. The fragment punches through the bumper and shatters into a spreading cloud of fragments and vapour, which spreads
its energy over a wide patch of the wall instead of one point.

Time t is seconds from the fragment touching the bumper (t = 0). Lengths in metres."""
from __future__ import annotations

import math

V_IMPACT = 10_000.0               # m/s
D_PELLET = 0.01                   # m, an aluminium sphere
RHO_AL = 2700.0                   # kg/m^3
BUMPER_T = 0.002                  # m
STANDOFF = 0.10                   # m, bumper to wall
CLOUD_HALF_ANGLE = math.radians(35.0)   # the debris cloud's cone (hypervelocity tests: roughly 30-45 degrees)
CLOUD_V_AXIAL = 0.9 * V_IMPACT    # the cloud's leading edge keeps most of the speed
MPH = 2.23694
BULLET_MS = 900.0                 # a rifle bullet, for comparison


def mass_kg() -> float:
    return RHO_AL * math.pi / 6.0 * D_PELLET ** 3


def energy_j() -> float:
    return 0.5 * mass_kg() * V_IMPACT ** 2


def pellet_x(t: float) -> float:
    """The fragment's front, along the impact axis: x = 0 at the bumper's outer face, + toward the wall. Before t = 0 it flies in;
    after, its remains travel on as the cloud's front."""
    return V_IMPACT * t if t < 0 else CLOUD_V_AXIAL * t


def cloud(t: float) -> dict:
    """The debris cloud behind the bumper at time t: its front's depth, the radius it has spread to, whether it has reached the
    wall, and the patch it spreads over on the wall (its radius)."""
    if t <= 0:
        return {"front": 0.0, "radius": 0.0, "at_wall": False, "wall_patch_r": 0.0}
    front = min(STANDOFF, CLOUD_V_AXIAL * t)
    r = front * math.tan(CLOUD_HALF_ANGLE) + D_PELLET / 2
    return {"front": front, "radius": r, "at_wall": CLOUD_V_AXIAL * t >= STANDOFF, "wall_patch_r": STANDOFF * math.tan(CLOUD_HALF_ANGLE) + D_PELLET / 2}


def spread_factor() -> float:
    """How many times larger the area the energy lands on, against the fragment's own cross-section."""
    return (cloud(1.0)["wall_patch_r"] / (D_PELLET / 2)) ** 2


def shield_physics() -> dict:
    problems = []
    mph = V_IMPACT * MPH
    if not 15_000 <= mph <= 25_000:
        problems.append(f"{mph:.0f} mph is not a typical debris impact")
    if V_IMPACT / BULLET_MS < 10:
        problems.append("the 'ten times faster than a bullet' claim fails")
    if spread_factor() < 100:
        problems.append("the cloud must spread the hit over a far wider patch")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "mph": round(mph), "mass_g": round(mass_kg() * 1000, 2),
            "energy_kj": round(energy_j() / 1000, 1), "times_bullet": round(V_IMPACT / BULLET_MS, 1), "spread_factor": round(spread_factor())}
