"""EP.50 a car hitting a moose: the model behind every frame and claim (pure Python, deterministic).

A 1,500 kg sedan (the channel's CC0 car: hood 0.84 m, windscreen from 0.88 to 1.22 m, roof 1.26 m) at 20 m/s (45 mph) meets a bull
moose standing broadside across its lane: 450 kg (about half a ton), its belly 0.98 m off the road, so the body sits above the hood
and only the legs are low enough for the bumper. The model, in the plane of the car's travel (y along, z up; the moose's long axis
across the road):
- the legs: the bumper (0.36-0.48 m up) sweeps them forward from first contact; they fold about the hips, and the body loses its
  support over the first 60 ms and starts to fall, picking up a little of the car's speed through the hips and a roll toward the car;
- the body: a soft cylinder (radius 0.42 m: hide, ribs and gut give) with gravity, meeting the car's outline (bumper, hood,
  windscreen, roof, rear window, boot) through a spring-damper contact with friction. The windscreen's slope turns the hit upward:
  the body rides up the glass and the A-pillars, rolls over the roof and drops behind the car;
- the car: slowed by the contact force (and braking from 0.45 s); the windscreen cracks (laminated: it cracks, it stays in) where the
  body hits it, and the roof and pillars give by the contact force over their stiffness (they hold: a few centimetres).
Time t is seconds from the bumper's first contact with the legs; world y is along the road (the car drives +y, its nose at y = 0 at
t = 0), z up; car-frame y is from the car's root (nose +1.926)."""
from __future__ import annotations

import math
from functools import lru_cache

G = 9.81
MPH = 0.44704
V0 = 20.1                                 # m/s, 45 mph
M_CAR = 1500.0
M_MOOSE = 450.0                           # a bull moose: about half a ton (adults 360-700 kg)
R_BODY = 0.42                             # the body's half-depth (the cylinder it is modelled as; the scan: belly 0.98 m, back 1.88 m)
BELLY = 0.98                              # belly height standing (the scan, moose_scan.py): above the hood (0.84 m)
Z0 = BELLY + R_BODY                       # the body's centre standing
I_BODY = 0.5 * M_MOOSE * R_BODY ** 2 * 1.6
NOSE = 1.926                              # the car's nose from its root (car frame)
LEG_TOP = 1.03                            # where the legs hinge (moose_scan: just above the belly)
LEG_Y = (-0.14, 0.14)                     # near and far legs from the body's centre (along the car's travel)
BUMPER_Z = 0.42
K_CONTACT = 1.4e5                         # N/m, the body's give (hide, ribs, gut) on the car
C_CONTACT = 3.0e3                         # N s/m
MU = 0.7
K_ROOF = 2.6e6                            # N/m, the roof and pillars' stiffness at the A-pillar header
BRAKE_T, BRAKE_G = 0.45, 0.8
SUPPORT_S = 0.06
DT = 1e-4
DURATION = 3.0
# the car's outline in its own frame (y, z) from front to back: bumper, hood, windscreen, roof, rear window, boot (the CC0 car)
OUTLINE = [(1.926, 0.36), (1.926, 0.62), (1.86, 0.80), (0.86, 0.842), (0.85, 0.881), (0.533, 1.216), (0.45, 1.258),
           (-0.62, 1.258), (-0.649, 1.208), (-1.082, 0.881), (-1.95, 0.84), (-2.065, 0.60)]
WINDSCREEN = (0.533, 0.86)                # its span along y (car frame)


def _closest(py, pz):
    """The closest point on the outline to (py, pz), its outward normal, and the distance."""
    best = None
    for (ay, az), (by, bz) in zip(OUTLINE, OUTLINE[1:]):
        dy, dz = by - ay, bz - az
        L2 = dy * dy + dz * dz
        u = max(0.0, min(1.0, ((py - ay) * dy + (pz - az) * dz) / L2))
        cy, cz = ay + u * dy, az + u * dz
        d = math.hypot(py - cy, pz - cz)
        if best is None or d < best[2]:
            nl = math.hypot(dy, dz)
            ny, nz = dz / nl, -dy / nl                       # outward (the outline runs front to back over the top)
            best = (cy, cz, d, ny, nz)
    return best


