"""EP.52 the 1997 moose test: the model behind every frame and claim (pure Python, deterministic).

A tall, narrow small car (the 1997 Mercedes A-Class's proportions: track 1.47 m, centre of mass high in a tall body) is driven at
37 mph (60 km/h, the speed the Swedish magazine reported) through a moose test: a hard swerve into the other lane around a moose
standing across the lane, then at once a hard swerve back. Two cars run the same course with the same driver:
- "1997": as tested. Soft roll, weight high (0.66 m). On the swerve back the body is still swinging out from the first swerve when
  the tyres pull the other way: the weight swings outward past the outside wheels' line, the inside wheels lift, and the car goes over
  onto its side.
- "fixed": as Mercedes rebuilt it (lowered, firmer roll) with ESP: a computer that watches how hard the car is turning and, when it
  turns too hard, brakes the outside front wheel alone. That brake turns the car's nose out of the turn and takes some of the front
  tyres' grip for braking, so the car can't swing as hard: the inside wheels stay down.

Single-track ("bicycle") yaw model with saturating tyres, a suspension roll degree of freedom (the body swinging on its springs),
the load on the inside wheels from the turn, the body's swing and its lean (lift when it reaches zero), and then rigid tipping about
the outside wheels' contact line. Qualitative explanation model with typical small-car numbers, not a reconstruction of the test car.

World frame: x across the road (+x to the right when looking along the travel), y along it (the car drives +y), z up. The car starts
in the right lane at x = 0; the moose stands across that lane at y = 0; the other lane's centre is at x = -3.5. Heading psi from +y,
positive turning left. Roll phi and tip theta positive leaning to the right (+x side)."""
from __future__ import annotations

import math
from functools import lru_cache

G = 9.81
MPH = 0.44704
KMH = 1 / 3.6
V0 = 60.0 * KMH                          # 37 mph
M = 1200.0                               # the car with two aboard
M_S = 1050.0                             # its sprung mass (the body)
IZ = 1700.0
IX_S = 420.0                             # the body's roll inertia about its own centre
WHEELBASE = 2.42
A = 1.02                                 # centre of mass to the front axle (front-heavy)
B = WHEELBASE - A
TRACK = 1.47
MU = 1.05                                # dry asphalt, grippy tyres
C_F, C_R = 62000.0, 78000.0              # cornering stiffness, N/rad (axle)
STEER_MAX = math.radians(17.0)           # road wheels (about 270 degrees at the steering wheel)
STEER_RATE = math.radians(70.0)           # road-wheel degrees a second
PREVIEW = 6.0                            # m: where the driver looks
DT = 5e-4
T_END = 7.0
Y_START = -42.0
LANE = 3.5
SWERVE_X = -3.3

CARS = {
    "1997": {"h": 0.68, "h_arm": 0.52, "roll_gradient_deg_g": 8.0, "zeta": 0.28, "esp": False},
    "fixed": {"h": 0.62, "h_arm": 0.48, "roll_gradient_deg_g": 5.0, "zeta": 0.4, "esp": True},
    # checks, not drawn: each fix alone
    "lowered only": {"h": 0.62, "h_arm": 0.48, "roll_gradient_deg_g": 5.0, "zeta": 0.4, "esp": False},
    "esp only": {"h": 0.68, "h_arm": 0.52, "roll_gradient_deg_g": 8.0, "zeta": 0.28, "esp": True},
}
ESP_AY = 0.72 * G                        # the turn the computer lets through before it brakes
ESP_GAIN = 9000.0                        # N of brake per m/s^2 over it
ESP_MAX = 0.85 * MU * M * G * A / WHEELBASE / 2     # one front wheel's grip
ESP_RAMP_S = 0.12

# body box for tipping and resting on the side (the car's frame: x across, z up from the road)
HALF_W = 0.86
ROOF = 1.58


def target_x(y: float) -> float:
    """The course: the right lane, a swerve left into the other lane past the moose, and straight back."""
    def ease(u):
        u = min(1.0, max(0.0, u))
        return u * u * (3 - 2 * u)
    if y < -14.0:
        return 0.0
    if y < -3.0:
        return SWERVE_X * ease((y + 14.0) / 11.0)
    if y < 1.0:
        return SWERVE_X
    return SWERVE_X * (1.0 - ease((y - 1.0) / 7.0))


