"""EP.70 timeline: why your hood has two latches (the secondary hood catch). About 49 s, one chain (the hood flown open at speed ->
the latch -> how it opens -> the wind and one latch -> the second catch -> the law -> the lever -> rusted open, and the hood flies),
frame 1 at the event's peak (the blue car on the interstate at highway speed, its hood flung up flat against the windshield, shaking
in the wind), a card from frame 0 and the voice at once, and a last shot that runs into the first frame (the loop).

Lines and shots:
1. That's your own hood, flung open at highway speed, | and now all you can see is paint.  A1 the car at speed, the hood on the glass
   ("HOOD UP").  A2 the driver's seat: the hood's underside fills the windshield ("CAN'T SEE").
2. Every hood is held down by a latch: | a steel loop on the hood, | gripped by a spring-loaded hook up front.  B1 the nose: the hood's
   front edge ("LATCH").  B2 the latch, cut away: the striker comes down into the throat, the fork turns round it ("STEEL LOOP").
   B3 the fork, close: shut round the bar, the pawl drops in ("HOOK").
3. Pull the lever by your knee, | and a cable drags that hook open, | and the hood pops up.  C1 the release handle on the kick panel,
   pulled ("PULL").  C2 the latch: the cable swings the pawl out, the fork lets the bar up ("CABLE").  C3 the car parked: the hood pops
   ("POP!").
4. But at highway speed, wind pushes up under the front edge. | With only one latch, a slip means it flies open.  D1 the nose at
   speed, the air's streaks running up under the hood's front edge ("WIND").  D2 the latch alone: the pawl slips, the bar shoots up and
   out ("ONE LATCH").  D3 the car at speed: the hood flies up onto the glass.
5. So engineers add a second catch: | a small hook that grabs the loop | after the hood rises just a few inches.  E1 (the reveal, the
   sting on "second") the hook appears in front of the latch, lit up ("SECOND CATCH").  E2 the pawl out, the bar rises and stops
   under the hook's lip, circled ("CAUGHT").  E3 the car at speed, the hood up a few inches and held ("A FEW INCHES").
6. Federal rules require it on every hood that opens from the front | and could block your view.  F1 the car at speed, wide ("FEDERAL
   RULE").  F2 the driver's seat, hood shut: the road ahead ("YOUR VIEW").
7. On most cars, that's the little lever you fumble for under the front edge, | by hand, on purpose.  G1 the lever tab lit up
   ("SAFETY LEVER").  G2 the lever swings the hook aside; the bar rises free ("BY HAND").
8. But it sits out in the rain and the road salt. | Recalls found them rusted stuck open, | and with the main latch loose, | the hood
   flew up.  H1 the hook rusts ("ROAD SALT").  H2 the hook rusted open, circled ("RUSTED OPEN").  H3 the pawl slips: the bar shoots
   past the rusted hook.  H4 the car at speed, the hood flies up onto the glass: the camera runs into frame 1's.

Cameras: "c" the car's frame (nose +y, its right +x, the ground z = 0; it drives with the car), "s" the studio latch's frame (x = u
across, y = w forward, z = v up, latch_geom), "k" the release handle's (its hinge; +y out of the kick panel)."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

from benchmarks.hood_latch import latch_geom as L

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep70-audio"
REVEAL = "E1-reveal"
CAPTION_LOW = ("B2-loop", "B3-fork", "C1-pull", "C2-cable", "D2-slip", "E1-reveal", "E2-catch", "G1-lever", "G2-free", "H1-salt",
               "H2-stuck", "H3-loose")
V_HWY = 29.0                     # m/s: 65 mph
Y_PARK = 240.0                   # where the car stands parked (C3) on the road (m along it)

CARDS = [("HOOD UP", 0.0, (1, "and")), ("CAN'T SEE", (1, "see"), (2,)), ("LATCH", (2, "latch"), (2, "steel")),
         ("STEEL LOOP", (2, "loop"), (2, "gripped")), ("HOOK", (2, "hook"), (3,)), ("PULL", (3, "pull"), (3, "and", 1)),
         ("CABLE", (3, "cable"), (3, "and", 2)), ("POP!", (3, "pops"), (4,)), ("WIND", (4, "wind"), (4, "with")),
         ("ONE LATCH", (4, "one"), (4, "flies")), ("SECOND CATCH", (5, "second"), (5, "a", 2)), ("CAUGHT", (5, "grabs"), (5, "after")),
         ("A FEW INCHES", (5, "few"), (6,)), ("FEDERAL RULE", (6, "federal"), (6, "and")), ("YOUR VIEW", (6, "view"), (7,)),
         ("SAFETY LEVER", (7, "lever"), (7, "by")), ("BY HAND", (7, "hand"), (8,)), ("ROAD SALT", (8, "salt"), (8, "recalls")),
         ("RUSTED OPEN", (8, "rusted"), (8, "and", 2))]


def cam(mode, loc, target, lens, fstop=0.0, roll=0.0) -> dict:
    return {"mode": mode, "loc": tuple(float(v) for v in loc), "target": tuple(float(v) for v in target), "lens": float(lens),
            "fstop": float(fstop), "roll": float(roll)}


def c(*a, **k):
    return cam("c", *a, **k)


def s_(*a, **k):
    return cam("s", *a, **k)


def k_(*a, **k):
    return cam("k", *a, **k)


def push(cm: dict, k: float = 0.08, lens: float = 2.0) -> dict:
    lo, tg = cm["loc"], cm["target"]
    return dict(cm, loc=tuple(p + (q - p) * k for p, q in zip(lo, tg)), lens=cm["lens"] + lens)


def W(line: int, word: str, k: int = 1, off: float = 0.0) -> tuple:
    return ("w", line, word, k, off)


EYE = (-0.36, 0.06, 1.10)                                                 # the driver's eye (EP.66's)
# the views
OPEN_SHOT = c((-1.40, 2.85, 1.48), (0.0, 0.72, 1.12), 31.0)               # front-left, a little high: the hood flat on the glass
OPEN_IN = c((-1.34, 2.72, 1.47), (0.0, 0.72, 1.12), 32.0)
POV = c(EYE, (-0.30, 4.0, 1.30), 22.0)                                   # the driver's eye: the hood's underside on the glass
POV_ROAD = c(EYE, (-0.33, 12.0, 0.92), 26.0)                             # the same, hood shut: the road ahead
NOSE = c((0.62, 3.05, 1.02), (0.0, 1.72, 0.70), 36.0)                    # the nose from ahead and above: the hood's front edge
WIND = c((-1.45, 3.65, 0.66), (0.0, 1.70, 0.74), 30.0)                   # low, front-left: the air meets the nose
PARKED = c((1.55, 3.55, 1.22), (0.0, 1.45, 0.76), 32.0)                  # parked, front-right: the hood pops
FLY = c((-2.35, 4.7, 1.55), (0.0, 1.05, 1.05), 38.0)                     # front-left, high: the hood flies up
AJAR = c((0.95, 2.95, 0.84), (0.0, 1.80, 0.74), 38.0)                    # front-right, low: the gap under the hood's edge
WIDE = c((-3.3, 6.2, 1.7), (0.0, 0.4, 0.75), 44.0)
# the studio (latch frame)
S_WIDE = s_((0.055, 0.30, 0.040), (0.008, 0.0, -0.008), 62.0)
S_FORK = s_((0.036, 0.165, 0.004), (0.014, 0.0, -0.014), 62.0)
S_TALL = s_((0.07, 0.42, 0.10), (0.006, 0.0, 0.030), 50.0)
S_HOOK = s_((-0.030, 0.20, 0.075), (0.008, 0.0, 0.034), 64.0)
S_CATCH = s_((-0.040, 0.15, 0.062), (0.004, 0.004, 0.046), 60.0)
S_LEVER = s_((0.079, 0.097, 0.065), (0.026, 0.018, 0.034), 58.0)
S_PAWL = s_((0.050, 0.17, -0.030), (0.020, 0.0, -0.040), 60.0)
S_OPEN = s_((0.0, 0.155, 0.068), (0.034, 0.004, 0.032), 58.0)            # the hook swung open (pushed, or rusted there)
HANDLE = k_((0.13, 0.34, 0.05), (0.0, 0.0, -0.026), 52.0)


def part(name: str, groups: list, pts: list | None = None) -> dict:
    p = {"name": name, "groups": list(groups)}
    if pts:
        p["pts"] = [tuple(x) for x in pts]
    return p


PH = L.POP_H
SHOTS = [
    # 1
    dict(label="A1-hook", cue=0.0, lines=(1,), set="road", view="out", cam=[("start", OPEN_SHOT), ("end", OPEN_IN)], subject=["hood"],
         v=V_HWY, hood="pinned", loop_clock=False),
    dict(label="A2-blind", out="whip", cue=(1, "and"), lines=(1,), set="road", view="pov", cam=[("start", POV), ("end", push(POV, 0.0, 3.0))],
         subject=["hood"], v=V_HWY, hood="pinned"),
    # 2
    dict(label="B1-nose", out="zoom", cue=(2,), lines=(2,), set="road", view="out", cam=[("start", NOSE), ("end", push(NOSE, 0.15, 4.0))],
         subject=["hood_front"], part=part("the hood's front edge", ["hood_front"]), v=V_HWY, hood=0.0),
    dict(label="B2-loop", cue=(2, "steel"), lines=(2,), set="studio", cam=[("start", S_WIDE), ("end", push(S_WIDE, 0.18, 6.0))],
         subject=["bar", "plates"], part=part("the striker loop", ["bar"]), h=[("start", 0.085), (W(2, "loop", 1, 0.35), 0.0)], pawl=1.0,
         glow={"striker": [("start", 0.0), (W(2, "loop", 1, -0.1), 1.0)]}),
    dict(label="B3-fork", cue=(2, "gripped"), lines=(2,), set="studio", cam=[("start", S_FORK), ("end", push(S_FORK, 0.08, 3.0))],
         subject=["fork"], part=part("the fork", ["fork"]), h=0.0, pawl=[("start", 1.0), (0.35, 0.0)],
         glow={"fork": [("start", 0.0), (W(2, "hook", 1, -0.1), 1.0)]}),
    # 3
    dict(label="C1-pull", out="whip", cue=(3,), lines=(3,), set="handle", cam=[("start", HANDLE), ("end", push(HANDLE, 0.12, 3.0))],
         subject=["handle"], part=part("the hood release handle", ["handle"]), handle=[("start", 0.0), (W(3, "pull", 1, 0.12), 0.0),
                                                                                       (W(3, "lever", 1, 0.05), 1.0)],
         glow={"handle": 0.6}),
    dict(label="C2-cable", cue=(3, "and", 1), lines=(3,), set="studio", cam=[("start", S_PAWL), ("end", S_WIDE)],
         subject=["pawl", "fork"], part=part("the pawl and its cable", ["pawl", "cable"]), h=[(W(3, "drags", 1, 0.25), 0.0), ("end", 0.030)],
         pawl=[("start", 0.0), (W(3, "drags", 1, 0.15), 1.0)], glow={"fork": 0.0}),
    dict(label="C3-pop", cue=(3, "and", 2), lines=(3,), set="road", view="out", cam=[("start", PARKED), ("end", push(PARKED, 0.06, 1.5))],
         subject=["hood"], part=part("the hood", ["hood_front"]), v=0.0,
         hood=[("start", 0.0), (W(3, "pops", 1, 0.0), 0.0), (W(3, "pops", 1, 0.22), L.POP_DEG)]),
    # 4
    dict(label="D1-wind", out="whip", cue=(4,), lines=(4,), set="road", view="out", cam=[("start", WIND), ("end", push(WIND, 0.08, 2.0))],
         subject=["hood_front"], v=V_HWY, hood=0.0, air=True),
    dict(label="D2-slip", cue=(4, "with"), lines=(4,), set="studio", cam=[("start", S_PAWL), ("end", push(S_PAWL, 0.06, 2.0))], subject=["fork", "bar"],
         part=part("the one latch", ["fork", "pawl"]), pawl=[("start", 0.0), (W(4, "slip", 1, 0.0), 0.0), (W(4, "slip", 1, 0.16), 1.0)],
         h=[("start", 0.0), (W(4, "slip", 1, 0.20), 0.0), (W(4, "means", 1, 0.25), 0.26)]),
    dict(label="D3-fly", cue=(4, "flies"), lines=(4,), set="road", view="out", cam=[("start", FLY), ("end", push(FLY, 0.05, 1.0))],
         subject=["hood"], v=V_HWY, hood={"fly": (W(4, "flies", 1, 0.05))}),
    # 5
    dict(label="E1-reveal", out="zoom", cue=(5,), lines=(5,), set="studio", cam=[("start", S_WIDE), (0.9, S_HOOK), ("end", push(S_HOOK, 0.06, 2.0))], subject=["hook"],
         part=part("the second catch", ["hook"]), h=0.0, pawl=0.0, hook=True, glow={"hook": [("start", 0.0), (W(5, "second", 1, -0.05), 0.0),
                                                                                               (W(5, "second", 1, 0.25), 1.0)]}),
    dict(label="E2-catch", cue=(5, "a", 2), lines=(5,), set="studio", cam=[("start", S_HOOK), ("end", S_CATCH)], subject=["hook", "bar"],
         part=part("the hook and the loop", ["hook", "bar"]), hook=True, glow={"hook": 1.0},
         pawl=[("start", 0.0), (W(5, "hook", 1, 0.0), 1.0)], h=[(W(5, "hook", 1, 0.1), 0.0), (W(5, "grabs", 1, 0.2), PH)],
         fx={"circle": (W(5, "grabs", 1, 0.2), "end", "lip")}),
    dict(label="E3-ajar", out="whip", cue=(5, "after"), lines=(5,), set="road", view="out", cam=[("start", AJAR), ("end", push(AJAR, 0.08, 2.0))],
         subject=["hood_front"], part=part("the hood, up a few inches", ["hood_front"]), v=V_HWY, hood="ajar"),
    # 6
    dict(label="F1-rule", cue=(6,), lines=(6,), set="road", view="out", cam=[("start", WIDE), ("end", push(WIDE, 0.10, 3.0))],
         subject=["hood"], v=V_HWY, hood=0.0),
    dict(label="F2-view", cue=(6, "and"), lines=(6,), set="road", view="pov", cam=[("start", POV_ROAD), ("end", push(POV_ROAD, 0.0, 3.0))],
         subject=["hood"], v=V_HWY, hood=0.0),
    # 7
    dict(label="G1-lever", out="zoom", cue=(7,), lines=(7,), set="studio", cam=[("start", S_LEVER), ("end", push(S_LEVER, 0.12, 4.0))],
         subject=["lever"], part=part("the safety lever", ["lever"]), h=PH, pawl=1.0, hook=True,
         glow={"lever": [("start", 0.0), (W(7, "lever", 1, -0.05), 0.0), (W(7, "lever", 1, 0.25), 1.0)]}),
    dict(label="G2-free", cue=(7, "by"), lines=(7,), set="studio", cam=[("start", S_OPEN), ("end", push(S_OPEN, 0.06, 2.0))], subject=["hook", "bar"],
         part=part("the hook swung aside", ["hook"]), pawl=1.0, hook=True, glow={"lever": 1.0},
         released=[("start", 0.0), (W(7, "hand", 1, 0.0), 1.0)], h=[(W(7, "hand", 1, 0.15), PH), (W(7, "purpose", 1, 0.3), 0.20)]),
    # 8
    dict(label="H1-salt", out="whip", cue=(8,), lines=(8,), set="studio", cam=[("start", S_HOOK), ("end", push(S_HOOK, 0.10, 3.0))],
         subject=["hook"], part=part("the hook", ["hook"]), h=0.0, pawl=0.0, hook=True, rust=[("start", 0.0), ("end", 1.0)],
         salt=True),
    dict(label="H2-stuck", cue=(8, "recalls"), lines=(8,), set="studio", cam=[("start", S_OPEN), ("end", push(S_OPEN, 0.06, 2.0))],
         subject=["hook"], part=part("the rusted hook", ["hook"]), h=0.0, pawl=0.0, hook=True, rust=1.0, stuck=True,
         fx={"circle": (W(8, "rusted", 1, 0.0), "end", "lip")}),
    dict(label="H3-loose", cue=(8, "and", 2), lines=(8,), set="studio", cam=[("start", S_PAWL), ("end", push(S_PAWL, 0.06, 2.0))], subject=["fork", "bar"],
         part=part("the main latch", ["fork", "pawl"]), hook=True, rust=1.0, stuck=True,
         pawl=[("start", 0.0), (W(8, "loose", 1, -0.05), 1.0)], h=[(W(8, "loose", 1, 0.12), 0.0), (W(8, "loose", 1, 0.55), 0.26)]),
    dict(label="H4-loop", cue=(8, "the", 4), lines=(8,), set="road", view="out", cam=[("start", push(FLY, 0.0, 0.0)), (0.75, OPEN_SHOT),
                                                                                       ("last", "opening")],
         subject=["hood"], v=V_HWY, hood={"fly": (W(8, "flew", 1, -0.05))}, loop_clock=True),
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
    from benchmarks.hood_latch.build_audio import onset_words, tighten_words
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


def clock(seg, t: float) -> float:
    """The road's clock: film time, except in the loop's shot, which runs on to frame 1's (its clock reaches 0 one frame after the
    film's last)."""
    return t - film_seconds() if seg["shot"].get("loop_clock") else t


