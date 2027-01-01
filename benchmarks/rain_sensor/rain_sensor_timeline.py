"""EP.84. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then.

One film clock, closed forms only, no random numbers. What a shot shows is its own list, MANIFEST: frame_state hands it over as st["parts"], the pose
places exactly those names (rain_sensor_sim.pose) and the renderer draws exactly those (render_rain_sensor_film.pose_only).

The film is the first on the dense template of 2027-01-01: 42 to 48 s, 26 shots of 0.9 to 3.0 s, the first twist at 4 to 6 s, at least three
quarters of seconds 4 to 10 something new, no second in which nothing moves, and a last beat that runs back into frame 0."""

from __future__ import annotations

import functools
import json
import math
import re
from pathlib import Path

import numpy as np

from . import rain_sensor_car as C
from . import rain_sensor_geom as G
from . import rain_sensor_marks as MK
from . import rain_sensor_sim as sim
from .build_audio import spoken_text

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep84-audio"
HOOK, DIVE_SHOT, QUICK, DRY, LOOP = "A1-hook", "A2-dive", "D2-faster", "H3-drywipers", "H4-loop"
GAP_S, LEAD_S, TAIL_S = 0.22, 0.06, 1.56  # build_audio's own
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.42  # Andrew, fitted to earlier films' recorded lines: seconds a letter, a tightened pause, the rest between lines


def estimated() -> bool:
    """Whether the film still runs on the plan's estimated words (no recording built yet)."""
    return not (AUDIO_DIR / "audio-validation.json").exists()


def measured() -> bool:
    """Whether every cut and card is timed from the recording's own words."""
    return not estimated()


