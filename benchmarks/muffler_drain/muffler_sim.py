"""EP.72. Where every part is in each frame: the fall, the water, the rust, the drips. Pure numpy; the renderer only copies it.

PARTS lists every mesh once. pose(st) gives the matrix of each part shown (a part left out is hidden), morph(st) the points of the two
meshes that change shape (the pool and the beads)."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import muffler_geom as G

G9 = 9.81
SLOW_FALL = 4.0  # the opening's slow motion
SLOW_DRIP = 2.2  # the drips' slow motion
DRIP_S = 0.95  # film seconds between drips
DROP_R = 0.00225  # Tate's law for a 3.2 mm hole (drop_radius below)
HUNG = G.CAR_AT[2] - G.B  # the can's underside over the road
EATEN = (0.0016, 0.0027, 0.0041, 0.0059, 0.0080, 0.0099, 0.0115, 0.0127, 0.0135, 0.014)  # m
OLD_EATEN = 0.66
NIGHTS = 3
# The lowest point is the near edge (toward the cut at y=0). The first drop
# detaches once the lip stops retreating, so falling drops never slide sideways.
LEAKS = tuple((G.BREACH[0], G.BREACH[1] - float(G.breach_radius(r, -math.pi / 2))) for r in EATEN)
N_BEADS, BEAD_N, BEAD_M = 210, 10, 5
SPLASH = 14


def drop_radius(hole_r=G.HOLE_R, sigma=0.072, rho=1000.0, f=0.62):
    """Tate's law: the drop that the rim of a hole can hold up (f: the share that leaves), metres."""
    return (3 * f * hole_r * sigma / (2 * rho * G9)) ** (1 / 3)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def T(t=(0, 0, 0), R=None, s=1.0):
    M = np.eye(4)
    M[:3, :3] = (np.eye(3) if R is None else R) * np.asarray(s, float)
    M[:3, 3] = t
    return M


# ---------------------------------------------------------------- the parts


