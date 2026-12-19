"""EP.69 timeline: why brakes squeal (the brake pad's wear tab). About 43 s, one chain (problem -> what wears -> the fix -> how it
warns -> what ignoring it does), frame 1 at the event's peak (the red car's front corner, wheel off, the disc turning with no pad left on
it: the steel backing plate grinding the iron, sparks pouring out of the caliper, the disc's faces gouged), a card from frame 0 and the
voice at once, and a last shot that runs into the first frame (the loop).

Lines and shots:
1. Those sparks are steel grinding on steel. | This car's brake pads are completely gone.  A1 the corner, held ("STEEL ON STEEL").
   A2 the caliper's trailing end from outside the disc: the bare backing plates on both faces, the sparks leaving ("NO PADS").
2. Every time you brake, | the pads squeeze the spinning disc, | and they wear a little thinner.  B1 new pads: the caliper clamps the
   turning disc.  B2 the section from above: the pads close on the disc.  B3 the inboard pad close, stop after stop, its block thinner
   ("WEARS THIN").
3. New, they're about half an inch thick. | But they hide behind the wheel, where nobody looks.  C1 on the bench: a new pad beside a
   steel rule ("1/2 INCH").  C2 the wheel slides back onto the studs: the caliper gone from view.
4. So engineers bend a little steel tab onto the pad, | on purpose, pointing at the disc.  D1 (the reveal, the sting on "tab") the
   pad's leading end on the bench: the tab lights up orange ("SQUEALER").  D2 in the caliper, from outside the disc: the tab's finger
   toward the disc, the gap circled.
5. When the pad wears down to about a tenth of an inch, | the tab touches the disc first, and it screams.  E1 the same view: the block
   wears, the gap closes ("1/10 INCH").  E2 the brake on: the tab on the disc, circled ("SQUEAL!").
6. That high squeal when you brake isn't a broken part. | It's your pads asking to be replaced.  F1 the wheel back on, turning: the
   brake clamps, the squeal.  F2 the bench: the worn pad, its tab level with its block, beside the new one ("REPLACE ME").
7. Ignore it, and the pad runs out, | and the steel plate behind it hits the disc.  G1 the section: the block gone, the plate closing on
   the disc.  G2 the trailing end again: plate on disc, the first sparks.
8. Now it's metal on metal: the disc gets gouged, | the stops get longer, | and the sparks start flying.  H1 the disc's gouged face,
   close ("GOUGED").  H2 the corner: the clamped disc slowing only slowly ("LONGER STOPS").  H3 the sparks pouring: the camera runs
   into frame 1's.

Cameras: "c" the corner (the hub's centre; +x the car's front, +y outboard, +z up), "k" the section (the disc's centre, same axes),
"b" the bench top's centre (+z up)."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

from benchmarks.brake_squeal import squeal_geom as SG
from benchmarks.brake_vanes import vane_geom as G

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep69-audio"
REVEAL = "D1-tab"
CAPTION_LOW = ("B1-clamp", "B3-thinner", "C1-new", "D1-tab", "D2-gap", "E1-wear", "E2-touch", "F2-replace", "G1-runout")
W0 = 6.0                        # rad/s: the disc's turn in frame 1 (drawn slower than the road wheel: a slowed shot; the sparks keep
                                # their real speed)

CARDS = [("STEEL ON STEEL", 0.0, (1, "this")), ("NO PADS", (1, "completely"), (2,)), ("WEARS THIN", (2, "wear"), (3,)),
         ("1/2 INCH", (3, "half"), (3, "but")), ("SQUEALER", (4, "tab"), (4, "pointing")), ("1/10 INCH", (5, "tenth"), (5, "the", 2)),
         ("SQUEAL!", (5, "screams"), (6,)), ("REPLACE ME", (6, "asking"), (7,)), ("GOUGED", (8, "gouged"), (8, "the", 2)),
         ("LONGER STOPS", (8, "stops"), (8, "and"))]


def cam(mode, loc, target, lens, fstop=0.0, roll=0.0) -> dict:
    return {"mode": mode, "loc": tuple(float(v) for v in loc), "target": tuple(float(v) for v in target), "lens": float(lens),
            "fstop": float(fstop), "roll": float(roll)}


def c(*a, **k):
    return cam("c", *a, **k)


def k_(*a, **k):
    return cam("k", *a, **k)


def b(*a, **k):
    return cam("b", *a, **k)


def push(cm: dict, k: float = 0.08, lens: float = 2.0) -> dict:
    lo, tg = cm["loc"], cm["target"]
    return dict(cm, loc=tuple(p + (q - p) * k for p, q in zip(lo, tg)), lens=cm["lens"] + lens)


def W(line: int, word: str, k: int = 1, off: float = 0.0) -> tuple:
    return ("w", line, word, k, off)


def _polar_c(r: float, phi: float, y: float) -> tuple:
    """A point of the disc frame (radius, angle, axle) in the corner's world-axed frame (disc y -> -z, disc z -> y)."""
    return (r * math.cos(phi), y, -r * math.sin(phi))


