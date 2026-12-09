"""EP.57 geometry (numpy only, no Blender): a real-size 225/45 R17 tyre with a moulded tread, its vent spews (the hairs), the
segmented mould that closes round it, and the 2-D profiles of the macro cutaways (mould, rubber, bladder; the spring vent).

Every moving part is built so it cannot pass through its neighbour (owner, 2026-12-09: "fewer parts overlapping"):
- the mould's tread face IS the tyre's tread surface pushed out by GAP, so closed it sits just clear of the rubber everywhere;
- the rubber's top in the cutaway is min(mould face - GAP, the rising level), so it can fill a cavity but never enter the steel;
- a hair is part of the tyre's own mesh (rooted in it), bends away from the surface, and is flattened (never pushed through) at the
  road by the contact clamp;
- the spring vent's coil wraps the stem with clearance and ends on the head and the shoulder; shut, the head stops just short of
  its seat;
- on the trimmer a hair is cut (and drawn sunk into the rubber) before any part of it reaches the blade or its holder.
tests/test_ep57_tyre.py checks these numerically.

Tyre frame: the axle is the y axis, the tyre turns in the x-z plane; theta = 0 at the top (+z), increasing towards +x.
Units: metres."""
from __future__ import annotations

import math

import numpy as np

# ---------------------------------------------------------------- the tyre: 225/45 R17
WIDTH = 0.225
BEAD_R = 0.4318 / 2                      # 17 in rim seat
R = BEAD_R + 0.45 * WIDTH                # 0.3172 m: outer radius at the crown centre
CROWN_HALF = 0.098                       # the tread runs to +-98 mm
CROWN_DROP = 0.0035                      # the crown falls this much from centre to tread edge
DEPTH = 0.0078                           # new tread depth (8 mm class)
PITCHES = 64                             # tread pitches round the tyre
GAP = 0.0004                             # the mould's clearance from the rubber when closed

GROOVES = [(-0.068, 0.0095), (-0.026, 0.0115), (0.026, 0.0115), (0.068, 0.0095)]   # circumferential grooves: centre, width
EDGE = 0.0007                            # groove wall rounding (smoothstep width)


