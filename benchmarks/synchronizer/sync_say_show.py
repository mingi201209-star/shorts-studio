"""EP.79. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, drawn_rate, say_show, window

from . import sync_geom as G
from . import sync_sim as sim
from . import sync_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "ring", "visible", ("synchronizer",), card="0.27 SEC"),
    claim(1, "spinning", "spin", ("gear",), card="0.27 SEC"),
    claim(1, "0", "visible", ("gap dial",), card="0.27 SEC"),
    claim(1, "seconds", "event", ("gap dial",), key="synced", to=True, card="0.27 SEC"),
    claim(1, "teeth", "visible", ("blocker ring",), card="0.27 SEC"),
    claim(2, "gear", "visible", ("gear",)),
    claim(2, "spins", "spin", ("gear",)),
    claim(2, "speed", "spin", ("dog teeth",)),
    claim(2, "shaft", "visible", ("gap dial",)),
    claim(2, "shove", "event", ("dog teeth",), key="pushed", to=True),
    claim(2, "clash", "event", ("dog teeth",), key="clash", to=True),
    claim(3, "ring", "visible", ("blocker ring",)),
    claim(3, "presses", "event", ("blocker ring",), key="on_cone", to=True),
    claim(3, "friction", "visible", ("blocker ring",)),
    claim(3, "drags", "spin", ("dog teeth",)),
    claim(3, "speed", "event", ("gap dial",), key="synced", to=True),
    claim(3, "blocker", "visible", ("blocker ring",), card="BLOCKER RING"),
    claim(4, "holds", "event", ("shift sleeve",), key="blocked", to=True),
    claim(4, "roof", "visible", ("roof teeth",)),
    claim(4, "block", "event", ("roof teeth",), key="blocked", to=True),
    claim(4, "push", "event", ("blocker ring",), key="pressed", to=True),
    claim(4, "grips", "event", ("blocker ring",), key="hot", to=True),
    claim(4, "pass", "visible", ("roof teeth", "gap dial")),
    claim(4, "speeds", "event", ("gap dial",), key="synced", to=True),
    claim(4, "go", "event", ("roof teeth",), key="unblocked", to=True),
    claim(4, "that's", "event", ("shift sleeve",), key="engaged", to=True),
    claim(4, "sleeve", "visible", ("shift sleeve",), k=3, card="SHIFT SLEEVE"),
    claim(5, "gears", "visible", ("gear cone", "gap dial", "gear number")),
    claim(5, "grip", "event", ("gear cone",), key="hot", to=True),
    claim(5, "steel", "event", ("intermediate ring",), key="steel_in", to=True),
    claim(5, "rig", "visible", ("test rig",)),
    claim(5, "mass", "visible", ("inertia disc", "small disc")),
    claim(5, "spinning", "spin", ("inertia disc",)),
    claim(5, "27", "event", ("gap dial", "timer"), key="stopped", to=True, card="0.27 SEC"),
    claim(5, "intermediate", "visible", ("intermediate ring",), card="INTERMEDIATE RING"),
    claim(6, "killer", "visible", ("clutch",)),
    claim(6, "fully", "event", ("pressure plate",), key="lifting", to=True),
    claim(6, "needs", "event", ("air gap",), key="released", to=True),
    claim(6, "050", "event", ("feeler blade",), key="feeler_in", to=True, card="0.050 IN"),
    claim(6, "gap", "visible", ("air gap", "feeler blade"), card="0.050 IN"),
    claim(6, "dragging", "spin", ("clutch shaft",)),
    claim(6, "grinds", "event", ("roof teeth",), key="grinding", to=True),
    claim(7, "blocker", "visible", ("blocker ring",)),
    claim(7, "intermediate", "visible", ("intermediate ring",)),
    claim(7, "0", "event", ("gap dial",), key="synced", to=True),
    claim(7, "seconds", "visible", ("synchronizer",)),
    claim(7, "synchronizer", "visible", ("synchronizer",), card="SYNCHRONIZER"),
    claim(7, "grind", "visible", ("synchronizer",)),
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
    _, axis, middle, mark = sim.turns(st, name)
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
        if not len(V):  # (not in the picture on this frame: a bar that has no length yet, a ring not there)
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
