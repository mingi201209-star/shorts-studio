"""EP.79. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then."""

from __future__ import annotations

import functools
import json
import math
import re
from pathlib import Path

import numpy as np

from . import sync_geom as G
from . import sync_sim as sim
from .build_audio import spoken_text

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep79-audio"
REVEAL, LOOP = "G3-reveal", "G4-loop"
TRANS_FRAMES = 3
GAP_S, LEAD_S, TAIL_S = 0.22, 0.06, 1.20  # build_audio's own
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.39  # Andrew, fitted to EP.73's nine recorded lines: seconds a letter, a tightened pause, the rest between lines


def estimated() -> bool:
    """Whether the film still runs on the plan's estimated words (no recording built yet)."""
    return not (AUDIO_DIR / "audio-validation.json").exists()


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
    from benchmarks.synchronizer.build_audio import onset_words, tighten_words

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
    """The k-th time a line says a word: the whole word, or a piece of one as say_show counts them ("lock" in "lock-up", "5" in "2.5")."""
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
    if isinstance(st, int):
        return max(0.0, line_starts()[st - 1] - 0.06)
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
    return [{"text": txt, "t0": at(a), "t1": min(at(e), film_seconds())} for txt, a, e in CARDS]


@functools.lru_cache(maxsize=None)
def segments() -> tuple:
    tt = [at(s["cue"]) for s in SHOTS] + [total_seconds()]
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"), "shot": s, "index": i,
                  "reveal": s["label"] == REVEAL} for i, s in enumerate(SHOTS))


def _t(ref, t0: float, t1: float) -> float:
    if ref == "start":
        return t0
    if ref == "end":
        return t1
    if ref == "last":
        return (frame_count() - 1) / FPS
    if isinstance(ref, tuple) and ref and ref[0] == "w":
        return word_at(ref[1], ref[2], ref[3]) + ref[4]
    return t0 + float(ref)


ease = _ease = sim.ease


def _fx(segs, i: int, f: int) -> dict:
    seg, t = segs[i], f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "trans": None, "draw": []}
    spec = sh.get("circle")
    if spec:
        a = _t(spec[0], seg["t0"], seg["t1"])
        if a <= t < seg["t1"] + 1e-9:
            fx["draw"].append({"kind": "circle", "on": spec[1], "progress": round(_ease((t - a) / 0.32), 5), "age": round(t - a, 4)})
    if i + 1 < len(segs) and sh.get("out"):
        k = int(math.floor(segs[i + 1]["t0"] * FPS - 1e-9)) - f
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": sh["out"], "side": "out", "adjacent": f + k + 1, "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    if i > 0 and segs[i - 1]["shot"].get("out"):
        k = f - int(math.ceil(seg["t0"] * FPS - 1e-9))
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": segs[i - 1]["shot"]["out"], "side": "in", "adjacent": f - k - 1, "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    return fx


# ---------------------------------------------------------------- cameras


def look(station, aim, az, el, width, lift=0.0, roll=0.0, away=2.6):
    """A camera on a station's point (units): az degrees round from straight in front of the cut (positive: toward the gearbox's side), el
    degrees up, its picture width units across at the aim, standing `away` widths off; the aim sits lift of the picture's height above its
    middle (the captions take the lower third)."""
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    k = G.MM * G.SCALE
    at = G.world(station, aim) - up / np.linalg.norm(up) * lift * width * k * 16 / 9
    loc = at + away * width * k * d
    return dict(loc=tuple(round(float(v), 6) for v in loc), target=tuple(round(float(v), 6) for v in at), lens=round(36 * away, 4), fstop=0.0, roll=roll)


def shot(label, cue, cam, card="", part=None, push=0.05, close=None, card_at=None, card_to=None, subject=None, out=None, roll=0.0):
    return dict(label=label, cue=cue, lines=[1 if cue == 0.0 else cue[0]], cam=dict(cam, roll=roll), card=card, card_at=card_at or cue, card_to=card_to, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=None, push=push, close=bool(part) if close is None else close)


OPEN_AIM, OPEN_AZ, OPEN_EL, OPEN_W, OPEN_LIFT, OPEN_ROLL = (12, 0, 0), -20, 9, 134, -0.035, 8.0
OPEN_MOVE = dict(push=0.03, turn=1.5, back=0.03, turn_back=-1.5)  # a slow push of 3 percent, and the same coming into the seam


def opening(tau, before, after):
    """The first shot's camera tau seconds after frame 0, and the last shots' (tau below 0): one move that stands still for the two frames
    round the seam, so that the loop is no cut."""
    g = (max(0.0, abs(tau) - 0.09) / ((after if tau > 0 else before) - 0.09)) ** 1.35
    m = OPEN_MOVE
    cam = look("unit", OPEN_AIM, OPEN_AZ + g * (m["turn"] if tau > 0 else m["turn_back"]), OPEN_EL, OPEN_W, OPEN_LIFT, OPEN_ROLL)
    cam["lens"] = round(cam["lens"] * (1 + (m["push"] if tau > 0 else -m["back"]) * g), 5)
    return cam


