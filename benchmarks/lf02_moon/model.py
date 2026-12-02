"""Long-form 2 (Artemis I's return): the numbers behind every claim and picture (pure Python).

Artemis I, 11 December 2022 (NASA): the crew module leaves the service module about 20 minutes before entry interface (400,000 ft,
12:20 p.m. EST) at about 11 km/s (24,500 mph); a skip entry: down to about 200,000 ft in two minutes, back up to about 295,000 ft
(Spaceflight Now's pre-entry profile), then the final descent; 11 parachutes from 12:36; splashdown 12:40 p.m. EST west of Baja
California at 20 mph or less. Afterwards: 103 spots of char loss on the Avcoat shield (NASA); root cause (December 2024): gas trapped
in Avcoat that was not permeable enough, during the skip's lower heating. Artemis II (splashdown 10 April 2026): no skip, a shorter
downrange; 9 spots (NASA)."""
from __future__ import annotations

import math

MPH = 2.23694
FT = 0.3048
V_MOON = 11_000.0                 # m/s at entry interface, returning from the Moon
V_LEO = 7_800.0                   # m/s, returning from low orbit (the space station's capsules): about 17,500 mph
SOUND_EI = 300.0                  # m/s, the speed of sound high in the atmosphere (mesopause about 187 K: 274 m/s; 300 is generous)
BIKE_MPH = 15.0
SPLASH_MPH = 20.0
EI_FT = 400_000
SKIP_LOW_FT, SKIP_HIGH_FT = 200_000, 295_000
SKIP_DIVE_S = 120.0
USA_KM = 4_500.0                  # coast to coast, roughly (Los Angeles to New York, great circle 3,940 km; mainland width ~4,500 km)
EI_TO_SPLASH_MIN = 20.0           # 12:20 to 12:40 EST
CHUTES = {"forward bay cover": 3, "drogue": 2, "pilot": 3, "main": 3}
MAIN_FT = 116.0
SHIELD_FT = 16.5
SHIELD_F = 5000.0
SUN_SURFACE_F = 10_000.0
STANDOFF_M = 0.29                 # benchmarks/reentry_shield/reentry_motion.shock_standoff_m(): "about a foot"
CHAR_LOSS_A1, CHAR_LOSS_A2 = 103, 9
TESTS = 121                       # post-flight thermal tests (NASA root cause)
FARTHEST_MI = 268_563


def reentry_gate() -> dict:
    p = []
    mph = V_MOON * MPH
    if not 24_000 <= mph <= 25_500:
        p.append(f"{mph:.0f} mph is not 'twenty-five thousand miles an hour'")
    if V_MOON / SOUND_EI <= 30:
        p.append("not 'more than thirty times the speed of sound'")
    leo = V_LEO * MPH
    if not 17_000 <= leo <= 18_000:
        p.append(f"low-orbit return {leo:.0f} mph is not 'about seventeen thousand'")
    ratio = (V_MOON / V_LEO) ** 2
    if not 1.8 <= ratio <= 2.2:
        p.append(f"energy ratio {ratio:.2f} is not 'about twice'")
    cross_min = USA_KM * 1000 / V_MOON / 60
    if not 6.0 <= cross_min <= 7.5:
        p.append(f"crossing the US takes {cross_min:.1f} min, not 'about seven'")
    if not 0.2 <= STANDOFF_M <= 0.45:
        p.append("shock standoff is not 'about a foot'")
    if not 0.4 <= SHIELD_F / SUN_SURFACE_F <= 0.6:
        p.append("shield is not 'about half as hot as the Sun's surface'")
    if sum(CHUTES.values()) != 11:
        p.append("the parachutes do not add to eleven")
    if not 9 <= CHAR_LOSS_A1 / CHAR_LOSS_A2 <= 12:
        p.append("Artemis II is not 'about ten times less'")
    if not (SKIP_HIGH_FT - SKIP_LOW_FT) <= 100_000:
        p.append("the climb is more than 'almost a hundred thousand feet'")
    return {"status": "FAIL" if p else "PASS", "problems": p, "mph": round(mph), "mach": round(V_MOON / SOUND_EI, 1), "leo_mph": round(leo),
            "energy_ratio": round(ratio, 2), "usa_minutes": round(cross_min, 1), "chutes": sum(CHUTES.values())}


def skip_altitude_ft(s: float) -> float:
    """The skip's shape for the pictures: altitude (ft) against u = 0..1 along the entry (dive, climb, final descent)."""
    if s < 0.18:
        u = s / 0.18
        return EI_FT + (SKIP_LOW_FT - EI_FT) * (0.5 - 0.5 * math.cos(math.pi * u))
    if s < 0.45:
        u = (s - 0.18) / 0.27
        return SKIP_LOW_FT + (SKIP_HIGH_FT - SKIP_LOW_FT) * math.sin(math.pi * u / 2) ** 2
    u = (s - 0.45) / 0.55
    return SKIP_HIGH_FT * (1 - u) ** 1.6


def direct_altitude_ft(s: float) -> float:
    """Artemis II's path for the pictures: one descent, no climb."""
    return EI_FT * (1 - s) ** 1.4


# the skipping stone (the lake shot): (time of each touch in s, distance in m); each hop a little shorter
STONE_HOPS = [(0.0, 0.0), (0.42, 3.0), (0.78, 5.4), (1.08, 7.2), (1.32, 8.5)]
