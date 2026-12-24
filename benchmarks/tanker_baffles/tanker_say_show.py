"""EP.74. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, say_show, window

from . import tanker_sim as sim
from . import tanker_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "brakes", "visible", ("front fuel",), card="SLOSH"),
    claim(1, "lurches", "event", ("front wall",), key="lurched", to=True),
    claim(2, "nothing", "visible", ("empty bore",)),
    claim(2, "wave", "visible", ("wave",)),
    claim(2, "slams", "event", ("slam",), key="slammed", to=True),
    claim(2, "stopped", "visible", ("cab",)),
    claim(2, "intersection", "event", ("cab",), key="over_line", to=True),
    claim(2, "tip", "event", ("left wheels",), key="tipped", to=True),
    claim(3, "top", "event", ("near fuel",), key="filled", to=True),
    claim(3, "warms", "event", ("warm fuel",), key="expanded", to=True),
    claim(3, "empty", "mark", ("gap",), mark="ring"),
    claim(3, "wave", "visible", ("wave",)),
    claim(4, "walls", "visible", ("wall one",)),
    claim(4, "holes", "visible", ("wall one",)),
    claim(4, "squeezes", "visible", ("bay fuel",)),
    claim(4, "pulses", "visible", ("bays",)),
    claim(4, "drain", "event", ("low opening",), key="drained", to=True),
    claim(5, "holes", "visible", ("wall one",)),
    claim(5, "solid", "visible", ("solid wall",)),
    claim(5, "compartments", "visible", ("solid wall",)),
    claim(5, "bulkhead", "visible", ("solid wall",), card="BULKHEAD"),
    claim(5, "hatch", "visible", ("near hatch",)),
    claim(5, "regular", "visible", ("petrol side",)),
    claim(5, "diesel", "visible", ("diesel side",)),
    claim(5, "mixing", "visible", ("diesel edge",)),
    claim(6, "holes", "visible", ("wall one",)),
    claim(6, "baffle", "visible", ("wall one",), card="BAFFLE"),
    claim(6, "slosh", "visible", ("bays",)),
    claim(6, "tame", "visible", ("front fuel",)),
    claim(6, "out", "visible", ("front fuel",)),
]

# the subjects measured in each shot
SUBJECTS = {
    "A1-lurch": ("front fuel",), "A2-hit": ("front wall",), "B1-empty": ("empty bore",), "B2-wave": ("wave",), "B3-slam": ("slam",), "C1-ice": ("cab",), "C2-cross": ("cab",), "C3-tip": ("left wheels",),
    "D1-fill": ("near fuel",), "D2-warm": ("warm fuel",), "D3-law": ("gap",), "D4-room": ("wave",), "E1-walls": ("wall one",), "E2-holes": ("wall one",), "F1-squeeze": ("bay fuel",),
    "F2-pulses": ("bays",), "G1-drain": ("low opening",), "H1-but": ("wall one",), "H2-solid": ("solid wall",), "H3-seal": ("solid wall",), "H4-bulkhead": ("solid wall",), "H5-hatch": ("near hatch",),
    "H6-fuels": ("petrol side", "diesel side"), "H7-apart": ("diesel edge",), "I1-wall": ("wall one",), "I2-baffle": ("wall one",), "I3-slosh": ("bays",), "I4-tame": ("front fuel",), "I5-loop": ("front fuel",),
}
RING_PX = {"gap": 215}  # half the ring's width
RING_FLAT = {"gap": 0.36}  # its height against its width: it lies along the empty strip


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
    return [{"kind": "ring", "on": it["on"], "since": st["t"] - it["age"], "size": RING_PX[it["on"]]} for it in st["fx"]["draw"] if it["progress"] > 0]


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
    """The frames a claim can be judged on (its word's window and a little more): the rest need no fuel surface built."""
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