@functools.lru_cache(maxsize=None)
def _plan() -> tuple:
    """(beats, words of each line) worked out from plan.json's text alone."""
    beats, spoken, t = [], [], 0.0
    lines = [spoken_text(b["narration_en"]) for b in json.loads((AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]
    for text in lines:
        c, row, ws = t + LEAD_S, [], text.split()
        for i, w in enumerate(ws):
            d = CHAR_S * (len(w) + 1)
            row.append({"text": w, "start": round(c, 6), "end": round(c + d, 6)})
            c += d + (STOP_S if w[-1] in ".,!?\u2026" and i + 1 < len(ws) else 0.0)
        beats.append({"narration_en": text, "start": round(t, 4), "end": round(c, 4)})
        spoken.append(tuple(row))
        t = c + REST_S
    return beats, spoken


@functools.lru_cache(maxsize=None)
def _audio() -> dict:
    if not estimated():
        return json.loads((AUDIO_DIR / "audio-validation.json").read_text())
    beats, _ = _plan()
    return {"beats": beats, "seconds": round(beats[-1]["end"] + TAIL_S, 3), "estimated": True}


@functools.lru_cache(maxsize=None)
def _capture() -> dict:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [bt["start"] for bt in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def _split(words: list, s: float, lead: float) -> tuple:
    out = []
    for w in words:
        parts = w["text"].split()
        a, e = s + w["start"] - lead, s + w["end"] - lead
        n = sum(len(q) + 1 for q in parts)
        cc = 0
        for q in parts:
            out.append({"text": q, "start": round(a + (e - a) * cc / n, 6), "end": round(a + (e - a) * (cc + len(q) + 1) / n, 6)})
            cc += len(q) + 1
    return tuple(out)


@functools.lru_cache(maxsize=None)
def words(line: int) -> tuple:
    if estimated():
        return _plan()[1][line - 1]
    from .build_audio import onset_words, tighten_words

    s = line_starts()[line - 1]
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    onsets = _audio().get("first_word_onsets")
    tw = onset_words(tw, onsets[line - 1] if onsets else None)
    return _split(tw, s, tw[0]["start"] - LEAD_S)


def first_word_s() -> float:
    return words(1)[0]["start"]


def last_word_s() -> float:
    return words(len(line_starts()))[-1]["end"]


def _norm(t: str) -> str:
    return t.split()[0].lower().replace("\u2019", "'").replace("\u2018", "'").strip(".,!?:;'\"\u201c\u201d\u2026")


@functools.lru_cache(maxsize=None)
def _hit(line, word, k, key):
    hits = [w[key] for w in words(line) if _norm(w["text"]) == word] or [w[key] for w in words(line) if word in re.findall(r"[\w']+", _norm(w["text"]))]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def word_at(line: int, word: str, k: int = 1) -> float:
    return _hit(line, word, k, "start")


def word_end(line: int, word: str, k: int = 1) -> float:
    return _hit(line, word, k, "end")


def at(st) -> float:
    """A cue in film seconds: a number, a line's start (line,), or (line, word, which, seconds from the word)."""
    if isinstance(st, float):
        return st
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    return word_at(*st[:3]) + (st[3] if len(st) > 3 else -0.04)


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def film_seconds() -> float:
    return frame_count() / FPS


def cards() -> list[dict]:
    return [{"text": txt, "sub": SUBLINES.get(txt, "") if k == 0 else "", "t0": at(a), "t1": min(at(e), film_seconds())} for txt, a, e, k in CARDS]


@functools.lru_cache(maxsize=None)
def segments() -> tuple:
    tt = [at(s["cue"]) for s in SHOTS] + [total_seconds()]
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"), "shot": s, "index": i, "reveal": s["label"] == REVEAL} for i, s in enumerate(SHOTS))


ease = _ease = sim.ease
ramp = lambda t, a, b: ease((t - a) / (b - a))  # 0 until a, 1 from b, soft at both ends  # noqa: E731

# ---------------------------------------------------------------- cameras


def look(station, aim, az, el, width, lift=0.0, roll=0.0, away=2.6):
    """A camera on a station's point (the bench: part millimetres; the street: metres of the car's own frame): az degrees round from straight in front
    (positive: toward +x), el degrees up, its picture `width` across at the aim, standing `away` widths off; the aim sits lift of the picture's
    height above its middle (the captions take the lower third)."""
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    k, p = sim.unit_of(station), sim.world(station, aim)
    at_ = p - up / np.linalg.norm(up) * lift * width * k * 16 / 9
    loc = at_ + away * width * k * d
    return dict(loc=tuple(round(float(v), 6) for v in loc), target=tuple(round(float(v), 6) for v in at_), lens=round(36 * away, 4), fstop=0.0, roll=roll)


def shot(label, cue, cam, card="", part=None, push=0.05, close=None, card_at=None, card_to=None, subject=None, lines=None):
    return dict(label=label, cue=cue, lines=lines or [1 if cue == 0.0 else cue[0]], cam=dict(cam), card=card, card_at=card_at or cue, card_to=card_to, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=None, circle=None, push=push, close=bool(part) if close is None else close)


PUSH = 0.03  # the opening's slow push


def wide(share):
    """The opening's camera, `share` of its 3 percent push in; it stands still at 0 (round the loop's seam)."""
    O = C.OPENING
    cam = look("street", O["aim"], O["az"], O["el"], O["width"], O["lift"], 0.0, O["away"])
    cam["lens"] = round(cam["lens"] * (1 + PUSH * share), 5)
    return cam


OPEN = wide(0.0)
b = lambda aim, az, el, w, lift=0.06: look("bench", aim, az, el, w, lift)  # noqa: E731
SHOTS = [
    shot(HOOK, 0.0, OPEN, "45\u00b0", push=0.0, subject="car", card_to=(2,), close=False),
    shot(DIVE_SHOT, (1, "themselves"), OPEN, push=0.0, subject="module", close=True),
    shot("B1-notcamera", (2,), b((0.0, 0, -11.0), -16, 13, 74), part="module"),
    shot("B2-beam45", (2, "infrared"), b((-6.6, 0, -7.0), -12, 7, 27), part="glass"),
    shot("B3-at45", (2, "glass"), b((-1.6, 0, -3.0), -9, 7, 15), part="glass"),
    shot("B4-mirror", (3,), b((0.0, 0, -2.6), -8, 7, 17), "DRY GLASS = MIRROR", part="glass", card_at=(3, "glass"), card_to=(4,)),
    shot("B5-photodiode", (3, "straight"), b((11.6, 0, -11.6), -20, 9, 17.4), part="photodiode"),
    shot("C1-drop", (4,), b((0.0, 0, -0.9), -10, 9, 13.4), part="drop"),
    shot("C2-bends", (4, "bends"), b((1.3, 0, 0.5), -8, 7, 14), part="drop"),
    shot("C3-angle", (4, "pushing"), b((0.0, 0, -1.4), -4, 5, 16.8), "41.3\u00b0 \u2192 61.6\u00b0", part="both angles", card_to=(4, "45")),
    shot("C4-41to62", (4, "from"), b((3.2, 0, -1.0), -4, 5, 7.0), part="angles"),
    shot("C5-45fail", (4, "45"), b((0.9, 0, -0.9), -11, 8, 18), "45\u00b0", part="beam", card_to=(5,)),
    shot("D1-less", (5,), b((0.0, 0, -7.0), -8, 10, 24), part="chart"),
    shot("D2-faster", (5, "drops"), look("street", (0.17, -0.47, 1.04), 22, 21, 1.20, 0.07, 0.0, 2.6), part="wipers", subject="windscreen", push=0.04),  # (the lens stays on the glass: on the blades it would breathe with their sweep)
    shot("E1-sunlight", (6,), b((-1.0, 0, -6.0), -12, 9, 62), "\u224890% SUNLIGHT", part="module", card_to=(6, "so")),
    shot("E2-photons", (6, "detector"), b((13.6, 0, -13.0), -12, 9, 17), part="photodiode"),
    shot("E3-pulse", (6, "so"), b((-11.8, 0, -12.6), -14, 8, 17.4), "PULSED IR", part="lamp", card_at=(6, "led"), card_to=(7,)),
    shot("E4-cancel", (6, "only"), b((2.0, 0, -9.0), -8, 7, 30), part="chart"),
    shot("F1-air", (7,), b((-5.6, 0, -7.4), -12, 8, 24), part="windows"),
    shot("F2-pad", (7, "gel"), b((-7.5, 0, -8.0), -16, 14, 36), "GEL PAD", part="gel pad", card_to=(8,)),
    shot("G1-tir", (8,), b((0.0, 0, -3.0), -9, 8, 20), "TOTAL INTERNAL REFLECTION", part="glass", card_to=(8, "that's", 2)),
    shot("G2-sensor", (8, "that's", 2), b((0.0, 0, -13.0), -25, 9, 78), "OPTICAL RAIN SENSOR", part="module", card_to=(9,)),
    shot("H1-swap", (9,), b((-1.5, 0, -8.0), 36, 22, 67), part="gel pad"),  # (from the other side and wide enough for the jaw that holds the new pane)
    shot("H2-bubble", (9, "trapped"), b((-4.4, 0, -5.4), -11, 8, 20), "BUBBLE = FAKE RAIN", subject="bubble", close=True, card_to=(9, "wipers")),
    shot(DRY, (9, "wipers"), OPEN, "DRY-DAY WIPERS", push=0.0, subject="car", card_to=(9, "just"), close=False),
    shot(LOOP, (9, "just"), OPEN, push=0.0, subject="car", close=False),
]
CARDS = [(s["card"], s["card_at"], s["card_to"], int(s["label"] == "C5-45fail")) for s in SHOTS if s["card"]]  # (the 45 degrees flash up once more without their second line)
SUBLINES = {  # a card's second line, the plan's eight
    "45\u00b0": "BOSCH \u00b7 US6810729B2", "DRY GLASS = MIRROR": "THE BEAM BOUNCES BACK", "41.3\u00b0 \u2192 61.6\u00b0": "CRITICAL ANGLE \u00b7 GLASS\u2013AIR \u2192 GLASS\u2013WATER", "\u224890% SUNLIGHT": "US7507982 \u00b7 ONE DESIGN", "PULSED IR": "50 \u00b5s @ 1,200 Hz \u00b7 US6124691",
    "GEL PAD": "NO AIR GAP", "OPTICAL RAIN SENSOR": "HIDDEN BEHIND THE MIRROR", "BUBBLE = FAKE RAIN": "LESS LIGHT COMES BACK",
}
CAPTION_LOW = tuple(s["label"] for s in SHOTS)


# ---------------------------------------------------------------- what each shot shows: its own list, and nothing else

WET_STREET, DRY_STREET = (*C.BODY, *C.SWEPT, *C.STREET, *C.RAIN), (*C.BODY, *C.SWEPT, *C.STREET)
STUDIO = ("Bench", "Backdrop", "Glass stand", "Glass")
SENSOR = ("Lenses", "Lamp", "Detector", "Cradles", "Board", "Chip", "Case", "Board screws", "Sensor post", "Post sleeve")
CUTAWAY = (*STUDIO, *SENSOR, "Pad")
HELD = ("Feet", "Spring left", "Spring right", "Spring screws")
BAND = tuple(MK.PIECES)
CHART = ("Chart case", "Chart face", "Chart line", "Chart arm", "Chart post", "Chart foot")
COUNTER = ("Counter bar", "Counter beads", "Counter arm", "Counter post", "Counter foot")
SIGN = ("Sign plate", "Sign slash", "Sign arm", "Sign post", "Sign foot")
RAYS = ("Ray dry in", "Ray dry back", "Ray wet in", "Ray wet back", "Ray wet out")
SUN = ("Photons", "Sun shaft")

MANIFEST = {
    HOOK: frozenset(WET_STREET),
    QUICK: frozenset(WET_STREET), DIVE_SHOT: frozenset(WET_STREET), f"{DIVE_SHOT}/open": frozenset((*CUTAWAY, *HELD, "Near case")),  # (one shot in two places: the cut between them is hidden in the black of the housing)
    "B1-notcamera": frozenset((*CUTAWAY, *HELD, *SIGN, "Beam rise")),
    "B2-beam45": frozenset((*CUTAWAY, "Beam rise", "Beam glass", "Landing", "Normal", "Angle")),
    "B3-at45": frozenset((*CUTAWAY, "Beam rise", "Beam glass", "Landing", "Normal near", "Angle near")),
    "B4-mirror": frozenset((*CUTAWAY, *BAND, "Landing")),
    "B5-photodiode": frozenset((*CUTAWAY, *BAND, "Landing", "Landing far", *CHART)),
    "C1-drop": frozenset((*CUTAWAY, *BAND, "Landing", "Drop 1", "Leak")),
    "C2-bends": frozenset((*CUTAWAY, *BAND, "Landing", "Drop 1", "Leak", "Straight on", "Turn")),
    "C3-angle": frozenset((*CUTAWAY, "Shown drop", *RAYS, "Sector dry", "Sector wet", "Normal dry", "Normal wet")),
    "C4-41to62": frozenset((*CUTAWAY, "Shown drop", "Ray wet in", "Ray wet back", "Ray wet out", "Sector wet", "Normal wet")),
    "C5-45fail": frozenset((*CUTAWAY, *BAND, "Landing", "Drop 1", "Leak")),
    "D1-less": frozenset((*CUTAWAY, *BAND, "Landing", "Drop 1", "Drop 2", "Drop 3", "Leak", *CHART)),
    "E1-sunlight": frozenset((*CUTAWAY, *HELD, *BAND, "Landing", *SUN, *COUNTER)),
    "E2-photons": frozenset((*CUTAWAY, *BAND, *SUN, "Landing far")),
    "E3-pulse": frozenset((*CUTAWAY, *BAND, *SUN, "Packets", *CHART, "Chart wash")),
    "E4-cancel": frozenset((*CUTAWAY, *BAND, *SUN, "Packets", *CHART, "Chart wash", "Chart windows")),
    "F1-air": frozenset((*STUDIO, *SENSOR, *BAND, "Landing", "Gap light", "Gap rays")),
    "F2-pad": frozenset((*CUTAWAY, *HELD, *BAND, "Landing", "Bubbles")),
    "G1-tir": frozenset((*CUTAWAY, *BAND, "Landing")),
    "G2-sensor": frozenset((*CUTAWAY, *HELD, *BAND, "Landing", "Landing far")),
    "H1-swap": frozenset((*CUTAWAY, *HELD, "Bubble")),
    "H2-bubble": frozenset((*CUTAWAY, *BAND, "Landing", "Bubble", "Bubble light", "Bubble rays", *CHART)),
    DRY: frozenset(DRY_STREET),
    LOOP: frozenset(WET_STREET),
}
IN_STREET = (HOOK, DIVE_SHOT, QUICK, DRY, LOOP)


def manifest(key) -> frozenset:
    return MANIFEST[key]


def manifest_keys(label) -> list:
    """The lists of a shot: one, and the dive's two."""
    return [k for k in MANIFEST if k == label or k.startswith(f"{label}/")]


# ---------------------------------------------------------------- instruments: where they stand


def corner(cam, kind, px, py, high, near=0.80, side=1):
    """An instrument seen at (px, py) of the 1080 x 1920 picture, `high` pixels from its middle to its top, `near` of the way out to what the lens is
    aimed at and turned to it: (x, y, z in mm, degrees about the upright, its size, the side its arm goes to, how far its arm reaches)."""
    eye = np.asarray(cam["loc"], float)
    f = np.subtract(cam["target"], eye)
    far = near * np.linalg.norm(f)
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    up = np.cross(r, f)
    lens = 1080 * cam["lens"] / 36
    d = f + (px - 540) / lens * r + (960 - py) / lens * up
    p = (eye + far * d) / sim.K
    _, _, wide_, tall = sim.INSTRUMENTS[kind]
    size = high * far / lens / (tall * sim.K)
    past = ((1080 - px if side > 0 else px) - high * wide_ / tall + 260) * far / lens / sim.K
    return tuple(round(float(v), 5) for v in (*p, math.degrees(math.atan2(-d[0], d[1])), size, side, past))


STAND = {  # shot: (which, px, py, px from its middle to its top, how near, the side its arm goes to)
    "B1-notcamera": ("sign", 800, 560, 150, 0.84, 1), "B5-photodiode": ("chart", 812, 690, 205, 0.80, 1), "D1-less": ("chart", 560, 935, 330, 0.72, 1),
    "E1-sunlight": ("counter", 704, 540, 60, 0.80, 1), "E3-pulse": ("chart", 820, 925, 215, 0.78, 1), "E4-cancel": ("chart", 540, 815, 385, 0.70, 1), "H2-bubble": ("chart", 850, 1010, 165, 0.76, 1),
}


@functools.lru_cache(maxsize=None)
def props(label) -> tuple:
    if label not in STAND:
        return ()
    kind, *where = STAND[label]
    return ((kind, *corner(next(s for s in SHOTS if s["label"] == label)["cam"], kind, *where)),)


# ---------------------------------------------------------------- one frame

WIPES, BEATS = 43, 86  # the wipers' cycles (out and back) and the rain's beats over the whole film: whole numbers, so that the last frame meets the first
MID_SWEEP = 0.25  # the wipers' place in their cycle at frame 0: half way up the glass
FLOW = 0.2  # of their spacing: what the arrowheads in the light move in a frame
SPAN = 1.2  # seconds the strip chart's picture holds
PULSE_FRAMES, FLIGHT = 8, 9  # frames between two of the lamp's pulses as they are drawn, and how long one is on its way (a diagram: the real ones are 833 microseconds apart)
NOW = 1.0 / FPS

REST = dict(shift=0.0, pad=True, pad_y=0.0, glass_y=0.0, spring=0.0, sweep=1.0, rise=0.0, inside=0.0, back=0.0, home=0.0, reach=1.0, leak=0.0, leak_reach=0.0, spot=0.0, far=0.0, angle=0.0, turn=0.0, drop1=0.0, drop2=0.0, drop3=0.0, arc=G.DRY, ray45=1.0, slash=0.0,
            sun=0.0, sun_reach=0.0, sun_phase=0.0, dot=0.42, dots=MK.PHOTONS, beads=0.0, level=0.0, wash_lit=0.0, window=0.0, fault=0.0, stray=0.0, bubble=0.0, pressed=0.0, rate=0.0, glint=0.0, flow=0.0, flag=0.0, stops=0.0)
ACTS = tuple(k for k in REST if k != "pad")
# (numbers in every frame's record, checked against the timeline by the assembly.) shift: mm the sensor stands above (+) or below (-) its seat; pad_y: mm the gel still has to go in; glass_y: mm the pane (its two feet on it) still stands behind its place in the jaws; spring: degrees the two springs stand open; sweep: how far the housing's near half has gone;
# rise, inside, back, home: how bright the light is from the lamp to the block's top, in the glass, on its way back, on to the detector; reach: how far its head has come (0 the lamp, 0.5 the glass's outer face, 1 the detector); leak, leak_reach: what goes out through the drop;
# spot, far: where it lands; angle, turn: how much of an angle's arc is drawn; drop1-3: each drop's height; arc: the critical angle drawn, degrees; ray45: 1 the 45 degree ray is held in, 0 it gets out; slash: the sign's bar; sun...: the sun's light; dot, dots: its photons' size (mm) and number; beads: how many of the ten are lit;
# level: the light that the detector gets; wash_lit, window: the sun's sheet and the chip's windows on the chart; fault, stray: red light at a fault, light thrown about; bubble, pressed: the trapped bubble's size, how far the others have been driven out; rate: the wipers' cycles a second; flag: how far a black flag has been swung over the windscreen, so that it mirrors cloth and not the sky; stops: how far the lens opens or closes for the dark it goes into and the lamps it finds there

TO_FACE = 0.5  # the share of its way at which the light meets the glass's outer face: half way, the way back is the way in turned round
TO_GLASS = (MK.lengths()["Beam rise"] + float(np.linalg.norm(G.UNDER - G.ENTRY))) / sum(MK.lengths().values())  # and at which it comes into the glass
OUT_OF_GLASS = 1.0 - TO_GLASS

FAST = (1.82, 0.14)  # the blades' other speed: cycles a second (one in 0.55 s, twice the film's own), and the seconds it takes to get there
AT_FAST = 0.14  # where in their cycle they are when it starts: just off the lower end


def hurries() -> float:
    """The moment the wipers go over to their faster speed."""
    return word_at(5, "faster") + 0.02


def hurried(t) -> tuple:
    """(place in the cycle, cycles a second) of the wipers in the shot that shows them quicken, a clock of its own: the film's speed, then the fast one."""
    slow = WIPES / film_seconds()
    x = max(0.0, min(1.0, (t - hurries()) / FAST[1]))
    gone = (t - hurries()) - FAST[1] * x + FAST[1] * (x**3 - x**4 / 2) if t > hurries() else 0.0  # (the integral of x * x * (3 - 2 * x))
    return (AT_FAST + slow * (t - hurries()) + (FAST[0] - slow) * gone) % 1.0, slow + (FAST[0] - slow) * x * x * (3 - 2 * x)


LEFT = (0.60, 0.40, 0.25, 0.10)  # of the lamp's light, what still comes back: with a drop where it lands, once its 45 degrees no longer hold, with a second drop, with a third. One falling row over three shots: none begins brighter than the last one ended


def level_at(label, t) -> float:
    """How much of the lamp's light the detector gets (0..1) at second t of a shot, also a little before it (the chart remembers)."""
    if label == "B5-photodiode":
        return 0.92 * ramp(t, word_at(3, "photodiode") - 0.04, word_at(3, "photodiode") + 0.14)
    if label == "D1-less":
        return LEFT[1] - (LEFT[1] - LEFT[2]) * ramp(t, second_drop(), second_drop() + 0.16) - (LEFT[2] - LEFT[3]) * ramp(t, third_drop(), third_drop() + 0.16)
    if label == "H2-bubble":
        return 0.92 - 0.62 * ramp(t, word_at(9, "fakes") - 0.06, word_at(9, "fakes") + 0.18)
    return 0.92


second_drop = lambda: word_at(5, "less") + 0.03  # noqa: E731
third_drop = lambda: word_at(5, "returns") + 0.14  # noqa: E731
RIPPLE = lambda s: 0.006 * math.sin(9.1 * s) + 0.004 * math.sin(23.7 * s + 1.0)  # a pen is never quite still  # noqa: E731
pulse_start = lambda: word_at(6, "pulses") - 0.05  # noqa: E731


def pulse_heads(t) -> tuple:
    """Where the lamp's pulses are on their way (0 the lamp, 1 the detector; -1: none)."""
    k0 = int(math.floor((t - pulse_start()) * FPS / PULSE_FRAMES + 1e-6))
    out = []
    for k in range(k0, k0 - MK.PACKETS, -1):
        s = ((t - pulse_start()) * FPS - k * PULSE_FRAMES) / FLIGHT
        out.append(s if k >= 0 and 0.0 <= s <= 1.06 else -1.0)
    return tuple(out)


def landings(t) -> list:
    """The moments (film seconds) up to t at which a pulse has reached the detector, the last ones first."""
    first = pulse_start() + FLIGHT / FPS
    k = int(math.floor((t - first) * FPS / PULSE_FRAMES + 1e-6))
    return [first + j * PULSE_FRAMES / FPS for j in range(k, max(-1, k - MK.GATES), -1)]


def _peak(d) -> float:
    """A pulse on the chart, d seconds from its middle: a narrow flat-topped spike."""
    return max(0.0, min(1.0, (0.030 - abs(d)) / 0.012))


def chart_line(label, t, sunlit=0.0, filtered=0.0) -> tuple:
    """The strip chart's line, oldest at the left: what the detector has got over the last SPAN seconds."""
    out = []
    for u in np.linspace(0.0, 1.0, MK.COLUMNS):
        s = t - (1.0 - u) * SPAN
        if label in ("E3-pulse", "E4-cancel"):
            bare = (0.58 + 0.030 * math.sin(2.1 * s) + 0.018 * math.sin(7.3 * s)) * sunlit
            hit = max((_peak(s - m) for m in landings(t + 0.05)), default=0.0)
            out.append(bare * (1 - filtered) + hit * (0.13 + 0.71 * filtered) + 0.02)
        else:
            out.append(max(0.0, level_at(label, s) + RIPPLE(s)))
    return tuple(out)


STUB = 0.40  # how far the light is out of the drop before it is said to bend: a short round piece
PANE_BACK, LOWERED = 26.0, 5.0  # mm: how far behind its place the new pane is when its shot begins (its front edge is in the jaws already: they hold it from y = 12.4 to 33.6), and how far below it the sensor waits
SEATING = 0.41  # seconds from the pane's standstill to the sensor's seat


def _set_state(label, stage, t, t0, t1, f) -> dict:
    """The shot's own numbers at second t (closed forms of it)."""
    u = (t - t0) / (t1 - t0)
    st = dict(REST, set="street" if label in IN_STREET and not stage else "bench", stage=stage, wet_day=label != DRY, wipe=(MID_SWEEP + WIPES * f / frame_count()) % 1.0, rain=(BEATS * f / frame_count()) % BEATS, props=props(label) if not stage else (), line=(0.0,) * MK.COLUMNS, wash=(0.0,) * 13, windows=(), packets=(-1.0,) * MK.PACKETS,
              rate=WIPES / film_seconds(), flow=(FLOW * f) % 1.0)
    on = lambda v=1.0: st.update(rise=v, inside=v, back=v, home=v)  # noqa: E731
    w = word_at
    if label == DIVE_SHOT and not stage:
        flag = ramp(t, *(t0 + k * (opens() - t0) for k in FLAG_IN))
        st.update(flag=flag, stops=IRIS[0] * flag)
    elif stage == "open":
        st.update(stops=IRIS[1] * (1 - ramp(t, opens(), opens() + 0.34)) + 0.0, sweep=ramp(t, opens() + 0.02, opens() + 0.38))
    elif label == "B1-notcamera":
        st.update(slash=ramp(t, w(2, "not") - 0.02, w(2, "not") + 0.20), rise=1.0, reach=0.20 * ramp(t, w(2, "fires"), t1))
    elif label == "B2-beam45":
        lands = w(2, "into") + 0.02
        st.update(rise=1.0, inside=1.0, reach=0.20 + (TO_FACE - 0.20) * ease(0.5 + 0.5 * min(1.0, (t - t0) / (lands - t0))) * 2 - (TO_FACE - 0.20) if t < lands else TO_FACE, spot=ramp(t, lands - 0.04, lands + 0.06), angle=ramp(t, w(2, "light") + 0.04, lands + 0.10))
    elif label == "B3-at45":
        hit = w(2, "45") - 0.10
        st.update(rise=1.0, inside=1.0, reach=TO_FACE, spot=0.75 + 0.55 * max(0.0, 1 - abs(t - hit) / 0.16), angle=ramp(t, w(2, "45"), w(2, "45") + 0.42))
    elif label == "B4-mirror":
        turns = w(3, "mirrors")
        on()
        st.update(reach=TO_FACE + (OUT_OF_GLASS + 0.01 - TO_FACE) * max(0.0, min(1.0, (t - turns) / (t1 - turns))), spot=0.75 + 0.60 * max(0.0, 1 - abs(t - turns) / 0.18), glint=ramp(t, t0 + 0.02, turns - 0.02) * (t < turns))
    elif label == "B5-photodiode":
        lands = w(3, "photodiode") - 0.02
        on()
        st.update(reach=OUT_OF_GLASS + 0.01 + (1.0 - OUT_OF_GLASS) * max(0.0, min(1.0, (t - t0) / (lands - t0))), spot=0.75, far=level_at(label, t), level=level_at(label, t), line=chart_line(label, t))
    elif label == "C1-drop":
        sets = w(4, "rain") + 0.02
        wet = ramp(t, sets + 0.16, sets + 0.42)
        on()
        st.update(drop1=ramp(t, sets, sets + 0.20), back=1 - (1 - LEFT[0]) * wet, home=1 - (1 - LEFT[0]) * wet, leak=0.55 * wet, leak_reach=STUB * wet, spot=0.75)
    elif label == "C2-bends":
        bends = w(4, "bends")
        go = ramp(t, bends + 0.02, bends + 0.42)
        on()
        st.update(drop1=1.0, back=LEFT[0], home=LEFT[0], leak=0.55 + 0.45 * go, leak_reach=STUB + (1 - STUB) * go, spot=0.8, turn=ramp(t, bends + 0.36, bends + 0.72))
    elif label in ("C3-angle", "C4-41to62"):
        st.update(arc=arc_at(t), ray45=1.0 - ramp(t, past_45() - 0.02, past_45() + 0.33), drop1=0.0)
    elif label == "C5-45fail":
        lost = ramp(t, w(4, "no") - 0.06, w(4, "no") + 0.24)
        on()
        v = LEFT[0] - (LEFT[0] - LEFT[1]) * lost
        st.update(drop1=1.0, back=v, home=v, leak=0.75 + 0.35 * lost, leak_reach=1.0, spot=0.8)
    elif label == "D1-less":
        v = level_at(label, t)
        on()
        st.update(drop1=1.0, drop2=ramp(t, second_drop(), second_drop() + 0.16), drop3=ramp(t, third_drop(), third_drop() + 0.16), back=v, home=v, leak=1.10, leak_reach=1.0, spot=0.8, level=v, line=chart_line(label, t))
    elif label == QUICK:
        st.update(zip(("wipe", "rate"), hurried(t)))
    elif label in ("E1-sunlight", "E2-photons"):
        up = ramp(t, w(6, "sunlight") + 0.02, w(6, "sunlight") + 0.50)
        on(0.55 if label == "E1-sunlight" else 0.34)
        st.update(sun=1.0 if label == "E1-sunlight" else 0.85 + 0.30 * ramp(t, t0, t0 + 0.7), sun_reach=1.05 * up, dot=0.56 if label == "E1-sunlight" else 0.30, dots=64 if label == "E1-sunlight" else MK.PHOTONS, spot=0.4, far=0.35, beads=beads_at(t), sun_phase=(0.72 if label == "E1-sunlight" else 0.34) * f / MK.SUN_LONG)
    elif label in ("E3-pulse", "E4-cancel"):
        q = ramp(t, w(6, "its") + 0.02, w(6, "own") + 0.05) if label == "E4-cancel" else 0.0
        before = 1.0 - ramp(t, w(6, "led") + 0.10, w(6, "pulses") - 0.06)
        on(0.10 + 0.45 * before)
        st.update(sun=0.62 * (1 - 0.55 * q), sun_reach=1.05, dot=0.42, dots=110, sun_phase=0.60 * f / MK.SUN_LONG, packets=pulse_heads(t), line=chart_line(label, t, 1.0, q), wash=tuple(0.58 * (1 - q) + 0.02 for _ in range(13)), wash_lit=1.0 - 0.9 * q, far=0.25,
                  window=ramp(t, w(6, "only") + 0.06, w(6, "only") + 0.28) if label == "E4-cancel" else 0.0, windows=tuple(1.0 - (t - m) / SPAN for m in landings(t + 0.10)), level=0.13 + 0.71 * q)
    elif label == "F1-air":
        open_ = ramp(t, w(7, "air") - 0.04, w(7, "air") + 0.24)
        st.update(pad=False, shift=G.PAD_T - 0.03 - 1.45 * open_, rise=1.0, fault=0.90 + 0.10 * math.sin(5.2 * t), stray=1.25)  # (no gel: however thin the air is, the light turns back in the block's top face, so from the first frame on there is none in the glass)
    elif label == "F2-pad":
        goes, lifts = ramp(t, t0 + 0.04, w(7, "pad") - 0.02), ramp(t, w(7, "presses") - 0.14, w(7, "presses") + 0.22)
        lit = ramp(t, w(7, "out") - 0.10, w(7, "out") + 0.16)  # (with the last bubbles, not before them)
        st.update(shift=-0.9 * (1 - lifts), pad_y=-9.5 * (1 - goes), spring=24.0 * (1 - ramp(t, w(7, "presses") + 0.10, w(7, "presses") + 0.46)), pressed=max(0.0, min(1.0, (t - w(7, "presses") - 0.08) / (w(7, "out") + 0.16 - w(7, "presses") - 0.08))), rise=0.25 + 0.75 * lit, inside=lit, back=lit, home=lit, spot=0.75 * lit)
    elif label in ("G1-tir", "G2-sensor"):
        on(1.0 if label == "G1-tir" else 0.85)
        st.update(spot=0.85, far=0.9, glint=max(0.0, min(1.0, (u - 0.06) / 0.88)))
    elif label == "H1-swap":
        stops, seated = w(9, "windshield"), w(9, "windshield") + SEATING  # (first the new pane, its feet and springs on it, comes forward in the jaws and stands still; then the sensor goes up to it; then the springs take hold of it)
        st.update(glass_y=PANE_BACK * (1 - ramp(t, t0, stops)), shift=-LOWERED * (1 - ramp(t, stops, seated)), spring=24.0 * (1 - ramp(t, seated, seated + 0.19)), bubble=0.55 * ramp(t, seated + 0.02, seated + 0.24))
    elif label == "H2-bubble":
        grown = ramp(t, w(9, "bubble") - 0.10, w(9, "fakes") + 0.02)
        bad = ramp(t, w(9, "fakes") - 0.08, w(9, "fakes") + 0.14)
        on()
        st.update(bubble=0.55 + 0.45 * grown, inside=1 - 0.78 * bad, back=1 - 0.80 * bad, home=1 - 0.80 * bad, spot=0.8 * (1 - 0.8 * bad), fault=bad * (0.9 + 0.1 * math.sin(5.2 * t)), stray=0.10 * grown + 0.90 * bad, level=level_at(label, t), line=chart_line(label, t))
    return st


ARC_FROM, ARC_TO = lambda: word_at(4, "pushing") + 0.08, lambda: word_at(4, "62") + 0.06


def arc_at(t) -> float:
    """The critical angle as it is drawn on the wet side: from glass against air to glass against water, one even swing over the two shots."""
    a, b_ = ARC_FROM(), ARC_TO()
    return G.DRY + (G.WET - G.DRY) * max(0.0, min(1.0, (t - a) / (b_ - a)))


@functools.lru_cache(maxsize=None)
def past_45() -> float:
    """The moment the swing passes 45 degrees."""
    return ARC_FROM() + (ARC_TO() - ARC_FROM()) * (G.AT_45 - G.DRY) / (G.WET - G.DRY)


def beads_at(t) -> float:
    """How many of the counter's ten beads are lit: nine for the sun, one after the other, and then the lamp's."""
    first = word_at(6, "nine") - 0.10
    nine = max(0.0, min(9.0, (t - first) / BEAD_S))
    return nine if nine < 9.0 else 9.0 + ramp(t, word_at(6, "hitting") + 0.02, word_at(6, "hitting") + 0.14)


BEAD_S = 0.15


def opens() -> float:
    """When the dive has reached the sensor's black housing, and the picture goes on inside it."""
    return word_at(1, "mirror") - 0.12


def beside(f, g, segs=None) -> tuple:
    """(frame, shot's index, stage) that motion blur reads for g = f - 1 or f + 1: this shot's own motion run on past its cut (and past the dive's hidden
    one), and the film's last frame beside its first (they are one motion: loop_seam)."""
    segs = segs or segments()
    n = frame_count()
    if not 0 <= g < n:
        return g % n, None, None
    s = next(s for s in reversed(segs) if s["t0"] <= f / FPS + 1e-9)
    return g, s["index"], stage_of(s["label"], f / FPS)


def stage_of(label, t) -> str:
    return "open" if label == DIVE_SHOT and t >= opens() - 1e-9 else ""


# the dive: (share of its time, aim in the car's metres, az, el, width in metres): from the wet windscreen to the black pad that sits on it, high up in the
# middle, and into the nearer of the pad's two dark windows, which fills the picture when the cut comes
WINDOW = (-0.0098, -0.3077, 1.2533)  # its middle (rain_sensor_car.sensor_pad)
DIVE = ((0.0, (0.0, -0.42, 1.10), -31.0, 9.0, 1.85), (0.35, (0.0, -0.36, 1.19), -24.0, 15.0, 0.74), (0.60, (0.0, -0.313, 1.2485), -16.0, 25.0, 0.160), (0.86, (-0.0050, -0.3080, 1.2528), -10.0, 33.0, 0.048), (1.0, WINDOW, -7.0, 38.0, 0.0125))
FLAG_IN = (0.10, 0.50)  # the shares of the dive in which the flag comes over the glass
IRIS = (0.85, -1.5)  # stops: open for the dark behind the glass, and nearly shut where the cut lands among the bench's lamps (black meets black), open again as the housing slides away


def _along(keys, x):
    """A smooth way through keys (x, numbers ...): one move, no stop at a key."""
    xs = [k[0] for k in keys]
    row = np.array([k[1] for k in keys], float)
    m = np.gradient(row, xs, axis=0)
    m[0], m[-1] = 0.35 * m[0], 0.55 * m[-1]
    i = min(len(xs) - 2, max(0, int(np.searchsorted(xs, x, "right")) - 1))
    h = xs[i + 1] - xs[i]
    u = (x - xs[i]) / h
    return (2 * u**3 - 3 * u**2 + 1) * row[i] + (u**3 - 2 * u**2 + u) * h * m[i] + (-2 * u**3 + 3 * u**2) * row[i + 1] + (u**3 - u**2) * h * m[i + 1]


def dive(tau, long) -> dict:
    """The second shot's camera in the street, tau seconds in: its width falls by equal shares in equal times."""
    v = _along([(k[0], (*k[1], k[2], k[3], math.log(k[4]))) for k in DIVE], max(0.0, min(1.0, tau / long)))
    return look("street", tuple(v[:3]), v[3], v[4], math.exp(v[5]), 0.03, 0.0, 2.5)


OPENING_OUT = ((0.0, ((0.0, -29.7, -16.9), -7.0, 7.0, 8.0)), (0.42, ((0.0, -6.0, -17.0), -12.0, 11.0, 40.0)), (1.0, ((0.0, 0.0, -14.5), -15.0, 12.5, 62.0)))


def out_again(tau, long) -> dict:
    """And inside: from the black of the housing's front back to where the whole cut can be seen."""
    v = _along([(x, (*a, az, el, math.log(w))) for x, (a, az, el, w) in OPENING_OUT], max(0.0, min(1.0, tau / long)))
    return look("bench", tuple(v[:3]), v[3], v[4], math.exp(v[5]), 0.06)


def frame_state(f, segs=None, shot_index=None, stage=None):
    """The film at frame f; shot_index and stage hold a shot on past its own cut (its state is a closed form of time)."""
    segs = segs or segments()
    t = f / FPS
    seg = segs[shot_index] if shot_index is not None else next(s for s in reversed(segs) if s["t0"] <= t + 1e-9)
    sh, label = seg["shot"], seg["label"]
    t0, t1 = seg["t0"], min(seg["t1"], film_seconds())
    u = (t - t0) / (t1 - t0)
    stage = stage_of(label, t) if stage is None else stage
    st = _set_state(label, stage, t, t0, t1, f)
    if label == HOOK:
        cam = wide(ease(0.5 * max(0.0, (f - 1) / (t1 * FPS - 1))) * 2.0 if f > 1 else 0.0)
    elif label == DRY:
        cam = wide(0.4 + 0.6 * u)
    elif label == LOOP:
        cam = wide(ease(max(0.0, (frame_count() - 1 - f) / (frame_count() - 1 - t0 * FPS))))
    elif label == DIVE_SHOT:
        cam = out_again(t - opens(), t1 - opens()) if stage else dive(t - t0, opens() - t0)
    else:
        cam = dict(sh["cam"])
        cam["lens"] = round(cam["lens"] * (1 + sh["push"] * u), 5)
    key = f"{label}/{stage}" if stage else label
    about = "sensor pad" if label == DIVE_SHOT and not stage else sh["subject"] or sh["part"]["name"]
    st.update(frame=f, clock=f, segment=label, t=t, film_t=t, u=u, cam=cam, part=sh["part"], subject=(about,), list=key, parts=MANIFEST[key], card=None, card_age=0.0, fx={"flash": 0.0, "trans": None, "draw": []})
    for k, c in enumerate(cards()):
        if c["t0"] - 1e-9 <= t < c["t1"] - 1e-9 and shot_index is None:
            st.update(card=c["text"], card_age=t - c["t0"], card_sub=c["sub"])
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    return dict(down=C.stroke(st["wipe"]) < 0.5 - 1e-9, opened=st["sweep"] > 0.9 and st["set"] == "bench", crossed=st["slash"] > 0.5, lit=st["rise"] > 0.5 and st["reach"] > 0.02, entered=st["inside"] > 0.5 and st["reach"] > TO_GLASS, landed=st["reach"] >= TO_FACE - 1e-6, measured=st["angle"] > 0.9,
                mirrored=st["reach"] > TO_FACE + 0.02, received=st["level"] > 0.5, wet=st["drop1"] > 0.5, bent=st["leak_reach"] > 0.55, swinging=st["arc"] > G.DRY + 1.0, widened=st["arc"] > G.AT_45, freed=st["ray45"] < 0.5, locked=st["arc"] > G.WET - 0.02, lost=st["drop1"] > 0.5 and st["back"] < 0.50, less=0.0 < st["level"] < 0.33, least=0.0 < st["level"] < 0.18,
                fast=st["rate"] > 1.5, sunny=st["sun_reach"] > 0.5, nine=st["beads"] >= 9.0 - 1e-6, ten=st["beads"] > 9.5, pulsing=max(st["packets"]) > -0.5 or bool(st["windows"]), own=st["window"] > 0.5 and st["wash_lit"] < 0.3, gapped=not st["pad"] and st["shift"] < G.PAD_T - 0.7, padded=st["pad_y"] > -0.5, pressed_on=abs(st["shift"]) < 0.05, driven_out=st["pressed"] > 0.9,
                glazed=abs(st["glass_y"]) < 0.05, seated=abs(st["shift"]) < 0.05 and st["pad"], trapped=st["bubble"] > 0.4, faked=st["bubble"] > 0.5 and st["back"] < 0.5)


# ---------------------------------------------------------------- gates

PARTS = ["total internal reflection", "optical rain sensor"]
PAYOFF = ["total internal reflection", "optical rain sensor"]
HIDDEN = ("total internal reflection", "internal reflection", "optical", "rain sensor")  # said, written and shown in the last line but one, and not before
SPOILERS = ("optical", "rain sensor", "total internal reflection", "photodiode", "infrared", "45", "prism", "gel", "bubble", "diode", "sensor")  # none of them in the first line
NAMED_IN = 8  # the line that gives the names
SECONDS, FRAMES, WORDS = (42.0, 48.0), (1008, 1152), (125, 145)
TWIST = (4.0, 6.0)  # where the second line has to start
NEW_INFO = (4.0, 10.0, 0.75)  # seconds; the least share of them that has to bring something new
SHOT_COUNT, SHOT_S = (22, 28), (0.90, 3.00)
CLOSE_MIN = 0.85
REVEAL = "G1-tir"  # the shot in which the payoff's name is said
REVEALED = (0.75, 0.95)
LAST_BEAT_S, DRY_TO_END_S = 3.6, 4.0  # from "fakes" to the last word; from "dry" to the film's end
LOOP_WORDS = "on a rainy day"
TEN = ("45\u00b0", "DRY GLASS = MIRROR", "41.3\u00b0 \u2192 61.6\u00b0", "\u224890% SUNLIGHT", "PULSED IR", "GEL PAD", "TOTAL INTERNAL REFLECTION", "OPTICAL RAIN SENSOR", "BUBBLE = FAKE RAIN", "DRY-DAY WIPERS")


def new_information() -> float:
    """The share of film seconds 4 to 10 in which the first twist and the line after it are being said (from the recording's own words)."""
    lo, hi, _ = NEW_INFO
    said = [(words(i)[0]["start"], words(i)[-1]["end"]) for i in (2, 3)]
    return sum(max(0.0, min(hi, e) - max(lo, a)) for a, e in said) / (hi - lo)


def _low(text) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def pace(segs=None):
    """The script, the names, the lengths and the cuts."""
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [x["narration_en"] for x in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds) + script["problems"]
    if not SECONDS[0] <= film_seconds() <= SECONDS[1] or not FRAMES[0] <= frame_count() <= FRAMES[1]:
        problems.append(f"{film_seconds():.2f} s and {frame_count()} frames, outside the brief's {SECONDS[0]:g}-{SECONDS[1]:g} s")
    if not measured():
        problems.append("the cuts still run on the plan's estimate, not on the recording")
    if not TWIST[0] <= starts[1] <= TWIST[1]:
        problems.append(f"the first twist starts at {starts[1]:.2f} s, outside {TWIST[0]:g}-{TWIST[1]:g} s")
    fresh = new_information()
    if fresh < NEW_INFO[2]:
        problems.append(f"new information fills {fresh:.0%} of seconds {NEW_INFO[0]:g}-{NEW_INFO[1]:g} (at least {NEW_INFO[2]:.0%})")
    problems += [f"line {i} gives {w!r} away" for i, line in enumerate(lines[: NAMED_IN - 1], 1) for w in HIDDEN if w in _low(line)]
    problems += [f"line 1 says {w!r}" for w in SPOILERS if w in _low(lines[0])]
    problems += [f"the card {c['text']!r} gives a name away at {c['t0']:.1f} s" for c in cards() if c["t0"] < starts[NAMED_IN - 1] - 0.07 and any(w in _low(c["text"] + " " + c["sub"]) for w in HIDDEN)]
    said_at = {"total internal reflection": word_at(NAMED_IN, "total") / seconds, "optical rain sensor": word_at(NAMED_IN, "optical") / seconds}
    problems += [f"{w} is named at {v:.1%}" for w, v in said_at.items() if not REVEALED[0] <= v <= REVEALED[1]]
    n = sum(1 for line in lines for w in line.split() if re.search(r"\w", w))
    if not WORDS[0] <= n <= WORDS[1]:
        problems.append(f"{n} words, outside {WORDS[0]}-{WORDS[1]}")
    wpm, cuts = 60 * n / seconds, 60 * len(segs) / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    if not SHOT_COUNT[0] <= len(segs) <= SHOT_COUNT[1]:
        problems.append(f"{len(segs)} shots")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if not SHOT_S[0] <= round(s["t1"] - s["t0"], 3) <= SHOT_S[1]]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < CLOSE_MIN:
        problems.append(f"close-ups fill {close:.1%} of the film (at least {CLOSE_MIN:.0%})")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, shots=len(segs), longest_shot=round(max(s["t1"] - s["t0"] for s in segs), 2), cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1), twist_at=round(starts[1], 3), first_twist_word=round(words(2)[0]["start"], 3),
                new_information=round(fresh, 3), named_at={k: round(v, 3) for k, v in said_at.items()}, seconds=seconds, frames=frame_count(), closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def last_beat():
    """The side effect is told at the very end, quickly, and its last words are the first line's first."""
    lines = [x["narration_en"] for x in _audio()["beats"]]
    beat, dry = last_word_s() - word_at(9, "fakes"), total_seconds() - word_at(9, "dry")
    problems = []
    if beat > LAST_BEAT_S:
        problems.append(f"the side effect takes {beat:.2f} s (at most {LAST_BEAT_S:g})")
    if dry > DRY_TO_END_S:
        problems.append(f"the dry day is said {dry:.2f} s before the end (at most {DRY_TO_END_S:g})")
    if not _low(lines[0]).startswith(LOOP_WORDS) or not _low(lines[-1]).endswith(LOOP_WORDS) or not lines[-1].rstrip().endswith("\u2026"):
        problems.append("the last line does not run into the first")
    return dict(status="FAIL" if problems else "PASS", problems=problems, side_effect_s=round(beat, 3), dry_to_end_s=round(dry, 3))


def card_rules():
    """Ten cards and one flash of the first again: none overlaps another, each can be read, none on the loop's shot, none with words the brief does not give."""
    cs, problems = cards(), []
    if tuple(c["text"] for c in cs if c["t0"] != at((4, "45"))) != TEN or sum(c["text"] == TEN[0] for c in cs) != 2 or len(cs) != 11:
        problems.append("not the ten cards and the one flash")
    problems += [f"{c['text']!r} stands {c['t1'] - c['t0']:.2f} s" for c in cs if c["t1"] - c["t0"] < 1.1]
    problems += [f"{p['text']!r} runs into {q['text']!r}" for p, q in zip(cs, cs[1:]) if p["t1"] > q["t0"] + 1e-9]
    if any(c["t1"] > at((9, "just")) + 1e-9 for c in cs):
        problems.append("a card on the loop's shot")
    return dict(status="FAIL" if problems else "PASS", problems=problems, cards=[(c["text"], round(c["t0"], 2), round(c["t1"], 2)) for c in cs])


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1) if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drawn(r) -> dict:
    """The state a frame's record was drawn from: the timeline's at that frame, under the record's own camera and numbers."""
    return {**frame_state(r["frame"]), **{k: r[k] for k in ("cam", *ACTS) if k in r}}


