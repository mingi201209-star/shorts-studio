"""EP.72. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, say_show

from . import muffler_sim as sim
from . import muffler_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "muffler", "visible", ("old muffler",), card="RUSTED OFF"),
    claim(1, "rotted", "visible", ("old muffler",), card="RUSTED OFF"),
    claim(1, "rust", "visible", ("rust hole",)),
    claim(2, "gas", "visible", ("gas pail",)),
    claim(2, "water", "event", ("water pail",), key="water_full", to=True),
    claim(2, "steam", "visible", ("steam", "tailpipe")),
    claim(3, "can", "visible", ("muffler",)),
    claim(3, "muffler", "visible", ("muffler",), card="MUFFLER"),
    claim(3, "trip", "event", ("muffler",), key="moving", to=False),
    claim(3, "fully", "event", ("dial",), key="needle", to=True),
    claim(4, "steam", "visible", ("steam", "cut muffler")),
    claim(4, "drops", "event", ("drops",), key="beaded", to=True),
    claim(4, "trickle", "event", ("running drops",), key="running", to=True),
    claim(4, "pool", "event", ("puddle",), key="pooling", to=True),
    claim(5, "clean", "event", ("puddle",), key="dirty", to=True),
    claim(5, "acidic", "event", ("pH strip",), key="acid", to=True, card="ACID"),
    claim(5, "steel", "visible", ("puddle",)),
    claim(6, "overnight", "event", ("muffler",), key="night", to=True),
    claim(6, "puddle", "visible", ("puddle",)),
    claim(6, "night", "visible", ("puddle",)),
    claim(6, "through", "event", ("rust hole",), key="through", to=True),
    claim(7, "hole", "event", ("drill",), key="drilled", to=True),
    claim(7, "lowest", "mark", ("weep hole",), mark="ring"),
    claim(7, "drips", "event", ("weep hole",), key="drips", to=1),
    claim(7, "drop", "visible", ("wet patch",), k=2),
    claim(8, "weep", "visible", ("weep hole",), card="WEEP HOLE"),
    claim(8, "eighth", "visible", ("weep hole", "pencil")),
    claim(8, "tailpipe", "visible", ("tailpipe mouth",)),
    claim(8, "bigger", "visible", ("tailpipe mouth", "sample")),
    claim(9, "drips", "event", ("wet patch",), key="drips", to=1),
    claim(9, "seal", "visible", ("putty",)),
    claim(9, "shut", "event", ("putty",), key="sealed", to=True),
    claim(9, "day", "visible", ("old muffler",)),
]

# the subjects measured in each shot
SUBJECTS = {
    "A1-fall": ("old muffler",), "A2-inside": ("rust hole",), "B1-burn": ("gas pail",), "B2-water": ("water pail",),
    "B3-steam": ("steam", "tailpipe"), "C1-under": ("muffler",), "C2-muffler": ("muffler",), "C3-trip": ("muffler",), "C4-cool": ("dial",),
    "D1-vapour": ("steam", "cut muffler"), "D2-beads": ("drops",), "D3-trickle": ("running drops",), "D4-pool": ("puddle",), "E1-dirty": ("puddle",),
    "E2-strip": ("pH strip",), "E3-steel": ("puddle",), "F1-night": ("muffler",), "F2-stays": ("puddle",), "F3-nights": ("puddle",),
    "F4-through": ("rust hole",), "G1-add": ("drill",), "G2-lowest": ("weep hole",), "G3-drip": ("weep hole",), "G4-drops": ("wet patch",),
    "H1-reveal": ("weep hole",), "H2-eighth": ("weep hole", "pencil"), "H3-pipe": ("tailpipe mouth", "sample"), "I1-drips": ("wet patch",),
    "I2-seal": ("putty",), "I3-loop": ("old muffler",),
}
RING_PX = {"hole": 230}


def project(cam, V):
    """World points to 1080 x 1920 pixels, as say_show.project (which takes one point), and their depths."""
    eye = np.asarray(cam["loc"], float)
    f = np.subtract(cam["target"], eye)
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r = r / np.linalg.norm(r)
    v = np.asarray(V, float).reshape(-1, 3) - eye
    d = v @ f
    k = 1080 * cam["lens"] / 36 / np.maximum(d, 1e-6)
    return np.stack([540 + k * (v @ r), 960 - k * (v @ np.cross(r, f))], 1), d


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
    return [{"kind": "ring", "on": "weep hole", "since": st["t"] - it["age"], "size": RING_PX[it["on"]]} for it in st["fx"]["draw"] if it["progress"] > 0]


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


def rows():
    return [show_state(f) for f in range(tl.frame_count())]


def predict():
    return say_show(CLAIMS, rows(), tl, LINES, tl.cards(), tl.FPS)


if __name__ == "__main__":
    print(json.dumps(predict(), indent=2))
