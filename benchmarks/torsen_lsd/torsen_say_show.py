"""EP.78. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, drawn_rate, say_show, window

from . import torsen_geom as G
from . import torsen_sim as sim
from . import torsen_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "wheel", "visible", ("torsen differential",), card="4:1 TORQUE"),
    claim(1, "differential", "visible", ("torsen differential",)),
    claim(1, "up", "visible", ("dry wheel",)),
    claim(1, "four", "event", ("bar board",), key="growing", to=True, card="4:1 TORQUE"),
    claim(1, "slipping", "spin", ("ice wheel",)),
    claim(1, "torque", "visible", ("bar board",), card="4:1"),
    claim(2, "differential", "visible", ("open differential",)),
    claim(2, "splits", "event", ("bar board",), key="split", to=True),
    claim(2, "caps", "event", ("bar board",), key="shrunk", to=True),
    claim(2, "twice", "visible", ("bar board",), card="2\u00d7"),
    claim(2, "ice", "event", ("bar board",), k=2, key="capped", to=True),
    claim(3, "lock", "event", ("lock collar",), key="dogs", to=True),
    claim(3, "solid", "event", ("lock collar",), key="locked", to=True),
    claim(3, "turn", "event", ("corner",), key="turning", to=True),
    claim(3, "scrub", "event", ("outer tyre",), key="scrubbing", to=True),
    claim(4, "stack", "event", ("clutch pack",), key="stacked", to=True),
    claim(4, "slip", "spin", ("steel plates",)),
    claim(4, "pack", "visible", ("clutch pack",), card="CLUTCH PACK"),
    claim(4, "wears", "event", ("friction plates",), key="worn", to=True),
    claim(4, "preload", "event", ("clutch pack",), key="pressed", to=True),
    claim(4, "fights", "event", ("abs trace",), key="spoiled", to=True),
    claim(5, "swap", "event", ("torsen differential",), key="swapped", to=True),
    claim(5, "gears", "event", ("worm gears",), key="seated", to=True),
    claim(5, "gear", "visible", ("worm gear pair",), card="WORM GEAR"),
    claim(5, "wedge", "event", ("worm gear end",), key="wedged", to=True),
    claim(5, "resisting", "event", ("resistance bar",), key="wedged", to=True),
    claim(6, "one", "visible", ("bar board",), card="4:1"),
    claim(6, "half", "visible", ("two axles' bars",), card="2.5\u00d7 MORE"),
    claim(6, "pull", "event", ("two axles' bars",), key="taller", to=True),
    claim(7, "multiplies", "visible", ("worm gear pair",)),
    claim(7, "lift", "event", ("lifted wheel",), key="lifted", to=True),
    claim(7, "zero", "visible", ("bar board",), k=2, card="0 \u00d7 4 = 0"),
    claim(8, "brake", "event", ("brake",), key="biting", to=True),
    claim(8, "load", "event", ("worm gears",), key="wedged", to=True),
    claim(8, "planted", "visible", ("planted wheel",)),
    claim(8, "times", "visible", ("bar board",), card="4\u00d7"),
    claim(9, "opens", "event", ("ice wheel",), key="opened", to=True),
    claim(9, "locker", "event", ("lock collar",), key="locked", to=True),
    claim(9, "bias", "visible", ("bar board",), card="INFINITE BIAS"),
    claim(9, "scrub", "event", ("outer tyre",), key="scrubbing", to=True),
    claim(9, "differential", "visible", ("torsen differential",), card="TORSEN DIFFERENTIAL"),
]

# the subjects measured in each shot: its own, and those its sentence's claims name
SUBJECTS = {s["label"]: ((s["subject"] or s["part"]["name"]),) for s in tl.SHOTS}


def _named():
    for c in CLAIMS:
        t = tl.word_at(c["line"], c["word"], c.get("k", 1))
        label = next(s["label"] for s in reversed(tl.segments()) if s["t0"] <= t + 1e-9)
        SUBJECTS[label] = tuple(dict.fromkeys(SUBJECTS[label] + tuple(c["subjects"])))


_named()


def project(cam, V):
    """World points to 1080 x 1920 pixels, as say_show.project (which takes one point), and their depths."""
    eye = np.asarray(cam["loc"], float)
    f = np.subtract(cam["target"], eye)
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r = r / np.linalg.norm(r)
    up = np.cross(r, f)
    a = np.radians(cam.get("roll", 0.0))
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


def row(st, objects) -> dict:
    return dict(frame=st["frame"], t=st["t"], segment=st["segment"], objects=objects, state=st["events"], trails={}, marks=[])


def neighbour(st):
    """(the state a rate is measured against, whether it comes before): the frame before inside the shot, the one after at its first."""
    f = st["frame"]
    before = tl.frame_state(f - 1) if f > 0 else None
    if before and before["segment"] == st["segment"]:
        return before, True
    return tl.frame_state(f + 1), False


def turning(st, name, now, other, other_state, first) -> dict:
    """A turning subject's row from its mesh's matrices now and one frame away: the middle of its turn, the mark on its rim, how far it
    faces the lens, and its drawn rate beside the timeline's own (the slow motion the film is drawn in)."""
    _, axis, middle, mark = sim.TURNS[name][st["set"]]
    k = G.MM * G.SCALE
    at = [(now @ (*(np.asarray(p) * k), 1.0))[:3] for p in (middle, mark)]
    (c, m), _ = project(st["cam"], at)
    ax = now[:3, :3] @ np.asarray(axis, float)
    view = np.subtract(st["cam"]["loc"], at[0])
    a, b = (other, now) if first else (now, other)
    sa, sb = (other_state, st) if first else (st, other_state)
    return dict(centre=tuple(map(float, c)), marker=tuple(map(float, m)), face=float(abs(ax @ view) / np.linalg.norm(view)),
                drawn_rate=drawn_rate(a, b, axis, tl.FPS), true_rate=sim.true_rate(sa, sb, name, tl.FPS))


def show_state(f):
    st = tl.frame_state(f)
    P = sim.pose(st)
    objects = {}
    for name in SUBJECTS[st["segment"]]:
        V = sim.group_points(st, name, P)
        if not len(V):  # (not in the picture on this frame: a bar that has no length yet, an arrow not come)
            continue
        px, _ = project(st["cam"], V)
        objects[name] = dict(measured_box(px), visible=None)
        if name in sim.TURNS:
            mesh = sim.TURNS[name][st["set"]][0]
            other, first = neighbour(st)
            objects[name].update(turning(st, name, P[mesh], sim.pose(other)[mesh], other, first))
    return row(st, objects)


def claim_frames():
    """The frames a claim can be judged on (its word's window and a little more)."""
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