@functools.lru_cache(maxsize=1)
def parts() -> dict:
    """{name: dict(part, mesh, mat, smooth)}; a mesh is in its own rest frame, pose() carries it."""
    P = {}

    def add(name, part, mesh, mat, smooth=True):
        P[name] = dict(part=part, mesh=(np.asarray(mesh[0], float), [tuple(q) for q in mesh[1]]), mat=mat, smooth=smooth)

    # the whole can, new and rotted (the can's own frame)
    for key, kw, part, mat in (("new", dict(hole=True), "muffler", "can"), ("old", dict(hole=False, holes_at=OLD_EATEN, flank=True), "old_muffler", "old")):
        add(f"{key} shell", part, G.shell(**kw), mat)
        for s, side in ((-1, "left"), (1, "right")):
            add(f"{key} {side} end cap", part, G.cap(s), mat)
            add(f"{key} {side} stub", part, G.stub(s, 0.040 if key == "new" else 0.022 + 0.008 * (s > 0)), "pipe" if key == "new" else "old")
            add(f"{key} {side} weld", part, G.weld(G.PIPE_R, s * (G.HALF + 0.0065)), "weld" if key == "new" else "old")
            if key == "new":
                add(f"new {side} hanger rod", part, G.can_rod(s), "rod")
        add(f"{key} lap weld", part, G.seam(), "weld" if key == "new" else "old")
    add("Weep hole lip", "muffler", G.lip(), "bare")
    add("cut hole lip", "muffler", G.lip(True), "bare")
    # what stays on the car (the car's frame)
    inlet, outlet = G.pipes()
    add("Inlet pipe", "inlet", inlet, "pipe")
    add("Tailpipe", "tailpipe", outlet, "pipe")
    for s, side in ((-1, "left"), (1, "right")):
        add(f"{side} clamp", side + "_clamp", G.clamp(s), "zinc")
    for name, mesh in G.hangers().items():
        mat = "rubber" if "rubber" in name else "rod"
        add("Hanger " + name, name.replace(" ", "_"), mesh, mat, smooth="rubber" in name or "rod" in name)
    add("Heat shield", "heat_shield", G.shield(), "alu")
    # the sectioned can (the can's own frame)
    add("cut shell 0", "muffler", G.shell(True, hole=False), "inner")
    # F4 is an exterior view. Close the far side of the cutaway so the leak opens into the can, not the sky.
    add("Opposite wall", "muffler", G.moved(G.shell(True, hole=False), R=G.rot("x", math.pi)), "inner")
    # The return leg is on the removed side of the cutaway, carried by the same two dividers.
    path = G.arc_path([(-G.TUBE_END, -0.058, 0.009), (0.004, -0.058, 0.009),
                       (0.061, -0.035, 0.022), (G.TUBE_END, -0.035, 0.022)], r=0.052)
    add("Return tube", "muffler", G.sweep(path, 0.014, 48, 0.0126), "soot")
    add("Far dividers", "muffler", G.moved(G.join(*(G.baffle(x) for x in G.BAFFLES)), R=G.rot("z", math.pi)), "soot")
    for i, lv in enumerate(EATEN, 1):
        add(f"cut shell {i}", "muffler", G.shell(True, hole=False, breach=lv), "inner")
    add("cut shell drilled", "muffler", G.shell(True, hole=True), "inner")
    for s, side in ((-1, "left"), (1, "right")):
        add(f"cut {side} end cap", "muffler", G.cap(s, True), "inner")
    tube, dots = G.tubes()
    add("Perforated tubes", "muffler", tube, "tube")
    add("Tube perforations", "muffler", dots, "dark", False)
    for i, x in enumerate(G.BAFFLES):
        add(f"Baffle {i}", "muffler", G.baffle(x), "tube", False)
    for i, x in enumerate((-0.17, 0.17)):
        add(f"Saddle stand {i}", f"stand_{i}", G.stand(x), "stand", False)
    add("Puddle", "water", G.pool_mesh(0.009), "water")
    add("Beads", "water", bead_mesh(1.0, 0.0), "drop")  # (full size at rest: its faces get their outsides from this)
    paper, pad = G.strip()
    add("pH paper", "ph_strip", paper, "paper", False)
    add("pH pad", "ph_strip", pad, "pad", False)
    # props
    bit, chuck, quill = G.drill()
    add("Twist drill", "drill", bit, "bit")
    add("Chuck", "drill", chuck, "chuck")
    add("Quill", "drill", quill, "bit")
    add("Feed press", "press", G.drill_base(), "stand")
    for i, arc in enumerate(G.heat_scale()):
        add(f"Dial band {i}", "dial", arc, f"band{i}", False)
    for name, mesh, mat in zip(("case", "face", "ticks", "needle"), G.dial(), ("chuck", "dialface", "dark", "dark")):
        add("Dial " + name, "dial", mesh, mat, name == "case")
    for k in ("gas", "water"):
        add(f"{k} pail", f"{k}_pail", G.pail(), "galv")
        wire, grip = G.bail()
        add(f"{k} bail", f"{k}_pail", wire, "rod")
        add(f"{k} grip", f"{k}_pail", grip, "rubber")
        add(f"{k} in the pail", f"{k}_level", G.liquid(), "gas" if k == "gas" else "clear")
    for name, mesh, mat in zip(("body", "wood", "lead"), G.pencil(), ("cedar", "wood", "lead")):
        add("Pencil " + name, "pencil", mesh, mat, name != "body")
    add("Sample grip", "gauge", G.sample_grip(), "rod")
    add("Comparison tab", "gauge", G.gauge(), "gauge", False)
    add("Putty plug", "putty", G.putty(), "putty")
    for name, mesh, mat in zip(("Blade", "Ferrule", "Grip"), G.spatula(), ("blade", "ferrule", "rubber")):
        add(name, "spatula", mesh, mat, name != "Blade")
    for i in range(SPLASH):
        add(f"Splash {i}", "spray", G.ball(1.0, 10, 7), "drop")
    for i in range(3):
        add(f"Hanging drop {i}", "spray", teardrop(), "drop")
        add(f"Falling drop {i}", "spray", G.ball(1.0, 16, 11, 1.04), "drop")
    for i in range(26):
        add(f"Rust flake {i}", "spray", G.flake(i), "old", False)
    add("Wet patch", "wet", G.puddle(3), "wet", False)
    add("Rust water patch", "wet", G.puddle(8, lobes=0.24), "wet", False)
    for i in range(PUFFS):
        add(f"Vapour {i}", "fx", (np.array([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0.0)], float), [(0, 1, 2, 3)]), "vapour", False)
    return P


PUFFS = 26


def teardrop():
    """A hanging drop of radius 1: its neck at the origin, its round foot at z = -2.4."""
    P = []
    for s in np.linspace(0.0, 1.0, 14):
        z = -2.4 * s
        r = 0.70 - 0.22 * math.sin(min(1.0, s / 0.35) * math.pi) if s < 0.35 else 0.0
        q = (z + 1.4) / 1.0
        r = max(r, math.sqrt(max(0.0, 1 - q * q))) if s > 0.16 else r
        P.append((max(r, 0.02), z))
    return G.lathe(P[::-1], 18)


# ---------------------------------------------------------------- the beads


