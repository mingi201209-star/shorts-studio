"""EP.75. Every object of the film and where it stands at a timeline state: one registry the renderer builds from, the timeline poses
and the gates measure. No Blender import."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import kingpin_fifthwheel as F
from . import kingpin_geom as K
from . import kingpin_marks as X
from . import kingpin_pin as P
from . import kingpin_tractor as T
from . import kingpin_van as V
from .kingpin_geom import AXLE_Z, BOGIE_Y, KP, LEG_Y, PIVOT, TRUNNION

# ---------------------------------------------------------------- matrices


def tr(x=0.0, y=0.0, z=0.0, R=None):
    m = np.eye(4)
    m[:3, 3] = x, y, z
    if R is not None:
        m[:3, :3] = R
    return m


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(3)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    m[i, i] = m[j, j] = c
    m[i, j], m[j, i] = -s, s
    return m


def about(p, R):
    return tr(*p) @ tr(R=R) @ tr(*[-v for v in p])


CURVE_R = 520.0  # the bend's radius along the rig's lane (m), to the left


def on_curve(s, x=0.0):
    """The road's frame at arc length s along the rig's lane, x metres to its right: (x, y, heading)."""
    a = s / CURVE_R
    return -CURVE_R + (CURVE_R + x) * math.cos(a), (CURVE_R + x) * math.sin(a), a


# ---------------------------------------------------------------- the registry
# name: (its mesh, material, part, sharp angle, frame)
# frames: B the trailer's axles, T the tractor, M the coupling fixed on it, F the fifth wheel (rocks on its trunnions), V the trailer, S posed by name


@functools.lru_cache(maxsize=None)
def cab():
    return T.cab()


@functools.lru_cache(maxsize=None)
def rear():
    return V.rear()


@functools.lru_cache(maxsize=None)
def cargo(half):
    return V.cargo(half)


REG = {
    "Tractor frame": (T.tractor_frame, "frame", "tractor_frame", 30, "T"), "Cut frame": (T.cut_frame, "cradle", "tractor_frame", 30, "T"), "Axles": (T.axles, "cast", "axles", 35, "T"), "Springs": (T.springs, "flap", "springs", 35, "T"),
    "Flap hangers": (T.flap_hangers, "frame", "tractor_frame", 30, "T"), "Mud flaps": (T.mud_flaps, "flap", "mud_flaps", 30, "T"),
    "Grille bars": (T.grille_bars, "chrome", "cab", 40, "T"), "Bumper": (T.bumper, "chrome", "bumper", 30, "T"), "Mirrors": (T.mirrors, "gasket", "mirrors", 40, "T"), "Mirror glass": (T.mirror_glass, "mirror", "mirrors", 30, "T"),
    "Diesel tanks": (T.side_tanks, "alloy", "side_tanks", 30, "T"), "Cab inside": (T.cab_inside, "trim", "cab", 35, "T"), "Cab seats": (T.seats, "seat", "cab", 35, "T"), "Door handles": (T.door_handles, "chrome", "cab", 40, "T"),
    "Wipers": (T.wipers, "gasket", "cab", 40, "T"), "Roof markers": (T.roof_lamps, "amber", "cab", 40, "T"), "Cab steps": (T.steps, "tread", "steps", 30, "T"), "Exhaust stack": (T.exhaust, "chrome", "exhaust", 40, "T"),
    "Cab guard": (T.cab_guard, "fitting", "cab_guard", 30, "T"), "Air lines": (T.air_lines, "hose", "air_lines", 40, "T"),
    "Fifth wheel": (lambda: F.top_plate("full"), "plate", "fifth_wheel", 30, "F"), "Fifth wheel half": (lambda: F.top_plate("half"), "plate", "fifth_wheel", 30, "F"), "Fifth wheel window": (lambda: F.top_plate("window"), "plate", "fifth_wheel", 30, "F"),
    "Mount": (lambda: F.mount("full"), "bracket", "mount", 30, "M"), "Mount half": (lambda: F.mount("half"), "bracket", "mount", 30, "M"),
    "Jaw left": (lambda: F.jaw(-1), "jaw", "jaw_left", 30, "S"), "Jaw right": (lambda: F.jaw(1), "jaw", "jaw_right", 30, "S"), "Plunger": (F.plunger, "machined", "plunger", 30, "S"), "Lock spring": (F.spring, "spring", "spring", 40, "S"),
    "Release bar": (F.release_bar, "bar", "release_bar", 30, "S"), "Safety latch": (F.latch, "latch", "latch", 30, "S"),
    "Kingpin": (P.kingpin, "pin", "kingpin", 30, "S"), "Kingpin weld": (P.weld, "weld", "kingpin", 50, "S"),
    "Coupler": (lambda: P.coupler("full"), "skid", "coupler", 30, "V"), "Coupler cut": (lambda: P.coupler("cut"), "skid", "coupler", 30, "V"), "Coupler strip": (lambda: P.coupler("strip"), "skid", "coupler", 30, "V"), "Coupler puck": (lambda: P.coupler("puck"), "skid", "coupler", 30, "S"),
    "Van skin": (V.skin, "van", "van_box", 30, "V"), "Van posts": (V.posts, "van", "van_box", 30, "V"), "Van rivets": (V.rivets, "van", "van_box", 40, "V"), "Van rails": (V.rails, "rail", "van_box", 30, "V"),
    "Van beams": (V.beams, "galv", "van_floor", 30, "V"), "Van deck": (V.deck, "oak", "van_floor", 30, "V"), "Van door": (lambda: rear()["door"], "van", "van_box", 30, "V"), "Van seal": (lambda: rear()["seal"], "gasket", "van_box", 30, "V"),
    "Van door hardware": (lambda: rear()["hardware"], "galv", "van_box", 35, "V"), "Underride guard": (V.underride, "frame", "van_box", 30, "V"), "Bogie": (V.bogie, "frame", "van_bogie", 30, "V"), "Bogie axles": (V.bogie_axles, "cast", "van_axles", 35, "B"),
    "Bogie springs": (V.bogie_springs, "flap", "van_springs", 35, "B"), "Van flaps": (V.flaps, "flap", "van_flaps", 30, "V"), "Landing gear": (V.gear, "frame", "landing_gear", 30, "V"), "Landing legs": (V.legs, "galv", "landing_legs", 30, "S"),
    "Van red lamps": (lambda: V.lamps()["red"], "marker", "van_box", 30, "V"), "Van amber lamps": (lambda: V.lamps()["amber"], "amber", "van_box", 30, "V"), "Tape red": (lambda: V.tape()["red"], "tape_red", "van_box", 0, "V"), "Tape grey": (lambda: V.tape()["grey"], "tape_grey", "van_box", 0, "V"),
    "Van skin cut": (lambda: V.skin(True), "van", "van_box", 30, "V"), "Van posts cut": (lambda: V.posts(True), "van", "van_box", 30, "V"), "Van rails cut": (lambda: V.rails(True), "rail", "van_box", 30, "V"), "Van beams cut": (lambda: V.beams(True), "galv", "van_floor", 30, "V"),
    "Van deck cut": (lambda: V.deck(True), "oak", "van_floor", 30, "V"), "Pallets": (lambda: cargo(True)["wood"], "pallet", "cargo", 30, "V"), "Cartons": (lambda: cargo(True)["carton"], "carton", "cargo", 30, "V"), "Carton tape": (lambda: cargo(True)["tape"], "carton_tape", "cargo", 30, "V"),
    "Mug": (P.mug, "ceramic", "mug", 35, "S"), "Ghost mug": (P.mug, "ghost_mug", "fx", 35, "S"), "Rule": (lambda: P.ruler()[0], "machined", "rule", 30, "S"), "Rule marks": (lambda: P.ruler()[1], "ink", "rule", 0, "S"),
    "Throat ring": (lambda: P.ring_block()[0], "cast", "throat_ring", 30, "S"), "Ring stand": (lambda: P.ring_block()[1], "bracket", "ring_stand", 30, "S"),
    "Glove": (P.glove, "leather", "glove", 0, "S"), "Sleeve": (P.sleeve, "cloth", "glove", 0, "S"), "Torch": (lambda: P.torch()[0], "anodised", "torch", 30, "S"), "Torch lens": (lambda: P.torch()[1], "torchlens", "torch", 30, "S"),
    "Load arrows": (X.load_arrows, "chalk", "graphic", 30, "S"), "Load column": (X.load_column, "column", "graphic", 30, "S"), "Push arrow": (lambda: X.flat_arrow(0.17, 0.060), "chalk", "graphic", 30, "S"), "Pull arrow": (lambda: X.flat_arrow(0.17, 0.060), "chalk", "graphic", 30, "S"), "Steer arrow": (X.arc_arrow, "chalk", "graphic", 30, "S"),
    "Lift arrow": (lambda: X.arrow(0.115, 0.055), "chalk", "graphic", 30, "S"), "Push side arrow": (lambda: X.arrow(0.135, 0.050), "chalk", "graphic", 30, "S"), "Pull side arrow": (lambda: X.arrow(0.135, 0.050), "chalk", "graphic", 30, "S"),
    "Torch beam": (X.beam, "beam", "fx", 0, "S"), "Grease bead": (F.bead, "smear", "fx", 0, "S"), "Lip grease": (F.lip_grease, "lipgrease", "fx", 40, "S"),
    **{f"Grease blob {i}": ((lambda i=i: P.grease_blob(i)), "grease", "fx", 0, "S") for i in range(8)},
}
CAB_PIECES = {"paint": "paint", "glass": "glass", "gasket": "gasket", "grille": "grille", "lamp": "lens", "bezel": "chrome", "lines": "lines", "trim": "trim"}
CAB = tuple("Cab " + p for p in CAB_PIECES)

TRACTOR = ("Tractor frame", "Axles", "Springs", "Flap hangers", "Mud flaps", "Grille bars", "Bumper", "Mirrors", "Mirror glass", "Diesel tanks", "Cab inside", "Cab seats", "Door handles", "Wipers", "Roof markers", "Cab steps", "Exhaust stack", "Cab guard") + CAB
VAN = ("Coupler", "Van skin", "Van posts", "Van rivets", "Van rails", "Van beams", "Van deck", "Van door", "Van seal", "Van door hardware", "Underride guard", "Bogie", "Bogie axles", "Bogie springs", "Van flaps", "Landing gear", "Landing legs",
       "Van red lamps", "Van amber lamps", "Tape red", "Tape grey", "Kingpin", "Kingpin weld")
VAN_CUT = ("Coupler cut", "Van skin cut", "Van posts cut", "Van rails cut", "Van beams cut", "Van deck cut", "Pallets", "Cartons", "Carton tape", "Kingpin", "Kingpin weld")
VANS = {"full": VAN, "cut": VAN_CUT, "strip": ("Coupler strip", "Kingpin", "Kingpin weld"), "pin": ("Kingpin", "Kingpin weld"), "plate": ("Coupler cut", "Kingpin", "Kingpin weld"), None: ()}
WHEELS_PLATE = {"full": "Fifth wheel", "half": "Fifth wheel half", "window": "Fifth wheel window"}
WHEEL_PIECES = ("tyre", "rim", "lug nuts")


def legs_down(dz):
    """How far the legs are wound out (m) for their feet to stand on the ground with the kingpin dz off its coupled height."""
    return KP[2] + V.FOOT + dz * (LEG_Y - BOGIE_Y) / -BOGIE_Y - K.LIFT


def frames(st) -> dict:
    """The vehicles' own frames in the world."""
    if st["place"] == "highway":
        x, y, a = on_curve(st["s"])
        t = tr(x, y, 0, rot("z", a))
        v = t @ tr(*KP) @ tr(0, st["gap"], 0)
    else:
        t = tr(0, st["surge"] - st["gap"], 0)
        v = tr(*KP) @ tr(0, st["surge"], 0)
    phi = math.atan2(st["dz"], -BOGIE_Y)
    level = v @ tr(R=rot("z", st["yaw"]))  # (the bogie's springs give: its wheels stay on the ground whatever the nose does)
    v = v @ about((0, BOGIE_Y, AXLE_Z - KP[2]), rot("x", phi)) @ tr(R=rot("z", st["yaw"]))
    if st.get("vlift"):  # (C5 "holds": the trailer tries to lift off the fifth wheel and stops a millimetre or two up, the pin's head caught on the shut jaws' seat)
        v = v @ tr(0, 0, st["vlift"])
    if st["lean"]:  # the bodies lean on their springs; the tyres do not (all of it is a fraction of a degree)
        v = v @ about((0, 0, -0.55), rot("y", st["lean"]))
    m = t @ tr(*KP)
    tt = t @ tr(0, st.get("flex", 0.0), 0)  # (the tractor's own body, shifted on its frame under a tug: the coupling and what bolts to it stay with the road)
    if st.get("rock"):  # (E6: the tractor rocks on the fifth wheel's trunnion shaft: its frame, cab, springs and mount tilt together — the mount stays bolted to the frame rails and the fifth wheel stays on the pin; the tyres stay planted)
        tt = t @ about((KP[0] + TRUNNION[0], KP[1] + TRUNNION[1], KP[2] + TRUNNION[2]), rot("x", st["rock"]))
    return {"T": t, "TT": tt, "TW": t, "M": m, "TM": m @ about(TRUNNION, rot("x", st.get("rock", 0.0))) if st.get("rock") else m, "F": m @ about(TRUNNION, rot("x", st["tilt"])), "V": v, "B": level}