OPEN = look("unit", OPEN_AIM, OPEN_AZ, OPEN_EL, OPEN_W, OPEN_LIFT, OPEN_ROLL)
NAME_CARD = "SYNCHRONIZER"
SHOTS = [
    shot("A1-hook", 0.0, OPEN, "0.27 SEC", push=0.0, subject="synchronizer", card_to=(1, "end", "grind"), roll=OPEN_ROLL),
    shot("A2-snap", (1, "seconds"), look("unit", (-2, 0, 24), 13, 7, 82, 0.015), part="blocker ring", push=0.08),
    shot("B1-gearbox", (2,), look("unit", (4, 0, 0), 38, 11, 150, 0.03), subject="gear", push=0.06),
    shot("B2-gap", (2, "at"), look("unit", (0, -40, 2), -24, 13, 72, 0.06), subject="dog teeth", close=True),
    shot("B3-clash", (2, "shove"), look("unit", (1, -44, -9), 6, 17, 46, 0.07), subject="dog teeth", close=True, push=0.08),
    shot("C1-press", (3,), look("unit", (-12, 0, 14), 26, 11, 94.3, 0.06), part="blocker ring", push=0.08),
    shot("C2-friction", (3, "friction"), look("unit", (0, 0, 22), -24, 9, 74, 0.05), part="blocker ring"),
    shot("C3-blocker", (3, "that's"), look("show", (-4, 0, 4), -52, 14, 128, 0.0), "BLOCKER RING", part="blocker ring", push=0.08),
    shot("D1-holdback", (4,), look("unit", (-10, 0, 8), -30, 13, 134, 0.05), subject="shift sleeve", push=0.07),
    shot("D2-roof", (4, "its"), look("unit", (-3, -44, -10), -7, 19, 33.3, 0.07), part="roof teeth"),
    shot("D3-push", (4, "push"), look("unit", (-12, 10, 22), 22, 32, 104, 0.13), part="blocker ring", push=0.08),
    shot("D4-nopass", (4, "and"), look("unit", (-4, -44, -10), -20, 15, 33.3, 0.05), part="roof teeth"),
    shot("D5-letsgo", (4, "speeds"), look("unit", (0, -44, -10), 9, 17, 34.4, 0.05), part="roof teeth", push=0.04),
    shot("D6-sleeve", (4, "that's"), look("unit", (-6, 0, -4), -33, 14, 126, -0.06), "SHIFT SLEEVE", part="shift sleeve", push=0.06),
    shot("E1-notenough", (5,), look("unit", (4, 0, 22), 20, 8, 72, 0.05), part="gear cone"),
    shot("E2-addring", (5, "add"), look("unit", (-8, 0, 18), -22, 10, 82.4, 0.06), part="intermediate ring", push=0.08),
    shot("E3-rig", (5, "on"), look("rig", (-4, 0, -8), 8, 11, 286, 0.05), subject="test rig"),
    shot("E4-mass", (5, "five"), look("rig", (67, -61, -12), 40, 14, 212, 0.05), subject="inertia disc", close=True),
    shot("E4-027", (5, "in"), look("rig", (30, 0, -4), 14, 8, 170, 0.05), subject="gap dial", close=True, push=0.06),
    shot("E5-intermediate", (5, "that's"), look("show", (-4, 0, 4), 47, 14, 112, 0.02), "INTERMEDIATE RING", part="intermediate ring", push=0.08),
    shot("F1-clutch", (6,), look("clutch", (-3, 0, 12), -17, 9, 74, 0.03), subject="clutch", push=0.05),
    shot("F2-release", (6, "a"), look("clutch", (10, 0, 35), -20, 10, 38.5, 0.12), part="pressure plate"),
    shot("F3-gap", (6, "it"), look("clutch", (5, 0, 47), -17, 10, 24, 0.0), part="air gap", push=0.08),
    shot("F4-drag", (6, "or"), look("clutch", (12, 0, 24), -22, 11, 50, 0.05), subject="friction disc", push=0.07),
    shot("F5-grind", (6, "and"), look("unit", (-2, -44, -10), 12, 18, 36.5, 0.07), part="roof teeth", push=0.08),
    shot("G1-flash1", (7,), look("unit", (-4, 0, 22), 17, 8, 62, 0.05), part="blocker ring", push=0.10),
    shot("G2-flash2", (7, "an"), look("unit", (-4, 0, 20), -18, 9, 66, 0.05), part="intermediate ring", push=0.08),
    shot(REVEAL, (7, "0.27"), OPEN, NAME_CARD, push=0.0, subject="synchronizer", card_at=(7, "that's"), card_to=(7, "end", "synchronizer"), roll=OPEN_ROLL),
    shot(LOOP, (7, "now"), OPEN, push=0.0, subject="synchronizer", roll=OPEN_ROLL),
]
CARDS = [(s["card"], s["card_at"], s["card_to"] or nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CARDS += [("0.27 SEC", (5, "0.27"), (5, "0.27", 1, 1.15)), ("0.050 IN", (6, "0.050-inch"), (6, "or"))]
CARDS.sort(key=lambda c: (0.0,) if c[1] == 0.0 else (at(c[1]),))
CAPTION_LOW = tuple(s["label"] for s in SHOTS)
ONE_MOVE = (LOOP,)  # no cut: the reveal's own camera and motion run on after the name


# ---------------------------------------------------------------- the dials' places


def corner(cam, station, px, py, radius, y=100.0, side=0):
    """A dial that is seen at (px, py) of the 1080 x 1920 picture, `radius` pixels large, standing in the plane y (units; behind the bench's
    unit by default) and turned to the lens: (x, y, z, degrees about the upright, its size, how far its arm reaches to a post past the picture's
    edge: 0 on its own post, else toward `side`), in the station's units."""
    eye, k = np.asarray(cam["loc"], float), G.MM * G.SCALE
    f = np.subtract(cam["target"], eye)
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    up, a = np.cross(r, f), math.radians(cam.get("roll", 0.0))
    r, up = math.cos(a) * r + math.sin(a) * up, math.cos(a) * up - math.sin(a) * r
    lens = 1080 * cam["lens"] / 36
    d = f + (px - 540) / lens * r + (960 - py) / lens * up
    base = G.world(station)
    far = (base[1] + y * k - eye[1]) / d[1]
    p = (eye + far * d - base) / k
    to = eye - (eye + far * d)
    return tuple(round(float(v), 5) for v in (*p, math.degrees(math.atan2(to[0], -to[1])), radius * far / lens / (G.DIAL_R * k), side and side * ((1080 - px if side > 0 else px) + 160) * far / lens / k))


DIALS = {  # shot: ((which, px, py, radius px, plane, the side its arm comes from),)
    "A1-hook": (("dial", 800, 190, 138, 100.0),), "A2-snap": (("dial", 800, 190, 138, 100.0),), "B1-gearbox": (("dial", 250, 300, 170, 100.0),), "B2-gap": (("dial", 845, 300, 185, -71.0, 1),),
    "C2-friction": (("dial", 250, 185, 148, 100.0),), "D4-nopass": (("dial", 845, 300, 185, -65.0, 1),), "D5-letsgo": (("dial", 235, 300, 185, -59.0, -1),), "E1-notenough": (("dial", 235, 168, 140, 140.0),),
    "E3-rig": (("dial", 760, 330, 175, 100.0),), "E4-027": (("dial", 290, 1010, 165, -165.0, -1), ("timer", 790, 1010, 165, -165.0, 1)),
}
DIALS[REVEAL] = DIALS[LOOP] = DIALS["A1-hook"]


@functools.lru_cache(maxsize=None)
def props(label) -> tuple:
    cam = next(s for s in SHOTS if s["label"] == label)["cam"]
    set_ = SET_OF.get(label, "unit")
    return tuple((kind, *corner(cam, set_, *where)) for kind, *where in DIALS.get(label, ()))


# ---------------------------------------------------------------- one frame

REST = dict(spin_s=0.0, index=0.0, travel=0.0, apart=0.0, steel=0.0, press=0.0, heat=0.0, wear=0.0, left=0.0, right=0.0, sweep=0.0, open=0.0, blade=-15.0, ring="single", window=False, engraved=False, thrown=(), props=(), hide=())
ACTS = ("spin_s", "index", "travel", "apart", "steel", "press", "heat", "wear", "left", "right", "sweep", "open", "blade")
# (numbers in every frame's record, checked against the timeline by the assembly.) spin, spin_s: degrees the gear and the shaft's side have turned (in the clutch: the engine
# and the friction disc); index: how far the ring has been dragged round against the hub; travel: the sleeve's, from neutral; apart: how far the hub's side stands off along the
# shaft; steel: how far the intermediate ring is from its seat; press: how far the ram drives the fork's rail on, 0..1 of G.PUSH; heat: the cone's temper colour; wear: the ring's; left, right: the gear's
# and the shaft's needles; sweep: the timer's hand; open: how far the clutch's plate has lifted; blade: the feeler's tip behind the cut

FAST, SLOW = 0.80, 0.40  # where the needles stand: the gear spins twice as fast as the shaft it has to join
SNAP_S = 0.27  # the needles meet in the rig's own time
PART_S = 0.90  # and part again over this, after the last word, for the first frame
PART_WAY = 0.45  # of the clutch's gap: a clutch that doesn't fully release (0.30 was 11 px in the picture, too little to read: review 2)
BLADE = (-15.0, 6.0)  # the feeler's tip before and after: out of the picture, home in the gap
SET_OF = {"C3-blocker": "show", "E5-intermediate": "show", "E3-rig": "rig", "E4-mass": "rig", "E4-027": "rig", "F1-clutch": "clutch", "F2-release": "clutch", "F3-gap": "clutch", "F4-drag": "clutch"}
SLOWED = {"B3-clash": 0.62, "D2-roof": 0.30, "D4-nopass": 0.30, "D5-letsgo": 0.36, "D6-sleeve": 0.70, "F5-grind": 0.45, "G1-flash1": 0.7, "G2-flash2": 0.7}  # slower still where teeth are read close
NO_FORK = ("fork", "fork_rail", "actuator")
NO_FEELER = ("feeler", "feeler_stand")
CLASH_AT = sim.clash_at(G.PITCH / 2)  # the first touch: roof on roof


@functools.lru_cache(maxsize=None)
def gear_step() -> float:
    """Degrees a film frame the gear is drawn turning: a whole and even number of teeth over the film, the shaft half as many."""
    n = frame_count()
    k = 2 * round(n * sim.GEAR_STEP / G.PITCH / 2)
    return k * G.PITCH / n


def gained(n: float, over: float, more: float) -> float:
    """Frames won, n frames after the pace starts to rise by `more` (a share of itself) over `over` frames."""
    v = max(0.0, min(1.0, n / over))
    return more * (over * (v ** 3 - v ** 4 / 2) + max(0.0, n - over))


def _set_state(label, t, t0, t1) -> dict:
    """What has happened by film second t in this shot."""
    s = dict(REST, set=SET_OF.get(label, "unit"), props=props(label), left=FAST, right=SLOW)
    n, step = clock_of(label, t) if label in OPENS else (t - t0) * FPS, gear_step() * SLOWED.get(label, 1.0)

    def go(line, word, k=1, lead=-0.05, over=0.35):
        return ease((t - word_at(line, word, k) - lead) / over)

    def turns(meet=None, over=SNAP_S):
        """The gear at twice the shaft's pace, until it is dragged down to it over `over` seconds from film second `meet`."""
        s.update(spin_s=0.5 * step * n, turned=step * n)
        if meet is not None:
            k = ease((t - meet) / over)
            s.update(left=FAST + (SLOW - FAST) * k, turned=step * (n - gained((t - meet) * FPS, over * FPS, 0.5)))

    def indexed(start, over=0.22):
        """The ring dragged round to its stop; the sleeve comes up to it and is stopped on its roofs."""
        i = G.INDEX * ease((t - start) / over)
        s.update(index=i, travel=4.0 * ease((t - start) / over) + (sim.BLOCKED - 4.0) * ease((t - start - over) / 0.16))

    held = dict(index=G.INDEX, travel=sim.BLOCKED)
    turns()
    if label in OPENS:
        s.update(held, ring="double", heat=0.6)
        if label != "A1-hook":  # (the gear is dragged down on the number, and let go again once the last word is over)
            meet, part = word_at(7, "0.27") + 0.10, word_end(7, "grind") + 0.05
            lost = lambda x: gained((x - meet) * FPS, SNAP_S * FPS, 0.5) - gained((x - part) * FPS, PART_S * FPS, 0.5)  # noqa: E731
            s.update(left=FAST + (SLOW - FAST) * (ease((t - meet) / SNAP_S) - ease((t - part) / PART_S)), turned=step * (n - lost(t) + lost(film_seconds())))
    elif label == "A2-snap":
        turns(word_at(1, "seconds") + 0.22)
        s.update(held, ring="double", heat=0.6)
    elif label in ("B1-gearbox", "B2-gap"):
        s.update(ring="none", window=label == "B2-gap")
    elif label == "B3-clash":  # shoved in with no ring: each of the gear's teeth that comes by throws it back
        reach = ease((t - word_at(2, "shove") + 0.06) / ((word_at(2, "clash") - word_at(2, "shove") + 0.08) / 0.634)) * CLASH_AT / 0.698
        s.update(ring="none", window=True, wanted=reach, travel=min(reach, sim.clash_at(s["turned"] - s["spin_s"])))
    elif label == "C1-press":
        s.update(hide=NO_FORK, apart=sim.APART * (1 - ease((t - t0 - 0.25) / (word_at(3, "presses") + 0.20 - t0 - 0.25))))
    elif label == "C2-friction":
        a, b = word_at(3, "drags"), word_at(3, "speed")
        turns(a, b + 0.30 - a)
        indexed(t0 + 0.02)
        s.update(heat=0.5 * ease((t - a) / (b - a)))
    elif label in ("C3-blocker", "E5-intermediate"):
        s.update(ring="single" if label[0] == "C" else "double", spin_s=0.42 * step * n)
    elif label == "D1-holdback":
        s.update(index=G.INDEX, window=True, heat=0.3, travel=sim.BLOCKED * ease((t - t0 - 0.05) / (word_at(4, "holds") + 0.18 - t0 - 0.05)))
    elif label == "D2-roof":
        b = word_at(4, "block")
        indexed(b - 0.30)
        s.update(window=True, heat=0.5)
    elif label == "D3-push":
        w = go(4, "push", 1, -0.02, 0.30)
        s.update(held, window=True, press=w, heat=0.5 + 0.5 * go(4, "grips", 1, -0.12, 0.40))
    elif label == "D4-nopass":
        rock = 0.5 * math.sin(2 * math.pi * 3.1 * (t - t0))
        s.update(held, window=True, press=1.0, heat=1.0, spin_s=s["spin_s"] + rock)
    elif label == "D5-letsgo":
        turns(word_at(4, "speeds") + 0.02)
        i = G.INDEX * (1 - go(4, "lets", 1, -0.04, 0.24))
        reach = sim.BLOCKED + (14.0 - sim.BLOCKED) * go(4, "go", 1, -0.10, 0.42)
        x = min(reach, sim.blocked_at(i) or reach)
        s.update(window=True, index=i, travel=x, press=pushed(x), heat=1.0 - 0.7 * ease((t - t0) / (t1 - t0)))
    elif label == "D6-sleeve":  # (their teeth stand between each other's now: gear and shaft turn as one)
        s.update(left=SLOW, turned=s["spin_s"], travel=14.0 + (sim.FULL - 14.0) * ease((t - t0 - 0.06) / 0.34), heat=0.2)
    elif label == "E1-notenough":
        s.update(held, press=1.0, heat=0.60 * ease((t - t0) / (word_at(5, "grip") - t0)) + 0.40 * go(5, "grip", 1, -0.10, 0.36), left=FAST - 0.15 * ease((t - t0) / (t1 - t0)), engraved=True)
    elif label == "E2-addring":
        s.update(ring="double", hide=NO_FORK, steel=14.0 * (1 - go(5, "add", 1, 0.02, 0.50)), apart=sim.APART * (1 - ease((t - word_at(5, "ring") + 0.05) / 0.62)))
    elif label in ("E3-rig", "E4-mass"):  # (the smaller test's plate comes in where the two are compared)
        s.update(held, ring="double", heat=0.3, hide=("small_disc", "small_stand") if label == "E3-rig" else ())
    elif label == "E4-027":
        a = word_at(5, "0.27") + 0.06
        turns(a)
        s.update(held, hide=("small_disc", "small_stand"), ring="double", heat=0.5, sweep=G.TIMER_STOP * max(0.0, min(1.0, (t - a) / SNAP_S)))
    elif label == "F1-clutch":
        s.update(hide=NO_FEELER, spin_s=s["turned"])
    elif label == "F2-release":  # the plate lifts not quite half of the way: too little, and the disc turns on with the engine
        s.update(hide=NO_FEELER, open=PART_WAY * go(6, "fully", 1, -0.05, 0.30), spin_s=s["turned"])
    elif label == "F3-gap":  # now the whole way: the disc runs down, the engine after it, and only then the blade goes in
        a = word_at(6, "it") + 0.11
        s.update(open=PART_WAY + (1 - PART_WAY) * ease((t - a) / 0.26), turned=step * (n - gained((t - a - 0.28) * FPS, 0.44 * FPS, 1.0)), spin_s=step * (n - gained((t - a - 0.10) * FPS, 0.30 * FPS, 1.0)),
                 blade=BLADE[0] + (BLADE[1] - BLADE[0]) * ease((t - word_at(6, "0.050-inch") - 0.46) / 0.90))
    elif label == "F4-drag":  # the plate comes back until it touches: the disc is dragged along again
        s.update(hide=NO_FEELER, open=1.0 - ease((t - t0) / 0.36), spin_s=step * gained(n - 0.22 * FPS, 6.0, 1.0))
    elif label == "F5-grind":  # the ring is hammered back and forth under the sleeve's roofs, and sheds chips
        index = lambda x: G.INDEX - 1.5 * abs(math.sin(2 * math.pi * 3.1 * (x - t0)))  # noqa: E731
        i, first = index(t), word_at(6, "grinds") - 0.06
        chips = []
        for k in range(G.CHIPS):
            born = first + 0.085 * k
            off = born + 0.14
            chips.append((ease((t - born) / 0.14), max(0.0, t - off), 0.5 * step * (off - t0) * FPS + index(off)))
        x = sim.blocked_at(i)
        s.update(window=True, index=i, travel=x, press=pushed(x), heat=1.0, wear=go(6, "grinds", 1, -0.06, 0.24), thrown=tuple(chips))
    elif label == "G1-flash1":
        s.update(held, heat=0.3 + 0.7 * ease((t - t0) / 0.5), press=1.0)
    elif label == "G2-flash2":
        s.update(ring="double", hide=NO_FORK, steel=6.0 * (1 - ease((t - t0 - 0.08) / 0.30)), apart=sim.APART * (1 - ease((t - t0 - 0.20) / 0.55)))
    return s


OPENS = ("A1-hook", REVEAL, LOOP)


def pushed(travel) -> float:
    """How far the ram still stands ahead of a sleeve that gives way under it (press): it holds its own place, G.PUSH past the block."""
    return max(0.0, min(1.0, 1.0 - (travel - sim.BLOCKED) / G.PUSH))


def clock_of(label, t) -> float:
    """Frames since frame 0; the last two shots count down to it: their wheels meet the first shot's."""
    f = t * FPS
    return f - frame_count() if label in (REVEAL, LOOP) else f


def beside(f, g, segs=None) -> tuple:
    """(frame, shot's index) that motion blur reads for g = f - 1 or f + 1: this shot's own motion run on past its cut, and the film's
    last frame beside its first (they are one motion: loop_seam)."""
    segs = segs or segments()
    n = frame_count()
    if not 0 <= g < n:
        return g % n, None
    return g, next(s["index"] for s in reversed(segs) if s["t0"] <= f / FPS + 1e-9)


def frame_state(f, segs=None, shot_index=None):
    """The film at frame f; shot_index holds a shot on past its own cut (its state is a closed form of time)."""
    segs = segs or segments()
    t = f / FPS
    seg = segs[shot_index] if shot_index is not None else next(s for s in reversed(segs) if s["t0"] <= t + 1e-9)
    sh, label = seg["shot"], seg["label"]
    t0, t1 = seg["t0"], seg["t1"]
    u = (t - t0) / (t1 - t0)
    st = _set_state(label, t, t0, t1)
    clock = round(clock_of(label, t), 6)
    st.update(spin=st.pop("turned"))
    wanted = st.pop("wanted", 0.0)
    if label in ("A1-hook", REVEAL, LOOP):
        cam = opening(clock / FPS, segs[-1]["t1"] - segs[-2]["t0"], segs[0]["t1"] - segs[0]["t0"])
    else:
        cam = dict(sh["cam"])
        cam["lens"] = round(cam["lens"] * (1 + sh["push"] * u), 5)
    st.update(frame=f, clock=clock, segment=label, t=t, film_t=t, u=u, cam=cam, part=sh["part"], subject=(sh["subject"] or sh["part"]["name"],),
              card=None, card_age=0.0, fx=_fx(segs, seg["index"], f))
    for c in cards():
        if c["t0"] - 1e-9 <= t < c["t1"] - 1e-9 and shot_index is None:
            st.update(card=c["text"], card_age=t - c["t0"])
    st["events"] = events(st, wanted)
    return st


def events(st, wanted=0.0) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    return dict(synced=abs(st["left"] - st["right"]) < 0.02, pushed=st["travel"] > 1.5, clash=wanted >= CLASH_AT and st["ring"] == "none", on_cone=st["apart"] < 0.5 and st["ring"] != "none", dragged=st["index"] > 3.0,
                blocked=st["index"] > 3.0 and st["travel"] > sim.BLOCKED - 0.1, pressed=st["press"] > 0.5, hot=st["heat"] > 0.75, unblocked=st["ring"] != "none" and st["index"] < 1.0 and st["travel"] > sim.BLOCKED + 1.0,
                engaged=st["travel"] > sim.FULL - 1.0 and st["ring"] != "none", steel_in=st["steel"] < 0.5, lifting=st["open"] > 0.15, released=st["open"] > 0.9, feeler_in=st["blade"] > 4.0, grinding=st["wear"] > 0.5, stopped=st["sweep"] >= G.TIMER_STOP - 1e-6)


# ---------------------------------------------------------------- gates

PARTS = ["blocker ring", "shift sleeve", "intermediate ring", "synchronizer"]
PAYOFF = ["synchronizer"]
SECONDS = (55.0, 60.0)  # the brief's


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds) + script["problems"]
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"{seconds:.1f} s, outside the brief's {SECONDS[0]:g}-{SECONDS[1]:g} s")
    if any(c in line for line in lines for c in "\u2014\u2013"):
        problems.append("a dash in the narration (it would be burned into the captions)")
    if any(NAME_CARD in c["text"] and c["t0"] < 0.70 * seconds for c in cards()):
        problems.append("a card gives the name away before the last 30 %")
    problems += [f"line {i}: a comma right after its first word" for i, line in enumerate(lines, 1) if line.split()[0].endswith(",")]
    cuts = 60 * (len(segs) - len(ONE_MOVE)) / seconds
    n = sum(len(line.split()) for line in lines)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if s["label"] not in ONE_MOVE and not 0.9 <= s["t1"] - s["t0"] <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.35:
        problems.append(f"part close-ups fill {close:.0%} of the film (at least 35 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, shots=len(segs), cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1),
                payoff_at=round(word_at(7, "synchronizer") / seconds, 3), seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1)
                if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drawn(r) -> dict:
    """The state a frame's record was drawn from: the timeline's at that frame, under the record's own camera and numbers."""
    return {**frame_state(r["frame"]), **{k: r[k] for k in ("cam", "spin", *ACTS)}}