@functools.lru_cache(maxsize=1)
def _seeds():
    rng = np.random.default_rng(72)
    x = rng.uniform(-0.208, 0.208, N_BEADS)
    phi = np.radians(rng.uniform(34, 152, N_BEADS))
    return dict(x=x, phi=phi, born=rng.uniform(0, 0.75, N_BEADS), r=0.0013 + 0.0018 * rng.random(N_BEADS) ** 2,
                run=rng.uniform(0, 1, N_BEADS), speed=rng.uniform(0.7, 1.3, N_BEADS))


def beads(grow, run, level=0.0):
    """(x, phi, radius, stretch) of each bead: it grows on the wall, then lets go and runs down to the water."""
    s = _seeds()
    r = s["r"] * np.clip((grow * 1.35 - s["born"]) / 0.35, 0, 1) ** 0.5
    floor = math.acos(np.clip(1 - level / (G.B - G.WALL), -1, 1)) if level > 0 else 0.06
    t = np.clip(run * 1.9 - 0.9 * s["run"], 0, None) * s["speed"]
    phi = np.maximum(s["phi"] - 2.2 * t**1.6, floor)
    gone = phi <= floor + 1e-6
    stretch = 1 + np.where((t > 0) & ~gone, 1.5 * np.minimum(1, 3 * t), 0)
    return s["x"], phi, np.where(gone, 0.0, r), stretch


def bead_points(grow, run, level=0.0):
    x, phi, r, st = beads(grow, run, level)
    c, n = G.oval(phi, G.WALL + G.LIFT)
    down = np.stack([-n[:, 1], n[:, 0]], 1)  # along the wall; its sign does not matter for a dome
    out = []
    for q in np.linspace(0, 1, BEAD_M):
        a = q * math.pi / 2
        for th in np.linspace(0, 2 * math.pi, BEAD_N, endpoint=False):
            u, w, h = math.cos(a) * math.cos(th), math.cos(a) * math.sin(th), 0.62 * math.sin(a)
            p = np.empty((N_BEADS, 3))
            p[:, 0] = x + r * u
            p[:, 1:] = c + (r * st * w)[:, None] * down - (r * h)[:, None] * n
            # a dome's rim on the curved wall: press it onto the oval
            out.append(p)
    return np.array(out).transpose(1, 0, 2).reshape(-1, 3)


def bead_mesh(grow, run):
    F = []
    for b in range(N_BEADS):
        o = b * BEAD_N * BEAD_M
        for i in range(BEAD_M - 1):
            F += [(o + i * BEAD_N + j, o + i * BEAD_N + (j + 1) % BEAD_N, o + (i + 1) * BEAD_N + (j + 1) % BEAD_N, o + (i + 1) * BEAD_N + j)
                  for j in range(BEAD_N)]
        F.append(tuple(o + j for j in range(BEAD_N))[::-1])
    return bead_points(grow, run), F


# ---------------------------------------------------------------- the fall


def _low(R):
    """How far the rotted can's lowest point is under its centre when turned by R."""
    return -float((_old_points() @ R.T)[:, 2].min())


@functools.lru_cache(maxsize=1)
def _old_points():
    """The points of the rotted can that can be its lowest one over the fall's range of tilts and rolls."""
    V = np.concatenate([p["mesh"][0] for p in parts().values() if p["part"] == "old_muffler"])
    V = V[V[:, 2] < 0]
    down = [-(G.rot("y", a) @ G.rot("x", b))[2] for a in np.radians(np.linspace(-3, 17, 161)) for b in np.linspace(-0.06, 0.01, 8)]
    keep = set()
    for k in range(0, len(down), 160):
        keep.update(np.argmax(V @ np.array(down[k:k + 160]).T, axis=0).tolist())
    return V[sorted(keep)]


TILT = math.radians(15)


def fall(tau):
    """The rotted can's pose at film second tau from its first touch (tau < 0: falling). Its right end hits at tau = 0, then the left
    end comes down; every later pose rests on the road (the lowest point exactly on it, or lifted by the two small bounces)."""
    s = tau / SLOW_FALL
    drop = math.sqrt(2 * 0.095 / G9)  # the right end's free fall, real seconds
    slap = 0.085  # the left end's fall after the touch
    if s <= 0:
        u = min(1.0, max(0.0, 1 + s / drop))
        tilt = TILT * u**2
        z0, z1 = G.CAR_AT[2], _low(G.rot("y", TILT)) + G.LIFT
        z = z0 + (z1 - z0) * u**2
        roll = -0.05 * u
    else:
        u = min(1.0, s / slap)
        tilt = TILT * (1 - u**2)
        after = max(0.0, s - slap)
        hop = 0.0
        t0 = 0.0
        for h, d in ((0.012, 0.099), (0.0035, 0.053)):
            if s > slap and t0 <= after < t0 + d:
                q = (after - t0) / d
                hop = 4 * h * q * (1 - q)
                tilt = -math.radians(1.6 if t0 == 0 else 0.5) * math.sin(math.pi * q)
            t0 += d
        roll = -0.05 * (1 - u)
        R = G.rot("y", tilt) @ G.rot("x", roll)
        z = _low(R) + G.LIFT + hop
    R = G.rot("y", tilt) @ G.rot("x", roll)
    back = 0.045 * min(1.0, max(0.0, (s + drop) / (2 * drop)))  # it lands a little behind where it hung
    return T((G.CAR_AT[0], G.CAR_AT[1] - back, z), R)


