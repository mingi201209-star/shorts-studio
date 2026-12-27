"""EP.75. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, say_show, window

from . import kingpin_rig as sim
from . import kingpin_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "rig", "visible", ("rig",), card="40 TONS"),
    claim(1, "held", "visible", ("rig",)),
    claim(1, "coffee", "mark", ("pin",), mark="ring"),
    claim(1, "mug", "visible", ("ghost mug",)),
    claim(2, "feet", "visible", ("trailer",)),
    claim(2, "steel", "visible", ("pin",)),
    claim(2, "millimeters", "visible", ("neck",)),
    claim(2, "mug", "visible", ("mug",)),
    claim(2, "swallow", "event", ("mug",), key="mug_swallowed", to=True),
    claim(3, "snap", "visible", ("jaw and pin",)),
    claim(3, "carrying", "exempt", (), why="a denial: the pin takes no weight. What does take it lands on the plate at 'weight'"),
    claim(3, "weight", "event", ("load",), key="plate_loaded", to=True),
    claim(3, "greased", "visible", ("greased top",)),
    claim(3, "plate", "visible", ("greased top",)),
    claim(3, "wheel", "visible", ("fifth wheel",), card="FIFTH WHEEL"),
    claim(3, "pushes", "event", ("jaws",), key="pushed", to=True),
    claim(3, "pulls", "event", ("jaws",), key="pulled", to=True),
    claim(3, "steers", "event", ("jaws",), key="steered", to=True),
    claim(3, "holds", "event", ("jaws",), key="held", to=True),
    claim(3, "ring", "event", ("pin in ring",), key="seated", to=True),
    claim(4, "underneath", "visible", ("fifth wheel",)),
    claim(4, "backs", "event", ("fifth wheel",), key="backing", to=True),
    claim(4, "jaws", "visible", ("jaws",)),
    claim(4, "shut", "event", ("jaws",), key="jaws_closing", to=True),
    claim(4, "clank", "event", ("jaws",), key="jaw_home", to=True, card="LOCKING JAWS"),
    claim(4, "locking", "event", ("jaws",), key="jaw_held", to=True, card="LOCKING JAWS"),
    claim(4, "plunger", "visible", ("plunger",)),
    claim(4, "locks", "event", ("plunger",), key="plunger_locked", to=True),
    claim(4, "hand", "visible", ("handle",)),
    claim(4, "pulls", "event", ("handle",), key="handle_pulled", to=True),
    claim(4, "handle", "visible", ("handle",)),
    claim(4, "escape", "event", ("jaws",), key="pulled", to=True),
    claim(5, "high", "visible", ("coupling",), card="HIGH HOOK"),
    claim(5, "skates", "event", ("pin",), key="skated", to=True),
    claim(5, "clamp", "event", ("jaws",), key="jaws_empty", to=True),
    claim(5, "air", "visible", ("jaws",)),
    claim(5, "hooked", "visible", ("nose",)),
    claim(5, "drops", "event", ("nose",), key="dropped", to=True),
    claim(5, "tug", "event", ("coupling",), key="tugged", to=True),
    claim(5, "locked", "event", ("coupling",), key="tug_held", to=True),
    claim(5, "check", "event", ("jaws",), key="checked", to=True),
    claim(5, "flashlight", "visible", ("jaws",)),
    claim(5, "gap", "visible", ("jaws",), state_key="top_gap_closed"),  # (not only the jaws in view: the plate sits on the fifth wheel with no gap and the jaws are shut)
    claim(5, "jaws", "visible", ("jaws",), k=2),
    claim(6, "pushes", "event", ("force",), key="pushed", to=True),
    claim(6, "pulls", "event", ("force",), key="pulled", to=True),
    claim(6, "pin", "visible", ("pin",)),
    claim(6, "kingpin", "visible", ("pin",), card="KINGPIN"),
    claim(6, "hold", "visible", ("rig",)),
    claim(6, "underneath", "visible", ("nose",)),
]

# the subjects measured in each shot
SUBJECTS = {
    "A1-shock": ("rig", "nose"), "A2-xray": ("pin", "pin and mug", "ghost mug"), "B1-length": ("trailer",), "B2-pin": ("pin", "neck"), "B3-mug": ("mug", "pin and mug"), "C1-why": ("jaw and pin",), "C2-weight": ("load", "fifth wheel"), "C3-plate": ("greased top",),
    "C4-fifthwheel": ("fifth wheel",), "C5-work": ("jaws",), "C6-ring": ("pin in ring",), "D1-under": ("fifth wheel",), "D2-align": ("jaws",), "D3-snap": ("jaws",), "D4-clank": ("jaws",), "D5-plunger": ("plunger",),
    "D6-release": ("handle", "hand"), "D7-nohand": ("jaws", "lock"), "E1-high": ("coupling",), "E2-skate": ("pin",), "E3-air": ("jaws",), "E4-looks": ("nose",), "E5-drop": ("nose",), "E6-tug": ("coupling",), "E7-flash": ("jaws",), "E8-gap": ("jaws", "pin"), "E8-hidden": ("jaws",),
    "F1-highway": ("rig",), "F1-pin": ("pin",), "F2-pushpull": ("force", "pin"), "F3-kingpin": ("pin",), "F4-loop": ("nose", "rig"),
}
RING_PX = {"pin": 215}  # its radius at 1080 px; the wide highway view asks for a smaller one
RING_SMALL = {"F1-highway": 110, "F1-pin": 215}  # (F1-pin: the ring sits round the whole pin head inside the lock window)


def ring_px(st, on):
    return RING_SMALL.get(st["segment"], RING_PX[on])


def project(cam, V):
    """World points to 1080 x 1920 pixels, as say_show.project (which takes one point), and their depths."""
    eye = np.asarray(cam["loc"], float)
    f = np.subtract(cam["target"], eye)
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r = r / np.linalg.norm(r)
    up = np.cross(r, f)
    a = np.radians(cam.get("roll", 0.0))  # (as lf02_moon.common.apply_cam turns the lens about its own axis)
    r, up = np.cos(a) * r + np.sin(a) * up, np.cos(a) * up - np.sin(a) * r
    v = np.asarray(V, float).reshape(-1, 3) - eye
    d = v @ f
    k = 1080 * cam["lens"] / 36 / np.maximum(d, 1e-6)
    return np.stack([540 + k * (v @ r), 960 - k * (v @ up)], 1), d


def measured_box(px):
    """An object's row from its projected points: centre, size, and the share of its box inside the picture."""
    lo, hi = px.min(0), px.max(0)
    size = np.maximum(hi - lo, 1e-6)
    cut = np.clip(np.minimum(hi, (1080, 1920)) - np.maximum(lo, 0), 0, None)
    return {"centre": tuple(float(v) for v in (lo + hi) / 2), "size": tuple(float(v) for v in size), "inside": float(np.prod(cut / size))}


