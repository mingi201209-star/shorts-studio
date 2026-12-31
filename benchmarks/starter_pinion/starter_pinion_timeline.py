"""EP.83. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then.

One film clock, closed forms only. What a shot shows is its own list, MANIFEST: frame_state hands it over as st["parts"], the pose places
exactly those names (starter_pinion_sim.pose) and the renderer draws exactly those (render_starter_pinion_film.pose_only)."""

from __future__ import annotations

import functools
import json
import math
import re
from pathlib import Path

import numpy as np

from . import starter_pinion_car as C
from . import starter_pinion_geom as G
from . import starter_pinion_sim as sim
from .build_audio import TWIST, spoken_text

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep83-audio"
HOOK, WIDE, LOOP = "A1-hook", "J4-how", "J7-loop"
TRANS_FRAMES = 3
GAP_S, LEAD_S, TAIL_S = 0.22, 0.06, 1.20  # build_audio's own
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.39  # Andrew, fitted to EP.73's nine recorded lines: seconds a letter, a tightened pause, the rest between lines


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
            c += d + (STOP_S if w[-1] in ".,!?…" and i + 1 < len(ws) else 0.0)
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
    from benchmarks.starter_pinion.build_audio import onset_words, tighten_words

    s = line_starts()[line - 1]
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    onsets = _audio().get("first_word_onsets")
    tw = onset_words(tw, onsets[line - 1] if onsets else None)
    return _split(tw, s, tw[0]["start"] - LEAD_S)


def first_word_s() -> float:
    return words(1)[0]["start"]


def _norm(t: str) -> str:
    return t.split()[0].lower().replace("’", "'").replace("‘", "'").strip(".,!?:;'\"“”…")


@functools.lru_cache(maxsize=None)
def _hit(line, word, k, key):
    """The k-th time a line says a word: the whole word, or a piece of one as say_show counts them ("out" in "out-gears", "4" in "0.4")."""
    hits = [w[key] for w in words(line) if _norm(w["text"]) == word] or [w[key] for w in words(line) if word in re.findall(r"[\w']+", _norm(w["text"]))]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def word_at(line: int, word: str, k: int = 1) -> float:
    return _hit(line, word, k, "start")


def word_end(line: int, word: str, k: int = 1) -> float:
    return _hit(line, word, k, "end")


def at(st) -> float:
    if isinstance(st, float):
        return st
    if st[1:2] == ("end",):  # (just after a word is over: (line, "end", word))
        return word_end(st[0], st[2]) + 0.04
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    return word_at(*st[:3]) + (st[3] if len(st) > 3 else -0.04)  # (line, word, occurrence, seconds from the word)


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def film_seconds() -> float:
    return frame_count() / FPS


def cards() -> list[dict]:
    return [{"text": txt, "sub": SUBLINES.get(txt, ""), "t0": at(a), "t1": min(at(e), film_seconds())} for txt, a, e in CARDS]


@functools.lru_cache(maxsize=None)
def segments() -> tuple:
    tt = [at(s["cue"]) for s in SHOTS] + [total_seconds()]
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"), "shot": s, "index": i, "reveal": s["label"] == REVEAL} for i, s in enumerate(SHOTS))


ease = _ease = sim.ease

# ---------------------------------------------------------------- cameras


def look(station, aim, az, el, width, lift=0.0, roll=0.0, away=2.6):
    """A camera on a set's point (part millimetres; in the yard metres of the car's own frame): az degrees round from straight in front of
    the cut (positive: toward the gears' side), el degrees up, its picture `width` across at the aim, standing `away` widths off; the aim
    sits lift of the picture's height above its middle (the captions take the lower third)."""
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    k, p = (1.0, np.array(C.AT) + aim) if station == "yard" else (sim.unit_of(station), sim.world(station, aim))
    at_ = p - up / np.linalg.norm(up) * lift * width * k * 16 / 9
    loc = at_ + away * width * k * d
    return dict(loc=tuple(round(float(v), 6) for v in loc), target=tuple(round(float(v), 6) for v in at_), lens=round(36 * away, 4), fstop=0.0, roll=roll)


def shot(label, cue, cam, card="", part=None, push=0.05, close=None, card_at=None, card_to=None, subject=None, lines=None, roll=0.0):
    return dict(label=label, cue=cue, lines=lines or [1 if cue == 0.0 else cue[0]], cam=dict(cam, roll=roll), card=card, card_at=card_at or cue, card_to=card_to, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=None, circle=None, push=push, close=bool(part) if close is None else close)


CAR_AIM, CAR_AZ, CAR_EL, CAR_W, CAR_LIFT, CAR_ROLL = (0.0, -0.10, 0.62), -33.0, 5.0, 3.72, -0.02, 0.0  # (the car stands level: three degrees had been declared here, and the lens never leaned)
CAR_AWAY = 2.3
PUSH = 0.03  # the opening's slow push


def wide(share):
    """The opening's camera, `share` of its 3 percent push in; it stands still at 0 (round the loop's seam)."""
    cam = look("yard", CAR_AIM, CAR_AZ, CAR_EL, CAR_W, CAR_LIFT, CAR_ROLL, CAR_AWAY)
    cam["lens"] = round(cam["lens"] * (1 + PUSH * share), 5)
    return cam


OPEN = wide(0.0)
SHOTS = [
    shot(HOOK, 0.0, OPEN, "30,000+ RPM", push=0.0, subject="car", card_to=(2,), roll=CAR_ROLL, close=False),
    shot("A2-dive", (1, "spins"), OPEN, push=0.0, subject="starter", close=True),
    shot("B1-muscle", (2,), look("engine", (-172, 0, 40), 12, 8, 660, 0.02), subject="engine block", push=0.05, close=True),
    shot("B2-gears", (2, "it", 2), look("unit", (12, 0, 10), 60, 9, 84, 0.06), part="pinion", push=0.05),
    shot("B3-teeth", (2, "ten"), look("unit", (12, 2, 2), 66, 8, 80, 0.06), part="pinion", push=0.05),
    shot("C1-ratio", (3,), look("unit", (12, 2, 4), 68, 8, 84, 0.05), "13 : 1", part="pinion", push=0.05, card_to=(3, "inside")),
    shot("C2-planetary", (3, "inside"), look("unit", (-130, 0, 0), -66, 10, 98, 0.05), part="planetary", push=0.06),
    shot("C3-six", (3, "up"), look("unit", (-130, -4, -8), -62, 9, 116, 0.08), "3.3–6 : 1", part="planetary", push=0.05, card_to=(4,)),
    shot("D1-meet", (4,), look("unit", (-3, 0, 9), -38, 9, 57, 0.05), part="pinion", push=0.06),
    shot("D2-play", (4, "with"), look("unit", (13, 0.6, 9.6), 82, 5, 15, 0.05), "0.4 MM PLAY", subject="dimension line", push=0.05, close=True, card_to=(4, "seven")),
    shot("D3-headon", (4, "seven"), look("unit", (-32, 0, 0), 20, 8, 104, 0.03), "70% HEAD-ON", subject="pinion", close=True, push=0.04, card_to=(5,)),
    shot("E1-solenoid", (5,), look("unit", (-114, 0, -62), 8, 9, 170, 0.10), part="solenoid", push=0.06),
    shot("E2-turns", (5, "the", 2), look("unit", (-200, 0, -40), -26, 9, 138, 0.06), part="armature", push=0.05),
    shot("E3-drop", (5, "a"), look("unit", (-2, 0, 9), -38, 10, 60, 0.06), part="pinion", push=0.05),
    shot("E4-helix", (5, "and"), look("unit", (-84, 0, -2), 14, 9, 78, 0.05), "HELICAL SPLINE", part="helical spline", push=0.05, card_to=(6,)),
    shot("F1-fire", (6,), look("unit", (-22, 0, 34), 30, 8, 236, 0.04), part="ring gear", push=0.05),
    shot("F2-drag", (6, "and"), look("unit", (-108, 0, -4), 14, 9, 278, 0.05), subject="starter", push=0.05, close=True),
    shot("F3-30k", (6, "thirty"), look("unit", (-190, 0, 24), -14, 8, 160, 0.03), "30,000+ RPM", part="rpm dial", push=0.05, card_to=(7,)),
    shot("G1-500", (7,), look("unit", (-192, 0, 12), -18, 9, 140, 0.05), "500 TURNS / SECOND", part="armature", push=0.05, card_to=(7, "thirty")),
    shot("G2-idle", (7, "thirty"), look("unit", (-190, 0, 44), -4, 7, 190, 0.05), "≈ 30× IDLE", part="idle gauge", push=0.04, card_to=(7, "switch")),
    shot("G3-switchoff", (7, "switch"), look("unit", (-100, 0, -14), 10, 9, 300, 0.05), subject="starter", push=0.06, close=True),
    shot("H1-clutch", (8,), look("clutch", (0, 52, 0), -16, 8, 82, 0.05), part="clutch", push=0.05),
    shot("H2-lock", (8, "rollers"), look("clutch", (0, 52, 12), -12, 7, 34, 0.05), subject="one roller", close=True, push=0.05),
    shot("H3-free", (8, "and"), look("clutch", (0, 52, 12), -12, 7, 36, 0.05), subject="one roller", close=True, push=0.05),
    shot("I1-letgo", (9,), look("switch", (0, 0, 0), 12, 9, 128, 0.05), part="ignition switch", push=0.05),
    shot("I2-cutout", (9, "the"), look("unit", (-140, 0, -52), 6, 9, 160, 0.06), part="solenoid", push=0.05),
    shot("I3-spring", (9, "and"), look("unit", (-59, 0, -22), 10, 9, 162, 0.05), part="spring", push=0.05),
    shot("J1-pinion", (9, "end", "back"), look("unit", (0, 0, 6), 44, 9, 62, 0.05), "PINION", part="pinion", push=0.06, card_to=(10, "that's", 2), lines=[10]),
    shot("J2-ring", (10, "that's", 2), look("unit", (8, 0, 60), 50, 8, 200, 0.05), "RING GEAR", part="ring gear", push=0.05, card_to=(10, "that's", 3)),
    shot("J3-clutch", (10, "that's", 3), look("unit", (-50, 0, 0), 34, 10, 78, 0.05), "OVERRUNNING CLUTCH", part="clutch", push=0.06, card_to=(10, "so")),
    shot(WIDE, (10, "so"), OPEN, push=0.0, subject="car", roll=CAR_ROLL, close=False),
    shot("J5-gears", (10, "it"), look("unit", (-90, 0, 10), 14, 9, 290, 0.05), subject="starter", push=0.05, close=True),
    shot("J6-win", (10, "then"), look("clutch", (0, 52, 6), -12, 7, 56, 0.05), part="rollers", push=0.05),
    shot(LOOP, (10, "win", 1, 0.36), OPEN, push=0.0, subject="car", roll=CAR_ROLL, close=False),
]
CARDS = [(s["card"], s["card_at"], s["card_to"]) for s in SHOTS if s["card"]]
SUBLINES = {  # a card's second line, only where the brief gives one
    "30,000+ RPM": "HIGH-SPEED STARTER · US9188097B2", "13 : 1": "ABOUT 130 : 10 · BOSCH", "3.3–6 : 1": "PLANETARY REDUCTION · BOSCH", "0.4 MM PLAY": "BOSCH YELLOW JACKETS", "70% HEAD-ON": "TOOTH-ON-TOOTH · BOSCH",
    "500 TURNS / SECOND": "30,000 ÷ 60", "≈ 30× IDLE": "IDLE 700–1,200 RPM · MAHLE",
}
CAPTION_LOW = tuple(s["label"] for s in SHOTS)


