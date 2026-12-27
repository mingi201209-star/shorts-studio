"""EP.76. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, drawn_rate, say_show, window

from . import turbo_geom as G
from . import turbo_sim as sim
from . import turbo_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "spin", "spin", ("turbine wheel",), card="200,000 RPM"),
    claim(1, "engine", "spin", ("crank",)),
    claim(2, "burning", "event", ("cylinder",), key="burning", to=True),
    claim(2, "air", "event", ("intake valve",), key="inlet_open", to=True),
    claim(2, "atmospheric", "visible", ("runner",)),
    claim(2, "extra", "visible", ("cylinder",)),
    claim(3, "exhaust", "visible", ("exhaust stub",)),
    claim(3, "spins", "spin", ("turbine wheel",)),
    claim(3, "turbine", "visible", ("turbine wheel",)),
    claim(3, "shaft", "together", ("compressor wheel", "turbine wheel")),
    claim(3, "packs", "visible", ("compressor wheel",)),
    claim(3, "compressor", "visible", ("compressor wheel",)),
    claim(3, "air", "event", ("cylinder",), k=2, key="packed", to=True),
    claim(3, "power", "visible", ("cylinder",)),
    claim(4, "spins", "spin", ("turbine wheel",)),
    claim(4, "degrees", "visible", ("turbine wheel",), card="1,050°C"),
    claim(4, "oil", "visible", ("oil films",)),
    claim(4, "outside", "event", ("outer film",), key="outer", to=True),
    claim(4, "inside", "event", ("inner film",), key="inner", to=True),
    claim(4, "journal", "visible", ("journal bearing",)),
    claim(4, "bake", "event", ("inner film",), key="baked", to=True),
    claim(4, "coolant", "visible", ("coolant",)),
    claim(4, "shield", "visible", ("heat shield",)),
    claim(5, "problem", "visible", ("compressor",)),
    claim(5, "boost", "event", ("gauge",), key="overboost", to=True),
    claim(5, "knock", "event", ("cylinder",), key="knocking", to=True),
    claim(5, "damaged", "event", ("piston",), key="damaged", to=True),
    claim(5, "pressure", "visible", ("actuator",)),
    claim(5, "one", "event", ("actuator",), key="pressed", to=True),
    claim(5, "opens", "event", ("flap",), key="open", to=True),
    claim(5, "skips", "visible", ("flap",)),
    claim(5, "climbing", "visible", ("compressor",)),
    claim(5, "stops", "visible", ("gauge",)),
    claim(5, "wastegate", "visible", ("wastegate",), card="WASTEGATE"),
    claim(5, "1962", "visible", ("wastegate",), card="1962"),
    claim(5, "held", "visible", ("wastegate",)),
    claim(5, "sprayed", "event", ("nozzle",), key="sprayed", to=True),
    claim(6, "gets", "event", ("scroll",), key="heated", to=True),
    claim(6, "boost", "visible", ("compressor",)),
    claim(6, "fahrenheit", "visible", ("hot tank",)),
    claim(6, "thinner", "visible", ("cylinder",)),
    claim(6, "knocks", "event", ("cylinder",), key="knocking", to=True),
    claim(6, "through", "event", ("open tubes",), key="through", to=True),
    claim(6, "70", "event", ("cool tank",), key="cooled", to=True),
    claim(6, "effective", "visible", ("cool tank",)),
    claim(6, "intercooler", "visible", ("intercooler",), card="INTERCOOLER"),
    claim(7, "spins", "spin", ("turbine wheel",)),
    claim(7, "floats", "visible", ("inner film",)),
    claim(7, "limits", "event", ("flap",), key="open", to=True),
    claim(7, "cool", "visible", ("open tubes",)),
    claim(7, "turbocharger", "visible", ("turbocharger",), card="TURBOCHARGER"),
    claim(7, "part", "visible", ("turbine wheel",)),
]

# the subjects measured in each shot
SUBJECTS = {s["label"]: ((s["subject"] or s["part"]["name"]),) for s in tl.SHOTS}
SUBJECTS.update({"A1-hook": ("turbine wheel", "coin"), "C4-shaft": ("both wheels", "compressor wheel", "turbine wheel"), "G6-loop": ("turbine wheel", "coin"),
                 "E1-boost": ("compressor", "gauge"), "E2-knock": ("cylinder", "piston"), "E6-stops": ("compressor", "gauge"), "E8-1962": ("wastegate", "gauge", "flap")})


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
    _, axis, middle, mark = sim.TURNS[name]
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
        px, _ = project(st["cam"], sim.group_points(st, name, P))
        objects[name] = dict(measured_box(px), visible=None)
        if name in sim.TURNS:
            mesh = sim.TURNS[name][0]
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