def hood_angle(seg, t: float) -> float:
    sh = seg["shot"]
    spec = sh.get("hood", 0.0)
    clk = clock(seg, t)
    if spec == "pinned":
        return L.OPEN_DEG + L.flutter(clk)
    if spec == "ajar":
        return L.POP_DEG - 0.22 * (1.0 + math.sin(2 * math.pi * 4.3 * clk))
    if isinstance(spec, dict):
        t_fly = _t(spec["fly"], seg["t0"], seg["t1"])
        return min(L.flight(t - t_fly), L.OPEN_DEG + L.flutter(clk))
    return _curve(seg, spec, t)


def road_y(seg, t: float) -> float:
    """Where the car is along the road (m): parked at Y_PARK, else running at its speed on the road's clock (each shot from its own
    stretch of road; the opening's and the loop's on one clock)."""
    v = seg["shot"].get("v", 0.0)
    if v == 0.0:
        return Y_PARK
    base = 0.0 if seg["index"] == 0 or seg["shot"].get("loop_clock") else 37.0 * seg["index"]
    return base + v * clock(seg, t)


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
    for kind in ("circle",):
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

GLOWS = ("fork", "hook", "striker", "handle", "lever")


def frame_state(f: int, segs=None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    i = next((j for j, x in enumerate(segs) if x["t0"] <= ft < x["t1"]), len(segs) - 1)
    seg = segs[i]
    sh = seg["shot"]
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    kd = next((k for k in cards() if k["t0"] <= ft < k["t1"]), None)
    st = {"frame": f, "film_t": ft, "segment": seg["label"], "u": round(u, 5), "t": round(ft - seg["t0"], 5), "set": sh["set"],
          "view": sh.get("view"), "part": sh.get("part"), "card": kd["text"] if kd else None,
          "card_age": round(ft - kd["t0"], 5) if kd else None, "subject": list(sh.get("subject", [])), "cam": _camera(seg, ft),
          "fx": _fx(segs, i, f), "caption_low": seg["label"] in CAPTION_LOW, "reveal": seg["reveal"],
          "clock": round(clock(seg, ft), 6)}
    if sh["set"] == "road":
        st.update({"hood": round(hood_angle(seg, ft), 5), "v": sh.get("v", 0.0), "road_y": round(road_y(seg, ft), 5),
                   "air": bool(sh.get("air", False))})
    else:
        st["hood"] = None
    if sh["set"] == "studio":
        rust = bool(sh.get("stuck", False))
        rel = _curve(seg, sh.get("released"), ft)
        lim = L.bar_limit(rel, rust) if sh.get("hook") else 1.0
        h = min(_curve(seg, sh.get("h"), ft), lim)
        pawl = _curve(seg, sh.get("pawl"), ft)
        st.update({"h": round(h, 6), "pawl": round(pawl, 5), "released": round(rel, 5), "stuck": rust, "hook": bool(sh.get("hook", False)),
                   "rust": round(_curve(seg, sh.get("rust"), ft), 5), "salt": bool(sh.get("salt", False)),
                   "fork": round(L.fork_angle(h), 6), "hook_angle": round(L.hook_angle(h, rel, rust), 6)})
    if sh["set"] == "handle":
        st["handle"] = round(_curve(seg, sh.get("handle"), ft), 5)
    st["glow"] = {k: round(_curve(seg, (sh.get("glow") or {}).get(k), ft), 5) for k in GLOWS}
    return st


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


def latch_poses(segs=None) -> dict:
    """Every studio frame's latch in 2D (latch_geom.gaps): no two parts closer than 0.3 mm in their shared layers, the fork turns
    only with the pawl swung clear, the bar never higher than the hook lets it."""
    segs = segs or segments()
    problems = []
    worst = {}
    for f in range(frame_count()):
        st = frame_state(f, segs)
        if st["set"] != "studio":
            continue
        g = L.gaps(L.pose(st["h"], st["pawl"], st["released"], st["stuck"]))
        if not st["hook"]:
            g.pop("bar_hook")
        for k, v in g.items():
            worst[k] = min(worst.get(k, 1.0), v)
            if v < 0.0003:
                problems.append(f"frame {f} ({st['segment']}): {k} {v * 1000:.2f} mm")
        if abs(st["fork"]) > 1e-6 and st["pawl"] < 0.999:
            problems.append(f"frame {f} ({st['segment']}): the fork turns with the pawl only {st['pawl']:.2f} out")
    return {"status": "FAIL" if problems else "PASS", "problems": problems[:12], "closest_mm": {k: round(v * 1000, 2) for k, v in worst.items()}}


def visible_action(segs=None) -> dict:
    """What each line says is on screen while it is said (from the states alone)."""
    segs = segs or segments()
    problems = []

    def need(ok, what):
        if not ok:
            problems.append(what)
    for lab in ("A1-hook", "A2-blind"):
        need(all(x["hood"] > L.OPEN_DEG - 1.5 and x["v"] > 25 for x in _sts(segs, lab)), f"{lab}: not the hood on the glass at speed")
    b2 = _sts(segs, "B2-loop")
    need(b2[0]["h"] > 0.05 and b2[-1]["h"] == 0.0, "line 2: the loop does not come down into the latch")
    b3 = _sts(segs, "B3-fork")
    need(all(x["h"] == 0.0 for x in b3) and b3[-1]["pawl"] == 0.0 and b3[-1]["glow"]["fork"] > 0.99, "line 2: the fork does not hold the loop")
    c1 = _sts(segs, "C1-pull")
    need(c1[0]["handle"] < 0.01 and c1[-1]["handle"] > 0.99, "line 3: the lever is not pulled")
    c2 = _sts(segs, "C2-cable")
    need(c2[0]["pawl"] < 0.01 and c2[-1]["pawl"] > 0.99 and c2[-1]["h"] > 0.02, "line 3: the cable does not open the latch")
    c3 = _sts(segs, "C3-pop")
    need(c3[0]["hood"] == 0.0 and abs(c3[-1]["hood"] - L.POP_DEG) < 1e-6 and all(x["v"] == 0 for x in c3), "line 3: the hood does not pop")
    d1 = _sts(segs, "D1-wind")
    need(all(x["air"] and x["v"] > 25 and x["hood"] == 0.0 for x in d1), "line 4: no wind at speed under the shut hood")
    d2 = _sts(segs, "D2-slip")
    need(not any(x["hook"] for x in d2) and d2[-1]["h"] > 0.2, "line 4: the one latch does not let the bar go")
    d3 = _sts(segs, "D3-fly")
    need(d3[0]["hood"] < 1.0 and d3[-1]["hood"] > L.OPEN_DEG - 1.5, "line 4: the hood does not fly open")
    e1 = _sts(segs, "E1-reveal")
    need(all(x["hook"] for x in e1) and e1[-1]["glow"]["hook"] > 0.99, "line 5: the second catch does not appear")
    e2 = _sts(segs, "E2-catch")
    need(abs(e2[-1]["h"] - L.bar_limit(0.0)) < 1e-6 and e2[-1]["pawl"] > 0.99, "line 5: the hook does not stop the loop")
    e3 = _sts(segs, "E3-ajar")
    need(all(L.POP_DEG - 0.5 <= x["hood"] <= L.POP_DEG and x["v"] > 25 for x in e3), "line 5: the hood is not held a few inches up")
    f2 = _sts(segs, "F2-view")
    need(all(x["hood"] == 0.0 and x["view"] == "pov" for x in f2), "line 6: the driver's view is not clear")
    g2 = _sts(segs, "G2-free")
    need(g2[-1]["released"] > 0.99 and g2[-1]["h"] > 0.15, "line 7: the lever does not free the hood")
    h1 = _sts(segs, "H1-salt")
    need(h1[0]["rust"] < 0.01 and h1[-1]["rust"] > 0.99, "line 8: the hook does not rust")
    h3 = _sts(segs, "H3-loose")
    need(h3[-1]["h"] > 0.2 and all(x["stuck"] for x in h3), "line 8: the bar does not pass the rusted hook")
    h4 = _sts(segs, "H4-loop")
    need(h4[0]["hood"] < 1.0 and h4[-1]["hood"] > L.OPEN_DEG - 1.5, "line 8: the hood does not fly up")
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
    dt = a["clock"] - z["clock"]
    if abs(dt - 1 / FPS) > 1e-4:
        problems.append(f"the road's clock jumps {dt:+.3f} s at the seam")
    dy = a["road_y"] - z["road_y"]
    if abs(dy - V_HWY / FPS) > 0.01:
        problems.append(f"the car jumps {dy:+.3f} m along the road at the seam")
    dh = a["hood"] - z["hood"]
    pinned = abs(z["hood"] - (L.OPEN_DEG + L.flutter(z["clock"]))) < 1e-4
    if not pinned or abs(a["hood"] - (L.OPEN_DEG + L.flutter(z["clock"] + 1 / FPS))) > 1e-4:
        problems.append(f"the hood's shake does not run on across the seam ({z['hood']:.3f} -> {a['hood']:.3f} deg)")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "camera_off": round(d, 4), "clock_step": round(dt, 4),
            "hood_step_deg": round(dh, 3)}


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
    first("A1-hook", lambda x: True, "the hood flat on the windshield at speed")
    first("A2-blind", lambda x: True, "the hood's underside fills the windshield")
    first("B2-loop", lambda x: x["h"] == 0.0, "the bar shut in the fork's notch")
    first("C2-cable", lambda x: x["h"] > 0.02, "the pawl out, the fork turned with the bar")
    first("C3-pop", lambda x: x["hood"] >= L.POP_DEG - 1e-6, "the hood popped (its edges by the body's)")
    first("D3-fly", lambda x: x["hood"] > L.OPEN_DEG - 1.0, "the hood strikes the windshield")
    first("E2-catch", lambda x: x["h"] >= L.bar_limit(0.0) - 1e-6, "the bar under the hook's lip")
    first("E3-ajar", lambda x: True, "the hood held a few inches up at speed")
    first("G2-free", lambda x: x["released"] > 0.99, "the hook swung aside over the bar")
    first("H2-stuck", lambda x: True, "the rusted hook open over the shut bar")
    first("C1-pull", lambda x: x["handle"] > 0.99, "the release handle pulled out of its recess")
    first("F2-view", lambda x: True, "the driver's view, hood shut")
    return out


if __name__ == "__main__":
    sg = segments()
    from benchmarks.hook_gate import first_second
    print(json.dumps({"frames": frame_count(), "every_frame": every_frame(sg), "first_second": first_second(cards(), first_word_s()),
                      "pace": pace(sg), "alignment": scene_alignment(sg), "action": visible_action(sg), "loop": loop_seam(),
                      "latch": latch_poses(sg),
                      "cards": [(k["text"], round(k["t0"], 2), round(k["t1"], 2)) for k in cards()],
                      "shots": [(x["label"], round(x["t0"], 3), round(x["t1"] - x["t0"], 2)) for x in sg],
                      "still_frames": still_frames()}, indent=None))