# ---------------------------------------------------------------- what each shot shows: its own list, and nothing else

ROLLERS = tuple(f"Roller {k + 1}" for k in range(G.N_ROLL))
CASES = ("Housing", "Yoke", "End cap", "Magnets", "Rear bearing", "Front bearing", "Brush plate", "Brushes", "Brush springs", "Brush caps", "Annulus", "Flange bolts")  # the starter's still parts
SOLENOID = ("Solenoid case", "Bore tube", "Bobbin", "Pull-in winding", "Hold-in winding", "Switch cap", "Contact bolts", "Motor strap", "Solenoid screws", "Plunger", "Return spring", "Contact rod", "Bridge spring", "Lever", "Lever pin")
FEED = ("Cable boot", "Cable", "Cable clamp")
DRIVE = ("Pinion", "Clutch open", "Roller springs", *ROLLERS, "Sleeve clip", "Collar", "Meshing spring", "Output shaft", "Stop ring")
WHEEL = ("Ring gear", "Flywheel", "Crank")
PLANETS, PLANET_HAZE = tuple(f"Planet {k}" for k in (1, 2, 3)), tuple(f"Planet blur {k}" for k in (1, 2, 3))
MOTOR, MOTOR_HAZE = ("Armature", "Armature copper", "Commutator"), ("Armature blur",)
SHOP = ("Bench", "Plate")
STARTER = (*CASES, *SOLENOID, *DRIVE)
UNIT = (*SHOP, *STARTER, *FEED, "Battery post", *WHEEL)
FAST = (*PLANET_HAZE, *MOTOR_HAZE)  # the motor in slow motion is still too quick to be drawn bar by bar
SLICE = ("Bench", "Clutch stand", "Shell slice", "Race slice", "Shaft slice", "Slice springs", *(f"Slice roller {k + 1}" for k in range(G.N_ROLL)))
KEY = ("Bench", "Switch case", "Switch rotor", "Switch contacts", "Switch wires")
CAR = (*C.BODY, "Car wheels", *C.YARD)
RPM_DIAL, GAUGE = ("Dial case", "RPM face", "RPM needle", "Dial post", "Dial foot", "Dial arm"), ("Gauge case", "Gauge post", "Gauge foot", "Gauge arm")
BOARD = ("Trial board", "Trial marks", "Board post", "Board foot", "Board arm")
ENGINE = ("Bench", "Engine", "Engine plate", "Engine stand")

MANIFEST = {
    HOOK: frozenset(CAR),
    "A2-dive": frozenset((*CAR, "Engine", "Engine plate", "Gearbox", *STARTER, *FAST, *WHEEL, "Front half")),
    "B1-muscle": frozenset((*ENGINE, *STARTER, *FAST, *WHEEL, "Small torque", "Big load")),
    "B2-gears": frozenset((*UNIT, *FAST, "Turn arc", "Ring arc")),
    "B3-teeth": frozenset((*UNIT, *FAST, "Tooth marks", "Teeth face", "Teeth count", *GAUGE)),
    "C1-ratio": frozenset((*UNIT, *FAST, "Ratio ring", "Ratio marks")),
    "C2-planetary": frozenset((*SHOP, "Housing", "Annulus whole", *PLANETS, "Sun shaft", *DRIVE, "Flange bolts", "Lever", "Lever pin", *WHEEL)),
    "C3-six": frozenset((*SHOP, "Housing", "Annulus whole", *PLANETS, "Sun shaft", *DRIVE, "Flange bolts", "Lever", "Lever pin", *WHEEL, "Ratio face", "Gauge needle", *GAUGE)),
    "D1-meet": frozenset((*UNIT, *PLANETS, *MOTOR)),
    "D2-play": frozenset((*UNIT, "Dimension")),
    "D3-headon": frozenset((*UNIT, *BOARD)),
    "E1-solenoid": frozenset((*UNIT, *PLANETS, *MOTOR)),
    "E2-turns": frozenset((*UNIT, *PLANETS, *MOTOR, "Current in", "Current over", "Current up")),
    "E3-drop": frozenset(UNIT),
    "E4-helix": frozenset(UNIT),
    "F1-fire": frozenset((*UNIT, *FAST, "Ring blur", "Pinion blur", "Drive arrows", "Back arrows")),
    "F2-drag": frozenset((*(n for n in UNIT if n not in ("Pinion", "Ring gear")), *FAST, "Ring blur", "Pinion blur", "Back arrows")),
    "F3-30k": frozenset((*(n for n in UNIT if n not in ("Pinion", "Ring gear")), *FAST, "Ring blur", "Pinion blur", *RPM_DIAL)),
    "G1-500": frozenset((*(n for n in UNIT if n not in ("Pinion", "Ring gear")), *FAST, "Ring blur", "Pinion blur", "Turns face", "Turns count", *GAUGE)),
    "G2-idle": frozenset((*(n for n in UNIT if n not in ("Pinion", "Ring gear")), *FAST, "Ring blur", "Pinion blur", *RPM_DIAL, "Idle face", "Gauge needle", *GAUGE)),
    "G3-switchoff": frozenset((*(n for n in UNIT if n not in ("Pinion", "Ring gear")), *FAST, "Ring blur", "Pinion blur", "Back arrows", "Current in", "Current over", "Current up")),
    "H1-clutch": frozenset(SLICE), "H2-lock": frozenset((*SLICE, "Slice torque")), "H3-free": frozenset((*SLICE, "Slice back")),
    "I1-letgo": frozenset((*KEY, "Wire current")),
    "I2-cutout": frozenset((*UNIT, *FAST, "Current in", "Current over", "Current up")),
    "I3-spring": frozenset((*UNIT, *FAST)),
    "J1-pinion": frozenset((*UNIT, *FAST)), "J2-ring": frozenset((*UNIT, *FAST)), "J3-clutch": frozenset((*UNIT, *PLANETS, *MOTOR)),
    WIDE: frozenset(CAR),
    "J5-gears": frozenset((*UNIT, *FAST, "Drive arrows")),
    "J6-win": frozenset((*SLICE, "Slice back")),
    LOOP: frozenset(CAR),
}
SET_OF = {HOOK: "car", "A2-dive": "car", "B1-muscle": "engine", "H1-clutch": "clutch", "H2-lock": "clutch", "H3-free": "clutch", "I1-letgo": "switch", WIDE: "car", "J6-win": "clutch", LOOP: "car"}