def tooth_gap(r) -> float:
    """Units between the sleeve's roofs and the roofs they meet (the ring's; with no ring there the gear's), off the numbers a frame is drawn
    from; below nothing they would run into each other."""
    at_ = sim.clash_at(r["spin"] - r["spin_s"]) if r["ring"] == "none" else sim.blocked_at(r["index"])
    return math.inf if at_ is None else at_ - r["travel"]


def visible_action(rows=None):
    """What is said is what happens in its shot, read from the frames' own numbers."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    by = {}
    for r in rows:
        by.setdefault(r["segment"], []).append(r)
    problems = []

    def ev(name):
        return lambda a: not a[0]["events"][name] and a[-1]["events"][name]

    def all_of(*tests):
        return lambda a: all(t(a) for t in tests)

    def holds(name, value=True):
        return lambda a: all(r["events"][name] == value for r in a)

    def two_speeds(a):
        """The gear turns, on every frame, twice as far as the shaft, and both forward."""
        g, s = (np.diff([r[k] for r in a]) for k in ("spin", "spin_s"))
        return len(g) > 0 and s.min() > 0 and float(np.abs(g - 2 * s).max()) < 1e-6

    def dragged_down(a):
        """The gear never turns slower than the shaft, and at the end no faster; the needles run together with it."""
        g, s = (np.diff([r[k] for r in a]) for k in ("spin", "spin_s"))
        v = [r["left"] - r["right"] for r in a]
        return g[0] > 1.9 * s[0] and abs(g[-1] - s[-1]) < 1e-6 and (g - s).min() > -1e-6 and v[0] > 0.3 and abs(v[-1]) < 1e-6 and all(y <= x + 1e-9 for x, y in zip(v, v[1:]))

    def as_one(a):
        return float(np.abs(np.diff([r["spin"] - r["spin_s"] for r in a])).max()) < 1e-6 and np.diff([r["spin"] for r in a]).min() > 0

    def stopped_on_roofs(a):
        """The sleeve stands against the ring's roofs and does not get past, however hard it is pushed."""
        return all(0.0 <= tooth_gap(r) < 0.1 for r in a)

    def thrown_back(a):
        """It comes up to the gear's teeth and is thrown back by them, more than once, and never gets between them."""
        x = [r["travel"] for r in a]
        back = sum(1 for p, q, r in zip(x, x[1:], x[2:]) if q > p + 0.05 and r < q - 0.05)
        return max(x) < sim.FULL + 0.5 and back >= 2 and min(tooth_gap(r) for r in a) > -1e-6 and a[-1]["events"]["clash"]

    def lets_go(a):
        i, x = [r["index"] for r in a], [r["travel"] for r in a]
        first = next((k for k, r in enumerate(a) if r["events"]["synced"]), None)
        turned = next((k for k, v in enumerate(i) if v < G.INDEX - 0.01), None)
        moved = next((k for k, v in enumerate(x) if v > sim.BLOCKED + 0.1), None)
        return None not in (first, turned, moved) and first <= turned <= moved and min(tooth_gap(r) for r in a) > -1e-6 and i[-1] == 0

    def closes(a):
        x = [r["apart"] for r in a]
        return x[0] == sim.APART and x[-1] == 0 and all(q <= p + 1e-9 for p, q in zip(x, x[1:]))

    def steel_first(a):
        """The steel ring is home on the cone before the brass one closes over it."""
        return closes(a) and ev("steel_in")(a) and all(r["apart"] > 4.0 for r in a if r["steel"] > 0.5) and all(r["ring"] == "double" for r in a)

    def too_slowly(a):
        """The gear's needle comes down by a tenth of the dial at least, so that one sees it, and is still well short of the shaft's at the end."""
        v = [r["left"] - r["right"] for r in a]
        return v[0] - v[-1] >= 0.10 and v[-1] > (FAST - SLOW) / 2 and all(y <= x + 1e-9 for x, y in zip(v, v[1:]))

    def timed(a):
        """The needles meet and the timer's hand runs to its mark, both within the rig's own 0.27 s."""
        run = [r["t"] for r in a if 0 < r["sweep"] < G.TIMER_STOP - 1e-6]
        meet = [r["t"] for r in a if 0.02 < r["left"] - r["right"] < FAST - SLOW - 0.02]
        return ev("stopped")(a) and ev("synced")(a) and all(v and v[-1] - v[0] < SNAP_S for v in (run, meet))

    def part_way(a):
        """The plate lifts, by not quite half of the gap and no more; the friction disc never leaves the engine's pace."""
        return ev("lifting")(a) and a[0]["open"] == 0 and max(r["open"] for r in a) <= PART_WAY + 1e-9 and as_one(a)

    def runs_down(a):
        """The plate lifts by the whole gap, the friction disc stops while the engine still turns, and the blade goes in where nothing turns."""
        e, d = (np.diff([r[k] for r in a]) for k in ("spin", "spin_s"))
        rest = next((k for k, v in enumerate(d) if abs(v) < 1e-6), None)
        still = next((k for k, v in enumerate(e) if abs(v) < 1e-6), None)
        return a[0]["open"] < 0.5 and ev("released")(a) and abs(d[0] - e[0]) < 1e-6 and None not in (rest, still) and still - rest >= 6 and np.abs(d[rest:]).max() < 1e-6 and np.abs(e[still:]).max() < 1e-6 and all(r["blade"] < 0 for r in a[:still])

    def driven(a):
        """The ram drives the fork's rail on by its whole push; the sleeve does not move at all, so the arm between them bends."""
        rail, sleeve = ([sim.pose(r)[n][0, 3] / sim.K for r in (a[0], a[-1])] for n in ("Fork rail", "Sleeve"))
        return a[0]["press"] < 0.05 and abs(rail[1] - rail[0] - G.PUSH * (a[-1]["press"] - a[0]["press"])) < 1e-6 and rail[1] - rail[0] > 0.95 * G.PUSH and abs(sleeve[1] - sleeve[0]) < 1e-6

    def dragged_along(a):
        e, d = (np.diff([r[k] for r in a]) for k in ("spin", "spin_s"))
        return a[0]["open"] > 0.9 and a[-1]["open"] == 0 and d[0] < 0.1 * e[0] and abs(d[-1] - e[-1]) < 1e-6

    def opens_like(a):
        """The opening's own picture but for the gear's pace: the double cone, the sleeve stopped on its roofs, the same dial."""
        o = by["A1-hook"][0]
        return all(r[k] == o[k] for r in a for k in ACTS if k not in ("spin_s", "left")) and all(r["ring"] == o["ring"] == "double" and r["props"] == o["props"] for r in a)

    def in_time(a):
        run = [r["t"] for r in a if 0.02 < r["left"] - r["right"] < FAST - SLOW - 0.02]
        return bool(run) and run[-1] - run[0] < SNAP_S

    def back_to_the_start(a):
        """Together while it is said, then apart again; the last frame is frame 0's own state."""
        o, v = by["A1-hook"][0], [r["left"] - r["right"] for r in a]
        g, d = (np.diff([r[k] for r in a]) for k in ("spin", "spin_s"))
        return abs(v[0]) < 1e-6 and all(y >= x - 1e-9 for x, y in zip(v, v[1:])) and a[-1]["left"] == o["left"] and abs(g[0] - d[0]) < 1e-6 and abs(g[-1] - 2 * d[-1]) < 1e-6

    for label, what, ok in [
        ("A1-hook", "the gear turning twice as fast as the shaft, the sleeve stopped on the ring's roofs, from frame 0", all_of(two_speeds, stopped_on_roofs, opens_like, lambda a: a[0]["card"] == SHOTS[0]["card"])),
        ("A2-snap", "the needles meeting on the double cone", all_of(ev("synced"), dragged_down, stopped_on_roofs, lambda a: a[0]["ring"] == "double")), ("B1-gearbox", "gear and shaft at two speeds, no ring", all_of(two_speeds, lambda a: a[0]["ring"] == "none")),
        ("B2-gap", "two rows of teeth at two speeds", all_of(two_speeds, holds("synced", False))), ("B3-clash", "the sleeve thrown back by the gear's teeth", thrown_back),
        ("C1-press", "the ring going onto the cone", all_of(closes, ev("on_cone"))), ("C2-friction", "the gear dragged to the shaft's speed", all_of(dragged_down, ev("synced"), ev("dragged"), lambda a: a[-1]["heat"] > 0.45)),
        ("C3-blocker", "the ring by itself", lambda a: a[0]["set"] == "show" and a[0]["ring"] == "single"), ("D1-holdback", "the sleeve coming up and stopping", ev("blocked")),
        ("D2-roof", "the ring dragged round, and the sleeve stopped on its roofs", all_of(ev("blocked"), lambda a: min(tooth_gap(r) for r in a) > -1e-6)),
        ("D3-push", "the ram driven on, the fork bent, and the sleeve no further", all_of(ev("pressed"), ev("hot"), stopped_on_roofs, driven)), ("D4-nopass", "the sleeve still stopped, the needles still apart", all_of(stopped_on_roofs, holds("synced", False))),
        ("D5-letsgo", "speeds matching, then the ring turning back, then the sleeve going through", all_of(ev("synced"), ev("unblocked"), lets_go)), ("D6-sleeve", "the sleeve home over the gear's teeth, all as one", all_of(ev("engaged"), as_one)),
        ("E1-notenough", "one cone getting hot on the gear marked 1ST, and the needles coming together too slowly", all_of(ev("hot"), holds("synced", False), stopped_on_roofs, too_slowly, lambda a: all("Gear mark" in sim.shown(r) for r in a))), ("E2-addring", "the steel ring going between the cones", steel_first),
        ("E3-rig", "the rig's disc turning, the needles apart", all_of(two_speeds, holds("synced", False))), ("E4-mass", "the big disc turning beside the small one", all_of(two_speeds, lambda a: "Small disc" in sim.pose(a[0]))),
        ("E4-027", "the needles meeting in 0.27 s by the timer", timed), ("E5-intermediate", "the steel ring by itself", lambda a: a[0]["set"] == "show" and a[0]["ring"] == "double"),
        ("F1-clutch", "the shut clutch turning as one", all_of(as_one, lambda a: all(r["open"] == 0 for r in a))), ("F2-release", "the plate lifting part way only, and the disc turning on", part_way), ("F3-gap", "the plate lifting the whole way, the disc stopping, and the blade going into the gap", all_of(runs_down, ev("feeler_in"))),
        ("F4-drag", "the plate touching again and the disc dragged along", dragged_along), ("F5-grind", "the sleeve hammering on the ring's roofs, chips coming off", all_of(ev("grinding"), lambda a: all(-1e-6 < tooth_gap(r) < 0.1 for r in a), lambda a: np.ptp([r["index"] for r in a]) > 1.2, lambda a: sum(age > 0 for _, age, _ in a[-1]["thrown"]) >= 4)),
        ("G1-flash1", "the ring pressed on the cone", stopped_on_roofs), ("G2-flash2", "the steel ring going in", steel_first), (REVEAL, "the opening's own unit, its needles meeting in 0.27 s", all_of(opens_like, stopped_on_roofs, ev("synced"), dragged_down, in_time)), (LOOP, "the needles together, then the first frame's own state, no card", all_of(opens_like, stopped_on_roofs, back_to_the_start, lambda a: not any(r["card"] for r in a))),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def no_strobe(rows=None):
    """No toothed wheel is drawn turning by more than sim.STEP_SHARE of the way from one tooth to the next between two frames of a shot."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    worst = {k: 0.0 for k in ("spin", "spin_s")}
    for a, b in zip(rows, rows[1:]):
        if a["segment"] == b["segment"]:
            for k in worst:
                worst[k] = max(worst[k], abs(b[k] - a[k]))
    share = {k: v / G.PITCH for k, v in worst.items()}
    problems = [f"{k} turns {v:.2f} of a tooth's spacing in a frame" for k, v in share.items() if v > sim.STEP_SHARE]
    return dict(status="FAIL" if problems else "PASS", problems=problems, share={k: round(v, 3) for k, v in share.items()})


def drift_time(frame, segment):
    return (frame - frame_count() if segment in (REVEAL, LOOP) else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same camera and state, the wheels and the oil one step back."""
    from .sync_say_show import project

    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems = []
    if a["cam"]["loc"] != b["cam"]["loc"] or a["cam"]["target"] != b["cam"]["target"] or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.002:
        problems.append("the camera jumps")
    if any(a[k] != b[k] for k in ("set", "ring", "window", "engraved", "props", "hide", *(k for k in ACTS if k != "spin_s"))) or a["card"]:
        problems.append("the opening's scene is not the last one")
    steps = [[q[k] - p[k] for p, q in ((a, b), (b, c))] for k in ("spin", "spin_s")]
    if any(abs(x - y) > 1e-6 for x, y in steps):
        problems.append(f"the wheels turn {steps} degrees round the seam")
    pts = [project(s["cam"], sim.pose(s)["Gear cut"][:3, 3] + G.verts("Gear cut"))[0] for s in (a, b)]
    shift = float(np.linalg.norm(pts[0] - pts[1], axis=1).max()) / 2
    if shift >= 1.5:
        problems.append(f"the picture jumps {shift:.2f} px at the 540 px seam")
    return dict(status="FAIL" if problems else "PASS", problems=problems, wheel_deg=[round(s[0], 3) for s in steps], camera_px=round(shift, 3))


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .sync_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def _frames(s):
    return [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]


def part_closeup():
    from benchmarks import hook_gate

    from .sync_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = _frames(s)
            fs = sorted({fs[0], fs[len(fs) // 2], fs[-1]} | set(fs[len(fs) // 2:][::6]))
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs]})
    return hook_gate.part_closeup(shots)


def caption_clear():
    """The subject of every shot stands above the captions: at least 60 % of its height in the picture is over the band's top."""
    from .sync_say_show import box01

    top, problems, out = 1 - 1160 / 1920, [], {}
    for s in segments():
        name = s["shot"]["subject"] or s["shot"]["part"]["name"]
        fs = _frames(s)
        b = box01(frame_state(fs[int(0.6 * len(fs))]), name)
        lo, hi = max(0.0, b[2]), min(1.0, b[3])
        share = 1.0 if lo >= top else max(0.0, (hi - top) / max(hi - lo, 1e-6))
        out[s["label"]] = round(share, 2)
        if share < 0.60:
            problems.append(f"{s['label']}: only {share:.0%} of the {name} is above the captions")
    return dict(status="FAIL" if problems else "PASS", problems=problems, above=out)


def first_second():
    from benchmarks import hook_gate

    return hook_gate.first_second(cards(), first_word_s())


# the moment a shot is looked at: a word and seconds after its start (every other shot: 62 % of the way through)
MOMENTS = {"A2-snap": ("seconds", 1, 0.40), "B3-clash": ("clash", 1, 0.25), "C1-press": ("presses", 1, 0.30), "C2-friction": ("speed", 1, 0.25), "D1-holdback": ("holds", 1, 0.30), "D2-roof": ("block", 1, 0.25), "D3-push": ("grips", 1, 0.40),
           "D5-letsgo": ("go", 1, 0.25), "D6-sleeve": ("sleeve", 1, 0.10), "E1-notenough": ("grip", 1, 0.25), "E2-addring": ("ring", 1, 0.15), "E4-027": ("0.27", 1, 0.45), "F2-release": ("fully", 1, 0.30),
           "F3-gap": ("0.050-inch", 1, 1.55), "F4-drag": ("dragging", 1, 0.25), "F5-grind": ("grinds", 1, 0.30), "G2-flash2": ("ring", 1, 0.10), REVEAL: ("synchronizer", 1, 0.15)}


def still_frames():
    """(frame, label): frame 1's picture, each moment something opens, closes or stops, one look at every other shot, the last frame."""
    out = []
    for s in segments():
        fs, m = _frames(s), MOMENTS.get(s["label"])
        f = round((word_at(s["lines"][0], m[0], m[1]) + m[2]) * FPS) if m else fs[int(0.62 * len(fs))]
        f = 0 if s["label"] == "A1-hook" else frame_count() - 1 if s["label"] == LOOP else f
        out.append((min(max(f, fs[0]), fs[-1]), s["label"]))
    return out


def validate():
    return {fn.__name__: fn() for fn in (pace, opening_hook, first_second, part_closeup, caption_clear, scene_alignment, visible_action, no_strobe, loop_seam)}


if __name__ == "__main__":
    from . import sync_say_show

    checks = validate()
    said = sync_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(sync_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