SETTLED = SLOW_FALL * (0.085 + 0.099 + 0.053)
FALL_S = SLOW_FALL * math.sqrt(2 * 0.095 / G9)


def flakes(tau):
    """Chips thrown out past the end that touches (tau >= 0), away from the can, ballistic in the same slow motion."""
    rng = np.random.default_rng(5)
    out = {}
    base = np.array([0.274, G.CAR_AT[1] - 0.035, 0.006])
    for i in range(26):
        a = math.radians(rng.uniform(-80, 55))
        v = np.array([0.62 * math.cos(a), 0.62 * math.sin(a), rng.uniform(0.35, 1.25)]) * rng.uniform(0.5, 1.0)
        size = rng.uniform(0.0020, 0.0055)
        lag, spin = rng.uniform(0, 0.02), rng.uniform(-30, 30, 3)
        s = tau / SLOW_FALL + 0.012 - lag
        if s < 0:
            continue
        land = (v[2] + math.sqrt(v[2] ** 2 + 2 * G9 * base[2])) / G9
        q = min(s, land)
        p = base + v * q + np.array([0, 0, -G9 * q * q / 2])
        R = G.rot("x", spin[0] * q) @ G.rot("y", spin[1] * q) @ G.rot("z", spin[2] * q)
        if s >= land:
            R = G.rot("z", spin[2] * land)
        out[f"Rust flake {i}"] = T((p[0], p[1], max(p[2], 0.27 * size)), R, size)
    return out


# ---------------------------------------------------------------- the drips


def drip(t, at, road=0.0, k=0, period=DRIP_S):
    """One hole's drips at film second t from the first release: the next drop swelling at the hole, the last one falling, its splash."""
    out = {}
    g = G9 / SLOW_DRIP**2
    n = math.floor(t / period)
    age = t - n * period
    h = at[2] - road
    grow = ease((age / period - 0.12) / 0.88)
    if grow > 0.05:
        out[f"Hanging drop {k}"] = T(at, None, DROP_R * (0.35 + 0.65 * grow))
    if t < 0:
        return out
    fallen = 0.5 * g * age * age
    z = at[2] - 2.4 * DROP_R - fallen
    if z > road + DROP_R:
        out[f"Falling drop {k}"] = T((at[0], at[1], z), None, DROP_R)
    elif k == 0:
        s = (age - math.sqrt(2 * max(1e-9, h - 3.4 * DROP_R) / g)) / SLOW_DRIP
        rng = np.random.default_rng(100 + n)
        for i in range(SPLASH):
            a = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / SPLASH
            v, up = rng.uniform(0.16, 0.34), rng.uniform(0.35, 0.75)
            zz = 0.0006 + up * s - G9 * s * s / 2
            if s >= 0 and zz > 0.0004:
                out[f"Splash {i}"] = T((at[0] + v * s * math.cos(a), at[1] + v * s * math.sin(a), road + zz), None, rng.uniform(0.0005, 0.0010))
    return out


def fall_seconds(h):
    """Film seconds a drop takes from the hole to the road."""
    return SLOW_DRIP * math.sqrt(2 * max(0.0, h - 3.4 * DROP_R) / G9)


def vapour(st, at, toward, spread, n=PUFFS, reach=0.5, rise=0.14, size=0.05):
    """Puffs drift down the exhaust path. Visibility uses their projected centres."""
    out = {}
    cam, rng = st["cam"], np.random.default_rng(17)
    d = np.asarray(toward, float)
    for i in range(n):
        ph, j, rate = (i + rng.random()) / n, rng.normal(0, 1, 3), rng.uniform(0.85, 1.15)
        q = (ph + st["t"] * 0.42 * rate) % 1.0
        p = np.asarray(at, float) + d * reach * q + j * spread * q + np.array([0, 0, rise * q * q])
        out[f"Vapour {i}"] = facing(p, cam, size * (0.35 + 1.3 * q), i * 1.7)
    return out