# the views
HOOK = c((0.30, 0.34, 0.10), (-0.02, 0.01, 0.025), 36.0, 14.0)          # front-outboard, a little high: the disc, the caliper, the sparks
HOOK_IN = c((0.285, 0.325, 0.095), (-0.02, 0.01, 0.025), 37.0, 14.0)
GRIND = c((-0.34, 0.22, 0.09), (-0.12, 0.0, 0.05), 32.0, 12.0)        # behind the caliper, low: the plates meet the disc, sparks up
CLAMP = c((-0.30, 0.26, 0.16), (-0.125, 0.0, 0.03), 40.0, 16.0)        # EP.59's B1
SEC = k_((-0.012, -0.02, 0.262), (-0.112, 0.004, 0.0), 66.0)          # EP.59's B2: the section from above
SEC_PAD = k_((-0.040, -0.035, 0.150), (-0.118, -0.010, 0.0), 72.0)    # closer, on the inboard pad and the disc's face
BENCH_SIDE = b((-0.10, -0.19, 0.026), (-0.10, 0.0, 0.010), 55.0)      # at bench height: the new pad, the rule beside it
TAB_PHI = SG.TAB_A
BENCH_TAB = b((-0.074, 0.175, 0.058), (-0.072, 0.066, 0.009), 55.0)   # from the pad's end: the tab beside the block
WHEEL_ON = c((0.42, 0.95, 0.10), (-0.01, 0.06, 0.0), 34.0, 11.0)


def _tab_cam(back: float, out: float, ax: float, lens: float, tr: float = -0.004, tz: float = -0.006) -> dict:
    """A view of the tab section ("t": the corner frame, turned with the section): from the cut-away half, `back` m along the disc's
    turn short of the tab's tip, `out` m out along its radius, `ax` m along the axle; aimed between the finger and the disc's face."""
    a = SG.TAB_A
    ca, sa = math.cos(a), math.sin(a)
    tip = ((SG.TAB_R1 + tr) * ca, (SG.TAB_R1 + tr) * sa, tz)
    p = (tip[0] + sa * back + ca * out, tip[1] - ca * back + sa * out, tip[2] + ax)
    return cam("t", (p[0], p[2], -p[1]), (tip[0], tip[2], -tip[1]), lens)


TAB_WIDE = _tab_cam(0.14, 0.0, -0.006, 60.0, -0.012, -0.004)
TAB_CLOSE = _tab_cam(0.09, 0.0, -0.004, 118.0, -0.004, -0.004)
TAB_CLOSER = _tab_cam(0.08, 0.002, -0.006, 125.0, -0.003, -0.004)
FACE = c((0.03, 0.215, 0.075), (-0.085, 0.028, 0.03), 44.0, 16.0)      # EP.59's A2: the outboard friction face, close
WIDE = c((0.33, 0.37, -0.05), (-0.01, 0.015, 0.01), 38.0, 14.0)        # EP.59's C1
BENCH_PAIR = b((-0.019, -0.17, 0.13), (-0.019, 0.03, 0.006), 40.0, 8.0)  # from the front, above: the new and the worn pad


def part(name: str, groups: list, pts: list | None = None) -> dict:
    p = {"name": name, "groups": list(groups)}
    if pts:
        p["pts"] = [tuple(x) for x in pts]
    return p