def pose(st) -> dict:
    """{object: its 4x4 matrix in the world} for everything shown but the world itself."""
    out = {}
    W = frames(st)
    F_ = W["F"]
    if st["truck"] == "full":
        out.update({n: W["TT"] for n in TRACTOR})
        for key, (hub, _, _) in T.WHEELS.items():
            m = W["TW"] @ tr(*hub, rot("x", -st["spin"]))
            out.update({f"Wheel {key} {p}": m for p in WHEEL_PIECES})
        out["Mount half" if st["fw"] == "half" else "Mount"] = W["TM"]
        if st["lines"]:
            out["Air lines"] = W["TT"]
    elif st["truck"] == "cut":
        out["Cut frame"], out["Mount half"] = W["TT"], W["M"]
        if st.get("cutwheels"):  # (D1-under: the far-side wheels turn behind the saw cut, so the backing truck reads as one)
            for key, (hub, side, _) in T.WHEELS.items():
                if side > 0:
                    m = W["TT"] @ tr(*hub, rot("x", -st["spin"]))
                    out.update({f"Wheel {key} {p}": m for p in WHEEL_PIECES})
    if st["fw"]:
        out[WHEELS_PLATE[st["fw"]]] = F_
        th = st["jaw"]
        L = F_ @ about((*PIVOT, 0), rot("z", -th))
        if st["fw"] != "half":
            out["Jaw left"] = L
        out["Jaw right"] = F_ @ about((-PIVOT[0], PIVOT[1], 0), rot("z", th))
        back = st["draw"] * K.TRAVEL
        out["Plunger"] = F_ @ tr(0, back, 0)
        q = np.eye(4)
        q[1, 1] = (K.STOP_Y - K.ROD_Y - back) / (K.STOP_Y - K.ROD_Y)
        out["Lock spring"] = F_ @ tr(0, K.ROD_Y + back, K.PLUNGER_Z) @ q
        if st["fw"] != "half":
            out["Release bar"] = F_ @ tr(-st["out"], 0, 0)
            out["Safety latch"] = F_ @ tr(*F.LATCH_HINGE, rot("y", st["latch"]))
    if st["van"]:
        out.update({n: W["B" if REG[n][4] == "B" else "V"] for n in VANS[st["van"]]})
        if st["van"] == "full":
            out["Landing legs"] = W["V"] @ tr(0, 0, -st["legs"])
            for key, (hub, _, _) in T.VAN_WHEELS.items():
                m = W["B"] @ tr(*hub, rot("x", -st["spin"] * (0 if st["locked"] else 1)))
                out.update({f"Wheel {key} {p}": m for p in WHEEL_PIECES})
    base = {"C": W["M"], "F": F_, "V": W["V"], "W": np.eye(4)}
    for name, (frame, m) in st["props"].items():
        out[name] = base[frame] @ m
    return out