def manifest(label) -> frozenset:
    return MANIFEST[label]


# ---------------------------------------------------------------- instruments: where they stand


def corner(cam, station, px, py, radius, near=0.80, side=0):
    """An instrument seen at (px, py) of the 1080 x 1920 picture, `radius` pixels large, `near` of the way out to what the lens is aimed at and
    turned to it: (x, y, z in mm of the set, degrees about the upright, its size, the side its arm goes to, how far its arm reaches)."""
    eye, k = np.asarray(cam["loc"], float), sim.unit_of(station)
    f = np.subtract(cam["target"], eye)
    far = near * np.linalg.norm(f)
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    up = np.cross(r, f)
    lens = 1080 * cam["lens"] / 36
    d = f + (px - 540) / lens * r + (960 - py) / lens * up
    p = (eye + far * d - sim.world(station)) / k
    size = radius * far / lens / (G.DIAL_R * k)
    past = ((1080 - px if side > 0 else px) - radius + 200) * far / lens / k if side else 0.0
    return tuple(round(float(v), 5) for v in (*p, math.degrees(math.atan2(-d[0], d[1])), size, side, past))


DIALS = {  # shot: ((which, px, py, radius px, how near, the side its arm goes to),)
    "B3-teeth": (("teeth", 250, 330, 165, 0.80, -1),), "C3-six": (("ratio", 885, 985, 165, 0.80, 1),), "D3-headon": (("trials", 330, 560, 245, 0.80, -1),), "F3-30k": (("rpm", 690, 690, 235, 0.80, 1),),
    "G1-500": (("turns", 815, 620, 195, 0.80, 1),), "G2-idle": (("idle", 270, 700, 185, 0.80, -1), ("rpm", 780, 660, 225, 0.80, 1)),
}


@functools.lru_cache(maxsize=None)
def props(label) -> tuple:
    s = next(s for s in SHOTS if s["label"] == label)
    return tuple((kind, *corner(s["cam"], SET_OF.get(label, "unit"), *where)) for kind, *where in DIALS.get(label, ()))


# ---------------------------------------------------------------- one frame

STEP = 13 * sim.RING_STEP  # degrees a frame the little gear turns in the cutaway's slow motion: 0.246 of a tooth, as the ring does
BODY_CYCLES, CRANK_CYCLES = 24, 288  # the car's body over the whole film: whole numbers of both, so that the last frame meets the first
DIP = (6, 12)  # frames: the starter's draw dims the headlamps once, as it bites
DIMMED = 0.93  # how much of their light goes: in the sun a lamp has to go nearly out for a picture to show it
TRIES = 10
TRY_ANGLES = (11.0, 13.0, 0.0, 11.0, 13.5, 11.0, 0.0, 10.5, 12.0, 0.0)  # degrees the little gear stands off a gap at each try: 0 is a gap (geom.TRIALS)
SQUEEZE = 6.5  # mm the lever goes on after a tooth has met a tooth: the meshing spring's
CUT_BACK = 12.4  # mm: where the drive stands with the contact open and the teeth still in mesh
TWIST_OF = G.twist_deg

REST = dict(tp=G.FULL, tc=G.FULL, pin=0.0, ring=0.0, shell=0.0, shaft=0.0, arm=0.0, free=0.0, key_deg=0.0, push={}, flow=0.0, drive=(0.0, 1.0), back=(0.0, 1.0), amps_in=1.0, amps=1.0, over=0, arc=1.0, dim=1.0, n_pin=0.0, n_ring=0.0, n_ratio=0.0,
            turns=0.0, trial=0.0, rpm=0.0, idle=0.0, ratio=0.0, haze=1.0, glow=0.0, bob=0.0, sway=0.0, nod=0.0, lamp=1.0, xray=0.0, sweep=1.0, shake=0.0)
ACTS = tuple(k for k in REST if k not in ("push", "drive", "back"))
# (numbers in every frame's record, checked against the timeline by the assembly.) tp, tc: mm the little gear and the lever's collar have slid; pin, ring, shell, shaft, arm: degrees each has turned; free: how far
# the rollers have left their jam, 0..1; key_deg: the switch's rotor; amps_in, amps: how far the current's arrows run (none without a current); over: they cross the contact on the face its bolts touch (1) or before its rim; dim: the dimension line's; n_*: ticks painted; haze: teeth drawn out into a blur, 0..1;
# glow: the engine's side warm; bob, sway, nod: the car's body; lamp: its headlamps; xray: how far its skin has cleared; sweep: how far the housings' near half has gone; shake: how hard the car is cranked


def turned(pin, tp, slip=0.0, flank=1.0, ring=None) -> dict:
    """What hangs on the little gear's angle: the ring in mesh with it, the clutch's shell (slip degrees behind it), the shaft (the helix), the motor (6 : 1)."""
    shell = pin - slip
    shaft = shell + TWIST_OF(tp)
    return dict(pin=pin, ring=-(pin - flank * G.FLANK) / 13.0 if ring is None else ring, shell=shell, shaft=shaft, arm=G.RATIO * shaft, tp=tp)


SWING = 2.1  # how far the body goes when it is cranked hardest: +-6 px of a 540 px wide picture at its headlamps