def facing(p, cam, s, turn=0.0):
    z = np.subtract(cam["loc"], p)
    z = z / np.linalg.norm(z)
    x = np.cross([0, 0, 1.0], z)
    x = x / max(1e-9, np.linalg.norm(x))
    R = np.stack([x, np.cross(z, x), z], 1) @ G.rot("z", turn)
    return T(p, R, s)


# ---------------------------------------------------------------- one frame

MOUNT = ("Inlet pipe", "Tailpipe", "Hanger left rubber", "Hanger left bracket", "Hanger right rubber", "Hanger right bracket", "Hanger tail rubber",
         "Hanger tail bracket", "Hanger tail rod", "Hanger pipe strap", "Heat shield")
NEW = tuple(f"new {k}" for k in ("shell", "left end cap", "right end cap", "left stub", "right stub", "left weld", "right weld", "left hanger rod",
                                 "right hanger rod", "lap weld")) + ("Weep hole lip",)
OLD = tuple(f"old {k}" for k in ("shell", "left end cap", "right end cap", "left stub", "right stub", "left weld", "right weld", "lap weld"))
CUT = ("cut left end cap", "cut right end cap", "Perforated tubes", "Tube perforations", "Baffle 0", "Baffle 1")
STANDS = ("Saddle stand 0", "Saddle stand 1")
FLIP_Z = G.B + 0.003 + G.LIFT
DIAL_PHI = -math.radians(128)


def dial_matrix():
    q, n = G.oval(DIAL_PHI)
    z = np.array([0.0, n[0], n[1]])
    x = np.array([1.0, 0, 0])
    return T(np.add(G.BENCH_AT, (0.02, q[0], q[1])), np.stack([x, np.cross(z, x), z], 1))


def pose(st) -> dict:
    """pose_of, worked out once for each state."""
    if "_pose" not in st:
        st["_pose"] = pose_of(st)
    return st["_pose"]


