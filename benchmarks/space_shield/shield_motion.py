"""EP.42 space junk hitting the space station: the model behind every frame and claim (pure Python).

A 1 cm aluminium fragment (1.4 g) hits a station module at 10 km/s (about 22,000 mph, the order of an average orbital-debris
impact in low orbit). The module's skin is guarded by a Whipple shield: a thin aluminium "bumper" sheet (2 mm) held 10 cm off the
pressure wall. The fragment punches through the bumper and shatters into a spreading cloud of fragments and vapour, which spreads
its energy over a wide patch of the wall instead of one point.

The station's "stuffed" Whipple (NASA JSC HVIT): a 2 mm aluminium bumper, 11.4 cm to a 4.8 mm aluminium rear wall, with an MLI
blanket, six layers of Nextel ceramic cloth and six of Kevlar in between; it stops a 1.3 cm aluminium sphere at 7 km/s. The film
shows the spray caught by the cloth layers (they bulge and hold); the wall is not touched.

Time t is seconds from the fragment touching the bumper (t = 0). Lengths in metres."""
from __future__ import annotations

import math

V_IMPACT = 10_000.0               # m/s
D_PELLET = 0.01                   # m, an aluminium sphere
RHO_AL = 2700.0                   # kg/m^3
BUMPER_T = 0.002                  # m
STANDOFF = 0.114                  # m, bumper to rear wall (NASA's stuffed Whipple)
WALL_T = 0.0048                   # m, the aluminium rear wall
MLI_X = 0.045                     # m, the MLI blanket behind the bumper
STUFF_X = 0.058                   # m, the first of the cloth layers
N_NEXTEL, N_KEVLAR = 6, 6
RATED_D, RATED_V = 0.013, 7000.0  # the shield stops a 1.3 cm aluminium sphere at 7 km/s
BULGE_MAX = 0.012                 # m, how far the cloth layers bow back as they catch the spray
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
    """The spray behind the bumper at time t: its front's depth, the radius it has spread to, whether it has reached the cloth
    layers, and the patch it lands on there (its radius)."""
    patch = STUFF_X * math.tan(CLOUD_HALF_ANGLE) + D_PELLET / 2
    if t <= 0:
        return {"front": 0.0, "radius": 0.0, "at_cloth": False, "patch_r": patch}
    front = min(STUFF_X, CLOUD_V_AXIAL * t)
    return {"front": front, "radius": front * math.tan(CLOUD_HALF_ANGLE) + D_PELLET / 2, "at_cloth": CLOUD_V_AXIAL * t >= STUFF_X,
            "patch_r": patch}


def caught(t: float) -> dict:
    """The cloth layers catch the spray: whether it has reached them, and how far they bow (eased in over 30 us)."""
    reach = STUFF_X / CLOUD_V_AXIAL
    if t <= reach:
        return {"reached": False, "bulge": 0.0, "wall_hit": False}
    u = min(1.0, (t - reach) / 30e-6)
    return {"reached": True, "bulge": BULGE_MAX * (1 - (1 - u) ** 3), "wall_hit": False}


def fleck_y(t: float) -> float:
    """The race: the paint fleck's distance (m) at time t (s) from the start, at orbital-debris impact speed."""
    return V_IMPACT * t


def bullet_y(t: float) -> float:
    return BULLET_MS * t


def spread_factor() -> float:
    """How many times larger the area the energy lands on, against the fragment's own cross-section."""
    return (cloud(1.0)["patch_r"] / (D_PELLET / 2)) ** 2


def shield_physics() -> dict:
    problems = []
    mph = V_IMPACT * MPH
    if not 15_000 <= mph <= 25_000:
        problems.append(f"{mph:.0f} mph is not a typical debris impact")
    if V_IMPACT / BULLET_MS < 10:
        problems.append("the 'ten times faster than a bullet' claim fails")
    if STUFF_X + 0.0016 * (N_NEXTEL + N_KEVLAR) + 0.002 + BULGE_MAX >= STANDOFF - WALL_T:
        problems.append("the bowed cloth layers would touch the rear wall")
    if D_PELLET > RATED_D:
        problems.append("the film's junk is bigger than the shield is rated to stop")
    if spread_factor() < 50:
        problems.append("the cloud must spread the hit over a far wider patch")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "mph": round(mph), "mass_g": round(mass_kg() * 1000, 2),
            "energy_kj": round(energy_j() / 1000, 1), "times_bullet": round(V_IMPACT / BULLET_MS, 1), "spread_factor": round(spread_factor())}
