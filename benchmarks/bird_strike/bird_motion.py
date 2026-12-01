"""EP.40 bird strike: the model behind every frame and claim (pure Python).

A twin-engine airliner climbing out at 165 knots (85 m/s) after takeoff, its engines at takeoff power. A big high-bypass turbofan:
a 3.0 m fan of 22 wide-chord blades turning 2,400 rpm, so the blade tips move at 377 m/s, faster than sound at sea level. A Canada
goose of 3.65 kg (8 lb, the largest single bird the FAA's ingestion rule asks of the biggest engines, 14 CFR 33.76) flies at the
plane at 15 m/s, 20 degrees off head-on, into the left engine.

Time t is seconds from the moment the goose's centre reaches the fan's face (t = 0). Everything is in the plane's frame: +y forward,
+x to the right wing, +z up; the left engine's fan face is the origin of the engine frame."""
from __future__ import annotations

import math

G = 9.81
V_AIR = 85.0                      # m/s, the climb-out speed (165 kt)
CLIMB_DEG = 8.0                   # the climb's flight path angle
ALT0 = 120.0                      # m above the airfield at t = 0
FAN_D = 3.0                       # m
BLADES = 22
N1_RPM = 2400.0                   # the fan's speed at takeoff power
HUB_R = 0.55                      # m, the spinner's base
INLET_L = 2.2                     # m, from the inlet lip to the fan face
GOOSE_KG = 3.65                   # the FAA's large bird for the biggest inlets (8.03 lb)
GOOSE_LEN = 0.8                   # m, beak to tail
GOOSE_SPAN = 1.6                  # m
GOOSE_V = 15.0                    # m/s, its own flying speed
GOOSE_HEADING = 20.0              # degrees off head-on (it comes from the inboard side)
GOOSE_HIT = (-0.35, 0.0, 0.9)     # where its centre meets the blades (engine frame): mid-span on the upper blades, r = 0.97 m
SPEED_OF_SOUND = 340.3            # m/s at sea level
ENGINE = (-9.6, 4.0, -2.9)        # the left engine's fan face in the plane's frame (slung under and ahead of the wing)


def tip_speed() -> float:
    return math.pi * FAN_D * N1_RPM / 60.0


def tip_mach() -> float:
    return tip_speed() / SPEED_OF_SOUND


def fan_angle(t: float) -> float:
    """The fan's turn (radians) at time t (it turns clockwise seen from the front: negative about +y)."""
    return -2 * math.pi * N1_RPM / 60.0 * t


def closing_speed() -> float:
    """How fast the goose comes at the fan in the plane's frame: the plane's speed plus the part of the goose's flying toward it."""
    return V_AIR + GOOSE_V * math.cos(math.radians(GOOSE_HEADING))


def goose(t: float) -> dict:
    """The goose's centre in the engine frame (it drifts in from the inboard side at its heading) and its wings' beat (3 beats a
    second)."""
    vc = closing_speed()
    vx = -GOOSE_V * math.sin(math.radians(GOOSE_HEADING))
    hx, hy, hz = GOOSE_HIT
    return {"x": hx + vx * t, "y": hy - vc * t, "z": hz, "flap": math.sin(2 * math.pi * 3.0 * t + 0.6), "ahead_m": -vc * t}


def blade_passing_s(radius: float | None = None) -> float:
    """Time between one blade and the next past a point (the same at every radius): one turn over the blade count."""
    return 60.0 / N1_RPM / BLADES


def slices() -> float:
    """How many blades cut through the goose while it passes the fan face (its length at the closing speed)."""
    return (GOOSE_LEN / closing_speed()) / blade_passing_s()


def m_hub_ok() -> bool:
    r = math.hypot(GOOSE_HIT[0], GOOSE_HIT[2])
    return HUB_R + 0.2 < r < FAN_D / 2 - 0.2


def climb(t: float) -> dict:
    """The plane's distance along its path and its height above the airfield at time t."""
    s = V_AIR * t
    return {"s": s, "alt": ALT0 + s * math.sin(math.radians(CLIMB_DEG))}


