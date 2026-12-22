"""EP.73. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, drawn_rate, say_show

from . import cv_boot_sim as sim
from . import cv_boot_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "turns", "spin", ("torn boot",), card="CLICK CLICK"),
    claim(1, "tore", "visible", ("tear",)),
    claim(2, "spins", "spin", ("half shaft",)),
    claim(2, "shaft", "visible", ("half shaft",), card="HALF SHAFT"),
    claim(3, "steer", "event", ("wheel",), key="steered", to=True),
    claim(3, "bend", "visible", ("boot",)),
    claim(3, "pulses", "spin", ("universal joint",)),
    claim(4, "balls", "visible", ("core",)),
    claim(4, "cage", "visible", ("cage",)),
    claim(4, "grooves", "visible", ("grooves",)),
    claim(4, "speed", "together", ("half shaft", "outer shaft")),
    claim(5, "grease", "event", ("grease",), key="packed", to=True),
    claim(5, "seals", "event", ("boot",), key="sealed", to=True),
    claim(5, "clamped", "visible", ("clamp",)),
    claim(6, "flexes", "event", ("boot",), key="steered", to=True),
    claim(6, "cracks", "event", ("tear",), key="cracked", to=True),
    claim(6, "between", "mark", ("tear",), mark="ring"),
    claim(7, "spinning", "spin", ("torn boot",)),
    claim(7, "grease", "visible", ("torn boot",)),
    claim(7, "get", "event", ("tear",), key="gritty", to=True),
    claim(7, "wear", "event", ("grooves",), key="worn", to=True),
    claim(8, "joint", "visible", ("CV joint",), card="CV JOINT"),
    claim(8, "clicking", "event", ("core",), key="clicks"),
    claim(8, "torn", "visible", ("tear",)),
    claim(9, "fail", "event", ("broken core",), key="failed", to=True),
    claim(9, "shaft", "contrast", ("half shaft", "wheel side"), stopped=True),
    claim(9, "until", "visible", ("torn boot",)),
]

# the subjects measured in each shot
SUBJECTS = {
    "A1-fling": ("torn boot",), "A2-torn": ("tear", "torn boot"), "B1-car": (), "B2-drive": ("half shaft",), "B3-shaft": ("half shaft",), "C1-steer": ("wheel",), "C2-bend": ("boot",),
    "C3-simple": ("universal joint",), "D1-balls": ("core", "cage"), "D3-grooves": ("grooves",), "D4-same": ("half shaft", "outer shaft"), "E1-grease": ("grease",),
    "E2-sleeve": ("boot",), "E3-clamp": ("clamp",), "F1-flex": ("boot",), "F2-crack": ("tear",), "G1-throw": ("torn boot",), "G2-grit": ("tear",), "G3-wear": ("grooves",),
    "H1-reveal": ("CV joint",), "H2-click": ("core",), "H3-boot": ("tear", "torn boot"), "I1-fail": ("broken core", "loose balls"), "I2-dead": ("half shaft", "wheel side"), "I3-nowhere": (),
    "I4-loop": ("torn boot",),
}
RING_PX = {"tear": 300}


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
    return [{"kind": "ring", "on": it["on"], "since": st["t"] - it["age"], "size": RING_PX[it["on"]]} for it in st["fx"]["draw"] if it["progress"] > 0]


def row(st, objects) -> dict:
    return dict(frame=st["frame"], t=st["t"], segment=st["segment"], objects=objects, state=st["events"], trails={}, marks=marks(st))


def previous(st):
    """The frame whose pose a rate is measured against: the one before inside the shot (the one after, at a shot's first frame)."""
    f = st["frame"]
    before = tl.frame_state(f - 1) if f > 0 else None
    return before if before and before["segment"] == st["segment"] else None


def turning(st, name, now, before) -> dict:
    """A turning subject's row from its mesh's final matrices now and one frame before: the middle of its turn, its mark, how far it
    faces the lens, and its drawn rate beside the simulation's own."""
    mesh, mark, middle = sim.TURNS[name]
    (c, m), _ = project(st["cam"], [(now @ (*p, 1.0))[:3] for p in (middle, mark)])
    axis = now[:3, 0] / np.linalg.norm(now[:3, 0])
    view = np.subtract(st["cam"]["loc"], (now @ (*middle, 1.0))[:3])
    out = dict(centre=tuple(map(float, c)), marker=tuple(map(float, m)), face=float(abs(axis @ view) / np.linalg.norm(view)))
    prev = previous(st)
    if prev is None:
        nxt = tl.frame_state(st["frame"] + 1)
        return dict(out, drawn_rate=drawn_rate(now, before(nxt), (1, 0, 0), tl.FPS), true_rate=sim.true_rate(st, nxt, name, tl.FPS))
    return dict(out, drawn_rate=drawn_rate(before(prev), now, (1, 0, 0), tl.FPS), true_rate=sim.true_rate(prev, st, name, tl.FPS))


def show_state(f):
    st = tl.frame_state(f)
    objects = {}
    for name in SUBJECTS[st["segment"]]:
        V = sim.group_points(st, name)
        if len(V):
            px, _ = project(st["cam"], V)
            objects[name] = dict(measured_box(px), visible=None)
            if name in sim.TURNS:
                mesh = sim.TURNS[name][0]
                objects[name].update(turning(st, name, sim.pose(st)[mesh], lambda other, m=mesh: sim.pose(other)[m]))
    return row(st, objects)


def rows():
    return [show_state(f) for f in range(tl.frame_count())]


def predict():
    return say_show(CLAIMS, rows(), tl, LINES, tl.cards(), tl.FPS)


if __name__ == "__main__":
    print(json.dumps(predict(), indent=2))
