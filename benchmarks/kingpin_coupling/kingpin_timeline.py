"""EP.75. Cuts keyed to the narration's words: Andrew's measured ones once the capture is in the repo, the plan's estimate until then."""

from __future__ import annotations

import functools
import json
import math
from pathlib import Path

import numpy as np

from . import kingpin_fifthwheel as FW
from . import kingpin_geom as K
from . import kingpin_pin as KP_
from . import kingpin_rig as rig
from .build_audio import CAPTURE
from .kingpin_rig import rot, tr

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep75-audio"
REVEAL = "F3-kingpin"
TRANS_FRAMES = 3
GAP_S, LEAD_S, TAIL_S = 0.25, 0.06, 0.30  # build_audio's own
CHAR_S, STOP_S, REST_S = 0.0560, 0.04, 0.39  # Andrew at -10 %, fitted to EP.73's nine recorded lines: seconds a letter, a tightened pause, the rest between lines


def estimated() -> bool:
    """Whether the film still runs on the plan's estimated words (no recording built yet)."""
    return not (AUDIO_DIR / "audio-validation.json").exists()


@functools.lru_cache(maxsize=None)
def _plan() -> tuple:
    """(beats, words of each line) worked out from plan.json's text alone."""
    beats, spoken, t = [], [], 0.0
    lines = [b["narration_en"] for b in json.loads((AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]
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
    return json.loads((CAPTURE / "capture.json").read_text())  # (the voice build_audio.VOICE names)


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
    from benchmarks.kingpin_coupling.build_audio import onset_words, tighten_words

    s = line_starts()[line - 1]
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    onsets = _audio().get("first_word_onsets")
    tw = onset_words(tw, onsets[line - 1] if onsets else None)
    return _split(tw, s, tw[0]["start"] - LEAD_S)


def first_word_s() -> float:
    return words(1)[0]["start"]


def _norm(t: str) -> str:
    return t.split()[0].lower().replace("’", "'").replace("‘", "'").strip(".,!?:;'\"“”…")


def _hit(line, word, k, key):
    hits = [w[key] for w in words(line) if _norm(w["text"]) == word]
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


@functools.lru_cache(maxsize=None)
def _f1_wide_t0() -> float:
    """F1-highway's start: F1-pin's highway hold runs the road on from the same s = 0."""
    return next(s["t0"] for s in segments() if s["label"] == "F1-highway")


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


def ease(v):
    v = min(1.0, max(0.0, v))
    return v * v * (3 - 2 * v)


_ease = ease


def ramp(t, a, b):
    """0 before a, 1 after b, eased between."""
    return ease((t - a) / (b - a))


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


def look(aim, az, el, width, dist, lift=0.12, roll=0.0):
    """A camera dist metres from aim, az degrees round from straight ahead of the truck toward the driver's side, el degrees up, its
    picture width metres across at the aim; the aim sits lift of the picture's height above its middle (the captions take the lower
    third). Aims are in the coupling's frame (in the studio: the slab's)."""
    return dict(aim=tuple(map(float, aim)), az=az, el=el, width=width, dist=dist, lift=lift, roll=roll)


def between(a, b, k):
    """A move from one look to another: straight in aim and angle, by ratio in width and distance (an even push)."""
    out = {q: a[q] + (b[q] - a[q]) * k for q in ("az", "el", "lift", "roll")}
    out.update({q: a[q] * (b[q] / a[q]) ** k for q in ("width", "dist")})
    out["aim"] = tuple(p + (q - p) * k for p, q in zip(a["aim"], b["aim"]))
    return out


def lens(L):
    a, e = math.radians(L["az"]), math.radians(L["el"])
    d = np.array([-math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)])
    up = np.array([0, 0, 1.0]) - d * d[2]
    aim = np.asarray(L["aim"], float) - up / np.linalg.norm(up) * L["lift"] * L["width"] * 16 / 9
    return aim + L["dist"] * d, aim, 36 * L["dist"] / L["width"]


def shot(label, cue, state, cam, card="", part=None, out=None, circle=None, push=0.05, close=None, card_at=None, subject=None, fixed=False, to=None, ride="tractor"):
    """to: (a second look, from, until) for a moving camera (seconds from the shot's start, or word references as _t reads them)."""
    return dict(label=label, cue=cue, lines=[1 if cue == 0.0 else cue[0]], state=state, cam=cam, card=card, card_at=card_at or cue, subject=subject,
                part=dict(name=part, groups=[part]) if part else None, out=out, circle=circle, push=push, close=bool(part) if close is None else close, fixed=fixed, to=to, ride=ride)


OPEN = look((0.0, -5.3, 0.75), 152, 5.5, 12.6, 21.0, 0.08, -1.2)  # the whole rig in the yard, from behind its left flank
HOOK = look((0.0, 0.0, 0.30), 40, 5.0, 4.0, 8.0, 0.10)  # the opening's close view from the front-left: the trailer nose, the fifth wheel sliding out from under it, the fall
A2_OPEN = look((0.0, -0.01, 0.000), 94, 5.0, 1.10, 3.4, 0.11)  # A2's own start: the pin is in frame from its first frame
INTO = look((0.0, -0.01, -0.030), 97, 1.5, 0.245, 1.75, 0.11)
RIDER = look((0, 0.02, -0.02), 152, 46, 0.44, 1.9, 0.12)
JAWS = look((0, 0.012, -0.05), 158, 50, 0.345, 1.6, 0.13)
SIDE = look((0, 0, 0), 90, 5, 0.5, 2.4, 0.12)
F1_WIDE = look((0.0, -5.0, 0.75), 146, 6, 13.0, 21.0, 0.08, -1.2)  # F1-highway's wide look, carried on through F1-pin's first frames
F1_PIN_CUT = 1184  # the frame F1-pin cuts from the highway wide to the x-ray lock window (the rig stays in view through "a forty-ton")
C5_HOLD_CUT = math.ceil(word_at(3, "and") * FPS - 1e-9)  # f487: C5 cuts at "and holds" from the top-down work view to a low side cut through the joint
C5_HOLD_LOOK = look((0.0, 0.03, -0.020), 104, 7, 0.40, 2.0, 0.11)  # E8-gap's low side cut: the pin's head stands under the shut jaws' lip
D1_LOOK = look((0.00, 0.60, 0.00), 150, -12, 1.55, 2.8, 0.08)  # D1: 0.44 m up, below the trailer's cut-open flank behind the hanging pin: the sawn frame, its wheels and the window-cut fifth wheel back in under it
D1_END = look((0.00, 0.60, 0.00), 150, -12, 1.00, 2.8, 0.08)
D1_PUSH_END = 1.30  # s: the push-in is done by f577, so from f570 the window-cut plate fills a tenth of the picture's height on every frame (f570 was a 9 % sliver)
D6_LOOK = look((-0.58, 0.10, -0.05), 118, 60, 0.90, 2.2, 0.10)  # D6: the lock window with the handle pulled, aimed toward the handle so the gloved hand and the coverall sleeve stay whole inside the frame
LOCK_LOOK = look((-0.42, 0.04, -0.05), 118, 60, 0.92, 2.2, 0.10)  # D7: the lock window with the pin in it and the pull arrow on the pin

SHOTS = [
    shot("A1-shock", 0.0, "loopdrop", HOOK, "40 TONS", push=0.05, subject="nose", fixed=True, ride=None, to=(OPEN, 22 / FPS, 25 / FPS)),  # (close on the drop for twenty-two frames, then a whip back to the whole rig in the yard: the nose sagged on to the tractor's tail and the truck jolted to a stop with its frame still under it)
    shot("A2-xray", (1, "steel", 1, -0.04), "xray", A2_OPEN, part="pin and mug", push=0.0, circle=(("w", 1, "coffee", 1, -0.02), "pin"), to=(INTO, 0.0, 0.90)),
    shot("B1-length", (2,), "passby", look((0, -11.0, 0.9), 116, 2, 21.0, 11.0, 0.04), subject="trailer", push=0.0, out="whip"),  # (a steady wide view from 1 m up: the 53 ft line runs x 164-778 for its last 18 frames)
    shot("B2-pin", (2, "a"), "pin", look((0, -0.010, 0.050), 90, 9, 0.150, 0.85, 0.11), part="pin", push=0.07),
    shot("B3-mug", (2, "a", 2), "mug", look((0, -0.012, 0.062), 90, 12, 0.300, 1.25, 0.11), part="pin and mug", push=0.04),
    shot("C1-why", (3,), "why", look((0, 0.0, -0.040), 100, 6, 0.290, 1.6, 0.11), part="jaw and pin", push=0.10),
    shot("C2-weight", (3, "the", 1), "weight", look((0, -0.02, 0.24), 90, 4, 1.12, 5.0, 0.10), part="load"),
    shot("C3-plate", (3, "that"), "grease", look((-0.24, -0.12, 0.004), 112, 50, 0.78, 2.0, 0.12), part="greased top"),
    shot("C4-fifthwheel", (3, "that's"), "bare", look((0, -0.08, -0.05), 136, 30, 1.42, 5.0, 0.12), "FIFTH WHEEL", "fifth wheel", push=0.08),
    shot("C5-work", (3, "pin", 2), "work", RIDER, part="lock", push=0.10),
    shot("C6-ring", (3, "like"), "ring", look((0, 0, 0.115), 90, 17, 0.330, 1.4, 0.10), part="pin in ring"),
    shot("D1-under", (4,), "under", D1_LOOK, part="fifth wheel", ride=None, push=0.0, to=(D1_END, 0.0, D1_PUSH_END)),  # (from behind the hanging kingpin at the height of the trailer's cut-open flank: its coupler cut and the pin in frame from frame 1, and the tractor's sawn frame, its far-side wheels and the window-cut fifth wheel backing in under them)
    shot("D2-align", (4, "two"), "align", dict(JAWS, width=0.37), part="jaws"),
    shot("D3-snap", (4, "snap"), "snap", dict(JAWS, az=164, el=46), part="jaws", push=0.10),
    shot("D4-clank", (4, "clank", 1, -0.10), "clank", dict(JAWS, az=150, el=42, width=0.31), "LOCKING JAWS", "jaws", push=0.06, card_at=(4, "clank", 1, 0.0)),
    shot("D5-plunger", (4, "spring-loaded"), "plunger", look((0.0, 0.18, -0.050), 144, 58, 0.42, 1.9, 0.12), part="plunger"),  # (the same lock window as D6: both jaw tails stand open and the wedge on its spring-driven plunger slides home between them)
    shot("D6-release", (4, "unless"), "release", D6_LOOK, part="lock"),  # (the gloved hand on the handle and the open lock window in one frame: the handle pulls, the plunger slides back)
    shot("D7-nohand", (4, "no"), "nohand", LOCK_LOOK, part="lock", out="whip"),  # (the same frame without the hand: the handle and the plunger home, a tug that cannot open the jaws)
    shot("E1-high", (5,), "high", look((0, 0.22, 0.04), 84, 3.0, 1.75, 6.0, 0.10), "HIGH HOOK", subject="coupling", ride=None),
    shot("E2-skate", (5, "the"), "skate", look((0, 0.0, -0.030), 90, 9, 0.190, 0.95, 0.10), part="pin", ride="trailer", push=0.0),
    shot("E3-air", (5, "the", 3), "air", dict(JAWS, az=164, el=44), part="jaws"),
    shot("E4-looks", (5, "it"), "looks", look((0, -1.0, 0.55), 52, 1.0, 7.6, 14.0, 0.10), subject="nose", ride=None),
    shot("E5-drop", (5, "until"), "drop", look((0, -1.15, 0.30), 72, 1.5, 5.4, 11.0, 0.10), subject="nose", ride=None, push=0.03),
    shot("E6-tug", (5, "truckers"), "tug", look((0, 0.05, -0.03), 96, 30, 0.88, 3.6, 0.12), part="coupling", ride=None),  # (tight on the coupling: the plate, pin and arrow fill the frame and the drive tyres are a tenth of it, not a third)
    shot("E7-flash", (5, "then"), "flash", look((0.0, -0.05, -0.058), 182, 3.0, 0.330, 1.55, 0.13), part="jaws", ride=None),
    shot("E8-gap", (5, "no"), "topcheck", look((0.0, 0.03, -0.020), 104, 7, 0.40, 2.0, 0.11), part="lock"),  # (a low side cut through the joint: the trailer's coupler plate sits flush on the fifth wheel's top plate, no gap, the shut jaws and the pin in the cut)
    shot("E8-hidden", (5, "jaws", 2, -0.04), "flash", look((0.0, -0.05, -0.052), 175, 2.5, 0.235, 0.95, 0.13), part="jaws", ride=None, out="whip"),  # (from behind: the shut jaws hide the pin)
    shot("F1-highway", (6,), "highway", F1_WIDE, subject="rig", push=0.06),  # (the whole rig rolling on the highway)
    shot("F1-pin", (6, "a", 1, -0.03), "ghosted", look((0.0, 0.02, -0.03), 112, 56, 0.50, 3.4, 0.12), subject="pin", circle=(("w", 6, "a", 1, 0.36), "pin"), push=0.04),  # (the highway wide runs on to f1184, then a cut to an x-ray look into the lock window: the pin standing in the shut jaws, the ring drawn round it)
    shot("F2-pushpull", (6, "pushes"), "forces", look((0, -0.015, -0.045), 90, 4, 0.50, 2.0, 0.12), part="force", push=0.07),
    shot(REVEAL, (6, "that's"), "hero", look((0, 0, 0.052), 98, 13, 0.150, 0.80, 0.11), "KINGPIN", "pin", push=0.08),
    shot("F4-loop", (6, "so"), "loopdrop", OPEN, push=0.0, subject="nose", fixed=True, ride=None, to=(HOOK, 1.15, 1.95)),  # (the whole rig through "why does it hold", the lens pushing in on the nose as "underneath" is said; the jaws open over f1328-1337, then the tractor eases out to the seam)
]
CARDS = [(s["card"], s["card_at"], nxt["cue"]) for s, nxt in zip(SHOTS, SHOTS[1:]) if s["card"]]
CAPTION_LOW = tuple(s["label"] for s in SHOTS)
MARKS = {"B1-length": "53 ft", "B2-pin": "2.00 in · 50.8 mm"}  # the two measurement marks the edit draws


# ---------------------------------------------------------------- one frame

SPEED = 27.0  # m/s: 60 mph
REST = dict(place="highway", s=0.0, gap=0.0, surge=0.0, dz=0.0, yaw=0.0, lean=0.0, tilt=0.0, flex=0.0, truck="full", fw="full", van="full", lines=False, jaw=0.0, draw=0.0, out=0.0, latch=0.0, legs=0.0, spin=0.0, locked=False,
            coupled=True, ghost=0.0, load=0.0, grease=0.0, beam=0.0, lens_glow=0.0, mug_alpha=0.0, pin_in_mug=False, cutwheels=False, rock=0.0, vlift=0.0)
OPEN_JAW = FW.OPEN
CUT = dict(truck="cut", fw="half", van="cut")
TOP = dict(place="yard", fw="window", van="strip")
G_ = 9.81
DRAWN = 0.0858  # the pin's head riding on the plate


def _road(t, s0=0.0):
    s = s0 + SPEED * t
    return dict(place="highway", s=round(s, 5), spin=round(s / K.TYRE_R, 5), lines=True)


def _yard(**k):
    """The parked trailer, its brakes on, its feet as low as its height asks."""
    k = dict(place="yard", locked=True, legs=rig.legs_down(k.get("dz", 0.0)), **k)
    k["spin"] = (k.get("surge", 0.0) - k.get("gap", 0.0)) / K.TYRE_R
    return k


@functools.lru_cache(maxsize=4096)
def _shut_angle(y):
    """The widest the jaws can stand with the pin y from its seat: its own neck and head push them shut as they come in."""
    if y <= -0.055:
        return OPEN_JAW
    lo = next((a for a in np.linspace(0, OPEN_JAW, 47) if FW.pin_clearance(a, y) > 0.0002), OPEN_JAW)
    return float(min(OPEN_JAW, lo + math.radians(1.6)))


DROP_OFF = -0.914 + K.PLATE_Y[0]  # the pin's last seat on the plate's tail edge
DROP_H = 0.30  # m: how far the nose falls once the pin leaves the plate's tail (the landing gear has the travel)
A1_DROP = 0.16  # m: in A1 the nose only sags on to the tractor's own tail: its frame stays under the trailer and the rig still reads held
A1_GAP = -1.85  # m: where the tractor jolts to a stop: the frame's tail 0.50 m under the nose and 15 mm clear of it
GO_V = 4.0  # m/s: the tractor's speed when the pin leaves the plate in E5-drop (it is clear of the falling nose: the frame top sits 4 cm under it)
T_OPEN = 10 / FPS  # s: the ten frames before the loop's ease-out (f1328-f1337): the jaws swing open and the plunger slides back
T_GO = 19 / FPS  # s: the eased pull-away that ends at the seam, from frame 1338: frame 0 is the instant the pin leaves the tail
PULL_V = 2 * abs(DROP_OFF) / T_GO  # ≈3.90 m/s: its speed at the seam, so the ease-out hands over to frame 0 without a jump
BRAKE = 2.2  # m/s²: in E5-drop's sibling only; A1 brakes in two frames (see _a1_gap)
A1_BRAKE_T = 2 * (DROP_OFF - A1_GAP - PULL_V / FPS) / PULL_V  # s: how long the brake takes once frame 1 has carried the seam's own speed


def _loop_tf(tau: float) -> float:
    """Seconds since the pin left the plate's tail. tau: film seconds from the seam (negative through F4-loop): the rig is
    coupled until T_GO before the seam, then the tractor eases out to PULL_V right at the seam; frame 0 starts the fall."""
    if tau <= 0.0:
        u = min(1.0, max(0.0, 1.0 + tau / T_GO))
        return DROP_OFF * (1.0 - u * u) / PULL_V  # (<= 0: the pin has not left the plate yet)
    return tau


def _pull_gap(tf: float) -> float:
    """The gap by the time the pin has been out tf seconds through the loop's own ease-out (F4-loop, tf <= 0)."""
    return DROP_OFF - PULL_V * tf


def _a1_gap(t: float) -> float:
    """A1's gap: frame 1 keeps the seam's own speed (the loop hands over without a jump), then the brake bites at once and the
    tractor jolts to a stop with its frame still under the trailer's nose — the rig is not left standing apart."""
    t1 = 1.0 / FPS
    if t <= t1:
        return DROP_OFF - PULL_V * t
    s = min(1.0, (t - t1) / A1_BRAKE_T)
    return (DROP_OFF - PULL_V * t1) - (DROP_OFF - A1_GAP - PULL_V * t1) * (2 * s - s * s)


def _drop_dz(tf: float, h: float = DROP_H) -> float:
    """How far the nose has fallen tf seconds after the pin left the plate's tail (the landing and its short rattle, as E5-drop)."""
    land = math.sqrt(2 * h / G_)
    dz = -min(h, G_ * tf * tf / 2) if tf > 0 else 0.0
    if tf > land:
        q = tf - land
        dz = -h + 0.022 * abs(math.sin(q * 17)) * math.exp(-q / 0.13)
    return dz


def _mug_gag(t):
    """The pin comes straight down the mug's own axis from above the frame and is swallowed on 'swallow': it crosses the mouth at
    the word and drops to the inner floor — no landing on the rim, no sideways slip, no hover, no bounce; the mug stands still.
    Matrices on the slab, and whether it is swallowed."""
    w = word_at(2, "swallow")
    t0 = at((2, "a", 2))  # (B3-mug's first frame)
    y1 = -0.062  # the mug's centre on y (the world of the slab); the pin's own axis comes down it exactly
    rim = K.LIFT + KP_.MUG_H  # the top of its rim
    floor = K.LIFT + KP_.MUG_FOOT + 0.0005  # the mug's inner floor, 0.5 mm clear of its fillet
    v = 0.183  # m/s: a steady descent from above the frame that enters the picture at about 'coffee' and reaches the mouth at 'swallow'
    if t <= w:
        z = rim + 0.0002 + v * (w - t)  # (the pin's foot: above the rim, falling straight down at a constant speed)
    else:
        q = t - w
        z = max(floor, rim + 0.0002 - v * q - 0.5 * G_ * q * q)  # (through the mouth and down to the floor: the same speed carried on, then gravity)
    pin = tr(0, y1, z + K.PIN_H)
    return pin, tr(0, 0, K.LIFT) @ tr(0, y1, 0, rot("z", math.pi / 2)), z < rim - 0.02


def _blobs(age):
    """Grease flung off the jaws' lips: eight lumps on plain ballistic arcs, each landing where it falls."""
    out = {}
    for i in range(8):
        rng = np.random.default_rng(100 + i)
        a = math.radians(rng.uniform(150, 390))
        v = rng.uniform(0.35, 0.75)
        r = rng.uniform(0.0022, 0.0052)
        p0 = np.array([0.050 * math.cos(a), 0.050 * math.sin(a), -0.036])
        up = rng.uniform(0.9, 1.5)
        q = min(age, 2 * up / G_ * 0.98)  # (it stays where it comes down)
        p = p0 + np.array([v * math.cos(a) * q, v * math.sin(a) * q, up * q - G_ * q * q / 2])
        m = np.eye(3) * r * min(1.0, age / 0.03 + 0.05)
        out[f"Grease blob {i}"] = ("F", tr(*p, rot("z", a) @ m))
    return out


def _pulse(t, a, b, fade=0.16):
    return ramp(t, a, a + fade) * (1 - ramp(t, b, b + fade))


UP = rot("x", math.pi / 2)  # turns an arrow that points ahead to point up
BACK = rot("z", math.pi)


def _set_state(label, kind, t, t0, t1, f=None) -> dict:
    """What has happened by film second t in this shot."""
    s, props, pts = dict(REST), {}, {}
    n = t - t0
    W = word_at
    if kind in ("highway", "loop", "passby", "ghosted", "forces", "weight", "grease", "why"):
        s.update(_road(t - film_seconds() if kind == "loop" else t if label in ("A1-shock", "A2-xray") else n))
    if kind == "loop":
        s["ghost"] = round(0.80 * (1 - ramp(t, t0, t0 + 0.55)), 4)
    elif kind == "xray":
        s.update(_yard(truck="cut"))  # (the same yard the opening is in: no background jump at the cut; the sawn cut frame stands under the mount, so nothing floats in the x-ray)
        s["ghost"] = round(ramp(t, t0, t0 + 0.42), 4)
        s["mug_alpha"] = round(ramp(t, W(1, "coffee") - 0.12, W(1, "coffee") + 0.18), 4)
        s["fw"] = "half"
        props["Ghost mug"] = ("V", tr(0, 0, -K.PIN_H - KP_.MUG_FOOT - 0.0004, rot("z", math.radians(90))))  # (handle to the side, not hidden behind the mug)
    elif kind == "loopdrop":
        # the opening (frame 1 is the drop itself) and the loop's last shot: ruled up to frame 1327, the jaws swing open and the
        # plunger slides back over f1328-1337 (T_OPEN), the tractor eases out from frame 1338, and the pin leaves the plate's tail
        # at the seam: frame 0 starts the fall. In A1 the nose only sags on to the tractor's own tail: the brake jolts the truck to a
        # stop before its frame can clear the trailer, so through "held together" the rig still reads as one.
        tau = t - film_seconds() if label == "F4-loop" else t
        tf = _loop_tf(tau)
        drop_h = DROP_H if label == "F4-loop" else A1_DROP
        land = math.sqrt(2 * drop_h / G_)
        gap = _pull_gap(tf) if label == "F4-loop" else _a1_gap(t)
        s.update(_yard(gap=round(gap, 5), dz=round(_drop_dz(max(tf, 0.0), drop_h), 5)), tilt=round(math.radians(5.0) * ramp(tf, 0.0, 0.12), 5), coupled=False)
        s["legs"] = rig.legs_down(-A1_DROP)  # (wound out as for the 16 cm sag, fixed through the drop: the feet hang 12 cm clear and meet the ground as the nose lands — no telescoping; F4-loop and A1 frame 0 match at the seam, as E5-drop's own DROP_H legs do)
        if label == "F4-loop":
            s.update(draw=round(ramp(tau, -T_GO - T_OPEN, -T_GO - 0.45 * T_OPEN), 6), jaw=round(OPEN_JAW * ramp(tau, -T_GO - 0.70 * T_OPEN, -T_GO), 6))
        else:
            s.update(draw=1.0, jaw=round(OPEN_JAW, 6))  # (the seam continues with the jaws open: nothing is holding the pin)
        s["dust"] = round(ramp(tf, land, land + 0.10), 4)
    elif kind == "passby":
        a = ramp(t, t0 + 0.10, t0 + 0.75)
        pts.update({"line a": ("V", (0, K.TAIL_Y, K.VAN_H + 0.55)), "line b": ("V", (0, K.TAIL_Y + K.VAN_L * max(a, 0.02), K.VAN_H + 0.55))})
    elif kind == "ghosted":  # (F1-pin: the highway wide runs on until F1_PIN_CUT, then an x-ray look into the lock window, steady from that cut: no shadow switch inside the shot)
        s.update(_road(t - _f1_wide_t0()))  # (the road carries on from F1-highway's own start: no jump at the shot line)
        if f is None or f >= F1_PIN_CUT:
            s.update(ghost=0.985, fw="window", van="strip")
    elif kind == "forces":
        s.update(_road(n), truck="cut", fw="half", van="strip", ghost=0.0, coupled=True, jaw=0.0, draw=0.0)  # (cut frame + mount hold the coupling; the half plate leaves the arrows clear, nothing floats, nothing is hidden)
        a, b = W(6, "pushes"), W(6, "pulls")
        push = ramp(t, a - 0.02, a + 0.12) * (1 - ramp(t, b - 0.12, b - 0.02))
        pull = ramp(t, b + 0.02, b + 0.16)
        beat = lambda u: 0.007 * max(0.0, math.sin(2 * math.pi * 1.5 * u)) if u > 0 else 0.0
        # the pin pushes the wear ring ahead of it (forward, +y) and pulls the jaws behind it (backward, -y): opposite ways, one after the other
        props["Push side arrow"] = ("C", tr(-0.075, 0.170 - 0.05 * (1 - push) + beat(t - a), -0.050) @ np.diag([1, max(push, 0.02), max(push, 0.02), 1.0]))
        props["Pull side arrow"] = ("C", tr(-0.075, -0.170 - 0.05 * pull - beat(t - b), -0.050, BACK) @ np.diag([1, max(pull, 0.02), max(pull, 0.02), 1.0]))
        s.update(force_push=round(push, 4), force_pull=round(pull, 4))
    elif kind == "weight":
        s.update(CUT, lines=False)
        a, e = t0, W(3, "weight") + 0.06  # (coming down all through the line, whole in the picture from its first frame)
        k = min(1.0, max(0.0, (t - a) / (e - a))) ** 1.7
        s["load"] = round(k, 4)
        settle = 0.010 * math.exp(-(t - e) / 0.12) * math.sin((t - e) * 34) if t > e else 0.0
        props["Load arrows"] = ("C", tr(-0.034, 0, 0.004 + 0.40 * (1 - k) + abs(settle)))
        props["Load column"] = ("C", tr(-0.014, 0, 0.0105))
    elif kind == "why":
        s.update(CUT, lines=False)
    elif kind == "grease":
        k = ramp(t, W(3, "rides") - 0.15, W(3, "greased") + 0.30)
        s.update(van="cut", lines=False, grease=round(k, 4))  # (it is coupled and loaded all along: only the grease moves; the plate's own greased surface carries the wear arcs — no separate chunk slides over it)
    elif kind == "bare":
        s.update(_yard(), van=None, tilt=math.radians(4.0), jaw=OPEN_JAW, draw=1.0, coupled=False)
    elif kind == "work":
        d, a, b, c = W(3, "pushes"), W(3, "pulls"), W(3, "steers"), W(3, "holds")
        push = ramp(t, d - 0.06, d + 0.10) * (1 - ramp(t, a - 0.22, a - 0.08))
        pull, steer, hold = _pulse(t, a - 0.05, b - 0.15, 0.12), _pulse(t, b - 0.02, c - 0.15, 0.12), ramp(t, c - 0.05, c + 0.15)
        s.update(force_push=round(push, 4), force_pull=round(pull, 4), force_steer=round(steer, 4), force_lift=round(hold, 4))
        if (f is not None and f >= C5_HOLD_CUT) or (f is None and t >= C5_HOLD_CUT / FPS - 1e-9):
            # ("and holds": a hard cut to E8-gap's low side cut: the pin's head stands under the shut jaws' lip. The arrow stands on the trailer's
            # coupler plate beside the pin — the trailer trying to lift off, not a load into the pin — and the trailer and pin rise 1.8 mm until
            # the pin's head meets the shut jaws' seat, rattle and settle: the jaws hold the pin)
            s.update(_yard(fw="half", van="plate"))
            s["holdcut"] = True
            q = max(0.0, t - c)
            up = ramp(t, c + 0.06, c + 0.22) * (1 - ramp(t, c + 0.54, c + 0.74))
            rattle = 0.00035 * abs(math.sin(q * 34)) * math.exp(-q / 0.09) if q > 0.22 else 0.0
            lift = max(0.0, 0.0018 * up - rattle * min(1.0, up / 0.9))
            s["vlift"] = round(lift, 6)
            if hold > 0.01:
                props["Lift arrow"] = ("C", tr(0.04, 0.13, 0.0097 + 0.115 * hold + lift, UP) @ np.diag([1.0, hold, hold, 1.0]))  # (standing on the coupler plate beside the pin: the trailer lifting off, not a load into the pin)
        else:
            s.update(TOP)
            s["yaw"] = round(math.radians(15) * math.sin(min(1.0, max(0.0, (t - b) / (c - 0.05 - b))) * 2 * math.pi) , 5)
            tap = 0.0
            jolt = 0.0
            if t > c:
                tap = 0.004 * abs(math.sin(min((t - c) / 0.16, 2) * math.pi)) * math.exp(-(t - c) / 0.25)
                jolt = 0.0011 * math.exp(-(t - c - 0.16) * 24) * math.sin((t - c - 0.16) * 95) if t > c + 0.16 else 0.0
            rise = 0.008 * ramp(t, c - 0.06, c + 0.16) * (1 - ramp(t, c + 0.42, c + 0.62)) + jolt  # (the lift tried at the pin: the jaws catch it and it jolts back — the pin itself does not move)
            if push > 0.01:
                props["Push arrow"] = ("F", tr(0, 0.205 - 0.04 * (1 - push), 0.016) @ np.diag([push, push, 1, 1.0]))  # forward, ahead of the pin
            if pull > 0.01:
                props["Pull arrow"] = ("F", tr(0, -0.225 - 0.04 * pull, 0.016, BACK) @ np.diag([pull, pull, 1, 1.0]))  # backward, behind the pin
            if steer > 0.01:
                props["Steer arrow"] = ("F", tr(0, 0, 0.030, rot("z", s["yaw"])) @ np.diag([1, 1, 1, 1.0]))
            if hold > 0.01:
                props["Lift arrow"] = ("F", tr(-0.086, 0.0, 0.100 + rise + tap, rot("z", math.pi / 2) @ UP) @ np.diag([hold, 1, hold, 1.0]))  # (beside the pin in the open window, rising until the jaws stop it)
    elif kind in ("pin", "mug", "ring", "hero"):
        s.update(place="studio", truck=None, fw=None, van=None, coupled=False)
        if kind == "pin":
            props["Kingpin"] = ("W", tr(0, 0, K.PIN_H + K.LIFT, rot("z", 0.25 * n)))
            props["Rule"] = props["Rule marks"] = ("W", tr(0.004, -0.092, K.LIFT, rot("z", math.radians(-8))))
            r = K.NECK_D / 2
            z = K.PIN_H + sum(K.NECK_Z) / 2
            pts.update({"line a": ("W", (0, r, z)), "line b": ("W", (0, -r, z))})
        elif kind == "mug":
            pin, mug, s["pin_in_mug"] = _mug_gag(t)
            props["Kingpin"], props["Mug"] = ("W", pin), ("W", mug)
            s["free"] = ("kingpin", "mug")
        elif kind == "ring":
            hit = W(3, "ring") + 0.02
            top = 0.125
            z = 0.098 + 0.010 * math.sin(2 * math.pi * 0.8 * (t - t0)) * (1 - ramp(t, hit - 0.5, hit - 0.2))
            z *= 1 - min(1.0, max(0.0, (t - hit + 0.20) / 0.20)) ** 2
            if t > hit:
                z = 0.006 * abs(math.sin((t - hit) * 22)) * math.exp(-(t - hit) / 0.09)
            m = tr(0, 0, top + z, rot("z", 0.9 * (t - t0)))
            props.update({q: ("W", m) for q in ("Kingpin", "Kingpin weld", "Coupler puck")})
            props["Throat ring"] = props["Ring stand"] = ("W", tr(0, 0, top + K.LIFT))
            s["free"] = ("kingpin", "coupler", "throat_ring", "ring_stand")
            s["ring_z"] = round(z, 5)
        else:
            m = tr(0, 0, 2 * K.LIFT + K.APRON_T, rot("x", math.pi) @ rot("z", 0.22 * n))
            props.update({q: ("W", m) for q in ("Kingpin", "Kingpin weld", "Coupler puck")})
    elif kind == "under":
        # (the tractor has taken up its slack and backs in from the first frames — the big reverse starts before "backs in" is said — and ends with its frame tucked under the dropped nose, the window-cut fifth wheel 1.1 m short of the pin)
        u = min(1.0, max(0.0, (t - (t0 + 0.06)) / ((t1 - 0.06) - (t0 + 0.06))))
        gap = -1.70 + 0.60 * ease(u)
        # from behind the hanging kingpin at the height of the trailer's cut-open flank: the trailer's sawn half (its coupler cut and the pin)
        # stays in frame, and the tractor's sawn frame, its far-side wheels and the window-cut fifth wheel back in under it
        s.update(_yard(gap=round(gap, 5), dz=-0.006, fw="window", van="cut", truck="cut", cutwheels=True), tilt=math.radians(5.0), jaw=OPEN_JAW, draw=1.0, coupled=False)
    elif kind in ("align", "snap", "clank", "nohand"):
        s.update(TOP, jaw=OPEN_JAW, draw=1.0, coupled=False)
        if kind == "align":
            s["gap"] = round(-0.34 + 0.262 * ease(n / (t1 - t0) * 0.80 + 0.10) / ease(0.9), 5)
        elif kind == "snap":
            u = n / (t1 - t0)
            c = (W(4, "shut") + 0.08 - t0) / (t1 - t0)  # the head meets the jaws on the word; from there time runs slow
            y = -0.078 + 0.047 * (u / c) if u < c else -0.031 * (1 - ease(min(1.0, 0.12 + 0.88 * (u - c) / (0.94 - c)))) / (1 - ease(0.12))
            s.update(gap=round(y, 5), jaw=round(_shut_angle(round(y, 4)) if y < -0.0002 else math.radians(1.6), 5))
            if u > 0.90:
                s["jaw"] = round(min(s["jaw"], math.radians(3.2)), 5)
        else:
            home = t >= W(4, "clank") - 1e-6 or kind == "nohand"
            s.update(jaw=0.0 if home else math.radians(3.0), coupled=home)
            if kind == "nohand":
                back = 1.0 - ramp(t, t0, t0 + 0.30)  # (the hand lets go: over the first seven frames the spring drives the plunger and the handle home)
                s["draw"], s["out"] = round(back, 5), round(D6_OUT * back, 5)
                s["van"] = "pin"  # (the pin hangs in the shut jaws; the coupler strip would hide it from above)
            if kind == "clank":
                h = W(4, "locking")
                if home:
                    props.update(_blobs(t - W(4, "clank")))
                pull = ramp(t, h - 0.06, h + 0.14)
                if pull > 0.01:
                    props["Pull arrow"] = ("F", tr(0, -0.232 - 0.03 * pull, 0.016, BACK) @ np.diag([pull, pull, 1, 1.0]))
                s["force_pull"] = round(pull, 4)
            else:
                s["draw"] = 0.0
                w = W(4, "escape") - 0.05
                pull = ramp(t, w, w + 0.14)  # (shown once, through the whole word, and held: no flicker)
                q = max(0.0, t - (w + 0.14))
                kick = 0.013 * math.sin(q * 46) * math.exp(-q / 0.11) if q > 0 else 0.0  # (the pull lands on the shut jaws and springs back off them: nothing opens, the pin stays)
                if pull > 0.01:
                    props["Pull arrow"] = ("F", tr(0, -0.185 - 0.030 * pull + kick, 0.016, BACK) @ np.diag([pull, pull, 1, 1.0]))  # (on the pin in the lock window: the way the pin would escape if the jaws let it, and they do not)
                s["force_pull"] = round(pull, 4)
    elif kind == "plunger":
        a, e = W(4, "plunger") + 0.10, W(4, "locks") + 0.08
        k = min(1.0, max(0.0, (t - a) / (e - a))) ** 1.8
        bounce = 0.05 * math.exp(-(t - e) / 0.05) * abs(math.sin((t - e) * 40)) if t > e else 0.0
        s.update(place="yard", fw="window", van="pin", draw=round(1 - k + bounce, 5))  # (the lock window of D6: both jaw tails in view as the wedge slides home between them)
    elif kind == "release":
        s.update(_yard(van="pin"), fw="window")  # (the lock's window is open: the handle, the plunger and the jaws share the frame)
        h, a = W(4, "hand"), W(4, "pulls")
        near, lift, pull = ramp(t, h - 0.32, h + 0.22), ramp(t, h + 0.10, h + 0.36), ramp(t, a + 0.02, a + 0.30)
        s.update(latch=round(math.radians(78) * lift, 5), out=round(D6_OUT * pull, 5), draw=round(pull, 5))  # (the handle pulled 50 mm: the plunger rides back with it)
        props["Glove"] = ("F", tr(-0.632 - s["out"] - 0.30 * (1 - near), BAR + 0.004, K.PLUNGER_Z - 0.070 * (1 - near), rot("y", math.radians(-8))))  # (the hand closes round the handle's far bar, x = -0.632)
        s["free"] = ("glove",)
    elif kind == "high":
        k = ease(n / (t1 - t0) * 0.7 + 0.15)
        s.update(_yard(gap=-1.00 + 0.55 * k, dz=0.16), **CUT, tilt=math.radians(5.0), jaw=OPEN_JAW, draw=1.0, coupled=False)
    elif kind == "skate":
        a, b = W(5, "skates") - 0.10, W(5, "top") + 0.10
        k = min(1.0, max(0.0, (t - a) / (b - a)))
        s.update(CUT, place="yard", gap=round(-0.36 + 0.56 * (k + 0.012 * math.sin(k * 50)) , 5), dz=DRAWN, jaw=OPEN_JAW, draw=1.0, coupled=False)
    elif kind == "air":
        a = W(5, "clamp") + 0.02
        k = min(1.0, max(0.0, (t - a) / 0.13)) ** 1.6
        s.update(TOP, van=None, jaw=round(OPEN_JAW * (1 - k), 5), draw=round(1 - min(1.0, max(0.0, (t - a - 0.10) / 0.10)), 5), coupled=False)
    elif kind == "looks":
        s.update(_yard(gap=0.20, dz=DRAWN), coupled=False)
        s["legs"] = rig.legs_down(-DROP_H)
    elif kind == "drop":
        gap = -0.35 - GO_V * n
        off = DROP_OFF  # the nose leaves the plate's tail
        tf = (off - gap) / GO_V
        land = math.sqrt(2 * DROP_H / G_)
        s.update(_yard(gap=round(gap, 5), dz=round(_drop_dz(tf), 5)), tilt=math.radians(5.0) * ramp(tf, 0.0, 0.12), coupled=False)
        s["legs"] = rig.legs_down(-DROP_H)
        s["dust"] = round(ramp(tf, land, land + 0.10), 4)
    elif kind == "tug":
        a, b = W(5, "tug") - 0.02, W(5, "locked")
        stroke1 = ramp(t, a, a + 0.16) * (1 - ramp(t, a + 0.30, a + 0.42))
        stroke2 = ramp(t, a + 0.42, a + 0.60)
        hold = 0.55 * ramp(t, a, a + 0.16)  # (the arrow stays long between the two tugs: no shrink to a dot)
        pull = max(hold, stroke1, stroke2)  # two tugs: the first slips back, the second holds against the locked wheels
        # the trailer sits on its locked brakes: nothing of it moves, and the tractor does not slide on its own frame either — the mount stays
        # bolted to the frame rails. The tractor's body rocks half a degree on the fifth wheel's trunnion shaft (nose up, tail down) and
        # settles back, its tyres planted; the arrow shows the pull, forward.
        rock = 0.010 * pull + 0.0006 * math.sin(2 * math.pi * 7 * (t - a)) * _pulse(t, a, b + 0.5)
        # the whole tractor with the half fifth wheel seen from the side: the cut frame holds the coupling, the mount and frame move as one piece
        s.update(_yard(surge=0.0), fw="half", van="strip", ghost=0.0, coupled=True, jaw=0.0, draw=0.0)
        s["rock"] = round(rock, 6)
        s["legs"] = rig.legs_down(0.0) - 0.045
        s["tug"] = round(pull, 4)
        props["Pull side arrow"] = ("C", tr(-0.10, 0.115 + 0.16 * pull, 0.012) @ np.diag([1, max(pull, 0.02), max(pull, 0.02), 1.0]))  # (on the plate ahead of the pin, pointing forward the way the tractor pulls: its tip travels 60 px as it grows)
    elif kind == "flash":
        s.update(_yard())
        s["legs"] = rig.legs_down(0.0) - 0.045
        props["Lip grease"] = ("F", tr())
        if label == "E7-flash":
            # (the torch clicks on at f1054 — t0 + 0.28 s, where kingpin_sfx puts the click: its head stands sideways in at the far right edge,
            # the lens and metallic bezel facing left into the lock — the axis meets the camera's way at dot(torch_axis, camera_dir) about -0.42..-0.48,
            # the viewer's side clear of the old head-on view — the front knurled ring of the grip still in frame and the tail off frame; the lens rim
            # and lens light warm white from the click, and the 20 deg beam sweeps from the right jaw to the pin as "a flashlight" is said; nothing lights
            # the jaws before that)
            t_on = t0 + 0.28
            s["beam"] = 1.0 if t >= t_on else 0.0
            s["lens_glow"] = 1.0 if t >= t_on else 0.0
            k = ramp(t, t_on, t_on + 0.25)
            sway = 0.003 * math.sin((t - t_on) * 5.0)
            lens = np.array([0.120, -0.120, -0.091])  # (the lens centre on the coupling, 0.82-1.0 of the picture width: the front bezel and lens rim in frame at the right edge, tail off frame)
            want = np.array([0.045 * (1 - k) + 0.015 * k + sway, -0.070 * (1 - k) - 0.055 * k, -0.060 * (1 - k) - 0.050 * k])
            d = want - lens
            aim = rot("z", math.pi + math.atan2(-d[0], d[1])) @ rot("x", -math.atan2(d[2], math.hypot(d[0], d[1])))
            m = tr(*lens, aim) @ tr(0, 0.035, 0)  # (the lens centre is the torch's local y = -0.035)
            props.update({"Torch": ("C", m), "Torch lens": ("C", m), "Torch beam": ("C", m @ tr(0, -0.046, 0) @ np.diag([1, 0.84, 1, 1.0]))})
            s.update(free=("torch",), on_jaws=round(k, 4))
        else:  # (E8-hidden: the torch behind the shut jaws, the hand held out of the picture)
            a = W(5, "check") + 0.06
            k = ramp(t, a - 0.12, a + 0.20)
            sway = 0.012 * math.sin((t - a) * 5.0)
            at = np.array([0.104, -0.40, -0.150])
            want = np.array([0.30 * (1 - k) + sway, -0.06, -0.060 - 0.05 * (1 - k)])
            d = want - at
            aim = rot("z", math.pi + math.atan2(-d[0], d[1])) @ rot("x", -math.atan2(d[2], math.hypot(d[0], d[1])))
            m = tr(*at, aim)
            s["beam"] = 1.0
            props.update({"Torch": ("C", m), "Torch lens": ("C", m), "Torch beam": ("C", m @ tr(0, -0.046, 0) @ np.diag([1, 0.84, 1, 1.0]))})
            props["Glove"] = ("C", m @ tr(0, 0.068, 0, rot("y", math.radians(-25))) @ np.diag([1, 1, 1, 1.0]))
            s.update(free=("torch", "glove"), on_jaws=round(k, 4))
    elif kind == "topcheck":  # (E8-gap: a low side cut through the joint — the coupler plate sits flush on the top plate, no gap, the shut jaws and pin in the cut, the torch on them; no hand in the picture)
        s.update(_yard(fw="half", van="plate"), beam=1.0, on_jaws=1.0)
        s["legs"] = rig.legs_down(0.0) - 0.045
        at = np.array([-0.55, -0.34, 0.30])
        want = np.array([0.0, 0.02, -0.06])
        d = want - at
        aim = rot("z", math.pi + math.atan2(-d[0], d[1])) @ rot("x", -math.atan2(d[2], math.hypot(d[0], d[1])))
        m = tr(*at, aim)
        props.update({"Torch": ("C", m), "Torch lens": ("C", m), "Torch beam": ("C", m @ tr(0, -0.046, 0) @ np.diag([1, 0.84, 1, 1.0]))})
        s.update(free=("torch",))
    s.setdefault("free", ())
    if s["van"] and kind in ("xray", "ghosted"):
        pts["pin"] = ("V", (0, 0, -K.PIN_H / 2))
    s.update(props=props, points=pts)
    return s


BAR = K.BAR_Y
D6_OUT = 0.050  # m: how far the gloved hand draws the release handle (the 30 mm in the casting is its lost travel)


def _base(st, ride) -> np.ndarray:
    """What the camera rides with: the rig on the highway, the tractor or the trailer in the yard, or the ground."""
    if st["place"] == "studio":
        return np.eye(4)
    W = rig.frames(dict(st, dz=0.0, yaw=0.0))
    if st["place"] == "highway" or ride == "tractor":
        return W["M"]
    if ride == "trailer":
        return rig.frames(dict(st, yaw=0.0))["M"] @ tr(0, st["gap"], st["dz"])
    return tr(*K.KP)


def camera(sh, st, t, t0, t1) -> dict:
    L = F1_WIDE if sh["label"] == "F1-pin" and st.get("ghost", 0.0) < 0.5 else C5_HOLD_LOOK if st.get("holdcut") else sh["cam"]
    if sh["to"]:
        b, a, e = sh["to"]
        L = between(L, b, ramp(t, _t(a, t0, t1), _t(e, t0, t1)))
    loc, target, f = lens(L)
    B = _base(st, sh["ride"])
    loc, target = (B[:3, :3] @ v + B[:3, 3] for v in (loc, target))
    return dict(loc=tuple(round(float(v), 5) for v in loc), target=tuple(round(float(v), 5) for v in target), lens=round(f, 4), fstop=0.0, roll=L["roll"])


def frame_state(f, segs=None):
    segs = segs or segments()
    t = f / FPS
    seg = next(s for s in reversed(segs) if s["t0"] <= t + 1e-9)
    return _state_in(seg, f, t, segs)


def carried_state(f, g, segs=None):
    """Frame g as frame f's own shot carries it there: the real frame when g is in the same shot, otherwise this shot's motion
    extrapolated one frame past its edge (the motion blur at a cut reads the shot's own movement, not the frame itself)."""
    segs = segs or segments()
    n = frame_count()
    own = next(s for s in reversed(segs) if s["t0"] <= f / FPS + 1e-9)
    if own["label"] == "F1-pin" and (f >= F1_PIN_CUT) != (g >= F1_PIN_CUT):  # the cut inside F1-pin: each side keeps its own move
        return _state_in(own, f, max(0.0, g / FPS), segs)
    if own["label"] == "C5-work" and (f >= C5_HOLD_CUT) != (g >= C5_HOLD_CUT):  # (the cut at "and holds": each side keeps its own move)
        return _state_in(own, f, max(0.0, g / FPS), segs)
    if 0 <= g < n:
        seg = next(s for s in reversed(segs) if s["t0"] <= g / FPS + 1e-9)
        if seg is own:
            return frame_state(g, segs)
    if own["label"] == "F4-loop" and g >= n:  # the loop seam: frame n is frame 0 of A1-shock, the same drop curve
        return frame_state(0, segs)
    return _state_in(own, g, max(0.0, g / FPS), segs)


def _state_in(seg, f, t, segs):
    sh, label = seg["shot"], seg["label"]
    t0, t1 = seg["t0"], seg["t1"]
    u = (t - t0) / (t1 - t0)
    st = _set_state(label, sh["state"], t, t0, t1, f)
    cam = camera(sh, st, t, t0, t1)
    push = sh["push"] * u
    if label == "F1-pin":  # (the wide hold carries F1-highway's own push on; the x-ray look pushes in from the cut)
        if st["ghost"] < 0.5:
            prev = segs[seg["index"] - 1]
            push = prev["shot"]["push"] * (t - prev["t0"]) / (prev["t1"] - prev["t0"])
        else:
            push = sh["push"] * (t - F1_PIN_CUT / FPS) / (t1 - F1_PIN_CUT / FPS)
    if label == "F4-loop":  # the opening's push, run backwards to meet it at frame 0
        push = SHOTS[0]["push"] * (t - film_seconds()) / (segs[0]["t1"] - segs[0]["t0"])
    if label == "C5-work" and st.get("holdcut"):  # (the side cut pushes in from its own cut)
        push = sh["push"] * (t - C5_HOLD_CUT / FPS) / (t1 - C5_HOLD_CUT / FPS)
    cam["lens"] = round(cam["lens"] * (1 + push), 5)
    if label == "D4-clank":  # the blow shakes the lens for three frames
        k = f - math.ceil(word_at(4, "clank") * FPS - 1e-9)
        if 0 <= k < 4:
            j = (0.0042, -0.0026, 0.0014, -0.0006)[k]
            cam["target"] = (round(cam["target"][0] + 0.4 * j, 5), cam["target"][1], round(cam["target"][2] + j, 5))
    if label == "D6-release":  # (under the trailer the arm is out of the picture)
        st["props"]["Sleeve"] = st["props"]["Glove"]
    st.update(frame=f, segment=label, t=t, film_t=t, u=u, cam=cam, part=sh["part"], set=st["place"], ride=sh["ride"], subject=(sh["subject"] or sh["part"]["name"],), card=None, card_age=0.0, fx=_fx(segs, seg["index"], f), mark=MARKS.get(label))
    if label == "F1-pin":
        st["subject"] = ("pin",) if st["ghost"] >= 0.5 else ("rig",)
    if st["mark"]:
        on = t0 + 0.10 if label == "B1-length" else word_at(2, "fifty-one") - 0.04
        st["mark"] = dict(text=st["mark"], age=round(t - on, 4)) if t >= on - 1e-9 else None
    if sh["card"] and t >= at(sh["card_at"]) - 1e-9:
        st.update(card=sh["card"], card_age=t - at(sh["card_at"]))
    st["events"] = events(st)
    return st


def events(st) -> dict:
    """Plain facts that flip when the thing said happens, read off the pose's own numbers."""
    k, label = st.get, st["segment"]
    shut = st["fw"] is not None and st["jaw"] < math.radians(0.5)
    return dict(
        mug_swallowed=st["pin_in_mug"], plate_loaded=st["load"] >= 0.999, seated=label == "C6-ring" and k("ring_z", 1) < 0.004,
        pulled=k("force_pull", 0) > 0.5, steered=abs(st["yaw"]) > math.radians(6), held=k("force_lift", 0) > 0.5, backing=label == "D1-under" and st["gap"] > -1.20,
        jaws_closing=st["fw"] is not None and st["jaw"] < OPEN_JAW - math.radians(1.2), jaw_home=shut and st["coupled"], jaw_held=shut and label == "D4-clank" and k("force_pull", 0) > 0.5, plunger_locked=st["fw"] is not None and st["draw"] < 0.02,
        handle_pulled=st["out"] > K.HANDLE_OUT / 2, skated=label == "E2-skate" and st["gap"] > -0.27, jaws_empty=shut and st["van"] is None, dropped=label == "E5-drop" and st["dz"] < -0.10,
        top_gap_closed=st["fw"] is not None and st["van"] is not None and st["coupled"] and shut and abs(st["dz"]) < 5e-4 and abs(st["gap"]) < 5e-4,
        tugged=k("tug", 0) > 0.5, tug_held=label == "E6-tug" and st["t"] > word_at(5, "locked") + 0.10 and k("tug", 0) > 0.75, checked=k("on_jaws", 0) > 0.7, pushed=k("force_push", 0) > 0.5, named_kingpin=label == REVEAL)


# ---------------------------------------------------------------- gates

PARTS = ["fifth wheel", "locking jaw", "kingpin"]
PAYOFF = ["kingpin"]
SECONDS = (53.0, 57.0)
PART_MIN_HEIGHT = 0.10  # a part shot's box must fill at least a tenth of the picture's height (no edge-on slivers: D1-under was 6 %)
HIDDEN_IN_HOOK = ("kingpin", "jaw", "jaws", "locking")


def pace(segs=None):
    from benchmarks.hook_gate import length_rule, opening_rule, script_rule

    segs = segs or segments()
    lines = [b["narration_en"] for b in _audio()["beats"]]
    seconds, starts = total_seconds(), line_starts()
    script = script_rule(lines, PAYOFF, PARTS, starts, seconds)
    problems = opening_rule(segs, starts[1]) + length_rule(seconds) + script["problems"]
    if not SECONDS[0] <= seconds <= SECONDS[1]:
        problems.append(f"{seconds:.1f} s, outside the brief's {SECONDS[0]:g}-{SECONDS[1]:g} s")
    problems += [f"line {i}: a comma right after its first word" for i, line in enumerate(lines, 1) if line.split()[0].endswith(",")]
    problems += [f"line 1 gives {w!r} away" for w in HIDDEN_IN_HOOK if w in lines[0].lower().split()]
    cuts = 60 * len(segs) / seconds
    n = sum(len(line.replace("—", " ").split()) for line in lines)
    wpm = 60 * n / seconds
    if not 150 <= wpm <= 215 or cuts < 18:
        problems.append(f"pace: {wpm:.0f} words and {cuts:.0f} cuts a minute")
    problems += [f"{s['label']} lasts {s['t1'] - s['t0']:.2f} s" for s in segs if not 0.9 <= s["t1"] - s["t0"] <= 3.6]
    close = sum(s["t1"] - s["t0"] for s in segs if s["shot"]["close"]) / seconds
    if close < 0.35:
        problems.append(f"part close-ups fill {close:.0%} of the film (at least 35 %)")
    return dict(status="FAIL" if problems else "PASS", problems=problems, script=script, cuts_per_min=round(cuts, 1), words=n, wpm=round(wpm, 1), payoff_at=round(word_at(6, "kingpin") / seconds, 3),
                seconds=seconds, closeup_share=round(close, 3), words_from="the plan's estimate" if estimated() else "the recording")


def scene_alignment(segs=None):
    segs = segs or segments()
    problems = [f"wrong shot for line {i}" for i, t in enumerate(line_starts(), 1)
                if not any(i in s["lines"] and s["t0"] <= t + 0.06 < s["t1"] for s in segs)]
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def visible_action(rows=None):
    """What is said is what happens in its shot, read from the frames' own numbers."""
    rows = rows or [frame_state(f) for f in range(frame_count())]
    by = {}
    for r in rows:
        by.setdefault(r["segment"], []).append(r)
    problems = []

    def ev(name):
        return lambda a: not a[0]["events"][name] and a[-1]["events"][name]

    def goes(key, by_at_least):
        return lambda a: abs(a[-1][key] - a[0][key]) >= by_at_least
    for label, what, ok in [
        ("A1-shock", "the nose dropping from frame 0", lambda a: a[-1]["dz"] < a[0]["dz"] - 0.15), ("A2-xray", "the shell clearing", goes("ghost", 0.9)), ("B1-length", "the trailer rolling by", goes("s", 20)),
        ("B3-mug", "the mug swallowing the pin", ev("mug_swallowed")), ("C2-weight", "the load landing on the plate", ev("plate_loaded")), ("C3-plate", "grease pressed out", goes("grease", 0.9)), ("C6-ring", "the pin landing in the ring", ev("seated")),
        ("C5-work", "a pull, a turn and a hold", lambda a: all(any(r["events"][k] for r in a) for k in ("pulled", "steered", "held")) and not a[0]["events"]["pulled"]),
        ("D1-under", "the tractor backing in", ev("backing")), ("D2-align", "the pin sliding in between open jaws", lambda a: goes("gap", 0.15)(a) and all(r["jaw"] == OPEN_JAW for r in a)), ("D3-snap", "the jaws closing round the pin", ev("jaws_closing")),
        ("D4-clank", "the jaws home on the clank", ev("jaw_home")), ("D5-plunger", "the plunger driven home", ev("plunger_locked")), ("D6-release", "the handle pulled with the jaws still shut", lambda a: ev("handle_pulled")(a) and all(r["jaw"] == 0 for r in a)),
        ("D7-nohand", "a tug the lock takes", lambda a: any(r["events"]["pulled"] for r in a) and all(r["events"]["jaw_home"] for r in a)), ("E1-high", "daylight over the plate", lambda a: all(r["dz"] > 0.1 for r in a) and goes("gap", 0.2)(a)),
        ("E2-skate", "the pin crossing the plate's top", ev("skated")), ("E3-air", "the jaws shut on nothing", ev("jaws_empty")), ("E4-looks", "a rig that stands still", lambda a: a[0]["gap"] == a[-1]["gap"]), ("E5-drop", "the nose falling", ev("dropped")),
        ("E6-tug", "the tug against locked wheels", lambda a: ev("tugged")(a) and all(r["locked"] for r in a)), ("E7-flash", "the light on the shut jaws", lambda a: ev("checked")(a) and all(r["events"]["jaw_home"] for r in a)), ("E8-gap", "the pin standing in the shut jaws with no gap up top", lambda a: all(r["events"]["top_gap_closed"] and r["events"]["jaw_home"] for r in a)), ("E8-hidden", "the shut jaws hiding the pin", lambda a: all(r["events"]["jaw_home"] and r["events"]["checked"] for r in a)),
        ("F2-pushpull", "the push, then the pull", lambda a: (lambda ip, il: ip is not None and il is not None and ip < il)(next((i for i, r in enumerate(a) if r["events"]["pushed"]), None), next((i for i, r in enumerate(a) if r["events"]["pulled"]), None))), (REVEAL, "the kingpin as it is named", lambda a: all(r["events"]["named_kingpin"] for r in a)),
        ("F4-loop", "the rig holding together, then easing out", lambda a: a[0]["gap"] == 0 and a[-1]["gap"] < -0.9 and all(r["dz"] == 0 for r in a)),
    ]:
        if not by.get(label) or not ok(by[label]):
            problems.append(f"{label} does not show {what}")
    return dict(status="FAIL" if problems else "PASS", problems=problems)


def drift_time(frame, segment):
    return (frame - frame_count() if segment == "F4-loop" else frame) / FPS


def loop_seam():
    """The last frame is one frame before frame 0: the same camera on the rig, the rig one frame further back on the same bend."""
    a, b, c = frame_state(frame_count() - 1), frame_state(0), frame_state(1)
    problems, rel = [], []
    for s in (a, b, c):
        B = np.linalg.inv(_base(s, s["ride"]))  # (in the frame the shots ride: here the ground under the coupling)
        rel.append([B[:3, :3] @ np.asarray(s["cam"][k]) + B[:3, 3] for k in ("loc", "target")])
    if max(np.abs(p - q).max() for p, q in zip(rel[0], rel[1])) > 2e-4 or abs(a["cam"]["lens"] / b["cam"]["lens"] - 1) > 0.004:
        problems.append("the camera jumps")
    if (any(a[k] != b[k] for k in ("place", "truck", "fw", "van", "ghost", "jaw", "lines"))
            or any(abs(a[k] - b[k]) > abs(c[k] - b[k]) + 1e-9 for k in ("dz", "gap")) or a["card"]):
        problems.append("the opening's scene is not the last one")
    road = [b["s"] - a["s"], c["s"] - b["s"]]
    if abs(road[0] - road[1]) > 0.01:
        problems.append(f"the rig covers {road[0]:.2f} and {road[1]:.2f} m round the seam")
    if not (SHOTS[0]["fixed"] and SHOTS[-1]["fixed"]):
        problems.append("the lens drifts across the seam")
    return dict(status="FAIL" if problems else "PASS", problems=problems, road_m=[round(v, 3) for v in road], lens=[a["cam"]["lens"], b["cam"]["lens"]])


def opening_rows(frames=None) -> list[dict]:
    """The opening frames' records for hook_gate.opening_hook, from the predicted picture (the assembly uses the rendered ones)."""
    from .kingpin_say_show import box01

    return [{"frame": f, "segment": st["segment"], "parts": [{"subject_box": box01(st, st["subject"][0])}]}
            for f in frames or range(FPS) for st in [frame_state(f)]]


def opening_hook():
    from benchmarks import hook_gate

    return hook_gate.opening_hook(opening_rows(range(int(segments()[0]["t1"] * FPS) + 2)), segments(), line_starts()[1], FPS)


def part_closeup():
    from benchmarks import hook_gate

    from .kingpin_say_show import box01

    shots = []
    for s in segments():
        if s["shot"]["part"]:
            fs = [f for f in range(math.ceil(s["t0"] * FPS - 1e-9), math.ceil(s["t1"] * FPS - 1e-9)) if f < frame_count()]
            fs = sorted({fs[0], fs[len(fs) // 2], fs[-1]} | set(fs[len(fs) // 2:][::6]))
            shots.append({"label": s["label"], "part": s["shot"]["part"]["name"], "boxes": [box01(frame_state(f), s["shot"]["part"]["name"]) for f in fs]})
    return hook_gate.part_closeup(shots, min_height=PART_MIN_HEIGHT)


def caption_clear():
    """The subject of every shot stands above the captions: at least 60 % of its height in the picture is over the band's top."""
    from .kingpin_say_show import box01

    top, problems, out = 1 - 1160 / 1920, [], {}
    for s in segments():
        name = s["shot"]["subject"] or s["shot"]["part"]["name"]
        b = box01(frame_state(math.ceil((s["t0"] + 0.6 * (s["t1"] - s["t0"])) * FPS)), name)
        lo, hi = max(0.0, b[2]), min(1.0, b[3])
        share = 1.0 if lo >= top else max(0.0, (hi - top) / max(hi - lo, 1e-6))
        out[s["label"]] = round(share, 2)
        if share < 0.60:
            problems.append(f"{s['label']}: only {share:.0%} of the {name} is above the captions")
    return dict(status="FAIL" if problems else "PASS", problems=problems, above=out)


def first_second():
    from benchmarks import hook_gate

    return hook_gate.first_second(cards(), first_word_s())


def still_frames():
    """(frame, label): frame 0's picture, each moment something hits, shuts or falls, one look at every other shot, the last frame."""
    out = []
    for s in segments():
        a, e = s["t0"], s["t1"]
        t = {"A1-shock": 0.0, "A2-xray": word_at(1, "mug") + 0.2, "B1-length": a + 0.42, "B3-mug": word_at(2, "swallow") + 0.02, "C2-weight": word_at(3, "weight") + 0.20, "C5-work": word_at(3, "pulls") + 0.35, "C6-ring": word_at(3, "ring") + 0.15,
             "D1-under": word_at(4, "backs") + 0.40, "D4-clank": word_at(4, "clank") + 0.12, "D5-plunger": word_at(4, "locks") + 0.20, "D6-release": word_at(4, "pulls") + 0.36, "D7-nohand": word_at(4, "escape") + 0.15, "E2-skate": word_at(5, "skates") + 0.12,
             "E3-air": word_at(5, "clamp") + 0.25, "E5-drop": e - 0.10, "E6-tug": word_at(5, "locked") + 0.25, "E7-flash": word_at(5, "flashlight") + 0.10, "E8-gap": word_at(5, "gap") + 0.22, "E8-hidden": word_at(5, "shut") + 0.24, "F1-pin": (F1_PIN_CUT + 2) / FPS, "F2-pushpull": word_at(6, "pulls") + 0.30, "F4-loop": (frame_count() - 1) / FPS}.get(s["label"], a + 0.62 * (e - a))
        t = min(t, e - 1.5 / FPS) if s["label"] != "F4-loop" else t
        out.append((max(math.ceil(a * FPS - 1e-9), int(round(t * FPS, 6))), s["label"]))
    return out


def coupling_fit():
    return rig.coupling_fit()


def validate():
    return {fn.__name__: fn() for fn in (coupling_fit, pace, opening_hook, first_second, part_closeup, caption_clear, scene_alignment, visible_action, loop_seam)}


if __name__ == "__main__":
    from . import kingpin_say_show

    checks = validate()
    said = kingpin_say_show.predict()
    checks["say_show (level A: predicted, visibility not measured)"] = {"status": said["status"], "problems": said["problems"], "claims": len(kingpin_say_show.CLAIMS)}
    print(json.dumps(checks, indent=2, default=float))
    raise SystemExit(any(r["status"] != "PASS" for r in checks.values()))
