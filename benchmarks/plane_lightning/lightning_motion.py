"""EP.41 lightning strike on an airliner: the model behind every frame and claim (pure Python).

An airliner cruising through a storm at 250 m/s, a lightning flash hits it: the leader attaches at the nose (the radome's tip and
its metal strips) and leaves from the tail, so for a moment the plane is part of the bolt. A flash is several return strokes in
under half a second; each peaks at about 30,000 amps (a typical strike), and the current runs through the plane's metal skin, which
works as a Faraday cage around the cabin. Airliners are hit about once a year on average.

Time t is seconds from the first return stroke (t = 0)."""
from __future__ import annotations

import math

V_AIR = 250.0                     # m/s, cruise
STROKES = (0.0, 0.055, 0.13, 0.31)  # the flash's return strokes (s)
STROKE_DECAY = 0.012              # s, each stroke's current falls off this fast
PEAK_KA = 30.0                    # a typical stroke's peak current (kA)
FLASH_END = 0.45                  # s, the channel stops glowing
STRIKES_PER_YEAR = 1.0            # an airliner is hit about once a year
TEST_KA = 200.0                   # the certification test's first stroke (SAE ARP5412 waveform A: 200,000 amps)
NOSE = (0.0, 22.0, 1.2)           # the radome's tip (the plane's frame, as EP.40's airliner)
TAIL = (0.0, -55.0, 2.0)          # the tail cone


def current_ka(t: float) -> float:
    """The current through the plane at time t (kA): the strokes' sum, each a fast rise and an exponential fall."""
    i = 0.0
    for s in STROKES:
        if t >= s:
            i += PEAK_KA * (0.75 if s else 1.0) * math.exp(-(t - s) / STROKE_DECAY)
    return i


def glow(t: float) -> float:
    """How bright the bolt's channel is (0..1): bright on each stroke, a dimmer glow between them, gone after the flash."""
    if t < 0 or t > FLASH_END:
        return 0.0
    return min(1.0, 0.18 + current_ka(t) / PEAK_KA)


def attached(t: float) -> bool:
    return 0.0 <= t <= FLASH_END


def lightning_physics() -> dict:
    problems = []
    if not 20.0 <= PEAK_KA <= 40.0:
        problems.append(f"{PEAK_KA} kA is not a typical stroke")
    if TEST_KA < 5 * PEAK_KA:
        problems.append("the lab's test stroke must be far bigger than a typical one (200 kA)")
    if not FLASH_END < 1.0 or len(STROKES) < 3:
        problems.append("a flash is several strokes in under a second")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "peak_ka": PEAK_KA, "strokes": len(STROKES),
            "flash_s": FLASH_END, "strikes_per_year": STRIKES_PER_YEAR,
            "test_ka": TEST_KA}