def pose_of(st) -> dict:
    """{part name: 4x4 matrix} of the parts shown. Car-set matrices are relative to the car's root (the renderer parents them to it)."""
    out, s = {}, st["set"]
    if s == "car":
        for n in MOUNT:
            out[n] = np.eye(4)
        if st["can"] == "new":
            for n in NEW:
                out[n] = T(G.CAR_AT)
            out["left clamp"] = out["right clamp"] = np.eye(4)
            if st["drip_t"] is not None:
                out.update(drip(st["drip_t"], (G.CAR_AT[0], G.CAR_AT[1], HUNG)))
            if st["wet"] > 0:
                out["Wet patch"] = T((G.CAR_AT[0], G.CAR_AT[1], 0.0001), None, (st["wet"], st["wet"], 1))
            if st["segment"] == "H3-pipe":
                # Slide the sample across the lip in its own plane. Keep the drill hole clear of the rim.
                phase = 0.5 - 0.5 * math.cos(math.pi * st["u"])
                slide = (0.0015 * phase, 0, 0.0045 - 0.009 * phase)
                out["Comparison tab"] = out["Sample grip"] = T(np.add(G.GAUGE_AT, slide))
            if st["segment"] == "I2-seal":
                k, lift = st["putty"], st["lift"]
                x = 0.014 * (1 - k)
                out["Putty plug"] = T((x, G.CAR_AT[1], HUNG))
                # Spring blade bears on the right shoulder of the patch, then the handle withdraws.
                tip = (x + 0.0016 + 0.052 * lift, G.CAR_AT[1], HUNG - 0.00072 / ((0.64 + 0.48*k)*(0.79 + 0.14*k)) - 0.016 * lift)
                blade = T(tip, G.rot("y", math.radians(25 + 14 * lift)))
                for name in ("Blade", "Ferrule", "Grip"):
                    out[name] = blade
        else:
            for n in OLD:
                out[n] = fall(st["tau"])
            out.update(flakes(st["tau"]))
            if st["wet"] > 0:
                out["Rust water patch"] = T((0.13, G.CAR_AT[1] - 0.065, 0.0001), None, (1.5 * st["wet"], st["wet"], 1))
        if st["segment"] == "C3-trip":
            out.update(vapour(st, (0.345, -2.10, 0.222), (0.10, -1.0, 0.04), 0.014,
                              n=16, reach=0.40, rise=0.068, size=0.034))
        elif st["steam"]:
            out.update(vapour(st, (0.345, -2.10, 0.222), (0.05, -1.0, 0.05), 0.018, reach=0.16, rise=0.042, size=0.042))
    elif s == "bench":
        at = T(G.BENCH_AT)
        for n in STANDS:
            out[n] = at
        if st["can"] == "new":
            for n in NEW:
                out[n] = at
            M = dial_matrix()
            for n in ("case", "face", "ticks", "band 0", "band 1", "band 2"):
                out["Dial " + n] = M
            out["Dial needle"] = M @ T((0, 0, 0), G.rot("z", math.radians(225 - 270 * st["needle"])))
        else:
            for n in CUT:
                out[n] = at
            out[f"cut shell {st['shell']}"] = at
            if st["segment"] == "F4-through":
                out["Opposite wall"] = out["Return tube"] = out["Far dividers"] = at
            if st["shell"] == "drilled":
                out["cut hole lip"] = at
            if st["depth"] > 5e-4:
                out["Puddle"] = at
            if st["grow"] > 0:
                out["Beads"] = at
            if st["ph"] is not None:
                out["pH paper"] = out["pH pad"] = at
            if st["drill"] is not None:
                tip = G.BENCH_AT[2] - G.B + st["drill"]
                for n in ("Twist drill", "Chuck", "Quill"):
                    out[n] = T((0, 0, tip), G.rot("z", st["turn"]))
                out["Feed press"] = np.eye(4)
            low = G.BENCH_AT[2] - G.B
            if st["drip_t"] is not None:
                out.update(drip(st["drip_t"], (0, 0, low)))
            if st["wet"] > 0:
                out["Wet patch"] = T((0, 0, 0.0001), None, (st["wet"], st["wet"], 1))
            if st["leak_t"] is not None:
                x, y = LEAKS[st["shell"] - 1]
                z = G.BENCH_AT[2] - G.B * math.sqrt(1 - (y / G.A) ** 2)
                out.update(drip(st["leak_t"], (x, y, z), period=0.62))
            if st["steam"]:
                out.update(vapour(st, np.add(G.BENCH_AT, (-0.20, -0.002, -0.008)), (1.0, 0.0, 0.03), 0.016, reach=0.36, rise=0.036, size=0.034))
    elif s == "flip":
        M = T((0, 0, FLIP_Z), G.rot("x", math.pi))
        for n in NEW:
            out[n] = M
        y = 0.0122
        z = FLIP_Z + G.B * math.sqrt(1 - (y / G.A) ** 2) + G.LIFT
        for n in ("Pencil body", "Pencil wood", "Pencil lead"):
            out[n] = T((-0.012, y, z), G.rot("x", -math.atan(G.B / G.A * y / G.A)))
    elif s == "pails":
        for k, x in (("gas", -0.118), ("water", 0.118)):
            out[f"{k} pail"] = T((x, 0, 0), G.rot("z", 0.5 if k == "gas" else 0.2))
            out[f"{k} bail"] = out[f"{k} grip"] = out[f"{k} pail"]
            z = st[k + "_z"]
            r = G.pail_radius(z) * 1.0035
            if z > 0.0088:
                out[f"{k} in the pail"] = T((x, 0, z), None, (r, r, 1))
    return out


# what a claim or a close-up is about: the meshes, and the piece of them in their own frame (lo, hi) when it is not the whole mesh
PUFF_NAMES = tuple(f"Vapour {i}" for i in range(PUFFS))
ENDS = ((-0.4, -2.2, 0.0), (0.4, -2.035, 1.0))
GROUPS = {
    "muffler": (("new shell", "new left end cap", "new right end cap"), None),
    "cut muffler": ((*(f"cut shell {n}" for n in range(len(EATEN) + 1)), "cut shell drilled", "cut left end cap", "cut right end cap"), None),
    "old muffler": (("old shell", "old left end cap", "old right end cap"), None),
    "weep hole": (("Weep hole lip", "cut hole lip"), None),
    "tailpipe": (("Tailpipe",), ((0.0, -2.2, 0.0), (0.5, -1.96, 1.0))),
    "tailpipe mouth": (("Tailpipe",), ENDS),
    "sample": (("Comparison tab",), None),
    "gas pail": (("gas pail",), None),
    "water pail": (("water pail",), None),
    "pails": (("gas pail", "water pail"), None),
    "steam": (PUFF_NAMES, None),
    "dial": (("Dial case", "Dial face", "Dial ticks", "Dial needle"), None),
    "drops": (("Beads",), ((0.095, -1.0, -0.058), (0.190, 1.0, 0.052))),
    "running drops": (("Beads",), ((-0.190, -1.0, -0.058), (-0.095, 1.0, 0.052))),
    "puddle": (("Puddle",), ((-0.085, -1.0, -1.0), (0.085, 1.0, 1.0))),
    "pH strip": (("pH pad", "pH paper"), ((-1.0, -1.0, -1.0), (1.0, 1.0, -0.008))),
    "drill": (("Twist drill", "Chuck"), None),
    "pencil": (("Pencil wood", "Pencil lead"), None),
    "putty": (("Putty plug",), None),
    "wet patch": (("Wet patch",), None),
}
RUST_HOLES = {"old shell": ((-0.095, -0.11, -0.062), (0.035, -0.050, 0.010)), "cut": ((0.011, 0.002, -0.07), (0.051, 0.038, -0.045))}


