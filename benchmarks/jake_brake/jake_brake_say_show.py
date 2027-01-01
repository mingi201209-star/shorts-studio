"""EP.81. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import functools
import json

import numpy as np

from benchmarks.say_show import claim, drawn_rate, say_show, window

from . import jake_brake_sim as sim
from . import jake_brake_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]
HP, NAME = tl.HOOK_CARD, "COMPRESSION-RELEASE ENGINE BRAKE"

CLAIMS = [
    claim(1, "ton", "visible", ("truck",), card=HP),
    claim(1, "truck", "visible", ("truck",), card=HP),
    claim(1, "rolls", "event", ("truck",), key="rolled", to=True, card=HP),
    claim(1, "mountain", "visible", ("truck",), card=HP),
    claim(1, "touching", "visible", ("brake drum",), card=HP),
    claim(1, "brakes", "visible", ("brake shoes",), card=HP),
    claim(2, "brakes", "visible", ("brake drum",)),
    claim(2, "lean", "event", ("brake shoes",), key="pressed", to=True),
    claim(2, "overheat", "event", ("brake drum",), key="hot", to=True),
    claim(2, "fade", "event", ("gauges",), key="fade", to=True, card="BRAKE FADE"),
    claim(3, "turn", "spin", ("brake drum",), card="BRAKE FADE"),
    claim(3, "speed", "spin", ("brake drum",), card="BRAKE FADE"),
    claim(3, "heat", "visible", ("brake drum", "gauges"), card="BRAKE FADE"),
    claim(3, "engine", "visible", ("engine",)),
    claim(3, "slowing", "event", ("gauges",), key="braking", to=True),
    claim(3, "600", "event", ("gauges",), key="at_600", to=True, card=HP),
    claim(3, "horsepower", "visible", ("gauges",), card=HP),
    claim(4, "wheels", "spin", ("wheels",)),
    claim(4, "drive", "event", ("driveline",), key="overrun", to=True),
    claim(4, "engine", "visible", ("engine",)),
    claim(4, "piston", "visible", ("piston",)),
    claim(4, "squeezes", "visible", ("piston", "air")),
    claim(4, "air", "visible", ("air",)),
    claim(4, "cylinder", "visible", ("liner",)),
    claim(4, "squeezing", "visible", ("piston",)),
    claim(4, "work", "event", ("work bar",), key="full", to=True),
    claim(5, "perfect", "visible", ("piston",)),
    claim(5, "quite", "visible", ("work bar",)),
    claim(5, "compressed", "visible", ("air",), card="SPRING BACK"),
    claim(5, "spring", "event", ("air",), key="sprung", to=True, card="SPRING BACK"),
    claim(5, "back", "visible", ("piston",), card="SPRING BACK"),
    claim(5, "pushes", "event", ("air", "piston"), key="pushing", to=True, card="SPRING BACK"),
    claim(5, "returns", "visible", ("work bar",)),
    claim(5, "almost", "visible", ("work bar",)),
    claim(5, "work", "event", ("work bar",), key="drained", to=True),
    claim(6, "valve", "visible", ("exhaust valve",)),
    claim(6, "opens", "event", ("exhaust valve",), key="crack", to=True),
    claim(6, "compression", "visible", ("piston",)),
    claim(6, "valve", "visible", ("exhaust valve",), k=2, card="EXHAUST VALVE"),
    claim(6, "escapes", "event", ("exhaust port",), key="escaped", to=True, card="EXHAUST VALVE"),
    claim(6, "almost", "visible", ("work bar",), card="NET LOSS"),
    claim(6, "back", "visible", ("work bar", "piston"), card="NET LOSS"),
    claim(7, "opens", "visible", ("valve-lift chart",)),
    claim(7, "stroke", "event", ("valve-lift chart",), key="late", to=True),
    claim(7, "top", "visible", ("camshaft",)),
    claim(7, "camshaft", "visible", ("camshaft",)),
    claim(7, "lobe", "event", ("dedicated cam lobe",), key="fitted", to=True),
    claim(7, "lobe", "visible", ("dedicated cam lobe",), k=2, card="DEDICATED CAM LOBE"),
    claim(8, "opens", "visible", ("valve-lift chart",)),
    claim(8, "twice", "event", ("valve-lift chart",), key="two_bumps", to=True),
    claim(8, "pre", "event", ("exhaust valve",), key="precharge", to=True, card="PRE-CHARGE"),
    claim(8, "intake", "visible", ("exhaust valve", "piston"), card="PRE-CHARGE"),
    claim(8, "release", "event", ("exhaust valve",), key="release", to=True),
    claim(8, "top", "visible", ("exhaust valve",)),
    claim(8, "only", "visible", ("dash switch",), card="3 BRAKING STAGES"),
    claim(8, "on", "event", ("dash switch", "solenoid"), k=2, key="switch_on", to=True, card="3 BRAKING STAGES"),
    claim(9, "valve", "visible", ("exhaust valve",)),
    claim(9, "lobe", "visible", ("dedicated cam lobe",)),
    claim(9, "air", "event", ("exhaust port",), key="blowdown", to=True),
    claim(9, "compression", "visible", ("cylinder",), card=NAME),
    claim(9, "brake", "visible", ("cylinder", "brake rocker"), card=NAME),
    claim(9, "jake", "visible", ("engine",), card="JAKE BRAKE"),
    claim(9, "piston", "exempt", (), why="the loop returns to the hook's own picture, the truck on the grade, and draws no piston there (owner's fix, 2027-01-01): the piston showed through the six shots before it"),
    claim(9, "reaches", "event", ("truck",), key="loop_reset", to=True),
]

# the subjects measured in each shot: its own, and those its sentence's claims name
SUBJECTS = {s["label"]: (tuple(s["subject"] or ()) or (s["part"]["name"],)) for s in tl.SHOTS}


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
    """A turning subject's row from its mesh's matrices now and one frame away: the middle of its turn, a mark on its rim, how far it
    faces the lens, and its drawn rate beside the timeline's own (the slow motion the film is drawn in)."""
    _, axis, middle, mark = sim.turns(st, name)
    at = [(now @ (*map(float, p), 1.0))[:3] for p in (middle, mark)]
    (c, m), _ = project(st["cam"], at)
    ax = now[:3, :3] @ np.asarray(axis, float)
    ax = ax / np.linalg.norm(ax)
    view = np.subtract(st["cam"]["loc"], at[0])
    a, b = (other, now) if first else (now, other)
    sa, sb = (other_state, st) if first else (st, other_state)
    return dict(centre=tuple(map(float, c)), marker=tuple(map(float, m)), face=float(abs(ax @ view) / np.linalg.norm(view)),
                drawn_rate=drawn_rate(a, b, axis, tl.FPS), true_rate=sim.true_rate(sa, sb, name, tl.FPS))


@functools.lru_cache(maxsize=None)
def show_state(f):
    st = tl.frame_state(f)
    P = sim.pose(st)
    objects = {}
    for name in SUBJECTS[st["segment"]]:
        V = sim.group_points(st, name, P)
        if not len(V):  # (not in the picture on this frame: a lobe not on its shaft yet)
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