def _tab_pts() -> list:
    """The tab's finger and the gap in front of it, up to the disc's face (corner frame), for the gap shots' part box and view."""
    out = []
    for dphi in (-SG.TAB_HALF, SG.TAB_HALF):
        for r in (SG.TAB_R1 - 0.006, SG.TAB_R1 + 0.002):
            for y in (-0.016, -0.0003):
                out.append(_polar_c(r, SG.TAB_A + dphi, y))
    return out


SEC_PLATES = part("the bare backing plates", ["sec_plates"],             # their cut faces, on the disc (the cut set)
                  [_polar_c(r, G.PHI_C - 0.003, z) for r in (G.BP_R0 + 0.004, G.BP_R1 - 0.004)
                   for z in (-0.5 * G.BP_T, G.FRONT.thick + 0.5 * G.BP_T)])
TAB_GAP = part("the tab and the disc", ["tab", "pad_in"], _tab_pts())
FACE_PART = part("the disc's gouged face", ["disc"], [_polar_c(r, G.PHI_C + a, G.FRONT.thick) for r in (0.10, 0.148)
                                                       for a in (-0.9, -0.45, 0.0)])

SHOTS = [
    # 1
    dict(label="A1-hook", cue=0.0, lines=(1,), set="corner", cam=[("start", HOOK), ("end", HOOK_IN)], subject=["disc", "caliper"],
         t=0.0, squeeze=1.0, omega=W0, sparks=1.0, scored=True, heat=0.35, loop_clock=False),
    dict(label="A2-gone", out="zoom", cue=(1, "this"), lines=(1,), set="cut", cam=[("start", SEC), ("end", SEC_PAD)],
         subject=["sec_pads"], part=SEC_PLATES, t=0.0, squeeze=1.0, omega=W0, sparks=1.0,
         scored=True, heat=0.35),
    # 2
    dict(label="B1-clamp", out="whip", cue=(2,), lines=(2,), set="corner", cam=[("start", CLAMP), ("end", push(CLAMP, 0.08, 1.0))],
         subject=["caliper"], part=part("the caliper", ["caliper_core"]), t=SG.PAD_T, squeeze=[("start", 0.0), (W(2, "brake", 1, 0.1), 1.0)],
         omega=[("start", 7.0), ("end", 2.5)]),
    dict(label="B2-squeeze", cue=(2, "pads"), lines=(2,), set="cut", cam=[("start", SEC), ("end", push(SEC, 0.04, 1.0))],
         subject=["sec_pads"], part=part("the pads", ["sec_pads"]), t=SG.PAD_T,
         squeeze=[("start", 0.0), (W(2, "squeeze", 1, 0.25), 1.0)], omega=[("start", 2.0), ("end", 0.6)]),
    dict(label="B3-thinner", cue=(2, "and"), lines=(2,), set="cut", cam=[("start", SEC_PAD), ("end", push(SEC_PAD, 0.06, 1.5))],
         subject=["sec_pad_in"], part=part("the pad's friction block", ["sec_pad_in"]), t=[("start", SG.PAD_T), ("end", 0.62 * SG.PAD_T)],
         pulses=3, omega=1.5),
    # 3
    dict(label="C1-new", out="whip", cue=(3,), lines=(3,), set="bench", cam=[("start", BENCH_SIDE), ("end", push(BENCH_SIDE, 0.10, 4.0))],
         subject=["bench_new"], part=part("the new pad", ["bench_new"]), bench=("new", "rule")),
    dict(label="C2-hidden", cue=(3, "but"), lines=(3,), set="corner", cam=[("start", WHEEL_ON), ("end", push(WHEEL_ON, 0.06, 1.0))],
         subject=["wheel"], t=0.62 * SG.PAD_T, omega=0.0, wheel=[("start", 1.0), (W(3, "wheel", 1, 0.15), 0.0)]),
    # 4
    dict(label="D1-tab", cue=(4,), lines=(4,), set="bench", cam=[("start", BENCH_TAB), ("end", push(BENCH_TAB, 0.25, 6.0))],
         subject=["bench_new"], part=part("the tab", ["bench_new_tab"]), bench=("new",),
         glow=[("start", 0.0), (W(4, "tab", 1, -0.05), 0.0), (W(4, "tab", 1, 0.25), 1.0)]),
    dict(label="D2-gap", out="zoom", cue=(4, "pointing"), lines=(4,), set="tabcut", cam=[("start", TAB_WIDE), ("end", TAB_CLOSE)],
         subject=["tab", "pad_in"], part=TAB_GAP, t=0.45 * SG.PAD_T, squeeze=0.0, omega=1.2, glow=1.0,
         fx={"circle": ("start", "end", "tab")}),
    # 5
    dict(label="E1-wear", cue=(5,), lines=(5,), set="tabcut", cam=[("start", TAB_CLOSE), ("end", TAB_CLOSER)],
         subject=["tab", "pad_in"], part=TAB_GAP, t=[("start", 0.45 * SG.PAD_T), (W(5, "tenth", 1, 0.3), SG.TAB_AT + 0.0002)],
         squeeze=0.5, omega=1.6, glow=1.0),
    dict(label="E2-touch", cue=(5, "the", 2), lines=(5,), set="tabcut", cam=[("start", TAB_CLOSER), ("end", push(TAB_CLOSER, 0.08, 3.0))],
         subject=["tab", "pad_in"], part=TAB_GAP, t=SG.TAB_AT, squeeze=[("start", 0.5), (W(5, "touches", 1, 0.1), 1.0)], omega=2.5,
         glow=1.0, fx={"circle": (W(5, "touches", 1, 0.1), "end", "tab"), "waves": (W(5, "touches", 1, 0.1), "end", "tab")}),
    # 6
    dict(label="F1-brake", out="whip", cue=(6,), lines=(6,), set="corner", cam=[("start", WHEEL_ON), ("end", push(WHEEL_ON, 0.05, 1.0))],
         subject=["wheel"], t=SG.TAB_AT, wheel=0.0, omega=[("start", 9.0), (W(6, "brake", 1, 0.0), 8.0), ("end", 0.0)],
         squeeze=[("start", 0.0), (W(6, "brake", 1, -0.1), 0.0), (W(6, "brake", 1, 0.1), 1.0)]),
    dict(label="F2-replace", cue=(6, "it's"), lines=(6,), set="bench", cam=[("start", BENCH_PAIR), ("end", push(BENCH_PAIR, 0.08, 3.0))],
         subject=["bench_worn", "bench_new"], part=part("the worn pad and a new one", ["bench_worn", "bench_new"]), bench=("new", "worn"), glow=1.0),
    # 7
    dict(label="G1-runout", out="whip", cue=(7,), lines=(7,), set="cut", cam=[("start", SEC_PAD), ("end", push(SEC_PAD, 0.06, 1.5))],
         subject=["sec_pad_in"], part=part("the backing plate", ["sec_pad_in"]), t=[("start", SG.TAB_AT), (W(7, "out", 1, 0.2), 0.0)],
         squeeze=1.0, omega=1.5),
    dict(label="G2-plate", cue=(7, "steel"), lines=(7,), set="corner", cam=[("start", GRIND), ("end", push(GRIND, 0.06, 2.0))],
         subject=["disc", "caliper"], t=0.0, squeeze=1.0, omega=W0, scored=False,
         sparks=[("start", 0.3), (W(7, "hits", 1, 0.25), 0.55)]),
    # 8
    dict(label="H1-gouge", out="zoom", cue=(8,), lines=(8,), set="corner", cam=[("start", FACE), ("end", push(FACE, 0.08, 2.0))],
         subject=["disc"], part=FACE_PART, t=0.0, squeeze=1.0, omega=W0, sparks=0.8, scored=True, heat=0.25),
    dict(label="H2-longer", cue=(8, "the", 2), lines=(8,), set="corner", cam=[("start", WIDE), ("end", push(WIDE, 0.05, 1.0))],
         subject=["disc", "caliper"], t=0.0, squeeze=1.0, omega=[("start", 9.0), ("end", 7.0)], sparks=0.8, scored=True, heat=0.3),
    dict(label="H3-loop", cue=(8, "and"), lines=(8,), set="corner", cam=[("start", push(HOOK, -0.25, -4.0)), ("last", "opening")],
         subject=["disc", "caliper"], t=0.0, squeeze=1.0, omega=W0, sparks=1.0, scored=True, heat=0.35, loop_clock=True),
]


