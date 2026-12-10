"""EP.60 the hose line as a position-based (PBD) rope (pure numpy, deterministic): the whip hose from the dispenser's outlet, the
breakaway's two halves (rigid; joined, then parted), the main hose and its far end (the nozzle in the car, or a hand off-frame).

Scenarios:
- "main": the car drives off with the nozzle in; the hose comes taut; the halves part (SEPARATE_AT); the upper half swings back on the
  whip hose, the lower half and the hose are dragged behind the car, which brakes BRAKE_AFTER s later.
- "tug": no car; the hose's far end held off-frame: two small tugs (the halves hold), then a hard pull (they part).
- "whatif": a hose with no breakaway; once it is taut the car drags the dispenser over: it tips about its front bottom edge.
- "click": the upper half hanging still; the lower half, its hose trailing to the ground, brought up until the halves click together.

Every node keeps clear of the ground, the island, the dispenser and the car (and its tyres) by its own radius plus a margin, so the
tubes drawn round the nodes never pass through them. state(t) interpolates the stored substeps. The first SETTLE seconds of each run
only let the hose come to rest (heavily damped; no parting, no tipping)."""
from __future__ import annotations

import functools
import math

import numpy as np

from benchmarks.fuel_breakaway import fuel_geom as g

SUB = 12                                      # substeps per 1/24 s
DT = 1.0 / (24 * SUB)
ITERS = 16
GRAV = np.array([0.0, 0.0, -9.81])
MARGIN = 0.003
SETTLE = 1.4
T_START = {"main": -2.6, "tug": -2.0, "whatif": -2.6, "click": -2.0}
T_END = {"main": 5.2, "tug": 2.6, "whatif": 3.2, "click": 2.2}

# the tug: the far end held 2.25 m from the coupling, toward the lane and a little down; two tugs (+12 cm and back), then a hard pull
TUG_DIR = np.array([-0.62, 0.58, -0.28]) / np.linalg.norm([-0.62, 0.58, -0.28])
TUG_REACH = 2.12
TUGS = (0.30, 0.78)                           # the tugs start (s)
TUG_LEN, TUG_DUR = 0.20, 0.26
PULL_AT, PULL_LEN, PULL_DUR = 1.30, 1.3, 0.30
TILT_MAX = math.radians(38.0)
BEND_K = 0.03                                 # the hose's bending stiffness (per iteration; it only resists folding)
COLLIDE_EVERY = 4
CLICK_AT = 0.85                               # the halves meet (s); before it the lower half rises from CLICK_FROM below
CLICK_FROM = 0.11


def _ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def hand(t: float) -> np.ndarray:
    """The tug scenario's far end, as an offset from its rest point along TUG_DIR."""
    k = 0.0
    for t0 in TUGS:
        u = (t - t0) / TUG_DUR
        if 0 <= u <= 1:
            k += TUG_LEN * math.sin(math.pi * u) ** 2
    if t > PULL_AT:                               # a yank: speeding up over PULL_DUR, then slowing to a stop as long again
        u = (t - PULL_AT) / PULL_DUR
        k += PULL_LEN * (0.5 * u * u if u < 1 else 0.5 + (u - 1) - 0.5 * (u - 1) ** 2 if u < 2 else 1.0)
    return TUG_DIR * k


def outlet_tilt(theta: float) -> np.ndarray:
    """The outlet after the dispenser tips by theta about its front (+y) bottom edge."""
    py, pz = g.DISP["y1"], g.DISP["z0"]
    x, y, z = g.OUTLET
    c, s = math.cos(theta), math.sin(theta)
    dy, dz = y - py, z - pz
    return np.array([x, py + dy * c + dz * s, pz - dy * s + dz * c])


def static_boxes() -> list:
    return [((g.ISLAND["x0"], g.ISLAND["y0"], -1.0), (g.ISLAND["x1"], g.ISLAND["y1"], g.ISLAND["h"])),
            ((g.DISP["x0"] - 0.005, g.DISP["y0"] - 0.005, -1.0), (g.DISP["x1"] + 0.005, g.DISP["y1"] + 0.005, g.DISP["top"]))]