ACTION = {}  # shot: (what it shows, the test on its frames' numbers), filled below


def _shows(label, what):
    def put(fn):
        ACTION[label] = (what, fn)
        return fn
    return put


def _flips(*names):
    return lambda a: all(not a[0]["events"][n] and a[-1]["events"][n] for n in names)


def _holds(**said):
    return lambda a: all(r["events"][n] == v for r in a for n, v in said.items())


def _both(*tests):
    return lambda a: all(t(a) for t in tests)


def _step(a, k):
    return np.diff([r[k] for r in a])


def _wipes(a):
    """The wipers go on by themselves, a cycle every 43rd of the film."""
    d = np.mod(_step(a, "wipe"), 1.0)
    return np.abs(d - WIPES / frame_count()).max() < 1e-9


_shows(HOOK, "the real car in the rain, its wipers sweeping, the card from frame 0")(lambda a: a[0]["set"] == "street" and a[0]["wet_day"] and a[0]["card"] == TEN[0] and set(a[0]["parts"]) == set(WET_STREET) and _wipes(a))
_shows(DIVE_SHOT, "a dive from the wet windscreen into the black sensor behind it, and its cut opening")(lambda a: a[0]["set"] == "street" and a[-1]["set"] == "bench" and a[-1]["events"]["opened"] and max(r["sweep"] for r in a if r["set"] == "bench") == 1.0)
_shows("B1-notcamera", "the camera on the sign struck out, then the lamp coming on")(_both(_flips("crossed", "lit")))
_shows("B2-beam45", "the light going into the glass and its 45 degrees drawn")(_both(_flips("entered", "landed", "measured")))
_shows("B3-at45", "the light standing on the glass's outer face, its 45 degrees drawn")(_both(_flips("measured"), _holds(landed=True)))
_shows("B4-mirror", "the light turned back by the dry face")(_both(_flips("mirrored"), _holds(wet=False)))
_shows("B5-photodiode", "the light landing on the detector and the line going up")(_both(_flips("received"), lambda a: _step(a, "reach").min() >= 0))
_shows("C1-drop", "a drop settling where the light lands")(_both(_flips("wet"), lambda a: a[-1]["leak"] > 0.5 and a[-1]["back"] < 0.65))
_shows("C2-bends", "the light bending out through the drop")(_both(_flips("bent"), lambda a: a[-1]["turn"] > 0.99))
_shows("C3-angle", "the critical angle swinging open past the 45 degree ray")(_both(_flips("widened", "freed"), lambda a: _step(a, "arc").min() >= 0))
_shows("C4-41to62", "the angle swinging on to 61.6 degrees and staying there")(_both(_flips("locked"), _holds(freed=True)))
_shows("C5-45fail", "the light leaving through the drop, the way back going dim")(_both(_flips("lost"), lambda a: a[-1]["leak"] > a[0]["leak"] and _step(a, "back").max() <= 1e-9))
_shows("D1-less", "the line falling step by step, a step for every drop")(_both(_flips("less", "least"), lambda a: max(_step(a, k).max() for k in ("level", "back", "home")) <= 1e-9 and a[-1]["drop2"] == a[-1]["drop3"] == 1.0))
_shows(QUICK, "the real wipers going over to twice their speed")(_both(_flips("fast"), lambda a: a[0]["set"] == "street" and a[0]["wet_day"] and np.mod(np.diff([r["wipe"] for r in a]), 1.0).sum() > 2.2))
_shows("E1-sunlight", "the sun's light pouring in and nine beads of ten lit")(_both(_flips("sunny", "nine", "ten")))
_shows("E2-photons", "the sun's light over the detector, the lamp's hardly to be seen in it")(lambda a: all(r["sun"] > 2 * r["home"] for r in a) and _step(a, "sun_phase").min() > 0)
_shows("E3-pulse", "the lamp going over to short pulses, each a small peak on the sun's level")(_both(_flips("pulsing"), lambda a: a[-1]["home"] < 0.2))
_shows("E4-cancel", "the chip's windows lighting up and the sun's level gone from the line")(_both(_flips("own"), lambda a: a[-1]["wash_lit"] < 0.2))
_shows("F1-air", "the sensor coming off the glass by a hair and the light lost in the gap: none of it in the glass on any frame")(_both(_flips("gapped"), lambda a: all(r["rise"] == 1.0 and r["inside"] == r["back"] == r["home"] == r["spot"] == 0.0 and min(r["fault"], r["stray"]) > 0.7 for r in a)))
_shows("F2-pad", "the gel going into the gap, pressed on by the springs, the bubbles driven out and the light back with the last of them")(_both(_flips("padded", "pressed_on", "driven_out"), lambda a: a[-1]["spring"] == 0.0 and a[-1]["back"] > 0.99 and all(max(r["inside"], r["back"], r["home"], r["spot"]) < 0.02 for r in a if r["pressed"] < 0.79)))
_shows("G1-tir", "the whole way of the light in the dry glass")(lambda a: all(r["reach"] == 1.0 and r["back"] == 1.0 and r["drop1"] == 0.0 for r in a) and a[-1]["glint"] > a[0]["glint"])
_shows("G2-sensor", "the whole sensor")(lambda a: all({"Case", "Pad", "Board", "Lamp", "Detector", "Spring left"} <= r["parts"] for r in a))
_shows("H1-swap", "a new pane coming forward in its jaws and standing still, then the sensor pressed on to it, and one bubble staying in the gel")(_both(_flips("glazed", "seated", "trapped"), lambda a: a[0]["glass_y"] > 10.0 and _step(a, "glass_y").max() <= 1e-9 and _step(a, "shift").min() >= -1e-9 and all(r["shift"] == a[0]["shift"] for r in a if r["glass_y"] > 0) and all(r["bubble"] == 0.0 for r in a if r["shift"] < -0.05)))
_shows("H2-bubble", "the light scattered by the bubble and the line falling as under a drop")(_both(_flips("faked", "less")))
_shows(DRY, "the same car in the sun, its wipers sweeping a dry windscreen")(lambda a: not a[0]["wet_day"] and not set(C.RAIN) & a[0]["parts"] and _wipes(a) and a[0]["card"] == TEN[-1])
_shows(LOOP, "the first picture again: rain, wipers, no card")(lambda a: a[0]["wet_day"] and a[0]["parts"] == MANIFEST[HOOK] and _wipes(a) and not any(r["card"] for r in a))


