"""EP.84. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, say_show, window

from . import rain_sensor_sim as sim
from . import rain_sensor_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    # 1: the real car in the rain, and what is behind its mirror
    claim(1, "rainy", "visible", ("car",), card="45\u00b0"),
    claim(1, "wipers", "visible", ("windscreen",), card="45\u00b0"),  # (the wipers lie flat on it: seen from in front they are long and low)
    claim(1, "sweep", "event", ("windscreen",), key="down", to=True, card="45\u00b0"),  # (they come past the middle of the glass, by themselves)
    claim(1, "behind", "visible", ("sensor pad",), card="45\u00b0"),
    claim(1, "mirror", "event", ("module",), key="opened", to=True, card="45\u00b0"),
    # 2: not a camera; light, at 45 degrees
    claim(2, "not", "event", ("sign",), key="crossed", to=True),
    claim(2, "fires", "event", ("module",), key="lit", to=True),
    claim(2, "into", "event", ("beam in",), key="landed", to=True),
    claim(2, "45", "event", ("angle",), key="measured", to=True),
    # 3: dry glass turns it back
    claim(3, "glass", "visible", ("glass",), card="DRY GLASS = MIRROR"),
    claim(3, "mirrors", "event", ("beam",), key="mirrored", to=True, card="DRY GLASS = MIRROR"),
    claim(3, "photodiode", "event", ("photodiode", "chart"), key="received", to=True, card="DRY GLASS = MIRROR"),
    # 4: a drop lets it out
    claim(4, "rain", "event", ("beam",), key="wet", to=True),  # (the drop itself is still low when it meets the glass)
    claim(4, "breaks", "visible", ("drop", "beam")),
    claim(4, "bends", "event", ("leak", "drop"), key="bent", to=True),
    claim(4, "pushing", "event", ("both angles",), key="swinging", to=True, card="41.3\u00b0 \u2192 61.6\u00b0"),
    claim(4, "trapping", "event", ("both angles",), key="widened", to=True, card="41.3\u00b0 \u2192 61.6\u00b0"),  # (past the 45 degree ray)
    claim(4, "62", "event", ("angles",), key="locked", to=True, card="41.3\u00b0 \u2192 61.6\u00b0"),
    claim(4, "no", "event", ("beam", "leak"), key="lost", to=True, card="45\u00b0"),
    # 5: less comes back, the wipers go faster
    claim(5, "less", "event", ("chart",), key="less", to=True),
    claim(5, "returns", "event", ("chart",), key="least", to=True),
    claim(5, "drops", "visible", ("windscreen",)),
    claim(5, "faster", "event", ("wipers",), key="fast", to=True),
    claim(5, "wipers", "visible", ("wipers",)),
    # 6: the sun, and how the lamp is told from it
    claim(6, "sunlight", "event", ("sunlight",), key="sunny", to=True, card="\u224890% SUNLIGHT"),
    claim(6, "photons", "event", ("counter",), key="nine", to=True, card="\u224890% SUNLIGHT"),
    claim(6, "sunlight", "visible", ("photodiode", "sunlight"), k=2, card="\u224890% SUNLIGHT"),
    claim(6, "pulses", "event", ("lamp", "chart"), key="pulsing", to=True, card="PULSED IR"),
    claim(6, "listens", "visible", ("chart",), card="PULSED IR"),
    claim(6, "own", "event", ("chart",), key="own", to=True, card="PULSED IR"),
    # 7: air, and the gel that keeps it out
    claim(7, "air", "event", ("windows",), key="gapped", to=True),
    claim(7, "gel", "event", ("gel pad",), key="padded", to=True, card="GEL PAD"),
    claim(7, "presses", "event", ("gel pad",), key="pressed_on", to=True, card="GEL PAD"),
    # 8: the names
    claim(8, "reflection", "visible", ("glass", "beam"), card="TOTAL INTERNAL REFLECTION"),
    claim(8, "sensor", "visible", ("module",), card="OPTICAL RAIN SENSOR"),
    # 9: new glass, one bubble, a dry day
    claim(9, "windshield", "event", ("glass",), key="glazed", to=True),  # (the new pane comes to its place; the sensor goes up to it after that)
    claim(9, "bubble", "visible", ("bubble",), card="BUBBLE = FAKE RAIN"),
    claim(9, "fakes", "event", ("bubble", "chart"), key="faked", to=True, card="BUBBLE = FAKE RAIN"),
    claim(9, "sweep", "event", ("windscreen",), key="down", to=True, card="DRY-DAY WIPERS"),
    claim(9, "dry", "visible", ("car",), card="DRY-DAY WIPERS"),
    claim(9, "rainy", "visible", ("car",)),
]

# the subjects measured in each shot: its own, and those its sentence's claims name
SUBJECTS = {s["label"]: ((s["subject"] or s["part"]["name"]),) for s in tl.SHOTS}
SUBJECTS[tl.DIVE_SHOT] = ("sensor pad", "module")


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
        if len(V):  # (the dive's two halves show a subject each)
            objects[name] = dict(measured_box(project(st["cam"], V)[0]), visible=None)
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
