"""EP.51 a car clipping a tree with one corner (the small-overlap crash): a planar model, the car a rigid body (mass, yaw inertia)
whose front-left corner crushes plastically against a rigid round trunk.

Crash tests now hit just that corner: the IIHS small-overlap test (since 2012) runs a car at 40 mph into a rigid barrier with a
rounded edge, like a pole or a tree, overlapping a quarter of its front. The car's two crash rails (the long beams that crush to absorb a
frontal crash) sit inboard of that quarter: the trunk passes outside the left rail, so only the corner meets it: the bumper's end and the
fender (soft), then the wheel. Two cars:
- "old": behind the wheel there is nothing to stop it but the hinge pillar: the wheel is shoved straight back toward the driver's feet,
  and the car stops on the trunk;
- "new": the corner is built to push the wheel outward and steer the car off the trunk: once the wheel is reached, part of the force
  turns sideways, the car moves out past the trunk and glances off, still rolling.
Car frame: x right, y forward (nose +y), the driver (left-hand drive) on -x. The trunk at world (XT, YT); the car starts heading +y
with its left corner overlapping the trunk by OVERLAP."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

MPH = 0.44704
V0 = 40 * MPH                       # the test's speed
M = 1500.0
I_Z = M * (4.0 ** 2 + 1.6 ** 2) / 12.0
HW = 0.804                          # the model car's half-width
NOSE = 1.926
RAIL_X = 0.38                       # the crash rails' centre lines (±), inboard of the corner
RAIL_W = 0.09
R_TREE = 0.16
OVERLAP = 0.36                      # how much of the front (from the left edge) meets the trunk: about a fifth to a quarter of it
WHEEL_C = 0.38                      # crush depth at which the trunk reaches the front wheel
F_CORNER = 90e3                     # bumper end and fender crushing
F_WHEEL = 400e3                     # the wheel shoved back into the hinge pillar and sill (old)
F_NEW_BACK, F_NEW_SIDE = 230e3, 260e3   # the new corner: the wheel deflected outward, the car pushed sideways off the trunk
SIDE_CRUSH = 0.7                    # new: the corner folds inward this much per metre of crush once the wheel is reached
PILLAR_C, F_PILLAR = 0.95, 1.5e6    # old: the trunk reaching the hinge pillar and cabin floor (rigid)
C_YAW = 4.0e4                       # the tyres resisting the car's spin (N m s)
ROLL_DECEL = 0.45 * 9.81            # after it glances off, the tyres scrubbing (front-left wheel bent)
DT = 2e-5
DURATION = 2.0
XT, YT = 0.0, 0.0                   # the trunk's centre (world)


def start_x() -> float:
    """The car's centre line so that its left edge overlaps the trunk by OVERLAP (the trunk's inner edge OVERLAP inside the edge)."""
    return XT + R_TREE + (HW - OVERLAP)


@lru_cache(maxsize=4)
def simulate(kind: str = "old") -> list[dict]:
    cx, cy, psi = start_x(), YT - NOSE - R_TREE, 0.0           # the nose touching the trunk at t = 0
    vx, vy, om = 0.0, V0, 0.0
    y_front = NOSE                                             # the corner's crushed front (car frame), plastic
    side = 0.0                                                 # new: how far the left side at the corner has folded inward
    out, t, k_out = [], 0.0, 0
    contact_ended = None
    peak = 0.0
    n = int(DURATION / DT)
    for i in range(n + 1):
        c, s = math.cos(psi), math.sin(psi)
        dx, dy = XT - cx, YT - cy
        px, py = c * dx + s * dy, -s * dx + c * dy                # the trunk in the car's frame
        fx = fy = 0.0
        in_contact = px + R_TREE > -HW + 0.3 * side - 0.02 and py - R_TREE <= y_front + 1e-9 and py > -2.0
        if in_contact and contact_ended is None:
            if py - R_TREE < y_front and kind == "new" and NOSE - y_front >= WHEEL_C:
                side += SIDE_CRUSH * (y_front - (py - R_TREE))
            y_front = min(y_front, py - R_TREE)
            crush = NOSE - y_front
            # the corner only crushes while the car is still moving into the trunk
            vrel_y = -(-s * vx + c * vy) + (om * px)               # the trunk's speed toward the car's front, car frame
            if vrel_y < 0:
                if crush < WHEEL_C:
                    fy = F_CORNER
                elif kind == "old":
                    fy = F_WHEEL if crush < PILLAR_C else F_PILLAR
                else:
                    fy, fx = F_NEW_BACK, F_NEW_SIDE
            if px + R_TREE < -HW + 0.3 * side + 0.005:          # (behind the folded corner the door's skin dents, no more)                          # the trunk has passed outside the car's side: it glanced off
                contact_ended = t
                fx = fy = 0.0
        elif contact_ended is None and t > 0.01 and py - R_TREE > y_front + 0.01:
            contact_ended = t
        # forces in the car frame: fy backward (-y), fx outward (+x, away from the trunk); applied at the contact point
        Fx_c, Fy_c = fx, -fy
        ax_w = (c * Fx_c - s * Fy_c) / M
        ay_w = (s * Fx_c + c * Fy_c) / M
        cpx, cpy = px + R_TREE * 0.6, y_front
        mz = cpx * Fy_c - cpy * Fx_c - C_YAW * om
        speed = math.hypot(vx, vy)
        if fx == 0.0 and fy == 0.0 and t > 0.005 and speed > 1e-3:        # off the trunk: the tyres scrubbing
            ax_w -= ROLL_DECEL * vx / speed
            ay_w -= ROLL_DECEL * vy / speed
            om *= math.exp(-2.5 * DT)
        peak = max(peak, math.hypot(Fx_c, Fy_c))
        if i % 50 == 0:
            out.append({"t": round(t, 6), "x": cx, "y": cy, "psi": psi, "vx": vx, "vy": vy, "om": om, "speed": speed,
                        "crush": NOSE - y_front, "side": side, "tree_car": (px, py), "f_kn": math.hypot(Fx_c, Fy_c) / 1000,
                        "contact": contact_ended is None and (fx != 0.0 or fy != 0.0)})
        vx += ax_w * DT
        vy += ay_w * DT
        om += mz / I_Z * DT
        if contact_ended is None and math.hypot(vx, vy) < 0.05 and t > 0.02:     # stopped on the trunk
            vx = vy = om = 0.0
        if fx == 0.0 and fy == 0.0 and math.hypot(vx, vy) < ROLL_DECEL * DT * 2:
            vx = vy = 0.0
            om = 0.0
        cx += vx * DT
        cy += vy * DT
        psi += om * DT
        t += DT
    out[0]["peak_kn"] = round(peak / 1000, 1)
    out[0]["contact_ended"] = contact_ended
    return out


def state(t: float, kind: str = "old") -> dict:
    s = simulate(kind)
    i = min(len(s) - 1, max(0, int(round(t / (DT * 50)))))
    return s[i]


def wheel_shove(crush: float, kind: str = "old") -> tuple[float, float]:
    """The front-left wheel: how far it is shoved back (m) and steered outward (radians) at this crush depth."""
    past = max(0.0, crush - WHEEL_C)
    if kind == "old":
        return min(0.48, past * 0.95), math.radians(6.0) * min(1.0, past / 0.3)
    return min(0.12, past * 0.4), math.radians(32.0) * min(1.0, past / 0.2)


def summary(kind: str = "old") -> dict:
    s = simulate(kind)
    end = s[-1]
    first = next((x for x in s if x["crush"] >= WHEEL_C), None)
    stop = next((x for x in s if x["speed"] < 0.05 and x["t"] > 0.02), None)
    return {"kind": kind, "speed_mph": 40, "rails_miss": XT + R_TREE < start_x() - RAIL_X - RAIL_W / 2 - 0.0 and True,
            "overlap_frac": round(OVERLAP / (2 * HW), 3), "peak_kn": s[0]["peak_kn"], "crush_m": round(end["crush"], 3),
            "wheel_back_m": round(wheel_shove(end["crush"], kind)[0], 3), "wheel_t": first["t"] if first else None,
            "contact_ended": s[0]["contact_ended"], "stopped_t": stop["t"] if stop else None,
            "exit_mph": round(next((x["speed"] for x in s if s[0]["contact_ended"] is not None and x["t"] >= s[0]["contact_ended"]), 0.0) / MPH, 1),
            "end_xy": (round(end["x"], 2), round(end["y"], 2)), "end_yaw_deg": round(math.degrees(end["psi"]), 1)}


if __name__ == "__main__":
    for k in ("old", "new"):
        print(summary(k))