@functools.lru_cache(maxsize=1)
def every_frame() -> tuple:
    segs = segments()
    return tuple(frame_state(f, segs) for f in range(frame_count()))


RUNS_ON = {  # what one shot ends with is what the next begins with: the same light under the same drop, the same bubble
    ("C1-drop", "C2-bends"): ("drop1", "back", "home", "leak", "leak_reach"), ("C5-45fail", "D1-less"): ("drop1", "back", "home", "leak", "leak_reach", "spot"), ("H1-swap", "H2-bubble"): ("glass_y", "shift", "spring", "bubble"),
}


def visible_action(rows=None):
    """What is said is what happens in its shot, read from the frames' own numbers, and what goes on over a cut does not jump there."""
    rows = rows or every_frame()
    by = {}
    for r in rows:
        by.setdefault(r["segment"], []).append(r)
    problems = [f"{label} does not show {what}" for label, (what, ok) in ACTION.items() if not by.get(label) or not ok(by[label])]
    problems += [f"{s['label']} has no rule" for s in SHOTS if s["label"] not in ACTION]
    problems += [f"{b} begins with {k} {by[b][0][k]:.3f}, {a} ends with {by[a][-1][k]:.3f}" for (a, b), keys in RUNS_ON.items() if by.get(a) and by.get(b) for k in keys if abs(by[a][-1][k] - by[b][0][k]) > 1e-6]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def no_still_second(rows=None):
    """In no second of the film does the picture stand: something other than the lens moves between every two frames, or the lens does."""
    rows = rows or every_frame()
    quiet, worst, where = 0, 0, 0
    for p, q in zip(rows, rows[1:]):
        moves = p["segment"] != q["segment"] or p["cam"] != q["cam"] or any(p[k] != q[k] for k in ("wipe", "rain")) and q["set"] == "street" or any(p[k] != q[k] for k in (*ACTS, "line", "packets"))
        quiet = 0 if moves else quiet + 1
        if quiet > worst:
            worst, where = quiet, q["frame"]
    problems = [f"nothing moves for {worst} frames up to {where}"] if worst > 2 else []
    return dict(status="FAIL" if problems else "PASS", problems=problems, still_frames=worst)