def _s(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _band(dist, half):
    """1 inside a band of half-width `half` (distance `dist` from its centre line), 0 outside, with a rounded wall."""
    return _s((half - np.abs(dist)) / EDGE + 0.5)


def tread_depth(theta, x):
    """How far (m) the surface is cut below the crown at (theta, x): the grooves, the shoulder slots and the rib notches."""
    theta = np.asarray(theta, float)
    x = np.asarray(x, float)
    d = np.zeros(np.broadcast(theta, x).shape)
    for xc, w in GROOVES:
        d = np.maximum(d, DEPTH * _band(x - xc, w / 2))
    p = 2 * math.pi / PITCHES
    ax = np.abs(x)
    # shoulder slots: from the outer groove out over the shoulder, slanted, 5 mm wide, getting shallower outward
    slant = 0.35 * (ax - 0.073) / R
    ph = ((theta - slant * np.sign(x) + 0.5 * p) % p) - 0.5 * p
    slot = _band(ph * R, 0.0025) * _s((ax - 0.073) / 0.002) * (1.0 - 0.45 * _s((ax - 0.095) / 0.012))
    d = np.maximum(d, DEPTH * 0.92 * slot)
    # middle-rib notches: from the outer groove inward 14 mm, 4 mm wide, offset half a pitch
    ph2 = ((theta + 0.5 * p - 0.5 * p + 0.25 * (ax - 0.047) / R * np.sign(x)) % p) - 0.5 * p
    notch = _band(ph2 * R, 0.002) * _s((ax - 0.046) / 0.0015) * _s((0.0635 - ax) / 0.0015)
    d = np.maximum(d, DEPTH * 0.8 * notch)
    return d


# ---------------------------------------------------------------- the cross-section profile (x lateral, r radius)

def _catmull(pts, n_per):
    pts = np.asarray(pts, float)
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        for t in np.linspace(0, 1, n_per, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return np.array(out)


def crown_r(x):
    return R - CROWN_DROP * (np.asarray(x) / CROWN_HALF) ** 2


def outer_profile(n_crown=200):
    """The outer surface from the left bead, up the left sidewall, across the crown, down to the right bead: (x, r, is_crown)."""
    side = [(-0.1005, BEAD_R - 0.002), (-0.1075, BEAD_R + 0.008), (-0.1115, BEAD_R + 0.022), (-0.1145, 0.262), (-0.1150, 0.276),
            (-0.1125, 0.291), (-0.1070, 0.3035), (-0.1015, 0.3105)]
    left = _catmull(side + [(-CROWN_HALF, float(crown_r(-CROWN_HALF)))], 8)
    xs = np.linspace(-CROWN_HALF, CROWN_HALF, n_crown)
    crown = np.stack([xs, crown_r(xs)], 1)
    right = left[::-1].copy()
    right[:, 0] *= -1
    prof = np.concatenate([left[:-1], crown, right[1:]])
    is_crown = np.concatenate([np.zeros(len(left) - 1, bool), np.ones(n_crown, bool), np.zeros(len(right) - 1, bool)])
    return prof, is_crown


def inner_profile():
    """The inner liner, right bead back to the left bead (closes the outer profile into a loop): (x, r)."""
    pts = [(0.0985, BEAD_R - 0.002), (0.0935, BEAD_R + 0.004), (0.0985, BEAD_R + 0.030), (0.1005, 0.268), (0.0965, 0.290),
           (0.0870, 0.2995), (0.060, 0.3022), (0.0, 0.3035)]
    half = _catmull(pts, 7)
    other = half[::-1][1:].copy()
    other[:, 0] *= -1
    return np.concatenate([half, other])


def tyre_mesh(n_theta=1536, n_crown=200):
    """The tyre as one closed mesh: (verts (N, 3), quads (M, 4) as vertex indices, per-vertex tread depth (N,))."""
    prof, is_crown = outer_profile(n_crown)
    inner = inner_profile()
    loop_x = np.concatenate([prof[:, 0], inner[1:-1, 0]])
    loop_r = np.concatenate([prof[:, 1], inner[1:-1, 1]])
    crown = np.concatenate([is_crown, np.zeros(len(inner) - 2, bool)])
    th = np.arange(n_theta) * (2 * math.pi / n_theta)
    T, X = np.meshgrid(th, loop_x, indexing="ij")
    Rr = np.broadcast_to(loop_r, T.shape).copy()
    dep = np.where(crown[None, :], tread_depth(T, X), 0.0)
    Rr = Rr - dep
    verts = np.stack([Rr * np.sin(T), X, Rr * np.cos(T)], -1).reshape(-1, 3)
    m = len(loop_x)
    i = np.arange(n_theta)[:, None]
    j = np.arange(m)[None, :]
    a = i * m + j
    b = i * m + (j + 1) % m
    c = ((i + 1) % n_theta) * m + (j + 1) % m
    d = ((i + 1) % n_theta) * m + j
    quads = np.stack([a, d, c, b], -1).reshape(-1, 4)
    return verts, quads, dep.reshape(-1)


def surface_point(theta, x):
    """A point on the tread surface and its outward normal (crown only)."""
    r = float(crown_r(x) - tread_depth(theta, x))
    p = np.array([r * math.sin(theta), x, r * math.cos(theta)])
    e = 1e-4
    dr_dt = (float(crown_r(x) - tread_depth(theta + e, x)) - r) / e
    dr_dx = (float(crown_r(x + e) - tread_depth(theta, x + e)) - r) / e
    radial = np.array([math.sin(theta), 0.0, math.cos(theta)])
    tang = np.array([math.cos(theta), 0.0, -math.sin(theta)])
    n = radial - dr_dt / max(r, 1e-6) * tang - dr_dx * np.array([0.0, 1.0, 0.0])
    return p, n / np.linalg.norm(n)


# ---------------------------------------------------------------- the vents (one per block top) and the hairs

VENT_X = (-0.091, -0.079, -0.049, -0.006, 0.006, 0.049, 0.079, 0.091)   # shoulder (2 lanes), middle rib, centre rib (2 lanes)


def vents(seed=57):
    """(theta, x) of every vent: block tops on every rib, every pitch (the centre rib's two lanes staggered half a pitch); a little
    scatter like a real mould. About 500 round the tyre, 15-30 mm apart, as on a new tyre."""
    rng = np.random.default_rng(seed)
    p = 2 * math.pi / PITCHES
    out = []
    for k in range(PITCHES):
        for x in VENT_X:
            if abs(x) > 0.07:                     # shoulder blocks: between two slots (a slot's centre is at k p + its slant)
                th = k * p + 0.35 * (abs(x) - 0.073) / R * math.copysign(1.0, x) + 0.5 * p
            elif abs(x) < 0.01:
                th = k * p + (0.5 * p if x > 0 else 0.0)
            else:
                th = k * p
            th += rng.uniform(-0.04, 0.04) * p
            out.append((th, x + rng.uniform(-0.0012, 0.0012)))
    return out


HAIR_R0, HAIR_R1 = 0.00042, 0.00016       # a hair's radius at its root and near its tip (the vents are about 0.8 mm)
HAIR_SIDES, HAIR_RINGS = 6, 7
SINK = 0.0002                             # a cut hair is drawn this far under its root (inside the rubber)


def hair_paths(seed=58):
    """For each vent: the hair's centre line (HAIR_RINGS points from the root, which sits 0.3 mm inside the rubber) and its theta."""
    rng = np.random.default_rng(seed)
    out = []
    for th, x in vents():
        p, n = surface_point(th, x)
        L = rng.uniform(0.0065, 0.0125)
        side = np.cross(n, [0.0, 1.0, 0.0])
        side = side / (np.linalg.norm(side) + 1e-9)
        bend = rng.uniform(-0.45, 0.45) * side + rng.uniform(-0.3, 0.3) * np.array([0.0, 1.0, 0.0])
        pts = []
        for k in range(HAIR_RINGS):
            s = k / (HAIR_RINGS - 1)
            pts.append(p - 0.0003 * n + (L * s + 0.0003) * n + L * (s * s) * bend)
        out.append({"theta": th, "x": x, "pts": np.array(pts), "len": L, "n": n})
    return out


def hair_mesh(paths, scale_len=None, sink=None):
    """Tubes along the hair paths: (verts, quads, tris). scale_len[i] in 0..1 shortens hair i from its tip (wear); a hair at 0
    collapses into its root. sink[i] True: hair i is gone (the trimmer cut it): all its points sit SINK below its root, inside
    the rubber, so nothing is left standing for the blade to touch."""
    V, Q, T = [], [], []
    ang = np.arange(HAIR_SIDES) * 2 * math.pi / HAIR_SIDES
    for i, h in enumerate(paths):
        k = 1.0 if scale_len is None else float(scale_len[i])
        pts = h["pts"]
        root = pts[0]
        if sink is not None and sink[i]:
            base = len(V)
            V.extend([root - SINK * h["n"]] * (HAIR_RINGS * HAIR_SIDES + 1))
            for r_i in range(HAIR_RINGS - 1):
                for a in range(HAIR_SIDES):
                    p0 = base + r_i * HAIR_SIDES + a
                    p1 = base + r_i * HAIR_SIDES + (a + 1) % HAIR_SIDES
                    Q.append((p0, p1, p1 + HAIR_SIDES, p0 + HAIR_SIDES))
            top = base + (HAIR_RINGS - 1) * HAIR_SIDES
            for a in range(HAIR_SIDES):
                T.append((top + a, top + (a + 1) % HAIR_SIDES, top + HAIR_SIDES))
            continue
        pts = root + (pts - root) * max(k, 0.03)
        base = len(V)
        for r_i, c in enumerate(pts):
            s = r_i / (len(pts) - 1)
            t = pts[min(r_i + 1, len(pts) - 1)] - pts[max(r_i - 1, 0)]
            t = t / (np.linalg.norm(t) + 1e-12)
            u = np.cross(t, [0.0, 1.0, 0.0])
            if np.linalg.norm(u) < 1e-6:
                u = np.cross(t, [1.0, 0.0, 0.0])
            u = u / np.linalg.norm(u)
            v = np.cross(t, u)
            rad = HAIR_R0 + (HAIR_R1 - HAIR_R0) * s
            for a in ang:
                V.append(c + rad * (math.cos(a) * u + math.sin(a) * v))
        for r_i in range(len(pts) - 1):
            for a in range(HAIR_SIDES):
                p0 = base + r_i * HAIR_SIDES + a
                p1 = base + r_i * HAIR_SIDES + (a + 1) % HAIR_SIDES
                Q.append((p0, p1, p1 + HAIR_SIDES, p0 + HAIR_SIDES))
        tip = len(V)
        V.append(pts[-1] + 0.6 * HAIR_R1 * (pts[-1] - pts[-2]) / (np.linalg.norm(pts[-1] - pts[-2]) + 1e-12))
        top = base + (len(pts) - 1) * HAIR_SIDES
        for a in range(HAIR_SIDES):
            T.append((top + a, top + (a + 1) % HAIR_SIDES, tip))
    return np.array(V), np.array(Q, int), np.array(T, int)


TRIM_CUT = -0.022            # the trimmer cuts a hair once its root comes this close before the top (the blade's leading edge, with margin)
TRIM_PAST = 0.17             # the hairs under and just past the blade and its holder (out to x = 54 mm) were cut before the shot starts
TRIM_EDGE = 0.00025          # the blade's edge over the block tops at the top of the tyre
# outlines in the plane the tyre turns in, hub-centred, z measured from R + TRIM_EDGE: the ground steel bar (its edge leads, at
# x = -4 mm) and the holder it is clamped in; both run right across the tread (the set extrudes them along the axle)
TRIM_BLADE = ((-0.004, 0.0), (0.018, 0.0015), (0.022, 0.012), (-0.002, 0.012))
TRIM_HOLDER = ((0.006, 0.012), (0.05, 0.012), (0.05, 0.04), (0.006, 0.04))
TRIM_CLEAR = HAIR_R0 + 0.0002   # a hair is cut before any point of its centre line comes this close to the steel (its radius + margin)
TRIM_STEP = 0.0005              # the turn steps the cut is checked at (0.16 mm of tread: under the margin)


def _outline_gap(P, poly):
    """A lower bound of the distance from points P (..., 2) to a convex outline (negative inside): the largest signed distance
    to its edge lines."""
    poly = np.asarray(poly, float)
    c = poly.mean(0)
    d = np.full(P.shape[:-1], -np.inf)
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        e = b - a
        nrm = np.array([e[1], -e[0]]) / np.linalg.norm(e)
        if np.dot(c - a, nrm) > 0:
            nrm = -nrm
        d = np.maximum(d, (P - a) @ nrm)
    return d


def hair_line(h, m=48):
    """m points along hair h's full centre line, root to the tip of its end cone (as hair_mesh draws it)."""
    pts = h["pts"]
    tip = pts[-1] + 0.6 * HAIR_R1 * (pts[-1] - pts[-2]) / (np.linalg.norm(pts[-1] - pts[-2]) + 1e-12)
    pts = np.vstack([pts, tip])
    u = np.linspace(0, len(pts) - 1, m)
    i0 = np.minimum(u.astype(int), len(pts) - 2)
    f = (u - i0)[:, None]
    return pts[i0] * (1 - f) + pts[i0 + 1] * f


def trim_gap(h, phi):
    """The smallest gap between hair h at full length, its root turned to `phi` (0 under the blade's edge line, negative before
    it), and the blade or its holder; negative: inside the steel."""
    P = hair_line(h)
    a = np.atleast_1d(np.asarray(phi, float))[:, None] - h["theta"]
    c, s = np.cos(a), np.sin(a)
    x = c * P[None, :, 0] + s * P[None, :, 2]
    z = -s * P[None, :, 0] + c * P[None, :, 2] - (R + TRIM_EDGE)
    Q = np.stack([x, z], -1)
    return np.minimum(_outline_gap(Q, TRIM_BLADE).min(1), _outline_gap(Q, TRIM_HOLDER).min(1))


_CUT_PHI = {}


def trim_cut_phi(paths) -> np.ndarray:
    """For each hair, the turn (its root's angle from the top, negative before it) at which the trimmer cuts it: the first step at
    which the whole hair at full length would come within TRIM_CLEAR of the blade or its holder, and no later than TRIM_CUT."""
    key = id(paths)
    if key not in _CUT_PHI:
        phis = np.arange(-0.12, TRIM_CUT, TRIM_STEP)
        out = np.full(len(paths), TRIM_CUT)
        for i, h in enumerate(paths):
            near = np.nonzero(trim_gap(h, phis) < TRIM_CLEAR)[0]
            if len(near):
                out[i] = phis[max(near[0] - 1, 0)]
        _CUT_PHI[key] = (paths, out)
    return _CUT_PHI[key][1]


def trim_scale(paths, spin: float) -> np.ndarray:
    """Hair lengths on the trimming spindle after it has turned the tyre from 0 to `spin` (phi = theta + spin; the blade sits over
    phi = 0): 1 for a hair the blade has not reached, 0 for one it has cut (drawn sunk: hair_mesh(..., sink=scale == 0))."""
    cut = trim_cut_phi(paths)
    out = np.ones(len(paths))
    for i, h in enumerate(paths):
        th = h["theta"] % (2 * math.pi)
        if th + spin >= 2 * math.pi + cut[i] or th <= TRIM_PAST:
            out[i] = 0.0
    return out


def roll_clamp(verts, angle, ground_z):
    """The tyre turned by `angle` about its axle (centre at the origin) and pressed onto the road at z = ground_z: whatever would go
    below the road is laid flat on it (the contact patch), never through it."""
    c, s = math.cos(angle), math.sin(angle)
    x = c * verts[:, 0] + s * verts[:, 2]
    z = -s * verts[:, 0] + c * verts[:, 2]
    z = np.maximum(z, ground_z)
    return np.stack([x, verts[:, 1], z], 1)


# ---------------------------------------------------------------- the segmented mould round the tyre

SEGMENTS = 9
MOULD_OUT = 0.372                        # the segments' outer radius


PRESS_N_THETA = 3072                     # the press tyre's grid round (0.65 mm) ...
PRESS_N_CROWN = 400                      # ... and across the crown (0.49 mm); the segments' faces are built on the same points
GAP_MOVING = 0.0002                      # the clearance kept while a segment slides open or shut
TRAVEL_CHECKED = 0.0105                  # past this the face is clear of the deepest cut whatever its angle


def _crown_grid(n_theta, n_crown):
    """The press tyre's crown as drawn: radius at each grid point (rows round the tyre, columns across), as tyre_mesh builds it."""
    th = np.arange(n_theta) * (2 * math.pi / n_theta)
    xs = np.linspace(-CROWN_HALF, CROWN_HALF, n_crown)
    T, X = np.meshgrid(th, xs, indexing="ij")
    return th, xs, crown_r(X) - tread_depth(T, X)


def segment_face(k, n_theta=PRESS_N_THETA, n_crown=PRESS_N_CROWN):
    """Segment k's tread face on the press tyre's own grid: (row angles, crown xs, face radius per row and column).

    The tyre is drawn as flat facets between its grid points, so every face point sits GAP above the highest tyre point of the
    facets round it (however a facet is split into triangles, it stays under the steel). The segment opens straight out along its
    centre line, so away from that line a face point also slides sideways over the rubber; on the wall of a cross slot that would
    drag steel through the block, so the face is set back there as far as the slide needs (a draft on the leading wall of each
    cross rib, steeper toward the segment's ends). One grid cell is left between neighbouring segments (the parting line)."""
    th, xs, tr = _crown_grid(n_theta, n_crown)
    h = 2 * math.pi / n_theta
    trx = tr.copy()                                                   # the highest of each point and its neighbours across
    trx[:, 1:] = np.maximum(trx[:, 1:], tr[:, :-1])
    trx[:, :-1] = np.maximum(trx[:, :-1], tr[:, 1:])
    side = shoulder_r(n_crown)                                        # past the crown edge the sidewall's first point (no cuts)
    trx[:, 0] = np.maximum(trx[:, 0], side)
    trx[:, -1] = np.maximum(trx[:, -1], side)
    i0 = int(math.floor(k * n_theta / SEGMENTS)) + 1
    i1 = int(math.floor((k + 1) * n_theta / SEGMENTS))
    rows = np.arange(i0, i1 + 1)
    mid = (k + 0.5) * 2 * math.pi / SEGMENTS
    phi = rows * h - mid

    def under(f):
        """Highest tyre point under the face facets round each row once the face has slid f cells back (per row)."""
        lo = rows - 1 - np.ceil(f).astype(int)
        hi = rows + 1 - np.floor(f).astype(int)
        out = np.full((len(rows), len(xs)), -np.inf)
        for m in range(4):
            idx = lo + m
            ok = idx <= hi
            out[ok] = np.maximum(out[ok], trx[idx[ok] % n_theta])
        return out

    face = under(np.zeros(len(rows))) + GAP
    r0 = R - DEPTH - CROWN_DROP
    for d in np.arange(0.0001, TRAVEL_CHECKED, 0.0001):
        moved = np.arctan2(r0 * np.sin(rows * h) + d * math.sin(mid), r0 * np.cos(rows * h) + d * math.cos(mid))
        f = (((rows * h - moved) + math.pi) % (2 * math.pi) - math.pi) / h
        face = np.maximum(face, under(f) + GAP_MOVING - d * np.cos(phi)[:, None])
    return rows * h, xs, face


def shoulder_r(n_crown=PRESS_N_CROWN) -> float:
    """Radius of the tyre's first outline point past the crown edge (the slots stop at the crown edge, the shoulder runs on)."""
    prof, is_crown = outer_profile(n_crown)
    return float(prof[int(np.argmax(is_crown)) - 1, 1])


def segment_mesh(k, n_theta=PRESS_N_THETA, n_crown=PRESS_N_CROWN):
    """Segment k: its tread face (segment_face) closed into a block out to MOULD_OUT, the face running 0.2 mm past the crown edge
    toward the side plates: (verts, quads, centre angle)."""
    th, xs, face = segment_face(k, n_theta, n_crown)
    xs = np.concatenate([[-CROWN_HALF - 0.0002], xs, [CROWN_HALF + 0.0002]])
    edge = np.maximum(face[:, :1], shoulder_r(n_crown) + GAP)                      # over the shoulder: clear of its first point
    face = np.concatenate([edge, face, np.maximum(face[:, -1:], shoulder_r(n_crown) + GAP)], 1)
    n_t, n_x = face.shape
    T, X = np.meshgrid(th, xs, indexing="ij")
    front = np.stack([face * np.sin(T), X, face * np.cos(T)], -1)
    back = np.stack([MOULD_OUT * np.sin(T), X, MOULD_OUT * np.cos(T)], -1)
    V = np.concatenate([front.reshape(-1, 3), back.reshape(-1, 3)])
    nf = n_t * n_x
    i = np.arange(n_t - 1)[:, None]
    j = np.arange(n_x - 1)[None, :]
    a = i * n_x + j
    Q = [np.stack([a, a + 1, a + n_x + 1, a + n_x], -1).reshape(-1, 4),                   # the tread face
         np.stack([a + nf, a + n_x + nf, a + n_x + 1 + nf, a + 1 + nf], -1).reshape(-1, 4)]  # the back
    ii = np.arange(n_t - 1)
    for jj, flip in ((0, False), (n_x - 1, True)):                                       # the two flat sides (facing the side plates)
        q = np.stack([ii * n_x + jj, (ii + 1) * n_x + jj, (ii + 1) * n_x + jj + nf, ii * n_x + jj + nf], -1)
        Q.append(q[:, ::-1] if flip else q)
    jj = np.arange(n_x - 1)
    for i_, flip in ((0, False), (n_t - 1, True)):                                       # the two ends (facing the next segments)
        q = np.stack([i_ * n_x + jj, i_ * n_x + jj + nf, i_ * n_x + jj + 1 + nf, i_ * n_x + jj + 1], -1)
        Q.append(q[:, ::-1] if flip else q)
    return V, np.concatenate(Q), (k + 0.5) * 2 * math.pi / SEGMENTS


# ---------------------------------------------------------------- the macro cutaway across the tread (section at theta = SEC_T)

SEC_T = 0.5 * 2 * math.pi / PITCHES      # mid-pitch: the section passes through the centre-rib vent
SEC_X = (-0.062, 0.062)                  # the cutaway's lateral window
VENT_R = 0.0004                          # a vent's bore radius (0.8 mm)
SEC_VENTS = (0.0,)                       # the vents the section cuts through (lateral positions)


def mould_face(x):
    """Height of the mould's tread face in the cutaway (z = 0 at the crown centre, up = out of the tyre)."""
    x = np.asarray(x, float)
    return (crown_r(x) - R) - tread_depth(SEC_T, x) + GAP


def rubber_top(x, level, gap=GAP):
    """The rubber's top: its rising level (domed between the steel ribs, the way it flows), but never closer than `gap` to the steel."""
    x = np.asarray(x, float)
    face = mould_face(x)
    ribs = np.array([xc for xc, _ in GROOVES])
    near = np.min(np.abs(x[..., None] - ribs), axis=-1) if x.ndim else min(abs(x - r) for r in ribs)
    dome = 0.0012 * _s(near / 0.012)
    return np.minimum(face - gap, level + dome)


def air_pockets(level, xs=None):
    """The gaps still holding air (lateral spans where the rubber has not reached the steel by more than 0.25 mm)."""
    xs = np.linspace(*SEC_X, 600) if xs is None else xs
    open_ = (mould_face(xs) - rubber_top(xs, level)) > 0.00025 + GAP
    spans, start = [], None
    for x, o in zip(xs, open_):
        if o and start is None:
            start = x
        if not o and start is not None:
            spans.append((start, x))
            start = None
    if start is not None:
        spans.append((start, xs[-1]))
    return spans


# ---------------------------------------------------------------- the spring vent (valve) in its bore

class Valve:
    """A spring vent in section (z up out of the tyre, the mould face at z = 0), dimensions of the patent drawings' order (mm class).
    closed = 0: the head stands HEAD_DROP proud of the face, the air passes round it; closed = 1: rubber has pushed it flush (its top
    SEAT_CLEAR short of the seat)."""
    BORE_R = 0.0016            # the insert's bore (above the seat)
    SEAT_R = 0.0010            # the seat's opening: narrower than the head, so the head closes on it
    COUNTER_R = 0.00135        # the counterbore the head sits in, flush with the face, when closed
    HEAD_R = 0.00125
    HEAD_T = 0.0004
    HEAD_DROP = 0.0007         # open: the head hangs this far below the mould face
    STEM_R = 0.00035
    STEM_L = 0.0065
    COIL_R = 0.00075           # the spring's mean radius (it sits on the head's top, round the stem)
    WIRE_R = 0.00011
    SHOULDER_Z = 0.0058        # the spring's upper seat (a shoulder in the bore)
    INSERT_TOP = 0.0080

    SEAT_CLEAR = 0.00002       # shut, the head's top stops this short of the seat (a contact the clip check would count)

    @classmethod
    def head_bottom(cls, closed: float) -> float:
        """The head's bottom face height (the mould face is z = 0): -HEAD_DROP open, -SEAT_CLEAR (flush to the eye) closed."""
        return -cls.SEAT_CLEAR - (cls.HEAD_DROP - cls.SEAT_CLEAR) * (1.0 - closed)

    RIDE = 0.00005             # once the rubber arrives, the head rides this far over it

    @classmethod
    def closed_at(cls, head_bottom: float) -> float:
        return (head_bottom + cls.HEAD_DROP) / (cls.HEAD_DROP - cls.SEAT_CLEAR)

    @classmethod
    def head_on(cls, level: float) -> float:
        """The head's bottom over a rubber `level`: hanging open until the rubber arrives, then riding on it up to its stop."""
        return max(-cls.HEAD_DROP, min(-cls.SEAT_CLEAR, level + cls.RIDE))

    @classmethod
    def coil(cls, closed: float, turns: float = 6.0, n: int = 360):
        """The spring's centre line from the head's top (above the seat, inside the bore) to the shoulder."""
        z0 = cls.head_bottom(closed) + cls.HEAD_T + cls.WIRE_R + 0.00004
        z1 = cls.SHOULDER_Z - cls.WIRE_R - 0.00004
        t = np.linspace(0, 1, n)
        a = t * turns * 2 * math.pi
        return np.stack([cls.COIL_R * np.cos(a), cls.COIL_R * np.sin(a), z0 + (z1 - z0) * t], 1)