def car_boxes(cy: float) -> list:
    out = [((-g.CAR_HALF_W - 0.01, -g.CAR_TAIL + cy - 0.01, 0.20), (g.CAR_HALF_W + 0.01, g.CAR_NOSE + cy + 0.01, g.CAR_ROOF))]
    for ax in (g.REAR_AXLE, g.FRONT_AXLE):
        for sx in (-1, 1):
            x = sx * g.TRACK_HALF
            out.append(((x - 0.11, ax + cy - g.TYRE_R - 0.02, -1.0), (x + 0.11, ax + cy + g.TYRE_R + 0.02, 2 * g.TYRE_R + 0.02)))
    fy = g.FUEL_DOOR[1] + cy                       # the nozzle's body, lever and guard (its swivel, above, is where the hose joins)
    out.append(((0.76, fy - 0.035, 0.645), (0.93, fy + 0.035, 0.75)))
    return out


class Rig:
    def __init__(self, kind: str):
        self.kind = kind
        P, W, R = [], [], []
        nw = max(2, round(g.WHIP_L / g.SEG))
        nm = round(g.MAIN_L / g.SEG)
        ox, oy, oz = g.OUTLET
        joined = kind != "whatif"
        for i in range(nw + 1):                    # the whip hose, straight down from the outlet (its first node is the outlet)
            P.append((ox, oy, oz - g.WHIP_L * i / nw))
            W.append(0.0 if i == 0 else 1 / 0.018)
            R.append(g.HOSE_R)
        self.whip = list(range(nw + 1))
        c0 = nw
        z0 = oz - g.WHIP_L
        if joined:
            W[c0] = 1 / 0.17
            R[c0] = g.COUPLING_R
            P += [(ox, oy, z0 - g.UPPER_L), (ox, oy, z0 - g.UPPER_L), (ox, oy, z0 - g.UPPER_L - g.LOWER_L)]
            W += [1 / 0.17] * 3
            R += [g.COUPLING_R] * 3
            self.c = (c0, c0 + 1, c0 + 2, c0 + 3)
            first = c0 + 3
            self.mid = []
        else:                                      # no breakaway: the hose runs on where the coupling would be
            nc = round((g.UPPER_L + g.LOWER_L) / g.SEG)
            for i in range(1, nc + 1):
                P.append((ox, oy, z0 - (g.UPPER_L + g.LOWER_L) * i / nc))
                W.append(1 / 0.018)
                R.append(g.HOSE_R)
            self.c = None
            first = len(P) - 1
            self.mid = list(range(nw, first + 1))
        self.main = [first]
        for i in range(1, nm + 1):
            P.append((ox, oy, P[first][2] - g.MAIN_L * i / nm))
            W.append(1 / 0.018)
            R.append(g.HOSE_R)
            self.main.append(len(P) - 1)
        self.end = len(P) - 1
        if kind in ("main", "whatif", "tug"):
            W[self.end] = 0.0
        if kind == "click":                        # the lower half is carried (driven); its hose's far end lies free
            W[self.c[2]] = W[self.c[3]] = 0.0
        self.P = np.array(P, float)
        self.W = np.array(W, float)
        self.R = np.array(R, float) + MARGIN
        E = []                                     # (a, b, rest, stiffness, kind): kind 0 a distance, 1 a bend (only resists folding)
        for a, b in zip(self.whip, self.whip[1:]):
            E.append((a, b, g.WHIP_L / nw, 1.0, 0))
        self.joint = self.straight = None
        if joined:
            c0, c1u, c1l, c2 = self.c
            E += [(c0, c1u, g.UPPER_L, 1.0, 0), (c1l, c2, g.LOWER_L, 1.0, 0)]
            self.joint = len(E)
            E.append((c1u, c1l, 0.0, 1.0, 0))
            self.straight = len(E)
            E.append((c0, c2, g.UPPER_L + g.LOWER_L, 1.0, 0))
            E.append((self.whip[-2], c1u, g.WHIP_L / nw + g.UPPER_L, 0.5, 1))     # the hose leaves each fitting along its axis
            E.append((c1l, self.main[1], g.LOWER_L + g.MAIN_L / nm, 0.5, 1))
        else:
            for a, b in zip(self.mid, self.mid[1:]):
                E.append((a, b, (g.UPPER_L + g.LOWER_L) / (len(self.mid) - 1), 1.0, 0))
        for a, b in zip(self.main, self.main[1:]):
            E.append((a, b, g.MAIN_L / nm, 1.0, 0))
        seqs = [self.whip, self.main] if joined else [self.whip + self.mid[1:] + self.main[1:]]
        for seq in seqs:
            for i in range(len(seq) - 2):
                E.append((seq[i], seq[i + 2], 2 * (g.MAIN_L / nm), BEND_K, 1))
        self.E = E
        self.active = np.ones(len(E), bool)
        if kind == "click":                        # apart until they click (the driver then holds them together)
            self.active[self.joint] = self.active[self.straight] = False
        self._groups()
        self.Q = self.P.copy()
        self.sep_t = self.taut_t = self.tilt_t = None
        self.tilt = 0.0
        self.hand0 = None
        self.rest_stretch = 1.0

    def _groups(self):
        """The active constraints grouped so that no node appears twice in a group (each group projects in one vectorized step), with
        each end's share of the correction precomputed from the masses."""
        groups = []
        for idx in np.nonzero(self.active)[0]:
            a, b, r, k, kind = self.E[idx]
            for gp in groups:
                if gp["kind"] == kind and a not in gp["nodes"] and b not in gp["nodes"]:
                    gp["rows"].append((a, b, r, k))
                    gp["nodes"].update((a, b))
                    break
            else:
                groups.append({"kind": kind, "rows": [(a, b, r, k)], "nodes": {a, b}})
        self.groups = []
        for gp in groups:
            arr = np.array(gp["rows"], float)
            a, b = arr[:, 0].astype(int), arr[:, 1].astype(int)
            wa, wb = self.W[a], self.W[b]
            ws = wa + wb
            keep = ws > 0
            a, b, arr, wa, wb, ws = a[keep], b[keep], arr[keep], wa[keep], wb[keep], ws[keep]
            if len(a):
                self.groups.append((gp["kind"], a, b, arr[:, 2], (arr[:, 3] * wa / ws)[:, None], (arr[:, 3] * wb / ws)[:, None]))

    # ------------------------------------------------------------ drivers and colliders
    def car_y(self, t):
        if self.kind == "whatif":
            return g.car_y(t, None if self.tilt_t is None else self.tilt_t + 0.05, g.WHATIF_DECEL)
        tb = None if self.sep_t is None or self.kind != "main" else self.sep_t + g.BRAKE_AFTER
        return g.car_y(t, tb)

    def drive(self, t):
        if self.kind in ("main", "whatif"):
            self.P[self.end] = (g.N_ATTACH[0], g.N_ATTACH[1] + self.car_y(t), g.N_ATTACH[2])
        if self.kind == "tug":
            self.P[self.end] = self.hand0 + hand(t)
        if self.kind == "whatif":
            self.P[0] = outlet_tilt(self.tilt)
        if self.kind == "click":
            c0, c1u, c1l, c2 = self.c
            up = self.P[c0] - self.P[c1u]
            up /= np.linalg.norm(up)
            gap = CLICK_FROM * (1 - _ease(t / CLICK_AT)) if t < CLICK_AT else 0.0
            self.P[c1l] = self.P[c1u] - up * (gap + g.STEM_GAP)
            self.P[c2] = self.P[c1l] - up * g.LOWER_L

    def boxes(self, t):
        bx = static_boxes()
        if self.kind == "whatif" and self.tilt > 0:
            bx = bx[:1]
        if self.kind in ("main", "whatif"):
            bx += car_boxes(self.car_y(t))
        return bx

    def collide(self, boxes, friction=False):
        P, R, Q = self.P, self.R, self.Q
        free = self.W > 0
        low = free & (P[:, 2] < R + (1e-4 if friction else 0.0))
        if low.any():
            P[low, 2] = np.maximum(P[low, 2], R[low])
            if friction:
                v = P[low, :2] - Q[low, :2]
                Q[low, :2] = P[low, :2] - v * 0.82          # friction on the ground
        for lo, hi in boxes:
            lo, hi = np.asarray(lo), np.asarray(hi)
            inside = free & np.all(P > lo - R[:, None], 1) & np.all(P < hi + R[:, None], 1)
            for i in np.nonzero(inside)[0]:
                p, r = P[i], R[i]
                d = np.concatenate([p - (lo - r), (hi + r) - p])     # how far in from each face
                k = int(np.argmin(d))
                ax = k % 3
                P[i, ax] = (lo[ax] - r) if k < 3 else (hi[ax] + r)
                if friction:
                    v = P[i] - Q[i]
                    v[ax] = 0.0
                    Q[i] = P[i] - v * 0.7

    # ------------------------------------------------------------ the solver
    def stretch(self) -> float:
        return float(np.linalg.norm(np.diff(self.P[self.main], axis=0), axis=1).sum() / g.MAIN_L)

    def step(self, t):
        P, Q, W = self.P, self.Q, self.W
        free = W > 0
        settling = t < T_START[self.kind] + SETTLE
        v = (P - Q) * (0.90 if settling else 0.9985)
        Q[:] = P
        P[free] += v[free] + GRAV * DT * DT
        self.drive(t)
        boxes = self.boxes(t)
        for it in range(ITERS):
            for kind, a, b, rest, ka, kb in self.groups:
                d = P[b] - P[a]
                L = np.sqrt(np.einsum("ij,ij->i", d, d))
                err = L - rest
                if kind:
                    err = np.minimum(err, 0.0)
                d *= (err / np.maximum(L, 1e-9))[:, None]
                P[a] += ka * d
                P[b] -= kb * d
            if it % COLLIDE_EVERY == COLLIDE_EVERY - 1:
                self.collide(boxes)
        self.collide(boxes, friction=True)
        if settling:
            self.rest_stretch = self.stretch()
            return
        if self.c is not None and self.sep_t is None and self.kind in ("main", "tug"):
            s = self.stretch() - (self.rest_stretch - 1.0)
            if self.taut_t is None and s > 1.002:
                self.taut_t = t
            if s > g.SEPARATE_AT and (self.kind == "main" or t >= PULL_AT):   # the tugs never part it (that is the point)
                self.separate(t)
        if self.kind == "whatif":
            self.solve_tilt()
            self.P[0] = outlet_tilt(self.tilt)                # the recorded outlet sits where the recorded tilt puts it
            if self.tilt > 0 and self.tilt_t is None:
                self.tilt_t = t

    def stretch_total(self) -> float:
        return float(np.linalg.norm(np.diff(self.P, axis=0), axis=1).sum() / (g.WHIP_L + g.UPPER_L + g.LOWER_L + g.MAIN_L))

    def solve_tilt(self):
        """The dispenser tips just enough that the taut hose can reach: the outlet's straight-line distance to the hose's end is held
        at the hose's length (it never tips back)."""
        L = 0.995 * (g.WHIP_L + g.UPPER_L + g.LOWER_L + g.MAIN_L)
        end = self.P[self.end]
        if np.linalg.norm(outlet_tilt(self.tilt) - end) <= L:
            return
        lo, hi = self.tilt, TILT_MAX
        if np.linalg.norm(outlet_tilt(hi) - end) > L:
            self.tilt = hi
            return
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if np.linalg.norm(outlet_tilt(mid) - end) > L:
                lo = mid
            else:
                hi = mid
        self.tilt = hi

    def separate(self, t):
        self.sep_t = t
        self.active[self.joint] = self.active[self.straight] = False
        self._groups()
        c0, c1u, c1l, c2 = self.c
        ax = self.P[c0] - self.P[c2]
        ax /= np.linalg.norm(ax)
        kick = 0.0015                                                   # the poppets' springs push the halves apart
        self.P[c1u] += ax * kick
        self.P[c1l] -= ax * kick

    def settle_guess(self):
        """A starting shape: the main hose sagging from the coupling to its far end with its own length."""
        a = self.P[self.main[0]].copy()
        b = self.P[self.end].copy()
        n = len(self.main) - 1
        s = np.linspace(0, 1, n + 1)
        lo, hi = 0.0, 4.0
        for _ in range(40):
            sag = 0.5 * (lo + hi)
            pts = a[None] + (b - a)[None] * s[:, None]
            pts[:, 2] -= sag * 4 * s * (1 - s)
            pts[:, 2] = np.maximum(pts[:, 2], self.R[self.main])
            ln = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
            if ln < g.MAIN_L:
                lo = sag
            else:
                hi = sag
        self.P[self.main[1:]] = pts[1:]
        self.Q[:] = self.P


