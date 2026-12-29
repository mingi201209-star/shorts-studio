"""EP.80. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in.

say_show splits a line at every full stop, so "3.5 amps" is a sentence that ends in 3 and one that begins with 5: each piece carries a claim of
its own. A word that says something runs, turns or is put somewhere needs a change on that word: the events are the timeline's own
(hyperflash_timeline.events)."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, say_show, window

from . import hyperflash_sim as sim
from . import hyperflash_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    claim(1, "turn", "event", ("arrow",), key="relit", to=True, card="2.2\u00d7 FLASH RATE"),
    claim(1, "signal", "visible", ("whole unit",), card="2.2\u00d7 FLASH RATE"),
    claim(1, "blinks", "visible", ("arrow", "right bulb"), card="2.2\u00d7 FLASH RATE"),
    claim(1, "twice", "visible", ("arrow",), card="2.2\u00d7 FLASH RATE"),
    claim(1, "glitch", "visible", ("filaments",)),
    claim(1, "one", "event", ("filament",), key="bulb_out", to=True, card="1 BULB OUT"),
    claim(1, "bulb", "visible", ("filament",), card="1 BULB OUT"),
    claim(1, "out", "visible", ("filaments",), card="1 BULB OUT"),
    claim(1, "telling", "event", ("arrow",), key="relit_2", to=True),
    claim(2, "checks", "event", ("shunt",), key="sensed", to=True),
    claim(2, "bulb", "visible", ("left bulb",)),
    claim(2, "put", "event", ("led bulb",), key="led_in", to=True),
    claim(2, "new", "visible", ("led bulb",)),
    claim(2, "led", "visible", ("led bulb",)),
    claim(2, "race", "event", ("comparator",), key="false_trip", to=True),
    claim(2, "same", "event", ("arrow",), key="relit_3", to=True),
    claim(3, "measures", "visible", ("shunt",)),
    claim(3, "current", "event", ("current trace",), key="through", to=True),
    claim(3, "bulbs", "visible", ("bulbs",)),
    claim(3, "twelve", "visible", ("battery",)),
    claim(3, "draw", "event", ("ammeter",), key="two_amps", to=True),
    claim(3, "5", "visible", ("ammeter",)),
    claim(3, "dies", "event", ("filament",), key="snap", to=True, card="3.5 A \u2192 1.75 A"),
    claim(3, "75", "event", ("ammeter",), key="halved", to=True, card="3.5 A \u2192 1.75 A"),
    claim(3, "perfect", "visible", ("ammeter",), card="3.5 A \u2192 1.75 A"),
    claim(3, "quite", "visible", ("ammeter",)),
    claim(3, "other", "visible", ("right bulb",)),
    claim(3, "shines", "visible", ("right bulb",)),
    claim(4, "runs", "event", ("current trace",), key="through", to=True, card="30 m\u03a9 SHUNT"),
    claim(4, "shunt", "visible", ("shunt",), card="30 m\u03a9 SHUNT"),
    claim(4, "that's", "visible", ("shunt",), card="30 m\u03a9 SHUNT"),
    claim(4, "put", "event", ("volt bar",), key="bar_full", to=True),
    claim(4, "tenth", "visible", ("volt bar",)),
    claim(4, "across", "visible", ("shunt",)),
    claim(4, "half", "event", ("volt bar",), key="bar_half", to=True),
    claim(5, "comparator", "visible", ("comparator",), card="81 mV = 2.7 A"),
    claim(5, "trips", "event", ("comparator",), key="trips", to=True, card="81 mV = 2.7 A"),
    claim(5, "81", "visible", ("volt bar",), card="81 mV = 2.7 A"),
    claim(5, "amps", "event", ("scale bar",), key="crossed", to=True, card="81 mV = 2.7 A"),
    claim(5, "middle", "visible", ("scale bar",), card="81 mV = 2.7 A"),
    claim(5, "comparator", "visible", ("comparator",), k=2, card="COMPARATOR"),
    claim(5, "oscillator", "visible", ("oscillator",)),
    claim(5, "runs", "event", ("oscillator",), key="osc_22", to=True),
    claim(5, "fast", "visible", ("oscillator",)),
    claim(5, "arrow", "visible", ("arrow",)),
    claim(5, "races", "event", ("arrow", "right bulb"), key="relit_2", to=True),
    claim(6, "blink", "visible", ("arrow",)),
    claim(6, "failure", "visible", ("whole unit",)),
    claim(6, "alarm", "visible", ("arrow",)),
    claim(6, "put", "event", ("volt bar",), key="false_trip", to=True),
    claim(6, "draws", "visible", ("board",)),
    claim(6, "little", "visible", ("volt bar",)),
    claim(6, "good", "visible", ("led bulb",), card="FALSE ALARM"),
    claim(6, "reads", "event", ("comparator", "arrow"), key="relit_2", to=True, card="FALSE ALARM"),
    claim(6, "dead", "visible", ("comparator", "arrow"), card="FALSE ALARM"),
    claim(7, "shunt", "visible", ("shunt",)),
    claim(7, "comparator", "event", ("comparator",), key="second", to=True),
    claim(7, "oscillator", "event", ("oscillator",), key="third", to=True),
    claim(7, "flasher", "visible", ("flasher housing",), card="ELECTRONIC FLASHER RELAY"),
    claim(7, "takes", "visible", ("bulbs",)),
    claim(7, "off", "event", ("left bulb",), key="snap_loop", to=True),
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


def show_state(f):
    st = tl.frame_state(f)
    P = sim.pose(st)
    objects = {}
    for name in SUBJECTS[st["segment"]]:
        V = sim.group_points(st, name, P)
        if not len(V):  # (not in the picture on this frame)
            continue
        px, _ = project(st["cam"], V)
        objects[name] = dict(measured_box(px), visible=None)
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