# ---------------------------------------------------------------------------------------------------------------- the rest of the film
HIT_BLADES = 7                    # the blades that cut through the goose (round(slices()))
CASE_R = FAN_D / 2 + 0.06         # the fan case's liner
BELT_R = (1.62, 1.76)             # the Kevlar belt wrapped round the case (inner, outer radius)
CANNON_V = 100.0                  # m/s, the air cannon's bird, about the speed of a plane at takeoff
CANNON_L = 14.0                   # m, from the muzzle to the fan face in the test cell
SPOOL_DOWN_S = 6.0                # the wrecked engine's fan running down after it is shut off (time constant)


def blades_hit(t: float) -> int:
    """How many blades have passed through the goose by time t (0 before it reaches the fan)."""
    if t <= 0:
        return 0
    return min(HIT_BLADES, int(t / blade_passing_s()) + 1)


def fragment(t: float) -> dict:
    """A blade tip's piece released at t = 0 flies off at the tip speed along the tangent until the case's liner stops it."""
    r0 = FAN_D / 2 - 0.02
    if t <= 0:
        return {"x": 0.0, "z": r0, "r": r0, "caught": False}
    s = tip_speed() * t
    r = math.hypot(r0, s)
    if r >= CASE_R:
        s = math.sqrt(CASE_R ** 2 - r0 ** 2)
        return {"x": -s, "z": r0, "r": CASE_R, "caught": True}
    return {"x": -s, "z": r0, "r": r, "caught": False}


def cannon_bird(t: float) -> float:
    """The cannon's bird: metres ahead of the fan face at time t after the shot (it reaches the fan at CANNON_L / CANNON_V)."""
    return CANNON_L - CANNON_V * max(0.0, t)


def fan_rpm_cell(t: float, wrecked_at: float | None) -> float:
    """The test engine's fan speed: takeoff power, running down after the large bird wrecks it and it is shut off."""
    if wrecked_at is None or t <= wrecked_at:
        return N1_RPM
    return N1_RPM * math.exp(-(t - wrecked_at) / SPOOL_DOWN_S)


def thrust_frac(u: float) -> float:
    """The flock test's thrust as a share of takeoff thrust over the shot (u 0..1): it drops after the hit but must stay at or above
    three quarters (14 CFR 33.76(c): no more than a sustained 25 % loss)."""
    return 1.0 - 0.22 * min(1.0, max(0.0, (u - 0.2) / 0.4))


def bird_physics() -> dict:
    problems = []
    if not 1.0 < tip_mach() < 1.5:
        problems.append(f"the fan tips at Mach {tip_mach():.2f}, not supersonic as a big fan's are at takeoff")
    if not 3.0 <= GOOSE_KG <= 3.7:
        problems.append(f"a {GOOSE_KG} kg goose is not the FAA's large bird (3.65 kg)")
    if not m_hub_ok():
        problems.append("the goose does not meet the blades between the hub and the tips")
    if round(slices()) != HIT_BLADES:
        problems.append(f"{slices():.1f} blades through the goose, the film shows {HIT_BLADES}")
    if not fragment(0.01)["caught"] or BELT_R[0] <= CASE_R:
        problems.append("the tip's piece is not stopped by the case inside the Kevlar belt")
    if thrust_frac(1.0) < 0.75:
        problems.append("the flock test's thrust falls below three quarters")
    if not 2.0 <= slices() <= 8.0:
        problems.append(f"{slices():.1f} blades through the goose")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "tip_speed_ms": round(tip_speed(), 1),
            "tip_mph": round(tip_speed() * 2.23694), "tip_mach": round(tip_mach(), 2), "closing_ms": round(closing_speed(), 1),
            "blade_passing_ms": round(1000 * blade_passing_s(), 3), "slices": round(slices(), 1), "goose_lb": round(GOOSE_KG / 0.45359, 2)}
