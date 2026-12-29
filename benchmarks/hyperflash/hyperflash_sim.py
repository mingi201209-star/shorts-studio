"""EP.80. Where every part is at a timeline state, and what the picture is about: matrices, groups, seats. Pure numpy.

Nothing here simulates anything. The film is a schematic of the datasheet's application circuit: the current, the voltage it leaves across the
shunt, the comparator's trip, the oscillator's rate and the relay's contact are closed forms of film time (hyperflash_timeline). What moves is small:
the relay's lever, the parted filament's loose end, the voltage column, the needles, the marker on the scale, the LED bulb in its clamp."""

from __future__ import annotations

import functools
import math

import numpy as np

from . import hyperflash_geom as G

FPS = 24
K = G.K

ease = lambda x: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, x)))  # noqa: E731


def mat(t=(0, 0, 0), R=None):
    m = np.eye(4)
    if R is not None:
        m[:3, :3] = R
    m[:3, 3] = t
    return m


# ---------------------------------------------------------------- the circuit's numbers (the datasheet's; V = I x R)

SHUNT_OHM = 0.030
TWO_A, ONE_A, TRIP_A = 3.5, 1.75, 2.7
FASTER = 2.2


def millivolts(amps: float) -> float:
    """What a current leaves across the shunt."""
    return 1000.0 * SHUNT_OHM * amps


# ---------------------------------------------------------------- the parted filament

LOOSE = G.FIL_HALF - (G.PART_X + G.HAIR / 2)  # from the right post's eye to the loose end
DROP = 32.0  # degrees the loose half hangs down once it has let go


def gap(droop: float) -> float:
    """Units between the two ends, the right half hanging `droop` degrees down."""
    a = math.radians(droop)
    return math.hypot(G.HAIR + LOOSE * (1 - math.cos(a)), LOOSE * math.sin(a))


# ---------------------------------------------------------------- the pose

MODULE = ("Can", "Can bosses", "Standoffs", "Board", "Board copper", "Board silk", "Shunt strip", "Shunt blocks", "Shunt bolts", "Sense leads", "Volt bar", "Volt ticks", "Volt fill", "Reference line", "Comparator", "Comparator lamp", "Oscillator", "Pulse face", "Rate dial",
          "Rate needle", "Chip", "Capacitor", "Relay iron", "Relay coil", "Contact post", "Armature", "Terminals", "Socket", "Trace in", "Trace strip", "Trace out", "Trace exit", "Trace sense a", "Trace sense b")
DISPLAY = ("Volt ticks", "Volt fill", "Reference line")  # what the voltage bar shows: put out until the story comes to it (its case stays: the sense leads end in it)
LED = ("LED base", "LED board", "LED pads", "LED dies")
BULB = {s: tuple(f"{n} {s}" for n in ("Holder", "Base", "Glass", "Mount", "Reflector")) for s in "AB"}
SETS = {
    "module": MODULE, "shut": ("Can front",), "bulb a": BULB["A"], "bulb b": (*BULB["B"], "Filament B"), "wires": ("Lamp wires", "Trace a", "Trace b"),
    "cluster": ("Cluster", "Cluster needle", "Arrow glyph", "Arrow well", "Arrow lens", "Cluster post", "Arrow wire"), "led": ("Holder A", *LED), "clamp": ("Clamp", "Clamp rail"),
    "battery": ("Battery",), "panel": ("Fuse panel", "Loom", "Trace loom a", "Trace loom b"), "car": ("Car body", "Apron"),
}
UNIT = ("module", "bulb a", "bulb b", "wires", "cluster")
A_AT, B_AT = (*G.BULB_A, 0.0), (*G.BULB_B, 0.0)


def shown(st) -> list:
    out = [n for s in st["sets"] for n in SETS[s] if st["volt"] or n not in DISPLAY]
    if "bulb a" in st["sets"]:
        out += ["Filament A"] if st["whole"] else ["Filament left", "Filament right"]
    return out


def rate_share(osc: float) -> float:
    """Where the oscillator's needle stands: a quarter of the way at its own pace, three quarters at 2.2 times that."""
    return 0.25 + 0.5 * (osc - 1.0) / (FASTER - 1.0)