def _tyre(alpha: float, fmax: float, c: float) -> float:
    if fmax <= 1.0:
        return 0.0
    return fmax * math.tanh(c * alpha / fmax)


@lru_cache(maxsize=4)
def simulate(which: str) -> tuple:
    p = CARS[which]
    h, h_arm = p["h"], p["h_arm"]
    k_phi = M_S * G * h_arm / math.radians(p["roll_gradient_deg_g"])
    c_phi = 2 * p["zeta"] * math.sqrt(k_phi * IX_S)
    i_o = IX_S + M_S * h_arm ** 2 + M * (h * h + (TRACK / 2) ** 2)
    x, y, psi, u, v, r = 0.0, Y_START, 0.0, V0, 0.0, 0.0
    phi, dphi, ddphi = 0.0, 0.0, 0.0
    th, dth, side = 0.0, 0.0, 0                        # tip angle about the outside wheels; side: +1 right, -1 left
    delta, fb = 0.0, 0.0
    on_side = False
    out, t, k = [], 0.0, 0
    lift_t = None
    dist, mt = 0.0, 0.0
    while t <= T_END + 1e-9:
        # the driver: pure pursuit on the course
        fx, fy = -math.sin(psi), math.cos(psi)
        lx, ly = -math.cos(psi), -math.sin(psi)
        tx, ty = target_x(y + PREVIEW), y + PREVIEW
        dx, dy = tx - x, ty - y
        fwd, left = dx * fx + dy * fy, dx * lx + dy * ly
        alpha_pp = math.atan2(left, fwd)
        want = math.atan(2 * WHEELBASE * math.sin(alpha_pp) / PREVIEW)
        want = max(-STEER_MAX, min(STEER_MAX, want))
        if on_side:
            want = 0.0
        elif th != 0.0:
            want = delta                             # on two wheels the driver holds the lock: there is no time to unwind it
        delta += max(-STEER_RATE * DT, min(STEER_RATE * DT, want - delta))
        grounded = 0.0 if on_side else min(1.0, max(0.0, (math.radians(55.0) - abs(th)) / math.radians(20.0)))   # the outside tyres grip on two wheels
        fzf, fzr = M * G * B / WHEELBASE, M * G * A / WHEELBASE
        uu = max(u, 1.0)
        a_f = delta - (v + A * r) / uu
        a_r = -(v - B * r) / uu
        fmax_f = math.sqrt(max(0.0, (MU * fzf) ** 2 - fb ** 2))
        fyf = _tyre(a_f, fmax_f, C_F) * grounded
        fyr = _tyre(a_r, MU * fzr, C_R) * grounded
        mz = 0.0
        if p["esp"]:                               # brake the outside front wheel when the turn is too hard
            ay_est = u * r
            want_fb = max(0.0, min(ESP_MAX, ESP_GAIN * (abs(ay_est) - ESP_AY)))
            fb += (want_fb - fb) * min(1.0, DT / ESP_RAMP_S)
            mz = -math.copysign(fb * TRACK / 2, r)    # the outside front brake turns the nose out of the turn
        fslide = 0.0
        if on_side or grounded < 1.0:
            fslide = (1.0 - grounded) * 0.6 * M * G     # the body sliding on the road
        speed = math.hypot(u, v)
        du = r * v - (fyf * math.sin(delta) + fb * grounded + fslide * (u / speed if speed > 0.1 else 0.0)) / M - 0.15
        dv = -u * r + (fyf * math.cos(delta) + fyr - fslide * (v / speed if speed > 0.1 else 0.0)) / M
        dr = (A * fyf * math.cos(delta) - B * fyr + mz * grounded) / IZ - (1.0 - grounded) * 2.0 * r
        ay = dv + u * r                              # lateral acceleration, + to the left
        # the body on its springs: a turn to the left swings it out to the right (+phi)
        if th == 0.0 and not on_side:
            ddphi = (M_S * h_arm * ay - k_phi * phi - c_phi * dphi) / IX_S
            mt = M * ay * h + M_S * h_arm * ddphi * h + M_S * G * h_arm * math.sin(phi)
            inside = M * G / 2 - abs(mt) / TRACK
            if inside <= 0.0:                        # the inside wheels lift: rigid tipping from here
                side = 1 if mt > 0 else -1
                lift_t = t if lift_t is None else lift_t
                dth = side * max(0.05, abs(dphi) * (IX_S + M_S * h_arm ** 2) / i_o)
                th = side * 1e-4
        if th != 0.0 and not on_side:
            s = side
            dx0 = TRACK / 2 - s * h_arm * math.sin(phi)
            a_lat = s * ay * grounded                   # outward push while the outside tyres still grip
            m_tip = M * a_lat * (h * math.cos(abs(th)) + dx0 * math.sin(abs(th))) - M * G * (dx0 * math.cos(abs(th)) - h * math.sin(abs(th)))
            ddth = s * m_tip / i_o
            dth += ddth * DT
            th += dth * DT
            if s * th <= 0.0:                           # back down on four wheels
                th, dth = 0.0, 0.0
                dphi *= 0.3
            elif s * th >= math.radians(90.0):
                th, dth, on_side = s * math.radians(90.0), 0.0, True
        elif not on_side:
            dphi += ddphi * DT
            phi += dphi * DT
        u += du * DT
        v += dv * DT
        r += dr * DT
        if on_side and math.hypot(u, v) < 0.3:
            u, v, r = 0.0, 0.0, 0.0
        u = max(0.0, u)
        psi += r * DT
        x += (u * -math.sin(psi) + v * -math.cos(psi)) * DT
        y += (u * math.cos(psi) + v * -math.sin(psi)) * DT
        if th == 0.0 and not on_side:
            res_x = mt / (M * G)                         # where the turn's push and the weight together meet the road
        else:
            res_x = side * (TRACK / 2 + 0.12 + 0.5 * math.sin(abs(th)))   # (past the outside wheels: the car is tipping)
        dist += math.hypot(u, v) * DT
        if k % 10 == 0:
            out.append({"t": round(t, 4), "dist": dist, "res_x": res_x, "x": x, "y": y, "psi": psi, "speed": math.hypot(u, v), "ay_g": ay / G, "r": r,
                        "delta": delta, "phi": phi, "theta": th, "on_side": on_side, "esp_n": fb, "tip_side": side,
                        "inside_load_frac": None if th != 0.0 or on_side else
                        max(0.0, (M * G / 2 - abs(M * ay * h + M_S * h_arm * ddphi * h + M_S * G * h_arm * math.sin(phi)) / TRACK) / (M * G / 2)),
                        "cg_offset": h_arm * math.sin(phi)})
        t += DT
        k += 1
    return tuple(out), lift_t