def group(st, name):
    """[(mesh name, piece)] of a group's parts shown in this frame."""
    shown = pose(st)
    if name == "rust hole":
        if "old shell" in shown:
            return [("old shell", RUST_HOLES["old shell"])]
        return [(n, RUST_HOLES["cut"]) for n in shown if n.startswith("cut shell")]
    if name == "puddle" and st["segment"] == "F3-nights":
        # The pool at the right wall, beyond the baffle.
        return [("Puddle", ((0.095, 0, -0.07), (0.188, 0.1, 0.0)))]
    names, piece = GROUPS[name]
    return [(n, piece) for n in names if n in shown]


def inside(V, piece):
    return V if piece is None else V[np.all((V >= piece[0]) & (V <= piece[1]), axis=1)]


def morph(st) -> dict:
    """{mesh name: its points} of the meshes that change shape in this frame."""
    out = {}
    if st["set"] == "pails":
        # Small travelling ripples on a moving level, fading at the rim and as the water settles.
        for k in ("gas", "water"):
            name = f"{k} in the pail"
            v = parts()[name]["mesh"][0].copy()
            x, y = v[:, 0], v[:, 1]
            a = min(1.0, max(0.0, (st[k + "_z"] - 0.009) / 0.01))
            r = np.hypot(x - 0.22, y + 0.12)
            v[:, 2] += a * 0.00085 * np.maximum(0, 1 - (x*x + y*y) / 0.86) * np.sin(20*r - 9*st["t"])
            out[name] = v
    if st["segment"] == "I2-seal":
        out["Putty plug"] = G.putty(spread=st["putty"])[0]
    if st["set"] == "bench" and st["can"] == "cut":
        if st["depth"] > 5e-4:
            pool = G.pool_points(st["depth"])
            top, bottom = np.split(pool, 2)
            x, y = top[:, 0], top[:, 1]
            # Local capillary fronts spread from individual drips and damp before the far wall.
            wall = np.clip((top[:, 2] - bottom[:, 2]) / 0.002, 0, 1)
            for cx, cy, phase in ((-0.016, 0.025, 0.11), (0.036, 0.017, 0.44), (-0.025, 0.019, 0.76), (0.143, 0.025, 0.21)):
                radius = np.hypot(x - cx, y - cy)
                age = (st["t"] + phase) % 0.95
                wave = (radius - 0.095 * age) / 0.0031
                height = 0.00081 * np.cos(wave * 1.55) * np.exp(-0.085 * wave**2)
                top[:, 2] += wall * height * ease(age / 0.07) * np.exp(-age * 2.9)
            top[:, 2] += 0.00020 * wall * np.exp(-y / 0.0016)
            out["Puddle"] = pool
        if st["grow"] > 0:
            out["Beads"] = bead_points(st["grow"], st["run"], st["depth"])
    return out


def group_points(st, name):
    """World points of a group, from the pose alone."""
    P, M, mo = parts(), pose(st), morph(st)
    off = np.array([0.0, st["car_y"], 0.0]) if st["set"] == "car" else np.zeros(3)
    out = []
    for n, piece in group(st, name):
        V = inside(mo.get(n, P[n]["mesh"][0]), piece)
        if name == "steam":
            V = V.mean(0, keepdims=True)  # (a puff counts by its middle: its edge fades out)
        out.append(V @ M[n][:3, :3].T + M[n][:3, 3] + off)
    return np.concatenate(out) if out else np.zeros((0, 3))


# ---------------------------------------------------------------- what sits on what


def _j(a, b, clearance=0.0, why=""):
    return dict(a=a, b=b, clearance=clearance, why=why)  # (part_contact.joint's own shape, kept free of its imports)