def rock(f, hard) -> dict:
    """The car's body on its springs at film frame f, cranked `hard` (0..1): a slow heave, the engine's own beat (it lies across the car: it nods) and
    half that beat, all in whole cycles of the film. At frame 0 every one of them is at its end: the picture stands still there, at the peak."""
    a, b, c = (2 * math.pi * k * f / frame_count() for k in (BODY_CYCLES, CRANK_CYCLES, CRANK_CYCLES // 2))
    far = SWING * hard**1.5
    return dict(shake=hard, bob=far * (0.0035 * math.cos(a) + 0.0030 * math.cos(b)), nod=far * 0.42 * math.cos(b), sway=far * (0.16 * math.cos(a) + 0.34 * math.cos(c)))


def sprung(t) -> float:
    """mm: where the drive stands as the return spring pulls it back, film second t."""
    return I2_END * (1.0 - ease((t - word_at(9, "pulls") + 0.02) / (word_at(9, "back") + 0.10 - word_at(9, "pulls"))))


@functools.lru_cache(maxsize=None)
def parted() -> float:
    """The film second at which the spring has the little gear's teeth out of the ring's."""
    a, b = word_at(9, "pulls"), word_at(9, "back") + 0.10
    for _ in range(50):
        a, b = ((a + b) / 2, b) if sprung((a + b) / 2) > G.TOUCH else (a, (a + b) / 2)
    return b


def released(t, tp) -> dict:
    """Line 9, the drive let go of. The engine runs since line 6: its ring turns on and drives the teeth it is in. The clutch lets them run
    ahead of the shaft, which coasts once its current is off; out of the ring the little gear runs down with it."""
    n, off, out = ((x - at((9, "the"))) * FPS for x in (t, word_at(9, "cuts"), parted()))
    coast = lambda k, tau: tau * (1.0 - math.exp(-max(0.0, k) / tau))  # noqa: E731
    shaft = lambda k: MOTOR_STEP / G.RATIO * (min(k, off) + coast(k - off, 9.0))  # noqa: E731
    shell = lambda k, x: shaft(k) + TWIST_OF(G.FULL) - TWIST_OF(x)  # noqa: E731
    pin = STEP * n
    if n > out:
        rate = STEP - (shell(out, G.TOUCH) - shell(out - 0.01, sprung(parted() - 0.01 / FPS))) / 0.01
        pin = STEP * out + shell(n, tp) - shell(out, G.TOUCH) + rate * coast(n - out, 4.0)
    return dict(pin=pin, ring=-(STEP * n + G.FLANK) / 13.0, shell=shell(n, tp), shaft=shaft(n) + TWIST_OF(G.FULL), arm=G.RATIO * shaft(n), free=1.0, tp=tp)


OUT, CLEAR = (0.60, 0.80), 0.78  # shares of a try: it is drawn back in this time, and is out of the ring's teeth from here on


SLOW, SLOW_LONG = 3, 6.9  # the first tries (a tooth, a tooth, a gap) are given this many frames each to be seen; the others share what is left
BEAT = 2.5  # times a second the turned-about arrows swell: under three


def which_try(n) -> tuple:
    """(the try, the share of it that is over) n frames in. The movements last as long in every try: what a slow one has more of is the stand
    against the tooth, or the slide into the gap."""
    every = ((at((5,)) - at((4, "seven"))) * FPS - SLOW * SLOW_LONG) / (TRIES - SLOW)
    n = max(0.0, n)
    k = min(TRIES - 1, int(n / SLOW_LONG) if n < SLOW * SLOW_LONG else SLOW + int((n - SLOW * SLOW_LONG) / every))
    into, long = n - (k * SLOW_LONG if k < SLOW else SLOW * SLOW_LONG + (k - SLOW) * every), SLOW_LONG if k < SLOW else every
    a, b = 0.34 * every, long - (1.0 - OUT[0]) * every
    return k, 0.34 * into / a if into < a else 0.34 + (OUT[0] - 0.34) * (into - a) / (b - a) if into < b else OUT[0] + (into - b) / every


def attempt(n) -> dict:
    """Ten tries, n frames into them: up to the ring's face; a tooth stops it and the lever goes on into the spring, or a gap lets it in.
    It is turned to the next try's angle only while it is out of the ring."""
    k, u = which_try(n)
    low, hit = 2.4, G.TRIALS[k] == 1
    there = lambda a, b: ease((u - a) / (b - a))  # noqa: E731
    out = 1.0 - max(0.0, min(1.0, (u - OUT[0]) / (OUT[1] - OUT[0])))
    into = there(0.34, 0.50) * out
    first = low + (G.TOUCH - low) * min(1.0, u / 0.34) * out
    tp = first + (0.0 if hit else 5.0 * into)
    tc = first + (SQUEEZE if hit else 5.0) * into
    angle = lambda i: TRY_ANGLES[max(0, min(TRIES - 1, i))]  # noqa: E731
    before, after = 0.33, 1.0 - CLEAR  # (from one try's angle to the next, out of the ring: the end of a try and the start of the next)
    pin = angle(k)
    if u < before and k:
        pin = angle(k - 1) + (angle(k) - angle(k - 1)) * (u + after) / (before + after)
    elif u > CLEAR and k + 1 < TRIES:
        pin = angle(k) + (angle(k + 1) - angle(k)) * (u - CLEAR) / (before + after)
    s = turned(pin, tp, ring=0.0)
    if tp < G.TOUCH:  # (out of the ring the helix turns it as it slides)
        s.update(pin=pin + TWIST_OF(G.TOUCH) - TWIST_OF(tp), shell=pin + TWIST_OF(G.TOUCH) - TWIST_OF(tp), shaft=pin + TWIST_OF(G.TOUCH), arm=G.RATIO * (pin + TWIST_OF(G.TOUCH)))
    return dict(s, tc=tc, trial=k + there(0.34, 0.44))


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s = dict(REST, set=SET_OF.get(label, "unit"), props=props(label))
    n = (t - t0) * FPS
    s["flow"] = 0.22 * n
    long = t1 - t0

    def go(line, word, k=1, lead=-0.05, over=0.35):
        return ease((t - word_at(line, word, k) - lead) / over)

    if label in (HOOK, WIDE, LOOP):
        f = t * FPS
        hard = 1.0
        if label == WIDE:  # the opening's picture again; on "spin" the engine catches and idles
            hard = 1.0 - 0.72 * go(10, "spin", 1, -0.02, 0.30)
        elif label == LOOP:  # idling, then cranked once more: the first frame's own state
            hard = 0.28 + 0.72 * ease((t - t0 - 0.30) / 0.45)
        s.update(rock(f, hard))
        dip = 0.5 - 0.5 * math.cos(2 * math.pi * (f - DIP[0]) / (DIP[1] - DIP[0])) if DIP[0] <= f <= DIP[1] else 0.0
        s.update(lamp=1.0 - DIMMED * dip if label == HOOK else 1.0, sweep=0.0, **turned(STEP * n, G.FULL))
    elif label == "A2-dive":
        s.update(turned(STEP * n, G.FULL), xray=ease((t - t0 - 0.02) / 0.30), lamp=1.0 - ease((t - t0 - 0.02) / 0.24), sweep=ease((t - word_at(1, "engine")) / 0.75), **rock(t * FPS, 0.35 - 0.30 * ease((t - t0) / 1.6)))  # (the engine shudders with its car, less as the lens comes near)
    elif label == "B1-muscle":
        grow = ease((t - t0 - 0.05) / 0.45)
        s.update(turned(STEP * n, G.FULL), push={"Small torque": (B1_SMALL, grow), "Big load": (B1_BIG, grow)})
    elif label == "B2-gears":
        s.update(turned(STEP * n, G.FULL), arc=ease((t - t0) / 0.60))
    elif label == "B3-teeth":
        a, b = word_at(2, "ten"), word_at(2, "driving")
        s.update(turned(STEP * n, G.FULL), n_pin=10 * min(1.0, max(0.0, (t - a) / (b - a))), n_ring=130 * min(1.0, max(0.0, (t - b) / (word_end(2, "thirty") - 0.05 - b))))
    elif label == "C1-ratio":
        s.update(turned(STEP * n, G.FULL), n_ratio=13 * min(1.0, (t - t0) / (min(word_end(3, "one"), t1 - 0.12) - t0)))
    elif label in ("C2-planetary", "C3-six"):  # the sun as fast as its teeth allow, the carrier a sixth of it
        s.update(turned(SLOW_CARRIER * n - TWIST_OF(G.FULL), G.FULL), ratio=0.2 + 0.8 * ease((t - word_at(3, "up") - 0.02) / (word_at(3, "six") + 0.10 - word_at(3, "up"))) if label == "C3-six" else 0.0)
    elif label == "D1-meet":  # it slides up to the ring turning on the helix, and meets it tooth on tooth
        tp = G.TOUCH * ease((t - t0 - 0.10) / (word_at(4, "meet") + 0.14 - t0 - 0.10))
        a = MEET + TWIST_OF(G.TOUCH) - TWIST_OF(tp)
        s.update(turned(a, tp, ring=0.0), tc=tp)
    elif label == "D2-play":  # rocked once from flank to flank, then measured
        u = (t - t0 - 0.08) / 0.70
        s.update(turned(G.FLANK * (1.0 - 2.0 * (math.sin(math.pi * u) ** 2 if 0 < u < 1 else 0.0)), G.FULL, ring=0.0), dim=ease((t - word_at(4, "millimeters") + 0.02) / 0.28))
    elif label == "D3-headon":
        s.update(attempt(n))
    elif label == "E1-solenoid":  # the plunger is drawn in; the teeth hold the gear, so the lever presses the spring
        s.update(turned(MEET, G.TOUCH, ring=0.0), tc=G.TOUCH + (E1_END - G.TOUCH) * ease((t - word_at(5, "keeps")) / (word_at(5, "pushing") + 0.12 - word_at(5, "keeps"))))
    elif label == "E2-turns":  # the bridge closes, the current runs, the motor starts
        shut = ease((t - t0 - 0.04) / 0.20)
        on = t0 + 0.26
        run = max(0.0, t - on) * FPS
        arm = MOTOR_STEP * (run - 3.0 * (1 - math.exp(-run / 3.0)))
        s.update(turned(arm / G.RATIO - MEET, G.TOUCH, ring=0.0), tc=E1_END + (G.FULL - E1_END) * shut, over=1, amps_in=ease((t - t0 - 0.19) / 0.10), amps=ease((t - t0 - 0.20) / 0.24))
    elif label == "E3-drop":  # turned on until a tooth stands before a gap: the spring throws it in
        a = word_at(5, "drops") + 0.06
        q = MOTOR_STEP / G.RATIO * (t - a) * FPS
        fall = ease((t - a) / 0.13)
        s.update(turned(min(q, 0.0) + max(q, 0.0), G.TOUCH + (E3_IN - G.TOUCH) * fall, ring=0.0 if q <= G.FLANK else None))
    elif label == "E4-helix":  # the ring holds the gear; the shaft turns on and its helix drives it home
        k = ease((t - word_at(5, "helix") + 0.05) / (word_at(5, "home") + 0.10 - word_at(5, "helix") + 0.05))
        s.update(turned(G.FLANK + 0.35 * n, E3_IN + (G.FULL - E3_IN) * k))
    elif label == "F1-fire":  # the ring runs away: its teeth blur, and now it is the one that drives
        a = word_at(6, "fires")
        flip = ease((t - a) / 0.40)
        s.update(turned(STEP * n, G.FULL, flank=1.0 - 2.0 * ease((t - a - 0.36) / 0.5)), haze=ease((t - a + 0.02) / 0.34), glow=flip * (0.82 + 0.18 * math.sin(2 * math.pi * BEAT * (t - a))), drive=(ease((t - a + 0.10) / 0.30), 1.0), back=(0.0, 0.62 * ease((t - a - 0.18) / 0.90)), flow=0.22 * n)
    elif label == "F2-drag":
        s.update(turned(STEP * n, G.FULL, flank=-1.0), glow=1.0, back=(0.0, 0.40 + 0.60 * go(6, "drag", 1, -0.22, 0.34)))
    elif label == "F3-30k":
        s.update(turned(STEP * n, G.FULL, flank=-1.0), rpm=0.13 + 0.82 * ease((t - word_at(6, "thirty") - 0.06) / (word_at(6, "rpm") + 0.10 - word_at(6, "thirty"))))
    elif label == "G1-500":  # a hundred ticks a lap, five laps a second
        s.update(turned(STEP * n, G.FULL, flank=-1.0), turns=(500.0 * (t - t0)) % 100.0, counted=500.0 * (t - t0))
    elif label == "G2-idle":
        s.update(turned(STEP * n, G.FULL, flank=-1.0), rpm=G.TOP_AT + 0.004 * math.sin(9.0 * (t - t0)), idle=G.rev_share(G.IDLE_RPM) * ease((t - t0 - 0.02) / 0.30))  # (both on one scale)
    elif label == "G3-switchoff":  # the contact opens and the current dies; the ring still drives the teeth it is in
        cut = go(7, "off", 1, -0.02, 0.16)
        x = G.FULL + (CUT_BACK - G.FULL) * cut
        s.update(turned(STEP * n, x, flank=-1.0), tc=x, amps=1.0 - cut, amps_in=1.0 - cut, glow=0.6)
    elif label == "H1-clutch":
        s.update(turned(LOCKED_STEP * n, 0.0, ring=0.0))
    elif label == "H2-lock":  # the shell turns: each roller is rolled into the narrow end of its pocket, jams, and the race goes with it
        jam = go(8, "lock", 1, -0.06, 0.26)
        a = LOCKED_STEP * n
        s.update(turned(a, 0.0, ring=0.0), free=1.0 - jam, arc=go(8, "lock", 1, 0.16, 0.36))
        s.update(pin=a - G.FREE_DEG * 0.6 * (1.0 - jam), shell=a)
    elif label in ("H3-free", "J6-win"):  # the race runs ahead: the rollers roll out of the narrow end and turn on the spot
        a = word_at(8, "roll") - 0.02 if label == "H3-free" else word_at(10, "lets") - 0.02
        out = ease((t - a) / 0.24)
        run = max(0.0, t - a) * FPS
        slip = SLIP_STEP * (run - 4.0 * (1 - math.exp(-run / 4.0)))
        s.update(turned(LOCKED_STEP * 0.4 * n + slip, 0.0, slip=slip, ring=0.0), free=out, arc=ease((t - a - 0.10) / 0.40))
    elif label == "I1-letgo":
        s.update(key_deg=G.SWITCH_ON * go(9, "go", 1, -0.02, 0.14), amps=1.0)
        s["amps"] = 1.0 - ease((t - word_at(9, "go") + 0.02) / 0.10)
    elif label == "I2-cutout":  # the plunger lets go: the contact opens, the current stops, the lever starts back
        k = ease((t - word_at(9, "cuts") + 0.06) / 0.42)
        x = G.FULL + (I2_END - G.FULL) * k
        s.update(released(t, x), tc=x, amps=1.0 - ease((t - word_at(9, "cuts") + 0.02) / 0.12))
        s["amps_in"] = s["amps"]
    elif label == "I3-spring":
        s.update(released(t, sprung(t)), tc=sprung(t))
    elif label in ("J1-pinion", "J2-ring", "J5-gears"):  # (what is named turns slower still: it is looked at)
        s.update(turned((1.0 if label == "J5-gears" else 0.4) * STEP * n, G.FULL), drive=(0.0, ease((t - t0) / 0.45)))
    elif label == "J3-clutch":
        s.update(turned(MOTOR_STEP / G.RATIO * n, G.FULL))
    return s


SLOW_CARRIER = 1.22  # degrees a frame: six times it is a quarter of the sun's own tooth
MOTOR_STEP = 6.3  # the most the armature's fourteen slots may turn in a frame
MEET = 12.0  # degrees off a gap: tooth on tooth
E1_END, E3_IN, I2_END = 12.6, 7.0, 9.0  # mm: the contact still open; the first bite of the teeth; the lever on its way back
LOCKED_STEP, SLIP_STEP = 2.2, 6.0
B1_SMALL, B1_BIG = (18.0, -150.0, -128.0), (66.0, -140.0, 236.0)  # (engine frame: the push at the ring's near rim; the load beside the ring, clear of the engine)


TIMES = (25.0, 43.0)  # how many times the engine's idle the starter turns: 30,000 over 1,200 to 700 rpm


def beside(f, g, segs=None) -> tuple:
    """(frame, shot's index) that motion blur reads for g = f - 1 or f + 1: this shot's own motion run on past its cut, and the film's
    last frame beside its first (they are one motion: loop_seam)."""
    segs = segs or segments()
    n = frame_count()
    if not 0 <= g < n:
        return g % n, None
    return g, next(s["index"] for s in reversed(segs) if s["t0"] <= f / FPS + 1e-9)


# the dive: (seconds into the shot, aim in the car's metres, az, el, width in metres): from the nose, through the grille, to the starter's saw plane
DIVE = ((0.0, (0.0, -1.55, 0.62), -26.0, 6.0, 2.05), (0.40, (0.04, -1.45, 0.52), -20.0, 9.0, 1.55), (1.40, (0.02, -1.25, 0.31), -8.0, 24.0, 0.58), (2.42, (-0.012, -1.248, 0.250), 3.0, 32.0, 0.36))


def dive(tau, long) -> dict:
    """The second shot's camera tau seconds in: one move, its width falling by equal shares in equal times."""
    x = max(0.0, min(1.0, tau / long)) * DIVE[-1][0]
    times = [k[0] for k in DIVE]
    row = np.array([[*k[1], k[2], k[3], math.log(k[4])] for k in DIVE])
    m = np.gradient(row, times, axis=0)
    m[0], m[-1] = 0.35 * m[0], 0.0 * m[-1]
    i = min(len(times) - 2, max(0, int(np.searchsorted(times, x, "right")) - 1))
    h = times[i + 1] - times[i]
    u = (x - times[i]) / h
    v = (2 * u**3 - 3 * u**2 + 1) * row[i] + (u**3 - 2 * u**2 + u) * h * m[i] + (-2 * u**3 + 3 * u**2) * row[i + 1] + (u**3 - u**2) * h * m[i + 1]
    return look("yard", tuple(v[:3]), v[3], v[4], math.exp(v[5]), 0.03, 0.0, 2.5)


def frame_state(f, segs=None, shot_index=None):
    """The film at frame f; shot_index holds a shot on past its own cut (its state is a closed form of time)."""
    segs = segs or segments()
    t = f / FPS
    seg = segs[shot_index] if shot_index is not None else next(s for s in reversed(segs) if s["t0"] <= t + 1e-9)
    sh, label = seg["shot"], seg["label"]
    t0, t1 = seg["t0"], min(seg["t1"], film_seconds())
    u = (t - t0) / (t1 - t0)
    st = _set_state(label, t, t0, t1)
    if label == HOOK:
        cam = wide(ease(0.5 * max(0.0, (f - 1) / (t1 * FPS - 1))) * 2.0 if f > 1 else 0.0)
    elif label == WIDE:
        cam = wide(ease(max(0.0, min(1.0, u))))
    elif label == LOOP:
        left = max(0.0, (frame_count() - 1 - f) / (frame_count() - 1 - t0 * FPS))
        cam = wide(ease(left))
    elif label == "A2-dive":
        cam = dive(t - t0, t1 - t0)
    else:
        cam = dict(sh["cam"])
        cam["lens"] = round(cam["lens"] * (1 + sh["push"] * u), 5)
    st.update(frame=f, clock=f, segment=label, t=t, film_t=t, u=u, cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],), parts=MANIFEST[label],
              card=None, card_age=0.0, fx={"flash": 0.0, "trans": None, "draw": []})
    for c in cards():
        if c["t0"] - 1e-9 <= t < c["t1"] - 1e-9 and shot_index is None:
            st.update(card=c["text"], card_age=t - c["t0"])
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    return dict(cranked=st["segment"] == HOOK and st["frame"] >= DIP[0] + 1, xrayed=st["xray"] > 0.6, opened=st["sweep"] > 0.9 and st["segment"] != HOOK, counted_ten=st["n_pin"] > 9.5, counted_all=st["n_ring"] > 129.5, six=st["ratio"] > 0.97,
                met=st["tp"] > G.TOUCH - 0.05, measured=st["dim"] > 0.9, struck=st["trial"] > 5.5, pushed=st["tc"] > 8.0, contact=sim.contact(st["tc"]), current=st["amps"] > 0.5, dropped=st["tp"] > G.TOUCH + 1.0,
                home=st["tp"] > G.FULL - 0.3, fired=st["haze"] > 0.5, reached=st["back"][1] > 0.9, past=st["rpm"] > 0.86, thirtyfold=TIMES[0] * st["idle"] <= st["rpm"] <= TIMES[1] * st["idle"], second=st.get("counted", 0.0) >= 500.0, jammed=st["free"] < 0.1, rolling=st["free"] > 0.5,
                let_go=st["key_deg"] > 0.5 * G.SWITCH_ON, returned=st["tp"] < 1.0, sliding=st["tp"] < I2_END - 1.5 and st["segment"] == "I3-spring", running=st["shake"] < 0.6)