def pose(st) -> dict:
    """{object: 4 x 4 world matrix} of what is shown (metres)."""
    out = {}
    base = np.asarray(G.STATIONS["car" if "car" in st["sets"] else "unit"], float)

    def put(name, p=(0, 0, 0), R=None):
        out[name] = mat((base + p) * K, R)

    turn = lambda a: G.rot("y", a)  # noqa: E731
    up = (0.0, 0.0, st["led"])
    fall = turn(-math.radians(st["droop"]))  # (its free end lies toward -x of the post and swings down)
    eye = lambda s: np.asarray(A_AT) + (s * G.FIL_HALF, 0, G.FIL_Z)  # noqa: E731
    moves = {
        "Volt fill": (G.on_board(G.BAR["u"], G.BAR["w0"]), np.diag([1.0, 1.0, max(st["mv"], 0.4) * G.SCALE_MV])),
        "Rate needle": (G.on_board(G.RATE["u"], G.RATE["w"]), turn(G.dial_angle(rate_share(st["osc"])))),
        "Armature": (G.ARM_AT, turn(math.radians(st["arm"]))),
        "Filament A": (A_AT, None), "Filament left": (eye(-1), None), "Filament right": (eye(1), fall),
        **{n: (np.add(A_AT, up), None) for n in (*LED, "Clamp")},
    }
    for side, at in (("A", A_AT), ("B", B_AT)):
        moves.update({f"{n} {side}": (at, None) for n in ("Holder", "Base", "Glass", "Mount", "Reflector")})
    moves["Filament B"] = (B_AT, None)
    for name in shown(st):
        put(name, *moves.get(name, ((0, 0, 0), None)))
    if "car" not in st["sets"]:
        out["Bench"] = mat()
    for kind, x, y, z, about, size, reach in st["props"]:
        Z = G.rot("z", math.radians(about))
        c, S = np.array([x, y, z]), np.eye(3) * size
        if kind == "ammeter":
            half = G.DIAL_R * size
            foot = c - (0, 0, half - 0.1)
            if reach:  # (carried by an arm from its side: the post stands past the picture's edge)
                w = np.sign(reach)
                put("Dial arm", c + Z @ np.array([w * (half - 0.1), 0, 0]), Z @ G.rot("y", w * math.pi / 2).T @ np.diag([size, size, abs(reach) - half + 2.0 * size]))
                foot = c + Z @ np.array([reach, 0, 0])
            put("Dial", c, Z @ S)
            put("Dial face", c, Z @ S)
            put("Dial post", foot, Z @ np.diag([size, size, foot[2] - 4.38]))
            put("Dial foot", (foot[0], foot[1], 0.0), Z @ np.diag([size, size, 1.0]))
            put("Needle", c, Z @ S @ turn(G.dial_angle(st["amps"] / G.AMPS)))
        else:  # the current scale: a plate on an arm from its side
            w = np.sign(reach) or 1.0
            half = (G.SCALE_W / 2 + 5.0) * size
            put("Scale plate", c, Z @ S)
            put("Scale line", c, Z @ S)
            put("Scale marker", c + Z @ np.array([G.scale_x(st["marker"]) * size, 0, 0]), Z @ S)
            put("Scale arm", c + Z @ np.array([w * (half - 0.1), 1.0, 0]), Z @ G.rot("y", w * math.pi / 2).T @ np.diag([size, size, abs(reach) - half + 2.0 * size]))
            foot = c + Z @ np.array([reach, 1.0, 0])
            put("Scale post", foot, Z @ np.diag([size, size, foot[2] - 0.02]))
    return out


# ---------------------------------------------------------------- groups: what a shot is about

