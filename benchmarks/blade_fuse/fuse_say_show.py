"""One witness per phrase. Electrical state is read back from the visible shader and contact geometry."""

from benchmarks import say_show as ss

from . import fuse_timeline as tl

LINES = [b["narration_en"] for b in tl._audio()["beats"]]


def event(line, word, subject, key, card=None):
    return ss.claim(line, word, "event", (subject,), key=key, to=True, card=card)


def seen(line, word, subject, card=None):
    return ss.claim(line, word, "visible", (subject,), card=card)


CLAIMS = [
    seen(1, "spark", "arc", "ONE SPARK?"),
    seen(1, "headlight", "lamp"),
    event(1, "goes", "lamp", "dimming"),
    event(1, "dark", "lamp", "dark"),
    event(2, "switch", "lamp", "on"),
    event(2, "flows", "wire", "flow", "POWER ON"),
    seen(2, "copper", "wire"),
    seen(2, "bulb", "lamp"),
    seen(3, "edge", "edge"),
    seen(3, "insulation", "jacket", "BARRIER"),
    event(3, "keeps", "jacket", "insulated"),
    seen(3, "clear", "edge"),
    event(4, "vibration", "jacket", "shaking"),
    event(4, "rubs", "jacket", "abraded", "FRICTION"),
    seen(4, "bare", "wire"),
    event(4, "touches", "wire", "contact", "CONTACT"),
    seen(4, "steel", "edge"),
    event(5, "short", "wire", "diverted", "SHORT CIRCUIT"),
    event(5, "takes", "edge", "bypass"),
    seen(5, "shortcut", "edge"),
    event(5, "surges", "wire", "surge", "OVERLOAD"),
    event(6, "heats", "wire", "hot", "NO PROTECTION"),
    event(6, "melt", "jacket", "melted"),
    ss.claim(
        6,
        "toaster",
        "exempt",
        (),
        why="A joke about the glowing harness, not a household appliance in the car.",
    ),
    ss.claim(
        7,
        "cut",
        "exempt",
        (),
        why="An unanswered question over a rewind. Showing the interruption here would spoil the reveal.",
    ),
    event(7, "gets", "wire", "warming"),
    seen(8, "blade", "fuse", "BLADE FUSE"),
    seen(8, "current", "link"),
    event(8, "melts", "link", "necking", "MELTDOWN"),
    seen(8, "link", "link"),
    event(8, "gap", "link", "slit"),
    event(8, "breaks", "link", "open", "OPEN CIRCUIT"),
    event(9, "lose", "lamp", "dark"),
    event(9, "save", "wire", "safe"),
    seen(9, "blade", "fuse"),
]


def evidence(frame, t, segment, objects, signals, marks=()):
    # Inputs are mm, and the actual emission / shader mix values. The same
    # thresholds serve the planned motion and the evaluated scene.
    s = signals
    state = {
        "dimming": s["lamp"] < 0.95,
        "dark": s["lamp"] < 0.06,
        "on": s["lamp"] > 0.2,
        "flow": s["flow"] > 0.2,
        "insulated": s["barrier"] > 0.24 and 0.99 <= s["clearance"] <= 1.05 and s["wear"] < 0.01,
        "shaking": abs(s["offset"]) > 0.02,
        "abraded": s["wear"] > 0.15,
        "contact": s["clearance"] < 0.002,
        "diverted": s["bypass"] > 0.15,
        "bypass": s["bypass"] > 0.7,
        "surge": s["flow"] > 1.5,
        "hot": s["heat"] > 0.3,
        "melted": s["sag"] > 0.47,
        "necking": s["neck"] > 0.13,
        "warming": s["heat"] > 0.12,
        "slit": s["gap"] > 0.12,
        "open": s["gap"] > 0.85,
        "safe": s["heat"] < 0.06,
    }
    return {
        "frame": frame,
        "t": t,
        "segment": segment,
        "objects": objects,
        "state": state,
        "trails": {},
        "marks": list(marks),
    }


def show_state(f):
    from . import fuse_geom as geom

    st = tl.frame_state(f)
    return evidence(f, f / tl.FPS, st["segment"], geom.prediction(st), st)


def prediction():
    return ss.say_show(
        CLAIMS, [show_state(f) for f in range(tl.frame_count())], tl, LINES, tl.cards(), tl.FPS
    )