def no_strobe(rows=None):
    """Nothing that repeats goes on by more than a quarter of its own spacing between two frames of a shot: the wipers' cycle, the arrowheads in the light, the
    lamp's pulses on their way and on the chart; the angle swings by less than 0.8 degrees a frame, and the lamp flashes at most 3 times a second."""
    rows = rows or every_frame()
    share = {"wipers": 0.0, "arrowheads": 0.0, "pulses": 1.0 / PULSE_FRAMES, "chart": (1.0 / FPS / SPAN) / (PULSE_FRAMES / FPS / SPAN)}
    swing = 0.0
    for p, q in zip(rows, rows[1:]):
        if p["segment"] != q["segment"] or p["set"] != q["set"]:
            continue
        share["wipers"] = max(share["wipers"], (q["wipe"] - p["wipe"]) % 1.0)
        share["arrowheads"] = max(share["arrowheads"], (q["flow"] - p["flow"]) % 1.0)
        swing = max(swing, abs(q["arc"] - p["arc"]))
    problems = [f"the {k} go on by {v:.2f} of their spacing in a frame" for k, v in share.items() if v > sim.STEP_SHARE + 1e-9]
    if swing > 0.8:
        problems.append(f"the angle swings {swing:.2f} degrees in a frame")
    if FPS / PULSE_FRAMES > 3.0 + 1e-9:
        problems.append("the lamp flashes more than three times a second")
    return dict(status="FAIL" if problems else "PASS", problems=problems, share={k: round(v, 3) for k, v in share.items()}, swing_deg=round(swing, 3))


