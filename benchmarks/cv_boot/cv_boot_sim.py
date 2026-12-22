"""EP.73. Where every part is in each frame: the two shafts, the balls between them, the boot, the grease it loses. Pure numpy; the
renderer only copies it.

parts() lists every mesh once. pose(st) gives the matrix of each part shown (a part left out is hidden), morph(st) the points of the
meshes that change shape. The film runs three times slower than the car: a tight turn at about 9 mph."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import cv_boot_geom as G

G9 = 9.81
SLOW = 3.0  # film seconds to one real second
OMEGA = 13.1  # rad/s: 4.15 m/s on a 0.317 m tyre
SPIN = OMEGA / SLOW  # rad/s as filmed
STEER = math.radians(28.0)  # the wheel's lock in the film (half shafts are built for up to about 45-50)
U_ANGLE = math.radians(38.0)
LAG = math.radians(0.9)  # the worn joint's play, let go once a ball
STEP = 2 * math.pi / G.N_BALLS
X = np.array([1.0, 0.0, 0.0])


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def T(t=(0, 0, 0), R=None):
    M = np.eye(4)
    M[:3, :3] = np.eye(3) if R is None else R
    M[:3, 3] = t
    return M


def rx(a):
    return G.rot("x", a)


def rz(a):
    return G.rot("z", a)


# ---------------------------------------------------------------- the joint's motion


def shaft_angle(st):
    """The half shaft's turn. A car driving forward turns it from the top towards the front: negative about +x."""
    return st["phase"] - st["roll"]


def wheel_angle(st):
    """The wheel side's turn: the same, less the play of a worn joint; a failed joint leaves it where it stopped."""
    if st.get("stopped") is not None:
        return st["phase"] - st["stopped"]
    return shaft_angle(st) + lag(st["roll"]) * st["worn_play"]


def lag(roll):
    """The play builds up while a ball climbs out of its pit and lets go at once: one click every sixth of a turn."""
    q = (roll / STEP) % 1.0
    return LAG * (q / 0.86 if q < 0.86 else (1 - q) / 0.14)


def clicks(roll):
    return int(math.floor(roll / STEP + 0.07))


def ball_places(theta, steer):
    """The six balls in J's frame: where the two tracks' planes cross, which is always the plane that halves the joint's angle."""
    a = rz(steer) @ X
    m = (a + X) / np.linalg.norm(a + X)
    phi = theta + STEP * np.arange(G.N_BALLS)
    e = np.stack([0 * phi, np.cos(phi), np.sin(phi)], 1)  # the track's direction on the shaft side
    v = e - (e @ m / (X @ m))[:, None] * X
    return G.PITCH_R * v / np.linalg.norm(v, axis=1)[:, None], m


def cardan(theta, beta):
    """A simple universal joint's output turn for its input turn: exact, from its two pins staying square to each other."""
    a_in = rx(theta) @ np.array([0.0, 1.0, 0.0])
    axis = rz(beta) @ X
    pin = np.cross(axis, a_in)
    pin /= np.linalg.norm(pin)
    local = rz(-beta) @ pin
    # the output yoke's pins start upright (+z) at theta 0
    return a_in, pin, math.atan2(-local[1], local[2])


# ---------------------------------------------------------------- the parts


@functools.lru_cache(maxsize=None)
def boot(kind):
    return G.Boot(torn=kind == "torn", split=kind == "split")


STRANDS, STRAND_K = 14, 26
DROPS_A_LIP = 7
N_DROPS = STRANDS * DROPS_A_LIP
SPLASH, SAND = 70, 60