def box01(st, name):
    """hook_gate's box of a group: [x0, x1, y0, y1], 0..1 of the picture, y up."""
    V = sim.group_points(st, name)
    if not len(V):
        return [0.0] * 4
    px, _ = project(st["cam"], V)
    lo, hi = px.min(0), px.max(0)
    return [round(float(v), 5) for v in (lo[0] / 1080, hi[0] / 1080, 1 - hi[1] / 1920, 1 - lo[1] / 1920)]


def marks(st):
    return [{"kind": "ring", "on": it["on"], "since": st["t"] - it["age"], "size": ring_px(st, it["on"])} for it in st["fx"]["draw"] if it["progress"] > 0]


def row(st, objects) -> dict:
    return dict(frame=st["frame"], t=st["t"], segment=st["segment"], objects=objects, state=st["events"], trails={}, marks=marks(st))


def show_state(f):
    st = tl.frame_state(f)
    objects = {}
    for name in SUBJECTS[st["segment"]]:
        V = sim.group_points(st, name)
        if len(V):
            px, _ = project(st["cam"], V)
            objects[name] = dict(measured_box(px), visible=None)
    return row(st, objects)


def claim_frames():
    """The frames a claim can be judged on (its word's window and a little more): the rest need not be posed."""
    out = set()
    for c in CLAIMS:
        lo, hi = window(c, tl.word_at, tl.word_end)
        out |= set(range(max(0, int(lo * tl.FPS) - 1), min(tl.frame_count(), int(hi * tl.FPS) + 2)))
    return sorted(out)


def rows():
    return [show_state(f) for f in claim_frames()]


def predict():
    return say_show(CLAIMS, rows(), tl, LINES, tl.cards(), tl.FPS)


if __name__ == "__main__":
    print(json.dumps(predict(), indent=2))
