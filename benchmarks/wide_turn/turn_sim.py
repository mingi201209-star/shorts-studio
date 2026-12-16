"""EP.67 motion (no Blender): the rig's steer axle driven along a path, the tractor and the trailer following it without slipping
(each axle's centre moves only along its unit's heading: the drive tandem is dragged by the steer axle, the trailer's tandem by the
kingpin, the classic tractrix), the paths the wheels leave on the road, the off-tracking, the gap the jug handle opens and the car
that slips into it.

Paths (the steer axle's centre; see PATHS): built from straights and clothoid-eased arcs (the curvature ramps, as a driver turns the
wheel), sampled every DS metres. Each starts far enough back that the rig is straight when it reaches the camera.

  python3 -m benchmarks.wide_turn.turn_sim        (prints the numbers the description and the facts quote)"""
from __future__ import annotations

import json
import math
from functools import lru_cache

import numpy as np

from benchmarks.wide_turn import turn_geom as G

DS = 0.02                                 # the path's sampling (m)
LEAD = 60.0                               # straight road before each path's first move (the rig settles straight)


def build_path(x0: float, y0: float, h0: float, pieces: list[tuple]) -> np.ndarray:
    """The steer axle's path from (x0, y0) heading h0: pieces are ("line", length), ("arc", radius, angle_deg) with a signed angle
    (+ right), each arc eased in and out over EASE m of clothoid, or ("shift", dx, length): an S-bend that moves the path dx across
    (+ right) over length along. Returns an (n, 3) array: x, y, heading."""
    pts = [(x0, y0, h0)]
    x, y, h = x0, y0, h0

    def step(k: float):
        nonlocal x, y, h
        h += k * DS
        x += math.sin(h) * DS
        y += math.cos(h) * DS
        pts.append((x, y, h))

    for pc in pieces:
        if pc[0] == "line":
            for _ in range(int(round(pc[1] / DS))):
                step(0.0)
        elif pc[0] == "arc":
            r, ang = pc[1], math.radians(pc[2])
            ease = pc[3] if len(pc) > 3 else min(6.0, 0.45 * r * abs(ang))
            k_max = (1.0 if ang > 0 else -1.0) / r
            # the eased arc: the curvature ramps up over `ease`, holds, ramps down; the hold is sized so the turn adds up to `ang`
            hold = (abs(ang) - abs(k_max) * ease) / abs(k_max)
            if hold < 0:
                raise ValueError("the ease is longer than the turn")
            n_e, n_h = int(round(ease / DS)), int(round(hold / DS))
            for i in range(n_e):
                step(k_max * (i + 0.5) / n_e)
            for _ in range(n_h):
                step(k_max)
            for i in range(n_e):
                step(k_max * (1 - (i + 0.5) / n_e))
        elif pc[0] == "shift":
            dx, length = pc[1], pc[2]
            # a smooth lane change: the lateral offset follows a cosine ramp; its heading change is small (integrate directly)
            n = int(round(length / DS))
            h_base = h
            ux, uy = math.sin(h_base), math.cos(h_base)
            rx, ry = math.cos(h_base), -math.sin(h_base)
            sx, sy = x, y
            for i in range(1, n + 1):
                u = i / n
                along = length * u
                off = dx * (1 - math.cos(math.pi * u)) / 2
                slope = dx * math.pi / (2 * length) * math.sin(math.pi * u)
                x = sx + ux * along + rx * off
                y = sy + uy * along + ry * off
                h = h_base + math.atan(slope)
                pts.append((x, y, h))
            h = h_base
        else:
            raise ValueError(pc[0])
    return np.array(pts)


def follow(F: np.ndarray) -> dict:
    """The tractor and the trailer behind the steer axle's path F (x, y, heading): the drive tandem's centre R (L1 behind, dragged),
    the kingpin K (A5 ahead of R), the trailer tandem's centre T (L2 behind K, dragged). Both start straight behind F."""
    n = len(F)
    P = F[:, :2]
    u0 = np.array([math.sin(F[0, 2]), math.cos(F[0, 2])])
    R = np.empty((n, 2))
    K = np.empty((n, 2))
    T = np.empty((n, 2))
    R[0] = P[0] - G.L1 * u0
    K[0] = R[0] + G.A5 * u0
    T[0] = K[0] - G.L2 * u0
    for i in range(1, n):
        d = P[i] - R[i - 1]
        R[i] = P[i] - G.L1 * d / np.linalg.norm(d)
        u1 = (P[i] - R[i]) / G.L1
        K[i] = R[i] + G.A5 * u1
        e = K[i] - T[i - 1]
        T[i] = K[i] - G.L2 * e / np.linalg.norm(e)
    h1 = np.arctan2(P[:, 0] - R[:, 0], P[:, 1] - R[:, 1])
    h2 = np.arctan2(K[:, 0] - T[:, 0], K[:, 1] - T[:, 1])
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return {"F": P, "hF": F[:, 2], "R": R, "K": K, "T": T, "h1": h1, "h2": h2, "s": s}


def to_road(origin, h, pts):
    """Points in a unit's own frame (x across, +x right; y forward) to the road, for a unit at origin heading h."""
    pts = np.asarray(pts, float)
    c, sn = math.cos(h), math.sin(h)
    x = origin[0] + pts[..., 0] * c + pts[..., 1] * sn
    y = origin[1] - pts[..., 0] * sn + pts[..., 1] * c
    return np.stack([x, y], axis=-1)