# ---------------------------------------------------------------- the narration's clock

@functools.lru_cache(maxsize=None)
def _audio() -> dict:
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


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
    from benchmarks.brake_squeal.build_audio import onset_words, tighten_words
    s = line_starts()[line - 1]
    tw, _, _ = tighten_words(line, _capture()["beats"][line - 1]["words"])
    onsets = _audio().get("first_word_onsets")
    tw = onset_words(tw, onsets[line - 1] if onsets else None)
    return _split(tw, s, tw[0]["start"] - 0.06)


def first_word_s() -> float:
    return words(1)[0]["start"]


def _norm(t: str) -> str:
    return t.split()[0].lower().replace("’", "'").replace("‘", "'").strip(".,!?:;'\"“”")


def word_at(line: int, word: str, k: int = 1) -> float:
    hits = [w["start"] for w in words(line) if _norm(w["text"]) == word]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def word_end(line: int, word: str, k: int = 1) -> float:
    hits = [w["end"] for w in words(line) if _norm(w["text"]) == word]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def at(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return max(0.0, line_starts()[st - 1] - 0.06)
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    return word_at(*st) - 0.04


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


# ---------------------------------------------------------------- curves

def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def _curve(seg, spec, t: float, default: float = 0.0) -> float:
    """A constant, or knots [(ref, value)] eased between (held flat past the ends)."""
    if spec is None:
        return default
    if isinstance(spec, (int, float)):
        return float(spec)
    pts = [(_t(r, seg["t0"], seg["t1"]), float(v)) for r, v in spec]
    xs = [p[0] for p in pts]
    if any(q <= p for p, q in zip(xs, xs[1:])):
        raise ValueError(f"{seg['label']}: knots out of order {xs}")
    if t <= xs[0]:
        return pts[0][1]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if t <= xb:
            return ya + (yb - ya) * _ease((t - xa) / (xb - xa))
    return pts[-1][1]


def _pulses(n: int, u: float) -> tuple[float, float]:
    """n stops in the shot (EP.59): (squeeze, how many are done, smoothly); each stop clamps for 60 % of its slot."""
    x = min(n - 1e-9, max(0.0, u * n))
    i, f = int(x), x - int(x)
    sq = _ease(f / 0.12) * (1.0 - _ease((f - 0.6) / 0.12))
    return round(sq, 5), i + _ease((f - 0.05) / 0.55)


def _omega(seg, t: float) -> float:
    return _curve(seg, seg["shot"].get("omega", 0.0), t)


@functools.lru_cache(maxsize=None)
def _spin0(i: int) -> float:
    """Each shot's disc angle at its start: frame 1's runs from 0 at the film's start; the loop's so it reaches frame 1's angle one
    frame after the film's last; the rest from a fixed offset (they are cuts)."""
    seg = segments()[i]
    if seg["shot"].get("loop_clock"):
        return W0 * (seg["t0"] - film_seconds())
    return 0.0 if i == 0 else 0.37 * i


def spin_angle(seg, t: float) -> float:
    """The disc's angle: its start angle plus the integral of the shot's omega (trapezoids every 10 ms)."""
    t0 = seg["t0"]
    n = max(1, int(math.ceil((t - t0) / 0.01)))
    h = (t - t0) / n
    acc = 0.0
    prev = _omega(seg, t0)
    for j in range(1, n + 1):
        cur = _omega(seg, t0 + j * h)
        acc += 0.5 * (prev + cur) * h
        prev = cur
    return _spin0(seg["index"]) + acc


# ---------------------------------------------------------------- cameras

@functools.lru_cache(maxsize=None)
def _opening_cam() -> dict:
    return dict(SHOTS[0]["cam"][0][1])


def _camera(seg, t: float) -> dict:
    keys = [(_t(r, seg["t0"], seg["t1"]), _opening_cam() if cm == "opening" else cm) for r, cm in seg["shot"]["cam"]]
    if t <= keys[0][0]:
        return dict(keys[0][1])
    for (ta, ca), (tb, cb) in zip(keys, keys[1:]):
        if t <= tb:
            u = _ease((t - ta) / (tb - ta))
            return {"mode": ca["mode"], "loc": tuple(a + (e - a) * u for a, e in zip(ca["loc"], cb["loc"])),
                    "target": tuple(a + (e - a) * u for a, e in zip(ca["target"], cb["target"])),
                    "lens": ca["lens"] + (cb["lens"] - ca["lens"]) * u, "fstop": ca["fstop"] if u < 0.5 else cb["fstop"],
                    "roll": ca["roll"] + (cb["roll"] - ca["roll"]) * u}
    return dict(keys[-1][1])


# ---------------------------------------------------------------- the edit's layer

TRANS_FRAMES = 3


def _fx(segs, i: int, f: int) -> dict:
    seg = segs[i]
    t = f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "trans": None, "draw": []}
    for kind in ("circle", "waves"):
        spec = (sh.get("fx") or {}).get(kind)
        if spec:
            a, e = _t(spec[0], seg["t0"], seg["t1"]), _t(spec[1], seg["t0"], seg["t1"])
            if a <= t < e + 1e-9:
                fx["draw"].append({"kind": kind, "on": spec[2], "progress": round(_ease((t - a) / 0.32), 5), "age": round(t - a, 4)})
    if i + 1 < len(segs) and sh.get("out") in ("zoom", "whip"):
        n_out = int(math.floor(segs[i + 1]["t0"] * FPS - 1e-9))
        k = n_out - f
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": sh["out"], "side": "out", "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    if i > 0 and segs[i - 1]["shot"].get("out"):
        kind = segs[i - 1]["shot"]["out"]
        n_in = int(math.ceil(seg["t0"] * FPS - 1e-9))
        k = f - n_in
        if 0 <= k < TRANS_FRAMES:
            fx["trans"] = {"kind": kind, "side": "in", "amount": round(1.0 - k / TRANS_FRAMES, 5)}
    return fx