WHEELS = ("front_left", "front_right", "rear_left", "rear_right")
ANCHORS = ("road",)
JOINTS = [
    *(_j(k + "_support", k) for k in WHEELS), *(_j(k + "_support", "body") for k in WHEELS), *(_j(k, "road") for k in WHEELS),
    *(_j(f"{k}_bracket", "body") for k in ("left", "right", "tail")), *(_j(f"{k}_rubber", f"{k}_bracket") for k in ("left", "right", "tail")),
    _j("left_rubber", "muffler"), _j("right_rubber", "muffler"), _j("tail_rubber", "tail_rod"), _j("tail_rod", "tailpipe"),
    _j("gauge", "tailpipe"), _j("inlet", "muffler"), _j("tailpipe", "muffler"), _j("left_clamp", "inlet"), _j("right_clamp", "tailpipe"),
    _j("left_clamp", "muffler"), _j("right_clamp", "muffler"), _j("pipe_strap", "inlet"), _j("pipe_strap", "body"), _j("heat_shield", "body"),
    _j("stand_0", "road"), _j("stand_1", "road"), _j("muffler", "stand_0"), _j("muffler", "stand_1"), _j("water", "muffler"),
    _j("ph_strip", "muffler"), _j("dial", "muffler"), _j("press", "road"), _j("drill", "press"), _j("pencil", "muffler"), _j("putty", "muffler"),
    _j("gas_pail", "road"), _j("water_pail", "road"), _j("gas_level", "gas_pail"), _j("water_level", "water_pail"), _j("wet", "road"),
]
# surfaces that meet on purpose: pressed, welded or wet
SEATS = {frozenset(p) for p in [
    *((k + "_support", k) for k in WHEELS), *((k + "_support", "body") for k in WHEELS), *((k, "road") for k in WHEELS), *(("body", k) for k in WHEELS),
    *((f"{k}_rubber", f"{k}_bracket") for k in ("left", "right", "tail")), ("left_rubber", "muffler"), ("right_rubber", "muffler"),
    ("tail_rubber", "tail_rod"), ("tail_rod", "tailpipe"), ("water", "muffler"), ("water", "ph_strip"), ("drill", "muffler"),
    ("spray", "water"), ("spray", "muffler"), ("spray", "wet"), ("spray", "putty"), ("putty", "muffler"), ("spatula", "putty")]}


def free_parts(st) -> tuple:
    """What is in the air in this frame: drops and chips always, the rotted can until it has settled."""
    if st["segment"] == "I2-seal":
        return ("spray", "spatula")  # held at the grip outside frame, including on withdrawal
    return ("spray", "old_muffler") if st["can"] == "old" and st["tau"] < SETTLED else ("spray",)


def points(st) -> dict:
    """{part name: world points} of every shown mesh of this film (not the CC0 car), in the set's frame."""
    P, M, mo = parts(), pose(st), morph(st)
    off = np.array([0.0, st["car_y"], 0.0]) if st["set"] == "car" else np.zeros(3)
    return {n: mo.get(n, P[n]["mesh"][0]) @ m[:3, :3].T + m[:3, 3] + off for n, m in M.items()}


def muffler_physics() -> dict:
    """The numbers behind the pictures, worked out again here."""
    problems = []
    ratio = (G.PIPE_BORE / G.HOLE_R) ** 2
    if not 200 < ratio < 250:
        problems.append(f"the pipe's opening is {ratio:.0f} times the hole's")
    if abs(drop_radius() - DROP_R) > 0.0004:
        problems.append(f"a drop from this hole is {drop_radius() * 1000:.2f} mm in radius, drawn {DROP_R * 1000:.2f}")
    gas, water = G.pail_level(G.GALLON_M3), G.pail_level(G.WATER_M3)
    if not gas < water < G.PAIL["height"] - 0.008:
        problems.append("the pails do not hold a gallon of gasoline and its water")
    # fuel C8H18 + 12.5 O2 -> 8 CO2 + 9 H2O: kilograms of water per kilogram of fuel, then per US gallon at 0.745 kg/l
    per_gallon = 9 * 18.015 / 114.23 * 0.745 * 3.785
    if abs(per_gallon - 4.04) > 0.15:
        problems.append(f"octane gives {per_gallon:.2f} kg of water a gallon, the source says 4.04")
    for tau in np.linspace(-FALL_S, 3.6, 90):
        M = fall(float(tau))
        low = float((_old_points() @ M[:3, :3].T + M[:3, 3])[:, 2].min())
        if low < 0.0:
            problems.append(f"the falling can is {-low * 1000:.1f} mm in the road at {tau:.2f} s")
            break
    if abs((_old_points() @ fall(0.0)[:3, :3].T + fall(0.0)[:3, 3])[:, 2].min() - G.LIFT) > 2e-4:
        problems.append("the can does not touch the road at frame 0")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "pipe_over_hole": round(ratio, 1), "water_kg_per_gallon": round(per_gallon, 2),
            "drop_radius_mm": round(drop_radius() * 1000, 2), "pool_l_at_full": round(G.pool_litres(G.POOL_MAX), 2)}