ALL = lambda V: np.ones(len(V), bool)  # noqa: E731
_whole = lambda *names: [(n, ALL) for n in names]  # noqa: E731
_coil_end = lambda V: V[:, 2] > 39.0  # noqa: E731  (the posts' upper ends, which carry the coil)
GROUPS = {
    "whole unit": _whole("Can", "Glass A", "Glass B", "LED base", "Cluster", "Terminals"), "flasher housing": _whole("Can", "Can front", "Terminals"), "board": _whole("Board"),
    "shunt": _whole("Shunt strip", "Shunt blocks", "Shunt bolts"), "volt bar": _whole("Volt bar"), "comparator": _whole("Comparator", "Comparator lamp"), "oscillator": _whole("Oscillator"),
    "relay": _whole("Relay iron", "Relay coil", "Contact post", "Armature"), "chip": _whole("Chip"),
    "current trace": _whole("Trace in", "Trace strip", "Trace out", "Trace exit"), "wire trace": _whole("Trace loom a", "Trace loom b"),
    "bulbs": _whole("Glass A", "Base A", "Glass B", "Base B"), "left bulb": _whole("Glass A", "Base A"), "right bulb": _whole("Glass B", "Base B"),
    "filament": [*_whole("Filament A", "Filament left", "Filament right"), ("Mount A", _coil_end)],
    "filaments": [*_whole("Filament A", "Filament left", "Filament right", "Filament B"), *[(n, _coil_end) for n in ("Mount A", "Mount B")]],
    "led bulb": [("LED base", lambda V: V[:, 2] > 26.5), *_whole("LED board", "LED dies")], "arrow": _whole("Arrow glyph"), "car": _whole("Car body"), "ammeter": _whole("Dial"), "scale bar": _whole("Scale plate"), "battery": _whole("Battery"),
}
_BULB_A = ("Glass A", "Base A", "Mount A", "Filament A", "Filament left", "Filament right")
_BULB_B = ("Glass B", "Base B", "Mount B", "Filament B")
# a subject's own other parts, which cannot stand in its way (they add no points): what is in the can is the flasher; a bulb's glass is its own
OWN = {
    "whole unit": (*MODULE, *_BULB_A, *_BULB_B, "Arrow glyph", "Arrow well", "Cluster needle"), "flasher housing": MODULE, "board": MODULE, "shunt": ("Sense leads", "Trace strip"), "volt bar": ("Volt ticks", "Volt fill", "Reference line"), "comparator": ("Reference line",), "oscillator": ("Pulse face", "Rate dial", "Rate needle"),
    "current trace": ("Shunt strip", "Shunt blocks", "Shunt bolts", "Board copper", "Contact post", "Relay iron"), "bulbs": (*_BULB_A, *_BULB_B), "left bulb": _BULB_A, "right bulb": _BULB_B, "filament": _BULB_A, "filaments": (*_BULB_A, *_BULB_B), "led bulb": ("Clamp", "LED pads"), "arrow": ("Cluster", "Arrow well"),
    "ammeter": ("Dial face", "Needle"), "scale bar": ("Scale marker", "Scale line"),
}


def inside(V, keep):
    """The points (metres, in the part's own frame) that a group takes: its rule reads units."""
    return V[keep(V / K)]


def group(st, name):
    return GROUPS[name]


@functools.lru_cache(maxsize=None)
def _own(obj, keep):
    return inside(G.verts(obj), keep)


def group_points(st, name, P=None) -> np.ndarray:
    P = P or pose(st)
    out = [V @ P[o][:3, :3].T + P[o][:3, 3] for o, keep in group(st, name) if o in P for V in [_own(o, keep)]]
    return np.concatenate(out) if out else np.zeros((0, 3))


# ---------------------------------------------------------------- what sits on what

ANCHORS = ("bench", "apron")
JOINTS = [dict(a=a, b=b) for a, b in [
    ("socket", "bench"), ("terminals", "socket"), ("housing", "terminals"), ("board", "housing"), ("shunt", "board"), ("sense_leads", "shunt"), ("sense_leads", "volt_bar"), ("volt_bar", "board"), ("comparator", "board"), ("oscillator", "board"), ("chip", "board"),
    ("capacitor", "board"), ("relay", "board"), ("armature", "relay"), ("wires", "housing"), ("wires", "holder_a"), ("wires", "holder_b"), ("holder_a", "bench"), ("holder_b", "bench"), ("bulb_a", "holder_a"), ("bulb_b", "holder_b"), ("glass_a", "bulb_a"), ("glass_b", "bulb_b"),
    ("reflector_a", "bench"), ("reflector_b", "bench"), ("cluster", "cluster_post"), ("cluster_post", "bench"), ("led_bulb", "clamp"), ("clamp", "clamp_rail"), ("clamp_rail", "bench"), ("battery", "bench"), ("panel", "bench"), ("dials", "bench"), ("scale", "bench"), ("car", "apron")]]
HOME = dict(a="led_bulb", b="holder_a")  # asked for once the LED bulb is home
SEATS: set = set()  # no two parts' surfaces cross, anywhere


def joints(st) -> list:
    """The seats asked for in this picture. The LED bulb on its way down hangs in the clamp alone; the relay's lever touches the fixed contact only
    while it is closed (open, it stands off by its own swing: a moving clearance, and it hangs on the yoke)."""
    out = [j for j in JOINTS if not ({j["a"], j["b"]} == {"wires", "holder_a"} and "panel" in st["sets"])]
    if "led" in st["sets"]:
        if st["led"] < 1e-6:
            out.append(HOME)
    return out


def free(st) -> tuple:
    """What may be in the air in this picture: nothing."""
    return ()