def trailer_origin(fl: dict, i: int) -> tuple[np.ndarray, float]:
    """The trailer's rig-frame origin (its rear doors' centre on the road) and heading at sample i."""
    h = fl["h2"][i]
    return fl["T"][i] - G.TANDEM_Y * np.array([math.sin(h), math.cos(h)]), h


def tractor_origin(fl: dict, i: int) -> tuple[np.ndarray, float]:
    return fl["F"][i], fl["h1"][i]


def wheel_paths(fl: dict) -> dict:
    """The road paths of the outside steer tyre's outer face (left, the turn's outside), and the inside (right) faces of the drive and
    trailer tandems' rearmost duals: the lines the film paints on the road."""
    out = {}
    n = len(fl["s"])
    steer_l = np.array([to_road(fl["F"][i], fl["h1"][i], [(-G.TRACTOR_HALF_W, 0.0)])[0] for i in range(n)])
    steer_r = np.array([to_road(fl["F"][i], fl["h1"][i], [(G.STEER_X + G.TIRE_W / 2, 0.0)])[0] for i in range(n)])
    drive_r = np.array([to_road(fl["F"][i], fl["h1"][i], [(G.OUTER_HALF_W, -G.L1)])[0] for i in range(n)])
    out["steer_out"] = steer_l
    out["steer_in"] = steer_r
    out["drive_in"] = drive_r
    tr = []
    for i in range(n):
        o, h = trailer_origin(fl, i)
        tr.append(to_road(o, h, [(G.OUTER_HALF_W, g_ax) for g_ax in (G.TANDEM_Y,)])[0])
    out["trailer_in"] = np.array(tr)
    return out


def corner_dist(xy: np.ndarray) -> np.ndarray:
    """Signed distance from road points to the south-east corner's curb face (+ on the road side, - over the curb): the north-south
    curb (x = HW) south of the return, the return (a quarter circle about CORNER_C), the east-west curb (y = -HW) east of it.
    Points north of y = -HW and west of x = HW are in the intersection (far from this curb: +inf)."""
    cx, cy = G.CORNER_C
    x, y = np.asarray(xy)[..., 0], np.asarray(xy)[..., 1]
    d = np.full(x.shape, np.inf)
    south = y <= cy
    d = np.where(south, G.HW - x, d)
    east = x >= cx
    d = np.where(east, y + G.HW, d)
    ret = (~south) & (~east) & (x > G.HW - 3.0) & (y < -G.HW + 3.0)
    d = np.where(ret, np.hypot(x - cx, y - cy) - G.CURB_R, d)
    return d


# ------------------------------------------------------------------------------------------------ the film's paths

def path(name: str) -> dict:
    return _path(name)


@lru_cache(maxsize=None)
def _path(name: str) -> dict:
    spec = PATHS[name]
    F = build_path(spec["x0"], spec["y_start"] - LEAD, 0.0, [("line", LEAD)] + spec["pieces"])
    fl = follow(F)
    fl["name"] = name
    fl["wheels"] = wheel_paths(fl)
    return fl


def _spec(x0: float, pre: list, arc: tuple, y_turn: float) -> dict:
    """A path that runs `pre` (straights and shifts) and turns `arc` with its first curve at y_turn (the steer axle's y)."""
    L_pre = sum(pc[1] if pc[0] == "line" else pc[2] for pc in pre)
    return {"x0": x0, "y_start": y_turn - L_pre, "pieces": list(pre) + [arc, ("line", 45.0)]}


PATHS = {
    # too tight: from the right lane straight round the corner, the trailer's tandem climbs the curb (lines 2-3)
    "tight": _spec(G.X_RIGHT, [("line", 24.0)], ("arc", 9.5, 90.0, 4.0), -13.5),
    # the jug handle: out to the left lane first, then the turn; the trailer clears the curb (lines 4-6, and 1 and 9 with the car)
    "jug": _spec(G.X_RIGHT, [("line", 6.0), ("shift", -3.4, 24.0), ("line", 14.0)], ("arc", 10.0, 90.0, 5.0), -14.0),
    # the button hook: straight on in the right lane, tight to the curb, wide only as it finishes (line 7)
    "hook": _spec(G.X_RIGHT, [("line", 34.0)], ("arc", 9.0, 90.0, 4.0), -10.8),
}


def report(name: str) -> dict:
    fl = path(name)
    W = fl["wheels"]
    rows = {}
    for k, P in W.items():
        d = corner_dist(P[fl["s"] >= LEAD - 25.0])
        rows[k] = {"min_to_curb_m": round(float(d.min()), 3)}
    # off-tracking: how far inside the steer axle's path the trailer tandem's centre path runs, at its worst (once the whole rig
    # is on the path)
    F, T, sF = fl["F"], fl["T"], fl["s"]
    off = 0.0
    for i in range(0, len(T), 10):
        if sF[i] < LEAD:
            continue
        dd = np.hypot(F[:, 0] - T[i, 0], F[:, 1] - T[i, 1]).min()
        off = max(off, float(dd))
    rows["offtrack_m"] = round(off, 3)
    rows["offtrack_ft"] = round(off / G.FT, 1)
    return rows


if __name__ == "__main__":
    for nm in PATHS:
        print(nm, json.dumps(report(nm)))