# ---------------------------------------------------------------- one frame

def frame_state(f: int, segs=None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    i = next((j for j, x in enumerate(segs) if x["t0"] <= ft < x["t1"]), len(segs) - 1)
    seg = segs[i]
    sh = seg["shot"]
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    kd = next((k for k in cards() if k["t0"] <= ft < k["t1"]), None)
    if sh.get("pulses"):
        squeeze, _done = _pulses(sh["pulses"], u)
    else:
        squeeze = _curve(seg, sh.get("squeeze"), ft)
    t_blk = _curve(seg, sh.get("t"), ft, SG.PAD_T)
    gs = SG.state(t_blk, squeeze)
    return {"frame": f, "film_t": ft, "segment": seg["label"], "u": round(u, 5), "t": round(ft - seg["t0"], 5), "set": sh["set"],
            "part": sh.get("part"), "card": kd["text"] if kd else None, "card_age": round(ft - kd["t0"], 5) if kd else None,
            "subject": list(sh.get("subject", [])), "cam": _camera(seg, ft), "fx": _fx(segs, i, f), "caption_low": seg["label"] in CAPTION_LOW,
            "reveal": seg["reveal"], "t_block": round(t_blk, 7), "squeeze": round(squeeze, 5), "gap": round(gs["gap"], 7),
            "tab_gap": round(gs["tab_gap"], 7), "plate_gap": round(gs["plate_gap"], 7), "tab_h": round(gs["tab_h"], 7),
            "omega": round(_omega(seg, ft), 5), "spin": round(spin_angle(seg, ft), 6),
            "sparks": round(_curve(seg, sh.get("sparks"), ft), 5),
            "sclock": round(ft - film_seconds() if sh.get("loop_clock") else ft, 6), "scored": bool(sh.get("scored", False)),
            "heat": round(_curve(seg, sh.get("heat"), ft), 5), "wheel": round(_curve(seg, sh.get("wheel"), ft, 1.0), 5), "wheel_shown": "wheel" in sh,
            "glow": round(_curve(seg, sh.get("glow"), ft), 5), "bench": list(sh.get("bench", ()))}


# ---------------------------------------------------------------- gates decided from the timeline alone

def pace(segs=None) -> dict:
    from benchmarks.hook_gate import length_rule, opening_rule
    segs = segs or segments()
    a = _audio()
    n_words = sum(len(bt["narration_en"].split()) for bt in a["beats"])
    secs = total_seconds()
    wpm = 60 * n_words / secs
    cuts = 60 * len(segs) / secs
    problems = opening_rule(segs, line_starts()[1]) + length_rule(secs)
    if cuts < 18:
        problems.append(f"{cuts:.0f} cuts a minute (rule: at least 18)")
    if not 150 <= wpm <= 200:
        problems.append(f"narration at {wpm:.0f} words a minute (rule: 150-200)")
    short = [x["label"] for x in segs if x["t1"] - x["t0"] < 0.9]
    if short:
        problems.append(f"shots under 0.9 s: {short}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cuts_per_min": round(cuts, 1), "wpm": round(wpm),
            "seconds": secs}


def scene_alignment(segs=None) -> dict:
    segs = segs or segments()
    problems, rows = [], []
    for k, st in enumerate(line_starts(), 1):
        seg = next((x for x in segs if x["t0"] <= st + 0.05 < x["t1"]), None)
        rows.append({"line": k, "cue_s": round(st, 2), "segment": seg["label"] if seg else None})
        if seg is None or k not in seg["lines"]:
            problems.append(f"line {k} at {st:.2f}s shows {seg['label'] if seg else 'nothing'}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": rows}


def _sts(segs, label):
    s = next(x for x in segs if x["label"] == label)
    return [frame_state(f, segs) for f in range(int(math.ceil(s["t0"] * FPS - 1e-9)), int(math.ceil(s["t1"] * FPS - 1e-9)))]


def visible_action(segs=None) -> dict:
    """What each line says is on screen while it is said (from the states alone)."""
    segs = segs or segments()
    problems = []

    def need(ok, what):
        if not ok:
            problems.append(what)
    for lab in ("A1-hook", "A2-gone", "H3-loop"):
        s = _sts(segs, lab)
        need(all(x["t_block"] == 0.0 and x["plate_gap"] <= G.GAP_APP + 1e-9 and x["sparks"] >= 0.99 and x["scored"] for x in s),
             f"{lab}: not the bare plate on the gouged disc with the sparks pouring")
    b1 = _sts(segs, "B1-clamp")
    need(b1[0]["squeeze"] < 0.05 and b1[-1]["squeeze"] > 0.95 and all(x["t_block"] == SG.PAD_T for x in b1),
         "line 2: the new pads do not clamp in B1")
    b3 = _sts(segs, "B3-thinner")
    need(b3[-1]["t_block"] < b3[0]["t_block"] - 0.003 and max(x["squeeze"] for x in b3) > 0.95, "line 2: the block does not wear thinner")
    c2 = _sts(segs, "C2-hidden")
    need(c2[0]["wheel"] > 0.99 and c2[-1]["wheel"] < 0.01, "line 3: the wheel does not go back on")
    d1 = _sts(segs, "D1-tab")
    need(d1[0]["glow"] < 0.01 and d1[-1]["glow"] > 0.99, "line 4: the tab does not light up")
    d2 = _sts(segs, "D2-gap")
    need(all(x["tab_gap"] > 0.004 for x in d2), "line 4: no clear gap between the tab and the disc")
    e1 = _sts(segs, "E1-wear")
    need(e1[0]["tab_gap"] > 0.003 and e1[-1]["t_block"] < SG.TAB_AT + 0.0004, "line 5: the block does not wear down to the tab")
    e2 = _sts(segs, "E2-touch")
    need(e2[-1]["tab_gap"] <= G.GAP_APP + 1e-6 and e2[-1]["omega"] > 1.0, "line 5: the tab is not on the turning disc")
    f1 = _sts(segs, "F1-brake")
    need(f1[-1]["squeeze"] > 0.95 and f1[-1]["omega"] < 0.5 and f1[0]["wheel"] < 0.01, "line 6: the wheel does not brake to a stop")
    g1 = _sts(segs, "G1-runout")
    need(g1[0]["t_block"] >= SG.TAB_AT - 1e-5 and g1[-1]["t_block"] == 0.0, "line 7: the block does not run out")
    g2 = _sts(segs, "G2-plate")
    need(all(x["plate_gap"] <= G.GAP_APP + 1e-9 for x in g2) and g2[0]["sparks"] < g2[-1]["sparks"]
         and g2[-1]["sparks"] > 0.5, "line 7: the plate is not on the disc, or the sparks do not pick up")
    h1 = _sts(segs, "H1-gouge")
    need(all(x["scored"] for x in h1), "line 8: the disc is not gouged")
    h2 = _sts(segs, "H2-longer")
    need(all(x["squeeze"] > 0.99 and x["omega"] > 5.0 for x in h2), "line 8: the clamped disc is not still turning")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def loop_seam() -> dict:
    n = frame_count()
    a, z = frame_state(0), frame_state(n - 1)
    problems = []
    if z["segment"] != SHOTS[-1]["label"]:
        problems.append("the last shot is not the loop")
    cam0 = _opening_cam()
    d = max(max(abs(p - q) for p, q in zip(z["cam"]["loc"], cam0["loc"])), max(abs(p - q) for p, q in zip(z["cam"]["target"], cam0["target"])),
            abs(z["cam"]["lens"] - cam0["lens"]) / 100)
    if d > 5e-3:
        problems.append(f"the last frame's camera is {d:.3f} off the opening's")
    dt = a["sclock"] - z["sclock"]
    if abs(dt - 1 / FPS) > 1e-4:
        problems.append(f"the sparks' clock jumps {dt:+.3f} s at the seam")
    ds = a["spin"] - z["spin"]
    if abs(ds - W0 / FPS) > 0.01:
        problems.append(f"the disc's angle jumps {ds:+.3f} rad at the seam")
    for key in ("t_block", "squeeze", "scored", "sparks", "heat"):
        if a[key] != z[key]:
            problems.append(f"{key} differs across the seam ({z[key]} -> {a[key]})")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "camera_off": round(d, 4), "clock_step": round(dt, 4)}


