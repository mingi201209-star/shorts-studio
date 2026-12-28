"""EP.77. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, drawn_rate, say_show, window

from . import torque_geom as G
from . import torque_sim as sim
from . import torque_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "put", "spin", ("pump",), card="2.5\u00d7 TORQUE"),
    claim(1, "drive", "spin", ("pump",), card="2.5\u00d7 TORQUE"),
    claim(1, "brakes", "visible", ("turbine",)),
    claim(1, "donut", "visible", ("donut",)),
    claim(1, "multiplies", "event", ("torque bars",), key="growing", to=True),
    claim(1, "times", "visible", ("output bar",), card="2.5\u00d7 TORQUE"),
    claim(1, "oil", "visible", ("oil arrows",)),
    claim(2, "clutch", "event", ("plate clutch",), key="clamped", to=True),
    claim(2, "engine", "spin", ("engine crank",)),
    claim(2, "wheels", "visible", ("wheels",)),
    claim(2, "stalls", "event", ("engine dial",), key="stalled", to=True),
    claim(2, "stop", "visible", ("wheels",)),
    claim(3, "1905", "visible", ("guide vanes",), card="1905"),
    claim(3, "turbine", "visible", ("ship's turbine",)),
    claim(3, "propeller", "visible", ("propeller",)),
    claim(3, "drop", "event", ("guide vanes",), key="removed", to=True),
    claim(3, "coupling", "visible", ("both wheels",)),
    claim(3, "facing", "visible", ("pump", "turbine")),
    claim(3, "oil", "visible", ("oil",)),
    claim(3, "turns", "spin", ("pump",)),
    claim(3, "pump", "visible", ("pump",), k=2),
    claim(3, "drives", "spin", ("turbine",)),
    claim(3, "turbine", "visible", ("turbine",), k=3),
    claim(3, "gear", "visible", ("both wheels",)),
    claim(3, "stall", "spin", ("pump",)),
    claim(4, "coupling", "visible", ("torque bars",)),
    claim(4, "multiply", "visible", ("output bar", "input bar")),
    claim(5, "third", "event", ("stator",), key="third_in", to=True),
    claim(5, "held", "event", ("one-way clutch",), key="wedged", to=True),
    claim(5, "throws", "event", ("stator blades",), key="redirected", to=True),
    claim(5, "stator", "visible", ("stator",), card="STATOR"),
    claim(5, "equals", "visible", ("torque bars",)),
    claim(5, "stator's", "visible", ("stator share",)),
    claim(5, "up", "visible", ("torque bars",)),
    claim(5, "times", "visible", ("output bar",), card="2.5\u00d7 TORQUE"),
    claim(5, "stall", "visible", ("turbine",)),
    claim(6, "speed", "spin", ("turbine",)),
    claim(6, "hits", "event", ("stator blades",), key="redirected", to=True),
    claim(6, "percent", "visible", ("ratio dial",), card="85%"),
    claim(6, "speed", "event", ("ratio dial",), k=2, key="coupled", to=True),
    claim(6, "spins", "spin", ("stator",)),
    claim(6, "multiplication", "event", ("output bar",), key="flat", to=True),
    claim(6, "slip", "event", ("dials",), key="slipping", to=True),
    claim(6, "rpm", "visible", ("engine dial",)),
    claim(6, "out", "visible", ("turbine dial",)),
    claim(6, "lost", "event", ("oil arrows",), key="hot", to=True, card="5% SLIP"),
    claim(7, "clamps", "event", ("lock-up clutch",), key="locked", to=True),
    claim(7, "slip", "event", ("dials",), key="equal", to=True),
    claim(7, "lock", "together", ("pump", "turbine"), card="LOCK-UP CLUTCH"),
    claim(7, "fuel", "visible", ("fuel bar",)),
    claim(7, "cruising", "visible", ("speed dial",)),
    claim(7, "speeds", "together", ("pump", "turbine")),
    claim(7, "1949", "visible", ("lock-up clutch",), card="1949"),
    claim(7, "ultramatic", "event", ("lock-up clutch",), key="locked", to=True),
    claim(7, "first", "together", ("pump", "turbine")),
    claim(8, "locked", "together", ("pump", "turbine")),
    claim(8, "stalls", "event", ("engine dial",), key="stalled", to=True),
    claim(8, "go", "event", ("lock-up clutch",), key="locked", to=False),
    claim(8, "13", "visible", ("speed dial",), card="13 MPH"),
    claim(9, "spins", "spin", ("pump",)),
    claim(9, "stator", "visible", ("stator blades",)),
    claim(9, "locks", "event", ("lock-up clutch",), key="locked", to=True),
    claim(9, "converter", "visible", ("torque converter",), card="TORQUE CONVERTER"),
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