# ---------------------------------------------------------------- gates

PARTS = ["pinion", "ring gear", "overrunning clutch"]
PAYOFF = ["overrunning clutch"]
HIDDEN = ("pinion", "ring gear", "overrunning", "clutch")  # said, written and shown in the last line only
NEVER = ("bendix",)
SPOILERS = ("pinion", "ring gear", "overrunning", "clutch", "bendix", "gear", "teeth", "solenoid", "helix", "roller")  # none of them in the first line
SECONDS = (55.0, 60.0)
REVEAL = "J3-clutch"  # the shot in which the payoff's name is said
REVEALED = (0.80, 0.95)  # where the names may be said: the last line's own stretch; the payoff's word itself 85-95 %
NEW_INFO = (4.0, 10.0, 0.60)  # seconds; the least share of them that has to bring something new


def new_information() -> float:
    """The share of film seconds 4 to 10 that the first twist and its number are being said (lines 2 and 3, from the recording's own words)."""
    lo, hi, _ = NEW_INFO
    said = [(words(i)[0]["start"], words(i)[-1]["end"]) for i in (2, 3)]
    return sum(max(0.0, min(hi, b) - max(lo, a)) for a, b in said) / (hi - lo)


def _low(text) -> str:
    return " ".join(re.findall(r"[a-z]+", text.lower()))


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds) + script["problems"]
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"{seconds:.1f} s, outside the brief's {SECONDS[0]:g}-{SECONDS[1]:g} s")
    if not measured():
        problems.append("the cuts still run on the plan's estimate, not on the recording")
    if not TWIST[0] <= starts[1] <= TWIST[1]:
        problems.append(f"the first twist starts at {starts[1]:.2f} s, outside {TWIST[0]:g}-{TWIST[1]:g} s")
    fresh = new_information()
    if fresh < NEW_INFO[2]:
        problems.append(f"new information fills {fresh:.0%} of seconds {NEW_INFO[0]:g}-{NEW_INFO[1]:g} (at least {NEW_INFO[2]:.0%})")
    if any(c in line for line in lines for c in "\u2014\u2013"):
        problems.append("a dash in the narration (it would be burned into the captions)")
    problems += [f"line {i} gives {w!r} away" for i, line in enumerate(lines[:-1], 1) for w in HIDDEN if w in _low(line)]
    problems += [f"line 1 says {w!r}" for w in SPOILERS if w in _low(lines[0])]
    problems += [f"{w!r} is said or shown" for w in NEVER if any(w in _low(x) for x in (*lines, *(c["text"] + " " + c["sub"] for c in cards())))]
    problems += [f"the card {c['text']!r} gives a name away at {c['t0']:.1f} s" for c in cards() if c["t0"] < starts[-1] - 0.5 and any(w in _low(c["text"] + " " + c["sub"]) for w in HIDDEN)]
    said_at = {w: word_at(10, w.split()[0]) / seconds for w in PARTS}
    problems += [f"{w} is named at {v:.1%}" for w, v in said_at.items() if not REVEALED[0] <= v <= REVEALED[1]]
    if not 0.85 <= said_at[PAYOFF[0]] <= 0.95:
        problems.append(f"the payoff's word comes at {said_at[PAYOFF[0]]:.1%}, outside 85-95 %")
    cuts = 60 * len(segs) / seconds
    n = sum(len(line.split()) for line in lines)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if not 0.9 <= round(s["t1"] - s["t0"], 3) <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.85:
        problems.append(f"close-ups fill {close:.1%} of the film (at least 85 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, shots=len(segs), cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1), twist_at=round(starts[1], 3), out_gears_at=round(word_at(2, "out-gears"), 3),
                new_information=round(fresh, 3), named_at={k: round(v, 3) for k, v in said_at.items()}, seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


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


def _in_mesh(a):
    """The ring turns a thirteenth of the little gear, the other way, never past the play between them."""
    return all(abs(r["pin"] + 13 * r["ring"]) <= G.FLANK + 1e-6 for r in a)


def _geared(a):
    return _in_mesh(a) and np.abs(_step(a, "pin") + 13 * _step(a, "ring")).max() < 1e-6 and _step(a, "pin").min() > 0 and np.abs(_step(a, "arm") - G.RATIO * _step(a, "shaft")).max() < 1e-6


def _overrun(a):
    """The running engine's ring turns on; the little gear is driven by it while they mesh, and is never behind its own shell: the clutch is free."""
    inside = [r for r in a if r["tp"] > G.TOUCH]
    return (np.abs(_step(a, "ring") + STEP / 13).max() < 1e-6 and all(abs(r["pin"] + 13 * r["ring"] + G.FLANK) < 1e-6 for r in inside)
            and (_step(a, "pin") >= _step(a, "shell") - 1e-9).all() and all(r["events"]["rolling"] for r in a))


def _rocks(a):
    return np.ptp([r["bob"] for r in a]) > 0.004 and np.ptp([r["nod"] for r in a]) > 0.4


_shows(HOOK, "the real car being cranked: its body rocking, its headlamps dimming once, the card from frame 0")(
    lambda a: a[0]["set"] == "car" and set(a[0]["parts"]) == set(CAR) and _rocks(a) and a[0]["card"] == SHOTS[0]["card"] and a[0]["lamp"] == 1.0 and min(r["lamp"] for r in a) < 0.4 and all(r["lamp"] == 1.0 for r in a if not DIP[0] <= r["frame"] <= DIP[1]))
_shows("A2-dive", "the car's skin clearing and the starter's near half going, the gears turning inside")(_both(_flips("xrayed", "opened"), _geared))
_shows("B1-muscle", "a small push against a big one, on an engine that is only just turned")(_both(_geared, lambda a: a[-1]["push"]["Small torque"][1] > 0.99 and a[-1]["push"]["Big load"][1] > 0.99))
_shows("B2-gears", "the little gear turning the big one")(_geared)
_shows("B3-teeth", "ten teeth painted, then a hundred and thirty")(_both(_geared, _flips("counted_ten", "counted_all"), lambda a: all(r["n_ring"] == 0 for r in a if r["n_pin"] < 9.9)))
_shows("C1-ratio", "the big ring's teeth in thirteen tens, one for each turn of the little gear")(_both(_geared, lambda a: a[0]["n_ratio"] == 0 or a[0]["n_ratio"] < 1, lambda a: a[-1]["n_ratio"] == 13))
_shows("C2-planetary", "the sun six times as fast as the carrier")(lambda a: _step(a, "arm").min() > 0 and np.abs(_step(a, "arm") - 6 * _step(a, "shaft")).max() < 1e-6)
_shows("C3-six", "the ratio's needle going up to six")(_both(_flips("six"), lambda a: _step(a, "ratio").min() >= -1e-9))
_shows("D1-meet", "the little gear sliding up to the ring and stopping tooth on tooth")(_both(_flips("met"), lambda a: a[-1]["tp"] == G.TOUCH and 9.0 < (a[-1]["pin"] % G.PITCH1) < 27.0 and _step(a, "tp").min() >= 0))
_shows("D2-play", "the play rocked through once, then measured")(_both(_flips("measured"), _in_mesh, lambda a: np.ptp([r["pin"] for r in a]) > 1.8 * G.FLANK and all(abs(r["pin"] - G.FLANK) < 1e-6 for r in a if r["dim"] > 0)))


@_shows("D3-headon", "ten tries, seven stopped by a tooth with the spring squeezed, three let in")
def _tries(a):
    hit = [r for r in a if r["tc"] - r["tp"] > 3.0]
    let = [r for r in a if r["tp"] > G.TOUCH + 1.0]
    k = lambda rows: len({int(r["trial"] + 0.02 if r["trial"] < 1 else math.ceil(r["trial"] - 1e-6)) for r in rows})  # noqa: E731
    return a[-1]["trial"] >= TRIES - 0.02 and k(hit) == sum(G.TRIALS) == 7 and k(let) == TRIES - 7 and all(r["tp"] <= G.TOUCH + 1e-6 for r in hit)


_shows("E1-solenoid", "the plunger drawn in while the teeth hold the gear: the spring takes it up")(_both(_flips("pushed"), lambda a: all(r["tp"] == G.TOUCH for r in a) and a[-1]["tc"] == E1_END, _holds(contact=False)))
_shows("E2-turns", "the contact closing, the current running, the motor starting")(_both(_flips("contact", "current"), lambda a: abs(_step(a, "arm")[0]) < 1e-9 and _step(a, "arm").min() >= 0 and _step(a, "arm")[-1] > 0.9 * MOTOR_STEP))
_shows("E3-drop", "a tooth coming before a gap and the spring throwing it in")(_both(_flips("dropped"), lambda a: a[0]["pin"] < -4.0 and all(r["tp"] == G.TOUCH for r in a if r["pin"] < -G.FLANK)))
_shows("E4-helix", "the shaft turning inside the held gear, and the helix driving it home")(_both(_flips("home"), _in_mesh, lambda a: (a[-1]["shaft"] - a[0]["shaft"]) - (a[-1]["pin"] - a[0]["pin"]) > 0.9 * G.twist_deg(G.FULL - E3_IN)))
_shows("F1-fire", "the ring running away, its teeth a blur, and the arrows turning round")(_both(_flips("fired"), lambda a: a[0]["drive"][0] < 0.05 and a[-1]["drive"][0] > 0.99 and a[0]["back"][1] == 0 and a[-1]["back"][1] > 0.5 and a[-1]["glow"] > 0.6))
_shows("F2-drag", "the red arrows reaching the motor")(_both(_flips("reached"), _holds(fired=True)))
_shows("F3-30k", "the needle going into the red band past thirty thousand")(_both(_flips("past"), lambda a: _step(a, "rpm").min() >= -1e-9))
_shows("G1-500", "five hundred ticks counted in a second")(_both(_flips("second"), lambda a: abs((a[-1]["counted"] - a[0]["counted"]) / (a[-1]["t"] - a[0]["t"]) - 500) < 1))
_shows("G2-idle", "two needles on one scale: the engine's idle hardly off its stop, the starter's about thirty times as far round")(_both(_flips("thirtyfold"), lambda a: TIMES[0] <= a[-1]["rpm"] / a[-1]["idle"] <= TIMES[1] and all(r["events"]["past"] for r in a)))
_shows("G3-switchoff", "the contact opening and the current dying while the teeth stay in mesh and are driven on")(lambda a: a[0]["events"]["contact"] and not a[-1]["events"]["contact"] and a[-1]["amps"] == 0 and all(r["tp"] > G.TOUCH + 6 and r["back"] == (0.0, 1.0) for r in a) and _in_mesh(a))
_shows("H1-clutch", "the clutch sawn across, turning as one")(lambda a: a[0]["set"] == "clutch" and np.abs(_step(a, "pin") - _step(a, "shell")).max() < 1e-6)
_shows("H2-lock", "a roller rolling into the narrow end and jamming, and the race going with the shell")(_both(_flips("jammed"), lambda a: abs(_step(a, "pin")[-1] - _step(a, "shell")[-1]) < 1e-6 and _step(a, "free").max() <= 1e-9))
_shows("H3-free", "the rollers leaving the narrow end, the race running ahead of the shell")(_both(_flips("rolling"), lambda a: _step(a, "pin")[-1] > 2 * _step(a, "shell")[-1] > 0))
_shows("I1-letgo", "the switch turning back and its current ending")(_both(_flips("let_go"), lambda a: a[0]["amps"] == 1 and a[-1]["amps"] == 0))
_shows("I2-cutout", "the plunger letting go, the contact opening, the running engine's ring driving the teeth ahead of the shaft")(_both(_overrun, lambda a: a[0]["events"]["contact"] and not a[-1]["events"]["contact"] and a[-1]["amps"] == 0 and a[0]["tc"] == G.FULL and abs(a[-1]["tc"] - I2_END) < 0.05))
_shows("I3-spring", "the spring drawing the gear out of the ring and home, the engine's ring turning on and the gear running down")(_both(_flips("returned"), _overrun, lambda a: _step(a, "tp").max() <= 1e-9, lambda a: _step(a, "pin")[-1] < 0.1 * STEP))
_shows("J1-pinion", "the little gear by itself, at work")(_geared)
_shows("J2-ring", "the big ring, at work")(_geared)
_shows("J3-clutch", "the open clutch, whole")(lambda a: all({"Clutch open", "Pinion", *ROLLERS} <= r["parts"] for r in a))
_shows(WIDE, "the opening's car again, cranked, then running by itself")(_both(_flips("running"), lambda a: a[0]["set"] == "car" and a[0]["parts"] == MANIFEST[HOOK]))
_shows("J5-gears", "the whole train, the drive running through it")(_both(_geared, lambda a: a[-1]["drive"][1] > 0.99))
_shows("J6-win", "the rollers free, the race running ahead")(_both(_flips("rolling"), lambda a: _step(a, "pin")[-1] > 2 * _step(a, "shell")[-1] > 0))
_shows(LOOP, "the car cranked again, the first frame's own state, no card")(lambda a: a[0]["events"]["running"] and a[-1]["shake"] == 1.0 and not any(r["card"] for r in a))


def visible_action(rows=None):
    """What is said is what happens in its shot, read from the frames' own numbers."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    by = {}
    for r in rows:
        by.setdefault(r["segment"], []).append(r)
    problems = [f"{label} does not show {what}" for label, (what, ok) in ACTION.items() if not by.get(label) or not ok(by[label])]
    problems += [f"{s['label']} has no rule" for s in SHOTS if s["label"] not in ACTION]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


# what repeats round a wheel, and which objects draw it: (number, state's angle, its objects)
REPEATS = {"little gear": (G.Z1, "pin", ("Pinion",)), "ring": (G.Z2, "ring", ("Ring gear",)), "armature": (G.SLOTS, "arm", ("Armature", "Armature copper", "Commutator")), "sun": (G.ZS, "arm", ("Sun shaft",)), "planets": (G.ZP, "shaft", PLANETS), "rollers": (G.N_ROLL, "shell", ("Clutch open", "Shell slice"))}


def no_strobe(rows=None):
    """No toothed or slotted wheel is drawn turning by more than a quarter of the way from one tooth to the next between two frames of a shot.
    (A wheel that is faster is not drawn tooth by tooth: its blur stands in the shot's list instead, or its teeth have been dissolved.)"""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    share = {k: 0.0 for k in REPEATS}
    for a, b in zip(rows, rows[1:]):
        if a["segment"] != b["segment"]:
            continue
        for k, (n, key, objs) in REPEATS.items():
            if not any(o in b["parts"] for o in objs) or (k in ("little gear", "ring") and "Ring blur" in b["parts"] and b["haze"] >= 0.98):
                continue
            step = abs(b[key] - a[key]) * (abs(1 - G.ZA / G.ZP) if k == "planets" else 1.0)
            share[k] = max(share[k], step * n / 360.0)
    problems = [f"the {k} turns {v:.2f} of a tooth's spacing in a frame" for k, v in share.items() if v > sim.STEP_SHARE + 1e-9]
    return dict(status="FAIL" if problems else "PASS", problems=problems, share={k: round(v, 3) for k, v in share.items()})


def slow_motion() -> dict:
    """The cutaway's declared slow motion: the crank at 150 rpm drawn 55 times slower, in teeth a frame, beside what is drawn."""
    asked = sim.CRANK_RPM / sim.SLOW * G.Z2 / 60.0 / FPS
    return dict(slow=sim.SLOW, crank_rpm=sim.CRANK_RPM, ring_teeth_a_frame=round(asked, 4), drawn=round(sim.RING_STEP / G.PITCH2, 4))


def manifest_check(rows=None) -> dict:
    """Every shot has its list, no shot shows anything else, nothing is listed that cannot be placed, and what a shot is about is on its list."""
    problems = [f"no list for {s['label']}" for s in SHOTS if not MANIFEST.get(s["label"])] + [f"a list for a shot that is not there: {k}" for k in MANIFEST if k not in {s["label"] for s in SHOTS}]
    known = set(G.parts()) | set(C.parts())
    problems += [f"{k} lists {n!r}, which is no part" for k, v in MANIFEST.items() for n in v if n not in known]
    for s in segments():
        for f in {_frames(s)[0], _frames(s)[len(_frames(s)) // 2], _frames(s)[-1]}:
            st = frame_state(f)
            placed = set(sim.pose(st))
            if placed != MANIFEST[s["label"]]:
                problems.append(f"{s['label']} frame {f}: {sorted(placed ^ MANIFEST[s['label']])[:4]} not as listed")
            if not sim.group(st, st["subject"][0]):
                problems.append(f"{s['label']} is about the {st['subject'][0]} and lists none of it")
    return dict(status="FAIL" if problems else "PASS", problems=problems, parts={k: len(v) for k, v in MANIFEST.items()})


def drift_time(frame, segment):
    return (frame - frame_count() if segment in (WIDE, LOOP) else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same camera, light and state, the car's body one step back on its own swing."""
    from .starter_pinion_say_show import project

    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if a["cam"]["loc"] != b["cam"]["loc"] or a["cam"]["target"] != b["cam"]["target"] or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.002:
        problems.append("the camera jumps")
    if a["parts"] != b["parts"] or a["set"] != b["set"] or a["card"] or any(abs(a[k] - b[k]) > 1e-9 for k in ("lamp", "shake", "xray", "sweep")):
        problems.append("the opening's scene is not the last one")
    pts = [project(s["cam"], C.verts("Car body") @ m[:3, :3].T + m[:3, 3])[0] for s in (a, b, c) for m in [sim.pose(s)["Car body"]]]
    steps = [float(np.linalg.norm(q - p, axis=1).max()) / 2 for p, q in zip(pts, pts[1:])]
    if steps[0] > 1.6 * steps[1] + 0.6:
        problems.append(f"the car jumps {steps[0]:.2f} px at the 540 px seam, {steps[1]:.2f} px a frame later")
    whole = all(abs(k - round(k)) < 1e-12 for k in (BODY_CYCLES, CRANK_CYCLES))
    if not whole:
        problems.append("the body's swing is no whole number of cycles")
    return dict(status="FAIL" if problems else "PASS", problems=problems, car_px=[round(v, 2) for v in steps], body_cycles=BODY_CYCLES)


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .starter_pinion_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]} for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def real_car_first():
    """Frame 0 is the whole real car in its drive, not a part on a bench; the cutaway comes with the second shot."""
    a, b = SHOTS[0], SHOTS[1]
    st = frame_state(0)
    problems = []
    if a["label"] != HOOK or a["subject"] != "car" or a["close"] or st["set"] != "car" or set(st["parts"]) & (set(G.parts()) - {"Bench"}):
        problems.append("the first shot is not the real car by itself, wide")
    if b["label"] != "A2-dive" or not {"Front half", "Clutch open", "Ring gear", "Pinion"} <= MANIFEST[b["label"]] or not b["close"]:
        problems.append("the second shot does not go into the starter's cutaway")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def _frames(s):
    return [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]


def part_closeup():
    from benchmarks import hook_gate

    from .starter_pinion_say_show import box01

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
    from .starter_pinion_say_show import box01

    top, problems, out = 1 - 1160 / 1920, [], {}
    for s in segments():
        name = s["shot"]["subject"] or s["shot"]["part"]["name"]
        fs = _frames(s)
        st = frame_state(fs[int(0.6 * len(fs))])
        b = box01(st, name)
        lo, hi = max(0.0, b[2]), min(1.0, b[3])
        share = 1.0 if lo >= top else max(0.0, (hi - top) / max(hi - lo, 1e-6))
        out[s["label"]] = round(share, 2)
        if share < 0.60:
            problems.append(f"{s['label']}: only {share:.0%} of the {name} is above the captions")
        if st["card"] and s["shot"]["part"]:
            w = max(0.0, min(b[1], CARD_BOX[1], 1.0) - max(b[0], CARD_BOX[0], 0.0)) * max(0.0, min(hi, CARD_BOX[3]) - max(lo, CARD_BOX[2]))
            area = max(1e-9, (min(1.0, b[1]) - max(0.0, b[0])) * (hi - lo))
            if w / area > 0.10:
                problems.append(f"{s['label']}: its card stands over {w / area:.0%} of the {name}")
    return dict(status="FAIL" if problems else "PASS", problems=problems, above=out)


def first_second():
    from benchmarks import hook_gate

    return hook_gate.first_second(cards(), first_word_s())


# the moment a shot is looked at: a word, which of them, and seconds after its start (every other shot: 62 % of the way through)
MOMENTS = {"A2-dive": ("how", 1, 0.45), "B3-teeth": ("thirty", 1, 0.25), "C1-ratio": ("one", 1, 0.22), "C3-six": ("six", 1, 0.35), "D1-meet": ("meet", 1, 0.22), "D2-play": ("millimeters", 1, 0.45), "D3-headon": ("hit", 1, 0.06), "E1-solenoid": ("pushing", 1, 0.20), "E2-turns": ("turns", 1, 0.25),
           "E3-drop": ("in", 1, 0.10), "E4-helix": ("home", 1, 0.15), "F1-fire": ("faster", 1, 0.30), "F2-drag": ("drag", 1, 0.30), "F3-30k": ("rpm", 1, 0.25), "G2-idle": ("idle", 1, 0.10), "G3-switchoff": ("unbolt", 1, 0.20), "H2-lock": ("way", 1, 0.10), "H3-free": ("free", 1, 0.40), "I1-letgo": ("go", 1, 0.25),
           "I2-cutout": ("out", 1, 0.20), "I3-spring": ("back", 1, 0.20), "J1-pinion": ("pinion", 1, 0.25), "J2-ring": ("gear", 1, 0.10), "J3-clutch": ("clutch", 1, 0.20), "J6-win": ("win", 1, 0.15)}


def still_frames():
    """(frame, label): frame 0's picture, frame 1's, each moment something opens, closes or stops, one look at every other shot, the last frame."""
    out = [(1, HOOK)]
    for s in segments():
        fs, m = _frames(s), MOMENTS.get(s["label"])
        f = round((word_at(s["lines"][0], m[0], m[1]) + m[2]) * FPS) if m else fs[int(0.62 * len(fs))]
        f = 0 if s["label"] == HOOK else frame_count() - 1 if s["label"] == LOOP else f
        out.append((min(max(f, fs[0]), fs[-1]), s["label"]))
    return sorted(out)


GATES = (pace, real_car_first, opening_hook, first_second, part_closeup, caption_clear, scene_alignment, visible_action, manifest_check, no_strobe, loop_seam)


def validate():
    return {fn.__name__: fn() for fn in GATES}


if __name__ == "__main__":
    from . import starter_pinion_say_show

    checks = validate()
    said = starter_pinion_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(starter_pinion_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