# ---------------------------------------------------------------- what the claims are measured on


@functools.lru_cache(maxsize=None)
def points(name) -> np.ndarray:
    if name.startswith("Wheel "):
        key, piece = name[6:].rsplit(" ", 1) if not name.endswith("lug nuts") else (name[6:-9], "nuts")
        _, side, dual = {**T.WHEELS, **T.VAN_WHEELS}[key]
        return T.wheel_pieces(dual)[piece][0] * (side, 1, 1)
    if name in CAB:
        return cab()[name[4:]][0]
    return np.asarray(REG[name][0]()[0], float)


ALL = ()


def _lim(ax, lo, hi):
    return ((ax, lo, hi),)


_PLATES = tuple(WHEELS_PLATE.values())
# {subject: ((object, limits in the object's own frame as (axis, from, to)), ...)}
GROUPS = {
    "rig": (("Van rivets", _lim(0, -2.0, 0.0)), ("Van rails", _lim(0, -2.0, -1.2)), ("Cab paint", _lim(0, -2.0, -0.6))),  # (the driver's side: the one the film sees)
    "trailer": (("Van skin", ALL), ("Van rails", ALL)),
    "nose": (("Van skin", _lim(1, -0.5, 1.0)), ("Van rivets", ((1, -2.6, 1.0), (0, -2.0, 0.0)))),
    "pin": (("Kingpin", ALL),),
    "neck": (("Kingpin", _lim(2, K.NECK_Z[1] - 0.001, K.NECK_Z[0] + 0.001)),),
    "mug": (("Mug", ALL),),
    "ghost mug": (("Ghost mug", _lim(0, 0.012, 0.2)),),  # (the wall toward the lens)
    "pin and mug": (("Kingpin", ALL), ("Mug", ALL), ("Ghost mug", ALL)),
    "fifth wheel": tuple((n, ALL) for n in _PLATES),
    "greased top": tuple((n, ((2, -0.0005, 0.0005), (0, -0.6, 0.03))) for n in _PLATES),  # (the half the sawn trailer leaves open)
    "coupling": tuple((n, _lim(1, -0.35, 0.42)) for n in _PLATES) + (("Kingpin", ALL),),
    "load": (("Load arrows", ALL),),
    "jaws": (("Jaw left", ALL), ("Jaw right", ALL)),
    "jaw and pin": (("Jaw right", ALL), ("Kingpin", ALL)),
    "lock": (("Jaw left", ALL), ("Jaw right", ALL), ("Plunger", ALL), ("Lock spring", ALL)),
    "plunger": (("Plunger", ALL), ("Lock spring", ALL)),
    "handle": (("Release bar", _lim(0, -0.66, -0.488)),),
    "hand": (("Glove", ALL),),
    "throat ring": (("Throat ring", ALL),),
    "pin in ring": (("Kingpin", ALL), ("Throat ring", ALL), ("Coupler puck", ALL)),
    "steer arrow": (("Steer arrow", ALL),), "pull arrow": (("Pull arrow", ALL),), "lift arrow": (("Lift arrow", ALL),),
    "force": (("Push side arrow", ALL), ("Pull side arrow", ALL), ("Kingpin", ALL)),
    "locked wheels": tuple((f"Wheel dual {k} left tyre", ALL) for k in (3, 4)),
    "torch": (("Torch", ALL),),
    "landing gear": (("Landing gear", _lim(2, -0.7, 0.0)), ("Landing legs", ALL)),
}