def manifest_check(rows=None) -> dict:
    """Every shot has its list, no shot shows anything else, nothing is listed that cannot be placed, and what a shot is about is on its list."""
    labels = {s["label"] for s in SHOTS}
    problems = [f"no list for {n}" for n in labels if not MANIFEST.get(n)] + [f"a list for a shot that is not there: {k}" for k in MANIFEST if k.split("/")[0] not in labels]
    known = set(MK.parts()) | set(C.parts())
    problems += [f"{k} lists {n!r}, which is no part" for k, v in MANIFEST.items() for n in v if n not in known]
    for s in segments():
        fs = _frames(s)
        cut = math.ceil(opens() * FPS - 1e-9)
        for f in {fs[0], fs[len(fs) // 2], fs[-1]} | ({cut - 1, cut} if s["label"] == DIVE_SHOT else set()):
            st = frame_state(f)
            placed = set(sim.pose(st))
            if placed != MANIFEST[st["list"]]:
                problems.append(f"{st['list']} frame {f}: {sorted(placed ^ MANIFEST[st['list']])[:4]} not as listed")
            if not sim.group(st, st["subject"][0]):
                problems.append(f"{st['list']} is about the {st['subject'][0]} and lists none of it")
    return dict(status="FAIL" if problems else "PASS", problems=problems, parts={k: len(v) for k, v in MANIFEST.items()})


def drift_time(frame, segment):
    return (frame - frame_count() if segment in (DRY, LOOP) else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same camera, street and light, the wipers and the rain one step back on their own clocks, and no card."""
    a, b_, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if a["cam"]["loc"] != b_["cam"]["loc"] or a["cam"]["target"] != b_["cam"]["target"] or abs(a["cam"]["lens"] / b_["cam"]["lens"] - 1) > 0.002:
        problems.append("the camera jumps")
    if a["parts"] != b_["parts"] or a["set"] != b_["set"] or a["wet_day"] != b_["wet_day"] or a["card"] or b_["card"] != TEN[0]:
        problems.append("the opening's scene is not the last one")
    steps = {}
    for k, whole in (("wipe", 1.0), ("rain", float(BEATS))):
        p, q = (b_[k] - a[k]) % whole, (c[k] - b_[k]) % whole
        steps[k] = (round(p, 5), round(q, 5))
        if abs(p - q) > 1e-6:
            problems.append(f"the {k} clock jumps at the seam: {p:.4f} beside {q:.4f} a frame")
    if b_["wipe"] != MID_SWEEP:
        problems.append("the wipers are not half way up at frame 0")
    return dict(status="FAIL" if problems else "PASS", problems=problems, steps=steps, wiper_cycles=WIPES, wiper_cycle_s=round(film_seconds() / WIPES, 4), rain_beats=BEATS)


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .rain_sensor_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]} for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def real_car_first():
    """Frame 0 is the whole real car in its wet street, its wipers on their way and nothing else in the picture; the cutaway comes with the second shot, out
    of the sensor's black housing. The dry day and the last shot are the same picture."""
    p, q = SHOTS[0], SHOTS[1]
    st, problems = frame_state(0), []
    if p["label"] != HOOK or p["subject"] != "car" or p["close"] or st["set"] != "street" or set(st["parts"]) - set(C.parts()) or not st["wet_day"]:
        problems.append("the first shot is not the real car by itself, wide, in the rain")
    if not 0.15 < C.stroke(st["wipe"]) < 0.85:
        problems.append("the wipers are not in mid-sweep at frame 0")
    if q["label"] != DIVE_SHOT or not q["close"] or not {"Near case", "Lamp", "Detector", "Lenses", "Board", "Pad", "Glass"} <= MANIFEST[f"{DIVE_SHOT}/open"]:
        problems.append("the second shot does not go into the sensor's cutaway")
    for n in (DRY, LOOP):
        if set(MANIFEST[n]) - set(C.parts()):
            problems.append(f"{n} has something in it that is no part of the street")
    if MANIFEST[DRY] != MANIFEST[HOOK] - set(C.RAIN):
        problems.append("the dry day is not the same street without the rain")
    return dict(status="FAIL" if problems else "PASS", problems=problems, stroke_at_0=round(C.stroke(st["wipe"]), 3))


def _frames(s):
    return [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]


def part_closeup():
    from benchmarks import hook_gate

    from .rain_sensor_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = _frames(s)
            fs = sorted({fs[0], fs[len(fs) // 2], fs[-1]} | set(fs[len(fs) // 2:][::6]))
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs]})
    return hook_gate.part_closeup(shots)


CARD_BOX = (0.06, 0.94, 1 - 422 / 1920, 1 - 77 / 1920)  # where a card may stand: x0, x1, y0, y1 of the picture, y up


def caption_clear():
    """The subject of every shot stands above the captions (at least 60 % of its height is over the band's top), and no card covers more than a tenth of a close-up's part."""
    from .rain_sensor_say_show import box01

    top, problems, out = 1 - 1160 / 1920, [], {}
    for s in segments():
        fs = _frames(s)
        st = frame_state(fs[int(0.72 * len(fs))])
        name = st["subject"][0]
        k = box01(st, name)
        lo, hi = max(0.0, k[2]), min(1.0, k[3])
        share = 1.0 if lo >= top else max(0.0, (hi - top) / max(hi - lo, 1e-6))
        out[s["label"]] = round(share, 2)
        if share < 0.60:
            problems.append(f"{s['label']}: only {share:.0%} of the {name} is above the captions")
        if st["card"] and s["shot"]["close"]:
            w = max(0.0, min(k[1], CARD_BOX[1], 1.0) - max(k[0], CARD_BOX[0], 0.0)) * max(0.0, min(hi, CARD_BOX[3]) - max(lo, CARD_BOX[2]))
            area = max(1e-9, (min(1.0, k[1]) - max(0.0, k[0])) * (hi - lo))
            if w / area > 0.10:
                problems.append(f"{s['label']}: its card stands over {w / area:.0%} of the {name}")
    return dict(status="FAIL" if problems else "PASS", problems=problems, above=out)


def first_second():
    from benchmarks import hook_gate

    return hook_gate.first_second(cards(), first_word_s())


# the moment a shot is looked at: a word, which of them, and seconds after its start (every other shot: 62 % of the way through)
MOMENTS = {DIVE_SHOT: ("mirror", 1, 0.40), "B1-notcamera": ("fires", 1, 0.25), "B2-beam45": ("into", 1, 0.16), "B3-at45": ("45", 1, 0.60), "B4-mirror": ("mirrors", 1, 0.34), "B5-photodiode": ("photodiode", 1, 0.40), "C1-drop": ("breaks", 1, 0.30), "C2-bends": ("light", 1, 0.34), "C3-angle": ("trapping", 1, 0.40), "C4-41to62": ("62", 1, 0.20),
           "C5-45fail": ("no", 1, 0.40), "D1-less": ("more", 1, 0.02), "D2-faster": ("wipers", 1, 0.10), "E1-sunlight": ("hitting", 1, 0.16), "E2-photons": ("sunlight", 2, 0.20), "E3-pulse": ("chip", 1, 0.20), "E4-cancel": ("pulse", 1, 0.10), "F1-air": ("last", 1, 0.20), "F2-pad": ("every", 1, 0.0), "G1-tir": ("reflection", 1, 0.20),
           "G2-sensor": ("sensor", 1, 0.10), "H1-swap": ("windshield", 1, 0.48), "H2-bubble": ("fakes", 1, 0.26), DRY: ("dry", 1, 0.10)}


def still_frames():
    """(frame, label): frame 0's picture, frame 1's, the moment of every other shot, the dive's street half as well, the last frame."""
    out = [(1, HOOK), (math.ceil((segments()[1]["t0"] + 0.42 * (opens() - segments()[1]["t0"])) * FPS), DIVE_SHOT)]
    for s in segments():
        fs, m = _frames(s), MOMENTS.get(s["label"])
        f = round((word_at(s["lines"][0], m[0], m[1]) + m[2]) * FPS) if m else fs[int(0.62 * len(fs))]
        f = 0 if s["label"] == HOOK else frame_count() - 1 if s["label"] == LOOP else f
        out.append((min(max(f, fs[0]), fs[-1]), s["label"]))
    return sorted(out)


GATES = (pace, last_beat, card_rules, real_car_first, opening_hook, first_second, part_closeup, caption_clear, scene_alignment, visible_action, manifest_check, no_still_second, no_strobe, loop_seam)


def validate():
    return {fn.__name__: fn() for fn in GATES}


if __name__ == "__main__":
    from . import rain_sensor_say_show

    checks = validate()
    said = rain_sensor_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(rain_sensor_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2, ensure_ascii=False))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
