"""EP.82. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, drawn_rate, say_show, window

from . import lift_axle_sim as sim
from . import lift_axle_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "truck", "visible", ("truck",), card=tl.CAPACITY),
    claim(1, "rolls", "spin", ("drive wheel",), card=tl.CAPACITY),
    claim(1, "wheel", "visible", ("wheel",), card=tl.CAPACITY),
    claim(1, "hanging", "visible", ("wheel",), card=tl.CAPACITY),
    claim(1, "air", "visible", ("wheel",), card=tl.CAPACITY),
    claim(1, "haul", "visible", ("wheel",), card=tl.CAPACITY),
    claim(2, "hauled", "visible", ("wheel",)),
    claim(2, "loaded", "event", ("wheel",), key="loaded", to=True),
    claim(2, "drops", "event", ("wheel",), key="drop", to=True),
    claim(2, "down", "event", ("wheel",), key="down", to=True),
    claim(2, "carries", "event", ("wheel",), key="load_on_axle", to=True),
    claim(2, "share", "visible", ("gauge",)),
    claim(3, "500", "visible", ("gauge",), card=tl.CAPACITY),
    claim(3, "pounds", "event", ("gauge",), key="full", to=True, card=tl.CAPACITY),
    claim(3, "four", "visible", ("gauge",), card=tl.FOUR),
    claim(3, "toyota", "visible", ("rav4",), card=tl.FOUR),
    claim(3, "rav4s", "event", ("rav4",), key="four_cars", to=True, card=tl.FOUR),
    claim(4, "u", "visible", ("weight bar",)),
    claim(4, "s", "visible", ("model axle",)),
    claim(4, "axle", "visible", ("model axle",)),
    claim(4, "carry", "event", ("weight bar",), key="filling", to=True),
    claim(4, "000", "event", ("weight bar",), key="at_cap", to=True, card=tl.LIMIT),
    claim(4, "pounds", "visible", ("weight bar",), card=tl.LIMIT),
    claim(4, "bridge", "visible", ("bridge diagram",), card=tl.FORMULA),
    claim(4, "ties", "visible", ("span line",), card=tl.FORMULA),
    claim(4, "legal", "visible", ("weight line",), card=tl.FORMULA),
    claim(4, "count", "event", ("weight line",), key="four_axles", to=True, card=tl.FORMULA),
    claim(4, "spacing", "event", ("span line",), key="longer", to=True, card=tl.FORMULA),
    claim(5, "loaded", "event", ("beam",), key="loaded", to=True),
    claim(5, "drops", "event", ("beam",), key="drop", to=True),
    claim(5, "axle", "visible", ("wheel",)),
    claim(5, "spreads", "event", ("wheel",), key="spread", to=True),
    claim(5, "wheels", "visible", ("lit wheels",)),
    claim(5, "longer", "event", ("span line",), key="extended", to=True),
    claim(5, "span", "visible", ("bridge diagram",)),
    claim(6, "empty", "event", ("wheel",), key="loaded", to=False),
    claim(6, "down", "visible", ("wheel",)),
    claim(6, "wheels", "visible", ("wheel",), card=tl.DRAG),
    claim(6, "drag", "event", ("wheel",), key="drag", to=True, card=tl.DRAG),
    claim(6, "fuel", "event", ("fuel gauge",), key="burning", to=True, card=tl.DRAG),
    claim(6, "wearing", "event", ("tread",), key="worn", to=True, card=tl.DRAG),
    claim(6, "tires", "visible", ("tread",), card=tl.DRAG),
    claim(7, "tires", "event", ("tire",), key="swollen", to=True, card=tl.LIMIT),
    claim(7, "limit", "visible", ("weight bar",), card=tl.LIMIT),
    claim(7, "tire", "visible", ("tire", "weight bar")),
    claim(7, "take", "visible", ("wheel",)),
    claim(7, "off", "event", ("weight bar",), key="over", to=True),
    claim(7, "need", "event", ("wheel",), key="off", to=False),
    claim(7, "loaded", "visible", ("beam",)),
    claim(8, "air", "event", ("valve",), key="shifted", to=True),
    claim(8, "lift", "visible", ("valve",)),
    claim(8, "vent", "event", ("ride spring",), key="ride_p", to=True),
    claim(8, "ride", "visible", ("ride spring",), k=2, card=tl.RIDE),
    claim(8, "fill", "event", ("lift spring",), key="lift_p", to=True),
    claim(8, "spring", "visible", ("lift spring",), k=2, card=tl.LIFT),
    claim(9, "beam", "visible", ("beam",)),
    claim(9, "pivots", "event", ("beam",), key="arc", to=True),
    claim(9, "hanger", "visible", ("hanger",)),
    claim(9, "wheels", "visible", ("wheel",)),
    claim(9, "rise", "event", ("wheel",), key="gap", to=True),
    claim(9, "half", "visible", ("gap line",)),
    claim(9, "clear", "visible", ("wheel", "gap line"), card=tl.HEIGHT),
    claim(10, "axle", "visible", ("lift axle",), card=tl.NAME_CARD),
    claim(10, "wheel", "visible", ("wheel",), card=tl.NAME_CARD),
    claim(10, "loaded", "visible", ("cargo",)),
    claim(10, "down", "visible", ("wheel",)),
    claim(10, "doesn't", "event", ("wheel",), key="drop", to=False),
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
    faces the lens, and its drawn rate beside the timeline's own."""
    _, axis, middle, mark = sim.turns(st, name)
    at = [(now @ (*p, 1.0))[:3] for p in (middle, mark)]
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
        if not len(V):  # (not in the picture on this frame: a gap that is still shut, arrows not there yet)
            continue
        px, _ = project(st["cam"], V)
        objects[name] = dict(measured_box(px), visible=None)
        if sim.turns(st, name):
            mesh = sim.turns(st, name)[0]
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