def group(st, name) -> list:
    shown = pose(st)
    return [(o, lim) for o, lim in GROUPS[name] if o in shown]


def inside(P_, limits):
    on = np.ones(len(P_), bool)
    for ax, lo, hi in limits:
        on &= (P_[:, ax] >= lo) & (P_[:, ax] <= hi)
    return P_[on]


def group_points(st, name) -> np.ndarray:
    M, out = pose(st), []
    for o, lim in GROUPS[name]:
        if o in M:
            Q = inside(points(o), lim)
            if len(Q):
                out.append(Q @ M[o][:3, :3].T + M[o][:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3))


# ---------------------------------------------------------------- seats and clearances


def _j(a, b, clearance=0.0, why=""):
    return dict(a=a, b=b, clearance=clearance, why=why)


def wheel_part(key):
    return "wheel_" + key.replace(" ", "_")


JOINTS = [
    *[_j(wheel_part(k), "road") for k in {**T.WHEELS, **T.VAN_WHEELS}], *[_j(wheel_part(k), "axles") for k in T.WHEELS], *[_j(wheel_part(k), "van_axles") for k in T.VAN_WHEELS],
    _j("axles", "springs"), _j("springs", "tractor_frame"), _j("mount", "tractor_frame"), _j("fifth_wheel", "mount"), _j("jaw_left", "fifth_wheel"), _j("jaw_right", "fifth_wheel"), _j("plunger", "fifth_wheel"), _j("spring", "plunger"),
    _j("spring", "fifth_wheel"), _j("release_bar", "fifth_wheel"), _j("latch", "fifth_wheel", 0.002, "it swings on its hinge pin"), _j("kingpin", "coupler"), _j("coupler", "van_floor"), _j("van_floor", "van_box"), _j("van_bogie", "van_floor"), _j("van_axles", "van_springs"),
    _j("van_springs", "van_bogie"), _j("van_flaps", "van_bogie"), _j("landing_gear", "van_floor"), _j("landing_legs", "landing_gear"), _j("cargo", "van_floor"), _j("cab", "tractor_frame"), _j("bumper", "tractor_frame"), _j("mirrors", "cab"),
    _j("side_tanks", "tractor_frame"), _j("steps", "side_tanks"), _j("exhaust", "tractor_frame"), _j("cab_guard", "tractor_frame"), _j("air_lines", "cab_guard"), _j("mud_flaps", "tractor_frame"), _j("throat_ring", "ring_stand"),
]
COUPLED = [_j("coupler", "fifth_wheel"), _j("jaw_left", "kingpin"), _j("jaw_right", "kingpin")]  # what else touches while the lock is home
# welded, bolted, strapped, hinged or sliding one in the other
SEATS = {frozenset((j["a"], j["b"])) for j in JOINTS if "road" not in (j["a"], j["b"])} | {
    frozenset(p) for p in [("steps", "cab"), ("side_tanks", "cab"), ("exhaust", "cab"), ("cab_guard", "cab"), ("axles", "tractor_frame"), ("air_lines", "van_box"), ("cab_guard", "exhaust"), ("landing_gear", "coupler"), ("van_axles", "van_bogie"),
                           ("van_floor", "kingpin"), ("van_box", "van_bogie"), ("glove", "release_bar"), ("glove", "torch"), ("landing_gear", "van_box"), ("coupler", "van_box"), ("throat_ring", "coupler"), ("kingpin", "throat_ring"), ("latch", "release_bar"), ("plunger", "release_bar"), ("landing_legs", "road")]}  # (a foot bears on its edge while the nose stands half a degree high)


