"""EP.43 a spacecraft hitting the air: the model behind every frame and claim (pure Python).

Orion's crew module coming home from the Moon (Artemis I, 11 December 2022) meets the top of the atmosphere at about 11 km/s,
close to 25,000 mph. The air in front of the heat shield cannot get out of the way: it piles up into a shock wave a few tens of
centimetres ahead of the shield and is squeezed and heated to thousands of degrees, hot enough to glow as plasma. The shield's
face, NASA's Avcoat ablator, reaches about 2,760 C (5,000 F); the cabin behind it stays at room temperature.

Geometry (NASA): a 5.03 m (16.5 ft) diameter crew module, about 3.3 m tall; the heat shield is a shallow spherical cap whose
radius is 1.2 diameters (the Apollo shape, scaled); the backshell is a cone at 32.5 degrees to the axis.

Time t is seconds of film-simulated flight from frame 0. Lengths in metres; the capsule's centre is the origin, flying toward +y
along a shallow descent; the Earth's centre is straight down (-z)."""
from __future__ import annotations

import math

V_ENTRY = 11_000.0                # m/s at entry interface (Artemis I: about 24,500 mph)
MPH = 2.23694
D_CAPSULE = 5.03                  # m, the heat shield's diameter (16.5 ft)
H_CAPSULE = 3.30                  # m
R_SHIELD = 1.2 * D_CAPSULE        # m, the heat shield's spherical radius
CONE_HALF = math.radians(32.5)    # the backshell's half-angle
ALT_OPENING = 95_000.0            # m, the opening's altitude: the plasma has just lit
GAMMA = math.radians(-6.0)        # flight-path angle (the shallow skip-entry corridor)
ATTACK = math.radians(17.0)       # angle of attack: the offset centre of mass tips the shield so it lifts
SHIELD_C = 2760.0                 # deg C, the shield's face at its hottest (NASA: about 5,000 F)
SHOCK_K = 0.78                    # Billig: standoff about 0.78 R_nose (rho_inf / rho_shock) for a sphere-cap
DENSITY_RATIO = 1.0 / 16.0        # density across a strong shock in hot, dissociating air
BULLET_MS = 900.0


def speed_mph() -> float:
    return V_ENTRY * MPH


def shock_standoff_m() -> float:
    """Distance from the shield's face to the bow shock (Billig's correlation for a blunt cap)."""
    return SHOCK_K * R_SHIELD * DENSITY_RATIO


def sound_speed(alt_m: float) -> float:
    """US Standard Atmosphere 1976, 86-100 km: about 186 K at the mesopause; enough for a Mach number."""
    t = 186.9 if alt_m >= 80_000 else 220.0
    return math.sqrt(1.4 * 287.05 * t)


def mach(alt_m: float = ALT_OPENING) -> float:
    return V_ENTRY / sound_speed(alt_m)


def glow(t: float, lit_at: float) -> float:
    """The plasma's brightness 0..1: already burning at frame 0, flaring as the line says "hits"."""
    base = 0.4
    if t < lit_at:
        return base
    return min(1.0, base + 0.6 * (1 - math.exp(-(t - lit_at) / 0.35)))


def flight(t: float) -> tuple[float, float]:
    """Distance flown (m) and altitude lost (m) in t seconds of real time."""
    s = V_ENTRY * t
    return s * math.cos(GAMMA), -s * math.sin(GAMMA)


def reentry_physics() -> dict:
    problems = []
    mph = speed_mph()
    if not 24_000 <= mph <= 25_500:
        problems.append(f"{mph:.0f} mph is not 'twenty-five thousand miles an hour'")
    d = shock_standoff_m()
    if not 0.15 <= d <= 0.5:
        problems.append(f"shock standoff {d:.2f} m outside a blunt capsule's tens of centimetres")
    m = mach()
    if m < 30:
        problems.append(f"Mach {m:.0f}: the entry is hypersonic beyond Mach 30")
    if not 2600 <= SHIELD_C <= 2800:
        problems.append("shield temperature differs from NASA's about 5,000 F")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "mph": round(mph), "mach": round(m, 1),
            "shock_standoff_m": round(d, 3), "bullets": round(V_ENTRY / BULLET_MS, 1), "shield_f": round(SHIELD_C * 9 / 5 + 32)}