@functools.lru_cache(maxsize=1)
def parts() -> dict:
    """{name: dict(part, mesh, mats, fmat, smooth, attr)}; a mesh is in its own rest frame, pose() carries it."""
    P = {}

    def add(name, part, mesh, mat, smooth=True, fmat=None, **attr):
        P[name] = dict(part=part, mesh=(np.asarray(mesh[0], float), [tuple(int(i) for i in q) for q in mesh[1]]), mats=mat if isinstance(mat, tuple) else (mat,),
                       smooth=smooth, fmat=fmat, attr=attr)

    # the joint
    cup = G.cup()
    add("Bell", "bell", cup, "forged", band=G.cup_attr(np.linspace(0, 2 * math.pi, 192, endpoint=False), True).ravel())
    V, F = G.cut_cup()
    nq = len(F) - 2 * (len(G.CUP_ROWS) + len(G.CUP_OUT) + 1)
    inner = 1 + len(G.CUP_ROWS)
    n = len(G.cut_phis())
    where = [2 if i >= nq else 0 if i // (n - 1) < inner else 1 for i in range(len(F))]
    add("Sectioned bell", "bell", (V, F), ("track", "forged", "sawn"), fmat=where, band=G.cup_attr(G.cut_phis(), False).ravel())
    add("Stub shaft", "bell", G.stub(), "forged")
    add("Stub paint", "bell", G.paint_dab(-0.0603, -0.0562, 0.60, 0.0225, 5), "paint")
    add("Inner race", "race", G.inner_race(), "track", band=G.race_attr())
    add("Ball cage", "cage", G.cage(), "cage")
    add("Broken cage", "cage", G.cage(True), "cage")
    for i in range(G.N_BALLS):
        add(f"Steel ball {i + 1}", f"ball_{i + 1}", G.ball_mesh(), "ball")
    add("Half shaft", "half_shaft", G.half_shaft(), "bar")
    add("Shaft paint", "half_shaft", G.paint_dab(), "paint")
    for kind in ("whole", "torn", "split"):
        B = boot(kind)
        add(f"Boot {kind}", "boot", (B.points(), B.F), ("rubber", "fibre"), fmat=B.fmat, **G.boot_fields(B))
    add("Torn fibres", "boot", (G.fibre_points(boot("torn"), 1.0, 0.0, 0.0), G.tube_faces(G.FIBRES, G.FIBRE_K, 5)), "fibre")
    add("Big clamp", "big_clamp", G.clamp(*G.BIG_CLAMP), "stainless")
    add("Small clamp", "small_clamp", G.clamp(*G.SMALL_CLAMP), "stainless")
    add("Packed grease", "grease", (G.grease_pack(1.0, 0.0), G.grease_faces()), "grease")
    grains, gf = G.grain_set()
    add("Sand in the grease", "fx", (grains.reshape(-1, 3), gf), "sand", False)
    # what flies
    add("Grease strands", "fx", (strands(0.0, 0.0), G.tube_faces(STRANDS, STRAND_K, 8)), "grease")
    drops = _blob(N_DROPS)
    add("Grease drops", "fx", drops, "grease")
    add("Muddy drops", "fx", _blob(SPLASH), "mud")
    more, mf = G.grain_set(SAND, 11)
    add("Flying sand", "fx", (more.reshape(-1, 3), mf), "sand", False)
    # the wheel end
    add("Tyre", "tyre", G.tyre(), "tyre")
    add("Alloy wheel", "wheel", G.wheel(), "alloy")
    add("Brake disc", "disc", G.rotor(), "disc")
    add("Hub", "hub", G.hub(), "forged")
    add("Steering knuckle", "knuckle", G.knuckle(), "cast")
    add("Caliper", "caliper", G.caliper(), "zinc")
    add("Brake pads", "pads", G.pads(), "pad")
    add("Caliper bracket", "bracket", G.carrier(), "cast")
    add("Strut", "strut", G.strut(), "strut")
    add("Brake hose", "hose", G.hose(), "hose")
    # the car's side
    add("Lower control arm", "control_arm", G.control_arm(), "arm")
    add("Arm bushings", "bushings", G.bushings(), "hose")
    add("Lower ball joint", "ball_joint", G.ball_joint(), "hose")
    add("Tie rod", "tie_rod", G.tie_rod_mesh(), "zinc")
    add("Rack bar", "tie_rod", G.rack_bar(), "zinc")
    add("Inner joint", "inner_joint", G.tripod(), "forged")
    add("Inner boot", "inner_boot", G.inner_boot(), "rubber", crease=np.zeros(len(G.inner_boot()[0])), grease=np.zeros(len(G.inner_boot()[0])))
    add("Gearbox", "gearbox", G.gearbox(), "alucast")
    add("Subframe", "subframe", G.subframe(), "arm")
    add("Arch liner", "body", G.liner(), "liner")
    add("Strut tower", "body", G.tower(), "arm")
    add("Front wing", "body", G.fender(), "paintwork")
    # the bench
    add("Rig base", "rig_base", G.rig_base(), "rig")
    add("Rig arm", "rig_arm", G.rig_arm(), "rig")
    add("Drive flange", "coupling", G.coupling(), "zinc")
    add("Universal joint input", "u_in", G.u_in(), "forged")
    add("Universal joint cross", "u_cross", G.cross(), "forged")
    add("Universal joint output", "u_out", G.u_out(), "forged")
    add("Output paint", "u_out", G.paint_dab(-0.0640, -0.0520, 0.60, 0.0138, 9), "paint")
    return P


# ---------------------------------------------------------------- thrown grease, splashed mud


@functools.lru_cache(maxsize=1)
def _unit_blob():
    return G.ball(1.0, 12, 8)


def _blob(n):
    V, F = _unit_blob()
    m = len(V)
    return np.tile(V, (n, 1)) * 0.001, [tuple(i + k * m for i in q) for k in range(n) for q in F]


@functools.lru_cache(maxsize=1)
def lips():
    """Where on the torn lip each strand hangs (row side, angle), and how fast it leaves."""
    rng = np.random.default_rng(77)
    phi = np.linspace(-0.80, 0.86, STRANDS) * G.TEAR_HALF + rng.uniform(-0.05, 0.05, STRANDS)
    return dict(phi=phi, side=np.arange(STRANDS) % 2, out=rng.uniform(0.06, 0.20, STRANDS), along=rng.uniform(-0.07, 0.10, STRANDS),
                r=rng.uniform(0.0008, 0.0021, STRANDS), beat=rng.uniform(0, 1, STRANDS))


def lip_points(turn, steer):
    """The strands' feet on the lips at a wheel-side turn (J's frame), (n, 3)."""
    B, s = boot("torn"), lips()
    return B.on_wall(np.where(s["side"] == 0, B.k, B.k + 1), s["phi"], -0.0008, 1.0, steer, turn)


@functools.lru_cache(maxsize=1)
def _lip_skin():
    B, s = boot("torn"), lips()
    return B.on_skin(np.where(s["side"] == 0, B.k, B.k + 1), s["phi"], -0.0008, 1.0)


def flight(turn, steer, ages, which=None):
    """Where grease that left the lips `ages` real seconds ago is now, when the wheel side stands at `turn` (J's frame): it leaves
    along the lip's own speed, a little outwards, and falls. which: the lip of each age (all lips by default, one age each)."""
    s = lips()
    which = np.arange(STRANDS) if which is None else np.asarray(which)
    ages = np.broadcast_to(np.asarray(ages, float), which.shape)
    u, r, phi = (q[which] for q in _lip_skin())
    p = boot("torn").place(u, r, phi + turn + OMEGA * ages, steer)
    a = rz(steer) @ X
    arm = p - (p @ a)[..., None] * a
    c, _ = G.spine(np.full(which.shape, G.CUFF_A + (G.CUFF_B - G.CUFF_A) * G.TEAR_PLEAT / G.PLEATS), steer)
    radial = p - c
    radial /= np.linalg.norm(radial, axis=-1, keepdims=True)
    v = np.cross(-OMEGA * a, arm) + s["out"][which][..., None] * radial + s["along"][which][..., None] * a
    return p + v * ages[..., None] + np.array([0, 0, -0.5 * G9]) * (ages * ages)[..., None]


STRAND_AGE = 0.074  # real seconds until a strand has thinned to drops


def strands(turn, steer, amount=1.0):
    """Viscous strings from the lips: each point is grease that left a moment earlier, thinning to beads at the end."""
    ages = STRAND_AGE * np.linspace(0, 1, STRAND_K) ** 1.15
    lip, age = np.meshgrid(np.arange(STRANDS), ages, indexing="ij")
    P = flight(turn, steer, age, lip)
    s = lips()
    q = np.linspace(0, 1, STRAND_K)
    wave = np.stack([0.5 + 0.5 * np.cos(2 * math.pi * (6.0 * q + b - turn * 1.0)) for b in s["beat"]])
    r = s["r"][:, None] * ((1 - q) ** 1.1 + 0.16) * (1 - 0.35 * q * wave) + s["r"][:, None] * 0.95 * q * wave ** 3
    r[:, -1] *= 0.3
    r[:, 0] *= 1.6
    return G.tubes(P, r * amount, 8)


DROP_GAP = 0.031  # real seconds between two drops off one lip


@functools.lru_cache(maxsize=1)
def _drop_dice():
    rng = np.random.default_rng(4242)
    return rng.normal(0, 0.035, (STRANDS, 97, 3)), 0.0008 * 3.6 ** rng.random((STRANDS, 97))


def thrown_drops(turn, steer, roll):
    """Drops that have left the strands, on their arcs, until they land. (centres, radii)."""
    clock = roll / OMEGA
    lip, j = np.meshgrid(np.arange(STRANDS), np.arange(DROPS_A_LIP), indexing="ij")
    beat = lips()["beat"][lip]
    n = np.floor(clock / DROP_GAP - beat).astype(int) - j
    age = clock - (n + beat) * DROP_GAP
    wild, size = _drop_dice()
    C = flight(turn, steer, age, lip) + wild[lip, n % 97] * age[..., None]
    R = np.where(age < STRAND_AGE * 0.8, 0.0, size[lip, n % 97])
    return C.reshape(-1, 3), R.ravel()


def landed(C, st):
    """Drops that have reached the road, the arm or the wheel are gone from the air."""
    z = C[:, 2]
    floor = -(G.AXLE_Z if st["set"] == "corner" else G.BENCH_Z) + 0.004
    arm = (abs(C[:, 1]) < 0.05 + 0.25 * np.clip(C[:, 0], 0, None)) & (C[:, 0] > -0.02) & (z < G.LCA_Z + 0.012) & (st["set"] == "corner")
    back = C @ (rz(st["steer"]) @ X) < 0.004  # behind the joint's mouth: the wheel and the knuckle are in the way
    return (z < floor) | arm | back


def blobs(C, R, stretch=None):
    V, _ = _unit_blob()
    V = V[None] * R[:, None, None]
    if stretch is not None:
        d = stretch / (np.linalg.norm(stretch, axis=1)[:, None] + 1e-9)
        V = V + (V @ d[:, :, None]) * d[:, None, :] * 0.8
    return (V + C[:, None]).reshape(-1, 3)


@functools.lru_cache(maxsize=4)
def splash_seeds(n, seed):
    rng = np.random.default_rng(seed)
    return dict(when=np.sort(rng.random(n)), v=np.stack([rng.uniform(-0.35, 0.15, n), rng.uniform(1.0, 1.9, n), rng.uniform(-0.15, 1.1, n)], 1),
                r=0.0006 * 3.4 ** rng.random(n), phi=rng.uniform(-0.75, 0.75, n) * G.TEAR_HALF, spread=rng.normal(0, 0.010, (n, 3)))


def splash(st, n, seed):
    """Road water (or sand) flung at the open tear: every drop arrives on its own moment of the shot. (centres, radii, velocities)"""
    s = splash_seeds(n, seed)
    B = boot("torn")
    k = B.on_wall(np.full(n, B.k), s["phi"], -0.001, st["tear"], st["steer"], wheel_angle(st)) + s["spread"] * (s["when"][:, None] > 0.25)
    left = (0.05 + s["when"] * st["splash_s"] - st["splash"]) / SLOW * 1.6  # real seconds until it lands
    C = k - s["v"] * left[:, None] + np.array([0, 0, 0.5 * G9]) * -(left[:, None] ** 2)
    return C, np.where((left > 0) & (left < 0.16), s["r"], 0.0), s["v"] + np.outer(-G9 * left, [0, 0, 1.0]) * -1


@functools.lru_cache(maxsize=1)
def grit_seeds():
    rng = np.random.default_rng(55)
    d = np.clip(np.round(rng.normal(0, 4.5, G.GRAINS)), -13, 15).astype(int)
    return dict(d=d, phi=np.clip(rng.normal(0.05, 0.50, G.GRAINS), -1.05, 1.25) * G.TEAR_HALF, deep=rng.uniform(-0.00005, 0.00025, G.GRAINS), rank=rng.permutation(G.GRAINS))


def grit_points(st):
    """Grains stuck in the grease round the tear; `grit` (0..1) is the share that has arrived."""
    B, s = boot("torn"), grit_seeds()
    P = B.on_wall(np.clip(B.k + s["d"], 0, B.shape[0] - 1), s["phi"], s["deep"], st["tear"], st["steer"], wheel_angle(st), st["slide"])
    rest = parts()["Sand in the grease"]["mesh"][0].reshape(G.GRAINS, -1, 3)
    here = (s["rank"] < st["grit"] * G.GRAINS)[:, None, None]
    return (rest * here + P[:, None]).reshape(-1, 3)


# ---------------------------------------------------------------- one frame

WHEEL_END = ("Tyre", "Alloy wheel", "Brake disc", "Hub")
UPRIGHT = ("Steering knuckle", "Caliper", "Brake pads", "Caliper bracket", "Strut", "Brake hose")
CAR_SIDE = ("Lower control arm", "Arm bushings", "Lower ball joint", "Gearbox", "Subframe", "Arch liner", "Strut tower", "Front wing")
BALLS = tuple(f"Steel ball {i + 1}" for i in range(G.N_BALLS))
FALLEN = (2, 3)  # the balls that drop out through the sawn window when the cage has gone


def origin(st):
    return np.array([0.0, 0.0, G.AXLE_Z if st["set"] == "corner" else G.BENCH_Z])


def pose(st) -> dict:
    """{part: 4x4 matrix} of everything shown."""
    if st["set"] == "car":
        return {}
    J = T(origin(st))
    th, tw, steer = shaft_angle(st), wheel_angle(st), st["steer"]
    side = J @ T(R=rz(steer))
    wheel, shaft = side @ T(R=rx(tw)), J @ T(R=rx(th))
    M = {}
    if st["set"] == "ujoint":
        a_in, pin, out = cardan(th, st["steer"])
        M["Universal joint input"] = J @ T(R=rx(th))
        M["Universal joint cross"] = J @ T(R=np.stack([np.cross(a_in, pin), a_in, pin], 1))
        # the output's own ears stand on z: its mesh is built on y, so a quarter turn is added
        M["Universal joint output"] = M["Output paint"] = side @ T(R=rx(out + math.pi / 2))
        M.update({"Rig base": J, "Rig arm": side, "Drive flange": shaft})
        return M
    if st["shaft"]:
        M.update({k: shaft for k in ("Half shaft", "Shaft paint")})
    if st["set"] == "corner":
        M.update({k: wheel for k in WHEEL_END + ("Bell",)})
        M.update({k: side for k in UPRIGHT})
        M.update({k: J for k in CAR_SIDE})
        M.update({k: shaft for k in ("Inner joint", "Inner boot")})
        R, at = G.tie_rod(steer)
        M["Tie rod"] = J @ T(at, R)
        M["Rack bar"] = J @ T(at + R @ np.array([0.300, 0.0, -0.022]))
    else:
        M["Rig base"] = J
        if st["shaft"]:
            M["Drive flange"] = shaft
        if st["bell"]:
            M.update({"Rig arm": side, "Stub shaft": wheel, "Stub paint": wheel, "Sectioned bell" if st["bell"] == "cut" else "Bell": side if st["bell"] == "cut" else wheel})
        if st["core"]:
            M["Inner race"] = shaft
            mid = th + 0.2 * (tw - th)  # (the opened outer tracks take most of the play)
            C, m = ball_places(mid if st.get("stopped") is None else th, steer)
            half = math.atan2(m[1], m[0])
            M["Broken cage" if st["core"] == "broken" else "Ball cage"] = J @ T(R=rz(half) @ rx(mid))
            for i, b in enumerate(BALLS):
                M[b] = J @ T(C[i] + _drop_out(st, i, C[i]), R=rz(half) @ rx(mid))
    if st["boot"]:
        name = "Boot " + st["boot"]
        M[name] = J
        if st["boot"] == "torn" and st["tear"] > 0.06:
            M["Torn fibres"] = J
        if st["clamps"]:
            M["Big clamp"] = wheel @ T((st["slide"], 0, 0))
            M["Small clamp"] = shaft @ T((st["slide"], 0, 0))
        if st["grit"] > 0:
            M["Sand in the grease"] = J
    if st["pack"] > 0:
        M["Packed grease"] = side
    if st["fling"]:
        M["Grease strands"] = M["Grease drops"] = J
    if st["splash"] is not None:
        M["Muddy drops"] = M["Flying sand"] = J
    return M


def _drop_out(st, i, c):
    """Two balls leave the sawn window: straight out past the cage's bars, then down to the plate."""
    if st["fallen"] is None or i not in FALLEN or st["fallen"] <= 0:
        return np.zeros(3)
    t = st["fallen"] / 2.4 - 0.05 * (i - FALLEN[0])  # (slowed 2.4 times)
    if t <= 0:
        return np.zeros(3)
    out = c / np.linalg.norm(c)
    v = 0.55
    p = out * v * t
    fall = -0.5 * G9 * max(0.0, t - 0.049) ** 2
    rest = -G.BENCH_Z + 0.0140 + G.BALL_R + G.LIFT - c[2]
    z = p[2] + fall
    if z <= rest:  # it lands and stays by its fellow, rolling a little
        z = rest
        p = out * min(v * t, 0.052)
    p[0] += (i - 2.5) * 0.026 * ease((t - 0.049) / 0.10)  # (they part on the way down)
    return np.array([p[0], max(p[1], -0.030), z])


def morph(st, only=None) -> dict:
    """The points of the parts that change shape (only: just these, for a measurement)."""
    M, out = pose(st), {}
    if st["set"] == "car":
        return out
    tw, th, steer = wheel_angle(st), shaft_angle(st), st["steer"]

    def wants(name):
        return name in M and (only is None or name in only)
    if wants("Sectioned bell"):
        out["Sectioned bell"] = G.cut_cup_points(tw, st["wear"])
    if st["boot"]:
        B = boot(st["boot"])
        if wants("Boot " + st["boot"]):
            split = st["boot"] == "split"
            out["Boot " + st["boot"]] = B.points(st["tear"] if B.torn else 0.0, steer, th if split else tw, st["slide"], tw if split else None)
        if wants("Torn fibres"):
            out["Torn fibres"] = G.fibre_points(B, st["tear"], steer, tw) + (st["slide"], 0, 0)
        if wants("Sand in the grease"):
            out["Sand in the grease"] = grit_points(st)
    if wants("Packed grease"):
        out["Packed grease"] = G.grease_pack(st["pack"], tw)
    if wants("Grease strands"):
        out["Grease strands"] = strands(tw, steer, st["fling"])
    if wants("Grease drops"):
        C, R = thrown_drops(tw, steer, st["roll"])
        out["Grease drops"] = blobs(C, np.where(landed(C, st), 0.0, R * st["fling"]))
    if wants("Muddy drops"):
        C, R, v = splash(st, SPLASH, 21)
        out["Muddy drops"] = blobs(C, R, v)
    if wants("Flying sand"):
        C, R, _ = splash(st, SAND, 22)
        rest = parts()["Flying sand"]["mesh"][0].reshape(SAND, -1, 3)
        out["Flying sand"] = (rest * (R > 0)[:, None, None] + C[:, None]).reshape(-1, 3)
    return out


def fields(st) -> dict:
    """{mesh: {attribute: values}} that move over a mesh: the sawn bell's cut stays put while its metal (texture, worn tracks) turns by."""
    M, tw, out = pose(st), wheel_angle(st), {}
    if "Sectioned bell" in M:
        V = G.cut_cup_points(tw, 0.0)
        out["Sectioned bell"] = dict(band=G.cup_attr(G.cut_phis() - tw, False).ravel(), rest=V @ rx(-tw).T)
    if "Packed grease" in M:
        out["Packed grease"] = dict(rest=G.grease_pack(st["pack"], tw) @ rx(-tw).T)
    return out


def tint(st) -> tuple:
    """What the materials read off each object's colour: (wear of the running surfaces, grease thrown about, wet grit)."""
    return st["wear"], float(st["boot"] in ("torn", "split") and st["set"] == "corner") * min(1.0, 2 * st["tear"]), st["wet"]


def tear_point(st):
    """The middle of the tear, in the world."""
    B = boot("torn")
    p = B.on_wall(np.array([B.k, B.k + 1]), np.zeros(2), 0.0, st["tear"], st["steer"], wheel_angle(st), st["slide"]).mean(0)
    return p + origin(st)


# ---------------------------------------------------------------- groups (what a shot is about)


def _near_tear(kind="torn", rows=6):
    B = boot(kind)
    i, j = np.meshgrid(np.arange(B.shape[0]), np.arange(B.shape[1]), indexing="ij")
    k = boot("torn").k
    keep = (i >= k - rows) & (i <= k + 1 + rows) & (abs(B.phi[j]) < G.TEAR_HALF * 1.02)
    return np.concatenate([np.flatnonzero(keep.ravel())])


def _bell_tracks():
    n = len(G.cut_phis())
    return np.arange(n * 18, n * (1 + len(G.CUP_ROWS)))  # the grooves' open ends at the mouth: the balls' cage stands before the rest


BAR = ((0.128, -1, -1), (0.246, 1, 1))
GROUPS = {
    "torn boot": (("Boot torn", None), ("Big clamp", None), ("Small clamp", None)),
    "boot": (("Boot whole", None), ("Big clamp", None), ("Small clamp", None)),
    "tear": (("Boot torn", "tear"), ("Boot whole", "crease")),
    "half shaft": (("Half shaft", BAR), ("Shaft paint", None)),
    "wheel": (("Tyre", None),),
    "wheel side": (("Boot split", "outboard"), ("Big clamp", None)),
    "outer shaft": (("Stub shaft", ((-0.0665, -1, -1), (0.0, 1, 1))), ("Stub paint", None)),  # (short of the bearing block)
    "balls": tuple((b, None) for b in BALLS),
    "cage": (("Ball cage", None),) + tuple((b, None) for b in BALLS),  # (with the balls in its windows)
    "core": (("Ball cage", None), ("Inner race", None)) + tuple((b, None) for b in BALLS),
    "grooves": (("Sectioned bell", "tracks"),),
    "bell": (("Sectioned bell", None),),
    "grease": (("Packed grease", "top"),),
    "clamp": (("Big clamp", None), ("Boot whole", "cuff")),
    "universal joint": (("Universal joint output", ((-0.075, -1, -1), (0.02, 1, 1))), ("Output paint", None)),
    "CV joint": (("Sectioned bell", None), ("Ball cage", None)) + tuple((b, None) for b in BALLS),
    "broken core": (("Broken cage", None), ("Inner race", None)),
    "loose balls": tuple((BALLS[i], None) for i in FALLEN),
}
# what turns: the mesh that carries it, its bright mark and the middle of its turn (the mesh's frame)
TURNS = {
    "torn boot": ("Big clamp", (0.0121, G.BIG_CLAMP[0] + 0.007, 0.0), (0.0121, 0.0, 0.0)),
    "half shaft": ("Half shaft", ((G.PAINT[0] + G.PAINT[1]) / 2, G.BAR_R, 0.0), ((G.PAINT[0] + G.PAINT[1]) / 2, 0.0, 0.0)),
    "outer shaft": ("Stub shaft", (-0.0582, 0.0225, 0.0), (-0.0582, 0.0, 0.0)),
    "wheel side": ("Big clamp", (0.0121, G.BIG_CLAMP[0] + 0.007, 0.0), (0.0121, 0.0, 0.0)),
    "universal joint": ("Universal joint output", (-0.0580, 0.0138, 0.0), (-0.0580, 0.0, 0.0)),
}


def turn_of(st, name):
    """The simulation's own angle of a turning group (rad), for the true rate."""
    if name == "universal joint":
        return cardan(shaft_angle(st), st["steer"])[2]
    return shaft_angle(st) if name == "half shaft" else wheel_angle(st)


def true_rate(before, now, name, fps):
    d = turn_of(now, name) - turn_of(before, name)
    return math.degrees((d + math.pi) % (2 * math.pi) - math.pi) * fps


def group(st, name):
    shown = pose(st)
    return [(m, piece) for m, piece in GROUPS[name] if m in shown]


@functools.lru_cache(maxsize=None)
def _index(piece):
    if piece == "tracks":
        return _bell_tracks()
    if piece == "top":  # the grease's own surface, not its underside against the race
        return np.arange(len(parts()["Packed grease"]["mesh"][0]) // 2)
    if piece == "cuff":  # the boot's own seat under the band
        return np.arange(7 * boot("whole").shape[1])
    if piece == "outboard":  # the outer skin on the wheel's side of a boot torn right round
        B = boot("split")
        return np.arange((B.k + 1) * B.shape[1])
    return _near_tear("torn" if piece == "tear" else "whole")


def inside(V, piece):
    if piece is None:
        return V
    if isinstance(piece, str):
        return V[_index(piece)]
    lo, hi = piece
    return V[np.all((V >= lo) & (V <= hi), 1)]


def group_points(st, name):
    M, shape = pose(st), morph(st, {m for m, _ in GROUPS[name]})
    out = []
    for m, piece in group(st, name):
        V = inside(shape.get(m, parts()[m]["mesh"][0]), piece)
        out.append(V @ M[m][:3, :3].T + M[m][:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3))


# ---------------------------------------------------------------- seats


def _j(a, b, clearance=0.0, why=""):
    return dict(a=a, b=b, clearance=clearance, why=why)


CAR_WHEELS = ("front_left", "front_right", "rear_left", "rear_right")
ANCHORS = ("road", "body", "subframe", "rig_base")  # the road, the car's own structure, the rig bolted to the ground
JOINTS = [
    _j("tyre", "wheel"), _j("wheel", "disc"), _j("disc", "hub"), _j("hub", "bell"), _j("hub", "knuckle", 0.0006, "the wheel bearing's play"),
    _j("knuckle", "strut"), _j("knuckle", "bracket"), _j("caliper", "bracket"), _j("caliper", "pads"), _j("hose", "strut"), _j("hose", "caliper"),
    _j("pads", "disc", 0.0006, "a pad stands just off the disc with the brake released"),
    _j("ball_joint", "knuckle"), _j("ball_joint", "control_arm"), _j("bushings", "control_arm"), _j("bushings", "subframe"),
    _j("tie_rod", "knuckle", 0.0004, "a ball end turns in its eye"), _j("tie_rod", "subframe"),
    _j("inner_boot", "half_shaft"), _j("inner_boot", "inner_joint"), _j("inner_joint", "gearbox"), _j("gearbox", "subframe"),
    _j("boot", "bell"), _j("boot", "half_shaft", 0.0012, "slides on the bar until it reaches its seat"),
    _j("big_clamp", "boot"), _j("small_clamp", "boot"),
    _j("race", "half_shaft"), _j("cage", "race", 0.0005, "a sliding fit"), _j("half_shaft", "rig_base"), _j("coupling", "half_shaft"), _j("bell", "rig_arm"), _j("rig_arm", "rig_base"),
    *[_j(f"ball_{i + 1}", "race", 0.0007, "a ball rolls in its track") for i in range(G.N_BALLS) if i not in FALLEN],
    _j("u_in", "u_cross"), _j("u_out", "u_cross"), _j("u_in", "rig_base"), _j("u_out", "rig_arm"), _j("u_in", "coupling"),
    _j("rig_base", "road"), _j("tyre", "road"),
    *(_j(k + "_support", k) for k in CAR_WHEELS), *(_j(k + "_support", "body") for k in CAR_WHEELS), *(_j(k, "road") for k in CAR_WHEELS),
]
SEATS = {frozenset(p) for p in [
    ("tyre", "wheel"), ("wheel", "disc"), ("disc", "hub"), ("hub", "bell"), ("knuckle", "strut"), ("knuckle", "bracket"), ("caliper", "bracket"), ("caliper", "pads"),
    ("hose", "strut"), ("hose", "caliper"), ("ball_joint", "knuckle"), ("ball_joint", "control_arm"), ("bushings", "control_arm"), ("bushings", "subframe"),
    ("tie_rod", "knuckle"), ("tie_rod", "subframe"), ("inner_joint", "gearbox"), ("gearbox", "subframe"), ("race", "half_shaft"), ("coupling", "half_shaft"), ("u_in", "coupling"),
    ("u_in", "u_cross"), ("u_out", "u_cross"), ("rig_arm", "rig_base"),
    # the CC0 car, seated on its hubs as in EP.71
    *((k + "_support", k) for k in CAR_WHEELS), *((k + "_support", "body") for k in CAR_WHEELS), *((k, "road") for k in CAR_WHEELS), *(("body", k) for k in CAR_WHEELS),
    # grease is soft: it lies against all it covers
    ("grease", "bell"), ("grease", "race"), ("grease", "cage"), ("grease", "boot"), ("grease", "half_shaft"), *[("grease", f"ball_{i + 1}") for i in range(G.N_BALLS)],
]}


def joints(st) -> list:
    """The seats that hold in this frame: a boot slid up its shaft is carried by the shaft alone."""
    return [j for j in JOINTS if st["slide"] < 1e-6 or {j["a"], j["b"]} != {"boot", "bell"}]


def free_parts(st) -> tuple:
    return tuple(f"ball_{i + 1}" for i in FALLEN) if st["set"] == "bench" and st["fallen"] is not None else ()


# ---------------------------------------------------------------- the physics gate


def cv_boot_physics() -> dict:
    """The film's numbers against the mechanism: equal speed at every angle, balls in both tracks, a universal joint's pulse, the throw."""
    problems, seen = [], {}
    worst, off = 0.0, 0.0
    for steer in np.radians([-45, -28, 0, 28]):
        for th in np.linspace(0, 2 * math.pi, 25):
            C, m = ball_places(th, steer)
            a = rz(steer) @ X
            worst = max(worst, float(abs(C @ m).max()))
            for i, c in enumerate(C):  # the same track angle on both shafts: the wheel side turns exactly with the shaft
                side = rz(-steer) @ c
                d = math.atan2(side[2], side[1]) - math.atan2(c[2], c[1])
                off = max(off, abs((d + math.pi) % (2 * math.pi) - math.pi))
            if abs(np.arccos(np.clip(a @ m, -1, 1)) - np.arccos(np.clip(X @ m, -1, 1))) > 1e-9:
                problems.append("the balls' plane does not halve the angle")
    seen.update(balls_off_plane_mm=round(worst * 1000, 6), speed_error_deg=round(math.degrees(off), 6))
    if worst > 1e-9 or off > 1e-9:
        problems.append("the balls leave the halving plane or the two sides turn apart")
    q = np.linspace(0, 2 * math.pi, 721)
    out = np.unwrap([cardan(t, U_ANGLE)[2] for t in q])
    rate = np.diff(out) / np.diff(q)
    lo, hi = math.cos(U_ANGLE), 1 / math.cos(U_ANGLE)
    seen["universal_joint_speed"] = [round(float(rate.min()), 3), round(float(rate.max()), 3)]
    if abs(rate.min() - lo) > 0.01 or abs(rate.max() - hi) > 0.01:
        problems.append("the universal joint's output does not pulse between cos and 1/cos of its angle")
    speed = OMEGA * G.TYRE_R
    radius = 2.6 / math.sin(STEER)
    seen.update(car_mph=round(speed * 2.23694, 1), lateral_g=round(speed ** 2 / radius / G9, 2), clicks_per_turn=G.N_BALLS)
    if not 4 <= speed * 2.23694 <= 12 or speed ** 2 / radius / G9 > 0.5:
        problems.append("the wheel is not in a slow, tight turn")
    throw = OMEGA * float(np.linalg.norm(lip_points(0.0, 0.0)[:, 1:], axis=1).max())
    seen["grease_leaves_at_m_s"] = round(throw, 2)
    if not 0.3 < throw < 0.9:
        problems.append(f"grease leaves the lip at {throw:.2f} m/s")
    if not G.BALL_R * 2 < G.CUP_R - G.RACE_R + 0.0125:
        problems.append("a ball does not fit between its tracks")
    return dict(status="FAIL" if problems else "PASS", problems=problems, **seen)