def state(which: str, t: float) -> dict:
    rows, _ = simulate(which)
    i = min(len(rows) - 1, max(0, int(round(t / (DT * 10)))))
    return rows[i]


def summary(which: str) -> dict:
    rows, lift_t = simulate(which)
    passing = [s for s in rows if -1.0 <= s["y"] <= 1.0]
    return {"car": which, "lift_t": lift_t, "on_side": rows[-1]["on_side"],
            "on_side_t": next((s["t"] for s in rows if s["on_side"]), None),
            "max_tip_deg": max(abs(math.degrees(s["theta"])) for s in rows),
            "peak_ay_g": max(abs(s["ay_g"]) for s in rows if not s["on_side"] and s["theta"] == 0.0),
            "peak_roll_deg": max(abs(math.degrees(s["phi"])) for s in rows),
            "x_at_moose": min(s["x"] for s in passing) if passing else None,
            "x_at_moose_max": max(s["x"] for s in passing) if passing else None,
            "min_inside_load": min(s["inside_load_frac"] for s in rows if s["inside_load_frac"] is not None),
            "esp_peak_n": max(s["esp_n"] for s in rows), "end": {k: rows[-1][k] for k in ("x", "y", "speed")}}


if __name__ == "__main__":
    import json
    for w in CARS:
        print(json.dumps(summary(w), indent=None, default=float))