def anchors(st) -> tuple:
    """What the world itself holds: the ground, and whatever the saw cut parted from its vehicle."""
    out = ["road"]
    if st["truck"] == "cut":
        out.append("tractor_frame")
    if st["van"] in ("cut", "strip", "plate"):
        out.append("coupler")
    return tuple(out)


def joints(st) -> list:
    out = JOINTS + (COUPLED if st["coupled"] else [])
    lift = st.get("vlift", 0.0)
    if lift > 0.0:  # (the trailer lifts off the fifth wheel by vlift in C5's "holds": the coupler plate stands that far clear of the top plate while the pin's head stops on the jaws' seat)
        out = [dict(j, clearance=max(j["clearance"], lift + 0.0002)) if {j["a"], j["b"]} == {"coupler", "fifth_wheel"} else j for j in out]
    return out


def free(st) -> tuple:
    """Parts in somebody's hand, or caught in the air by the shot."""
    return tuple(st["free"])


# ---------------------------------------------------------------- the lock's own gate


def coupling_fit() -> dict:
    """The figures the film stands on, read back off the meshes and the hinge."""
    p, pin = [], P.kingpin()[0]
    r = np.hypot(pin[:, 0], pin[:, 1])
    neck = (pin[:, 2] < K.NECK_Z[0] - 0.003) & (pin[:, 2] > K.NECK_Z[1] + 0.003)
    d = dict(neck_mm=round(2e3 * r[neck].max(), 2), head_mm=round(2e3 * r[pin[:, 2] < K.NECK_Z[1] - 0.003].max(), 2), shoulder_mm=round(2e3 * r[pin[:, 2] > K.NECK_Z[0] + 0.003].max(), 2), height_mm=round(-1e3 * pin[:, 2].min(), 2))
    for k, want in (("neck_mm", 50.80), ("head_mm", 73.03), ("shoulder_mm", 71.43), ("height_mm", 85.19)):
        if abs(d[k] - want) > 0.05:
            p.append(f"{k} is {d[k]}, SAE J700 has {want}")
    d["shut_gap_mm"] = round(1e3 * F.pin_clearance(0.0, 0.0), 2)
    d["open_gap_mm"] = round(1e3 * min(F.pin_clearance(F.OPEN, y) for y in np.arange(-0.14, -0.054, 0.004)), 2)
    d["tails_apart_open_mm"] = round(1e3 * F.tails_gap(F.OPEN), 2)
    if not 0 < d["shut_gap_mm"] <= 0.5:
        p.append("shut jaws do not touch the neck")
    if d["open_gap_mm"] <= 0 or d["tails_apart_open_mm"] <= 0:
        p.append("open jaws do not let the pin's head by")
    if not -2 * F._jaw_points(False)[F._jaw_points(False)[:, 1] > 0.095][:, 0].max() - 2 * 0.0218 < 0.001:
        p.append("the wedge does not fill the tails")
    return dict(status="FAIL" if p else "PASS", problems=p, **d)