def every_frame(segs=None) -> dict:
    segs = segs or segments()
    problems = []
    for f in range(frame_count()):
        try:
            frame_state(f, segs)
        except Exception as e:                                   # noqa: BLE001 (every failure is reported, with its frame)
            problems.append(f"frame {f}: {e}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems[:10], "failed": len(problems)}


def still_frames() -> list[tuple[int, str]]:
    """The still check's key frames: each moment two parts meet or nearly do, found from the states (production guide step 7.7)."""
    segs = segments()
    out = []

    def first(label, ok, what):
        s = next(x for x in segs if x["label"] == label)
        for f in range(int(math.ceil(s["t0"] * FPS - 1e-9)), int(math.ceil(s["t1"] * FPS - 1e-9))):
            if ok(frame_state(f, segs)):
                out.append((f, f"{label}: {what}"))
                return
    first("B1-clamp", lambda x: x["squeeze"] > 0.99, "the new pads clamp the disc")
    first("B3-thinner", lambda x: x["squeeze"] > 0.99, "the worn block on the disc (section)")
    first("C2-hidden", lambda x: x["wheel"] < 0.02, "the wheel on the studs, past the caliper")
    first("D2-gap", lambda x: True, "the tab's finger toward the disc")
    first("E2-touch", lambda x: x["tab_gap"] <= G.GAP_APP + 1e-6, "the tab on the disc")
    first("F1-brake", lambda x: x["squeeze"] > 0.99, "the worn pads clamp behind the wheel")
    first("G1-runout", lambda x: x["t_block"] == 0.0, "the plate on the disc (section)")
    first("G2-plate", lambda x: x["sparks"] > 0.5, "the plate on the disc, sparks")
    first("F2-replace", lambda x: True, "the two pads on the bench")
    first("C1-new", lambda x: True, "the new pad beside the rule")
    return out


if __name__ == "__main__":
    sg = segments()
    from benchmarks.hook_gate import first_second
    print(json.dumps({"frames": frame_count(), "every_frame": every_frame(sg), "first_second": first_second(cards(), first_word_s()),
                      "pace": pace(sg), "alignment": scene_alignment(sg), "action": visible_action(sg), "loop": loop_seam(),
                      "cards": [(k["text"], round(k["t0"], 2), round(k["t1"], 2)) for k in cards()],
                      "shots": [(x["label"], round(x["t0"], 3), round(x["t1"] - x["t0"], 2)) for x in sg],
                      "still_frames": still_frames()}, indent=None))