@lru_cache(maxsize=1)
def simulate() -> list[dict]:
    """States every millisecond: the car (y, speed), the body (world y, z, roll, velocities), the contact force, the legs' sweep."""
    yc, vc = -NOSE, V0                                  # the car's root (world y): its nose at 0 at t = 0
    yb, zb = LEG_Y[1] + 0.0 + 0.02, Z0                 # the body's centre: just past the near legs
    vy, vz, phi, om = 0.0, 0.0, 0.0, 0.0
    out, t, k = [], 0.0, 0
    peak_f, first_glass, sweep = 0.0, None, 0.0
    while t <= DURATION + 1e-9:
        # the legs: the bumper's travel past the near legs (from t = 0) folds them about the hips
        travel = max(0.0, (yc + NOSE) - 0.0)
        sweep = min(1.0, travel / 0.9)
        support = max(0.0, 1.0 - t / SUPPORT_S)
        fy = 0.0
        fz = -M_MOOSE * G + support * M_MOOSE * G
        tq = 0.0
        if t < SUPPORT_S:                                # the hips dragged a little forward, the body rolled toward the car
            fy += M_MOOSE * 0.12 * V0 / SUPPORT_S
            tq += -I_BODY * 8.0 / SUPPORT_S
        # the body on the car
        py, pz = yb - yc, zb
        cy, cz, d, ny, nz = _closest(py, pz)
        f_n = 0.0
        if d < R_BODY:
            pen = R_BODY - d
            rvy, rvz = vy - vc, vz                       # the body's velocity relative to the car
            vn = rvy * ny + rvz * nz
            f_n = max(0.0, K_CONTACT * pen - C_CONTACT * vn)
            ty, tz = -nz, ny
            vt = rvy * ty + rvz * tz - om * R_BODY      # the contact point's slip (the body's surface turns with it)
            f_t = -MU * f_n * (1.0 if vt > 0 else -1.0) * min(1.0, abs(vt) / 0.2)
            fy += f_n * ny + f_t * ty
            fz += f_n * nz + f_t * tz
            tq += -f_t * R_BODY
            if WINDSCREEN[0] <= cy <= WINDSCREEN[1] and first_glass is None and f_n > 2e4:
                first_glass = t
            peak_f = max(peak_f, f_n)
        # the ground (after it drops off): rests and slides on its side
        if zb < R_BODY * 0.85:
            pen = R_BODY * 0.85 - zb
            fg = max(0.0, 5e5 * pen - 2e4 * vz)
            fz += fg
            fy += -0.6 * fg * (1.0 if vy > 0 else -1.0) * min(1.0, abs(vy) / 0.3)
            tq += -0.5 * om * I_BODY * 8.0
        # the car: the contact's reaction, braking
        fcar = -(f_n * ny + f_t * ty) if d < R_BODY else 0.0
        brake = -BRAKE_G * G * M_CAR if t >= BRAKE_T and vc > 0 else 0.0
        ac = (fcar + brake) / M_CAR
        if k % 10 == 0:
            out.append({"t": round(t, 4), "car_y": yc, "car_v": vc, "y": yb, "z": zb, "phi": phi, "vy": vy, "vz": vz, "om": om,
                        "f_n": f_n, "contact_y": cy if d < R_BODY else None, "sweep": sweep, "support": support})
        vc = max(0.0, vc + ac * DT)
        yc += vc * DT
        vy += fy / M_MOOSE * DT
        vz += fz / M_MOOSE * DT
        om += tq / I_BODY * DT
        yb += vy * DT
        zb += vz * DT
        phi += om * DT
        t += DT
        k += 1
    out[0]["peak_force_n"] = peak_f
    out[0]["first_glass_t"] = first_glass
    return out


def state(t: float) -> dict:
    s = simulate()
    i = max(0, min(len(s) - 1, int(round(t / 0.001))))
    return s[i]


def summary() -> dict:
    s = simulate()
    over = next((x["t"] for x in s if x["y"] < x["car_y"] - 0.65 and x["z"] > 1.0), None)
    behind = next((x["t"] for x in s if x["y"] < x["car_y"] - 2.1), None)
    landed = next((x["t"] for x in s[50:] if x["z"] < R_BODY * 0.9), None)
    peak = s[0]["peak_force_n"]
    ztop = max(x["z"] for x in s)
    return {"first_glass_t": s[0]["first_glass_t"], "peak_force_kn": round(peak / 1000, 1), "roof_give_m": round(peak / K_ROOF, 3),
            "over_roof_t": over, "behind_car_t": behind, "landed_t": landed, "body_top_z": round(ztop, 2),
            "car_v_end_mph": round(s[-1]["car_v"] / MPH, 1), "car_v_after_hit_mph": round(state(0.4)["car_v"] / MPH, 1),
            "moose_kg": M_MOOSE, "speed_mph": round(V0 / MPH, 1)}


if __name__ == "__main__":
    import json
    print(json.dumps(summary(), indent=1))
    for t in (0, 0.03, 0.06, 0.08, 0.1, 0.12, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0, 1.5):
        x = state(t)
        print(t, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in x.items() if k in ("car_y", "car_v", "y", "z", "phi", "f_n", "contact_y")},
              "rel", round(x["y"] - x["car_y"], 2))