@functools.lru_cache(maxsize=None)
def run(kind: str) -> dict:
    rig = Rig(kind)
    t = T_START[kind]
    if kind == "tug":
        rig.hand0 = rig.P[rig.c[3]] + TUG_DIR * TUG_REACH
    if kind == "click":
        rig.P[rig.end] = rig.P[rig.c[3]] + np.array([-0.45, 0.30, -1.2])
    rig.drive(t)
    rig.settle_guess()
    times, states, info = [], [], []
    n = int(round((T_END[kind] - T_START[kind]) / DT)) + 1
    for i in range(n):
        t = T_START[kind] + i * DT
        rig.step(t)
        times.append(t)
        states.append(rig.P.astype(np.float32).copy())
        info.append((rig.sep_t is not None, rig.tilt, rig.car_y(t) if kind in ("main", "whatif") else 0.0))
    return {"kind": kind, "times": np.array(times), "P": np.array(states), "sep_t": rig.sep_t, "taut_t": rig.taut_t,
            "tilt_t": rig.tilt_t, "info": info, "c": rig.c, "whip": rig.whip, "mid": rig.mid, "main": rig.main, "end": rig.end,
            "n": len(rig.P), "brake_t": (rig.sep_t + g.BRAKE_AFTER) if (kind == "main" and rig.sep_t is not None) else None}


