"""EP.83. What each sentence says, and the picture that proves it. Predicted from the pose alone: the sizes are exact, the visibility
is left unmeasured (None) until the renderer's ray casts fill it in."""

from __future__ import annotations

import json

import numpy as np

from benchmarks.say_show import claim, drawn_rate, say_show, window

from . import starter_pinion_sim as sim
from . import starter_pinion_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]

CLAIMS = [
    # 1: the real car, then its starter
    claim(1, "turn", "event", ("car",), key="cranked", to=True, card="30,000+ RPM"),
    claim(1, "key", "visible", ("car",), card="30,000+ RPM"),
    claim(1, "spins", "event", ("car",), key="xrayed", to=True, card="30,000+ RPM"),  # (its skin clears; the engine behind it is the next claim's)
    claim(1, "heavy", "visible", ("engine block",)),  # (what is heavy: the skin has gone from before it)
    claim(1, "engine", "visible", ("engine block",)),
    claim(1, "how", "visible", ("starter",), card="30,000+ RPM"),
    # 2: ten teeth, a hundred and thirty
    claim(2, "muscle", "visible", ("load arrow",)),  # (what the engine asks for, beside the little motor's own arrow)
    claim(2, "engine", "visible", ("engine block",)),
    claim(2, "gears", "spin", ("pinion",)),
    claim(2, "ten", "visible", ("pinion",)),
    claim(2, "driving", "spin", ("pinion",)),
    claim(2, "thirty", "event", ("tooth counter",), key="counted_all", to=True),
    # 3: 13 : 1, then up to 6 : 1
    claim(3, "one", "spin", ("pinion",), card="13 : 1"),
    claim(3, "inside", "visible", ("planetary",)),
    claim(3, "planetary", "visible", ("planetary",)),
    claim(3, "cuts", "spin", ("sun",)),
    claim(3, "six", "event", ("ratio dial",), key="six", to=True, card="3.3–6 : 1"),
    # 4: the teeth have to meet
    claim(4, "meet", "event", ("pinion",), key="met", to=True),
    claim(4, "millimeters", "event", ("dimension line",), key="measured", to=True, card="0.4 MM PLAY"),
    claim(4, "play", "visible", ("dimension line",), card="0.4 MM PLAY"),
    claim(4, "seven", "visible", ("trial counter",), card="70% HEAD-ON"),
    claim(4, "hit", "event", ("pinion",), key="struck", to=True, card="70% HEAD-ON"),
    # 5: pushed, turned, dropped in, screwed home
    claim(5, "solenoid", "visible", ("solenoid",)),
    claim(5, "pushing", "event", ("solenoid",), key="pushed", to=True),
    claim(5, "motor", "event", ("contact bridge",), key="contact", to=True),
    claim(5, "turns", "spin", ("armature",)),
    claim(5, "drops", "event", ("pinion",), key="dropped", to=True),
    claim(5, "helix", "visible", ("helical spline",), card="HELICAL SPLINE"),
    claim(5, "home", "event", ("helical spline",), key="home", to=True, card="HELICAL SPLINE"),
    # 6: the engine fires, and is the faster motor
    claim(6, "fires", "event", ("ring gear",), key="fired", to=True),
    claim(6, "faster", "visible", ("ring gear",)),
    claim(6, "drag", "event", ("starter",), key="reached", to=True),
    claim(6, "thousand", "visible", ("rpm dial",), card="30,000+ RPM"),
    claim(6, "rpm", "event", ("rpm dial",), key="past", to=True, card="30,000+ RPM"),
    # 7: five hundred a second; switching off does not take it out
    claim(7, "turns", "event", ("turns counter",), key="second", to=True, card="500 TURNS / SECOND"),
    claim(7, "second", "visible", ("armature",), card="500 TURNS / SECOND"),
    claim(7, "thirty", "event", ("idle gauge", "rpm dial"), key="thirtyfold", to=True, card="≈ 30× IDLE"),  # (two needles on one scale)
    claim(7, "idle", "visible", ("idle gauge", "rpm dial"), card="≈ 30× IDLE"),
    claim(7, "off", "event", ("solenoid",), key="contact", to=False),
    claim(7, "steel", "visible", ("starter", "back arrows")),
    # 8: one way locked, the other free
    claim(8, "stop", "visible", ("clutch",)),
    claim(8, "rollers", "visible", ("one roller",)),
    claim(8, "lock", "event", ("one roller",), key="jammed", to=True),
    claim(8, "roll", "event", ("one roller",), key="rolling", to=True),
    claim(8, "free", "spin", ("one roller",)),
    # 9: let go
    claim(9, "go", "event", ("ignition switch",), key="let_go", to=True),
    claim(9, "cuts", "event", ("solenoid",), key="contact", to=False),
    claim(9, "spring", "visible", ("spring",)),
    claim(9, "pulls", "event", ("spring",), key="sliding", to=True),
    # 10: the names, and the question again
    claim(10, "pinion", "visible", ("pinion",), card="PINION"),
    claim(10, "ring", "visible", ("ring gear",), card="RING GEAR"),
    claim(10, "clutch", "visible", ("clutch",), card="OVERRUNNING CLUTCH"),
    claim(10, "tiny", "visible", ("car",)),
    claim(10, "spin", "event", ("car",), key="running", to=True),
    claim(10, "live", "visible", ("car",)),  # (its engine idles on)
    claim(10, "gears", "visible", ("starter",)),
    claim(10, "win", "visible", ("rollers",)),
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
    k = sim.K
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
        if not len(V):  # (not in the picture on this frame: a dial not there yet)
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