def state(kind: str, t: float) -> dict:
    """The hose line at time t (linear between substeps): node positions, whether the halves have parted, the dispenser's tilt, the
    car's position."""
    r = run(kind)
    T = r["times"]
    t = min(max(t, T[0]), T[-1])
    i = min(max(int(np.searchsorted(T, t)) - 1, 0), len(T) - 2)
    k = (t - T[i]) / (T[i + 1] - T[i])
    P = r["P"][i] * (1 - k) + r["P"][i + 1] * k
    sep_now = r["info"][i + 1][0] if k > 0.5 else r["info"][i][0]
    tilt = r["info"][i][1] * (1 - k) + r["info"][i + 1][1] * k
    cy = r["info"][i][2] * (1 - k) + r["info"][i + 1][2] * k
    return {"P": P.astype(float), "separated": bool(sep_now), "tilt": float(tilt), "car_y": float(cy), "t": float(t)}


def events() -> dict:
    """The moments the timeline is cut to."""
    m, tg, w = run("main"), run("tug"), run("whatif")
    return {"main_taut": m["taut_t"], "main_sep": m["sep_t"], "main_brake": m["brake_t"], "tug_sep": tg["sep_t"],
            "whatif_tilt": w["tilt_t"]}


if __name__ == "__main__":
    import json
    import time
    for kind in ("main", "tug", "whatif", "click"):
        t0 = time.time()
        r = run(kind)
        P = r["P"]
        print(kind, round(time.time() - t0, 1), "s", {k: (round(r[k], 3) if r[k] is not None else None) for k in ("sep_t", "taut_t", "tilt_t", "brake_t")},
              "min z", round(float(P[:, :, 2].min()), 4), "states", len(P))
    print(json.dumps({k: (round(v, 4) if v is not None else None) for k, v in events().items()}))
