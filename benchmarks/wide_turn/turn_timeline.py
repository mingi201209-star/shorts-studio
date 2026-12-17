"""EP.67 timeline: why trucks swing wide on a right turn. About 55 s, one chain (problem -> fix -> new problem -> fix), frame 1 at the
event's peak (the trailer's tandem already up on the blue car's hood, the hood crushed under it, the windshield cracked), a card
from frame 0 and the voice at once, and a last shot that slows into the first frame (the loop).

Lines and shots:
1. This car tried to slip past a turning truck on the right, | and the trailer's wheels just rolled onto its hood.  A1 the crash,
   held, pushing in ("ON THE RIGHT").  A2 wide from the corner: the rig, the car under its trailer (circled).  A3 the duals in the hood.
2. When a truck turns, | its back wheels don't follow the front ones. | They cut inside the corner, | and the longer the trailer, the
   more they cut.  B1 overhead: a tight turn, the steer tyres' track (blue) and the trailer's (red) drawn as they roll.  B2 low at the
   corner: the trailer's wheels cutting in ("CUTS INSIDE").  B3 overhead: the three tracks (steer, drive, trailer).
3. It's called off-tracking, | and it can roll those wheels right over the curb.  C1 overhead: the ground between the steer and the
   trailer tracks ("OFF-TRACKING").  C2 low at the curb: the tandem climbing it (slowed).
4. So the driver swings wide, | to give the trailer room.  D1 high behind: the rig moving out into the left lane ("SWING WIDE").
5. But swing left first, the 'jug handle', | and you leave a gap on the right | that looks just like a lane.  E1 overhead: the steer
   track's jug handle ("JUG HANDLE").  E2 the right lane lit as the gap ("THE GAP").  E3 from the car behind: the open lane.
6. A car slips in, | the truck turns, | and the trailer cuts straight across that gap.  F1 chasing the car into the gap.  F2 from the
   corner: the trailer swinging in.  F3 the driver's view: the tandem coming at the windshield (slowed), the hit.
7. So truckers are taught the opposite, the 'button hook': | keep the trailer tight to the curb, | and swing wide only as you finish
   the turn.  G1 overhead: the button hook's tracks ("BUTTON HOOK").  G2 low at the corner: the tandem past the curb, on the road.
   G3 the cab swinging wide at the end.
8. That's what 'wide right turns' signs mean: | that gap is the truck's room. | Never pass a turning truck on the right.  H1 the door's
   sign, the blinker.  H2 the gap again, hatched red ("TRUCK'S ROOM").  H3 a car waiting behind a turning truck ("NEVER ON THE RIGHT").
9. Squeeze in anyway, | and your car becomes the curb.  J1 the hit again from outside.  J2 the crash, slowing into the first frame.

Clocks: each shot runs one scenario (turn_sim.SCEN) on its own clock (seconds; for the jug handle and the crash, 0 is the hit) through
knots (monotone cubic: slow motion, fast forward, freezes). Cameras stand in the world ("world") or ride with the car ("car"), the
trailer or the tractor (their frames turn with them). The hand-held drift is periodic over the film, so the loop has no seam.

Until the narration is captured the words' times come from the plan's estimates (each line's words spread over its span)."""
from __future__ import annotations

import functools
import json
import math
from pathlib import Path

from benchmarks.mud_flaps import flap_geom as fg
from benchmarks.wheel_off.wheel_timeline import _ease, _fstop_mix, _pchip, _shake, _turn
from benchmarks.wide_turn import turn_geom as G
from benchmarks.wide_turn import turn_sim as TS

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
AUDIO_DIR = ROOT / "examples/episodes/ep67-audio"
SHUTTER = 0.5 / FPS
AFTER = 1.0                                  # the clock of the crash's aftermath (any tau > 0: the scene is still)
DRIFT = 0.22
POV_DRIFT = 0.12
EYE = fg.EYE                                 # the driver's eye (car frame; the same CC0 sedan as EP.66)
WAIT_CAR = (G.X_RIGHT, -36.8, 0.0)           # (H3) a car stopped 3 m behind the button-hooking trailer's doors

CAPTION_LOW = ("A1-crash", "A3-hood", "C2-curb", "F3-pov", "H1-sign", "J2-loop")
REVEAL = "G1-hook"                                   # the shot under "truckers are taught the OPPOSITE" (the channel's sting)

CARDS = [("ON THE RIGHT", 0.0, (1, "and")), ("CUTS INSIDE", (2, "they"), (2, "and")), ("OFF-TRACKING", (3, "called"), (3, "and")),
         ("SWING WIDE", (4, "swings"), (5,)), ("JUG HANDLE", (5, "jug"), (5, "gap")), ("THE GAP", (5, "gap"), (6,)),
         ("BUTTON HOOK", (7, "button"), (7, "and")), ("TRUCK'S ROOM", (8, "that"), (8, "never")),
         ("NEVER ON THE RIGHT", (8, "never"), (9,))]


def W(line: int, word: str, k: int = 1, off: float = 0.0) -> tuple:
    return ("w", line, word, k, off)


def cam(loc, target, lens, roll=0.0, fstop=0.0, focus=None) -> dict:
    c = {"loc": tuple(float(v) for v in loc), "target": tuple(float(v) for v in target), "lens": float(lens), "roll": float(roll),
         "fstop": float(fstop)}
    if focus:
        c["focus"] = float(focus)
    return c


def push(c: dict, k: float = 0.08, lens: float = 3.0) -> dict:
    loc = tuple(a + (b - a) * k for a, b in zip(c["loc"], c["target"]))
    return cam(loc, c["target"], c["lens"] + lens, c["roll"], c["fstop"])


def pull(c: dict, k: float = 0.08, lens: float = 3.0) -> dict:
    loc = tuple(a + (a - b) * k for a, b in zip(c["loc"], c["target"]))
    return cam(loc, c["target"], c["lens"] - lens, c["roll"], c["fstop"])


def slide(c: dict, dx=0.0, dy=0.0, dz=0.0, lens=0.0) -> dict:
    return cam(tuple(a + d for a, d in zip(c["loc"], (dx, dy, dz))), tuple(a + d for a, d in zip(c["target"], (dx, dy, dz))),
               c["lens"] + lens, c["roll"], c["fstop"])


def _aim(eye, yaw_deg, pitch_deg, dist=30.0):
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    return (eye[0] + dist * math.sin(y) * math.cos(p), eye[1] + dist * math.cos(y) * math.cos(p), eye[2] + dist * math.sin(p))


# ---------------------------------------------------------------- the cameras (their frames' coordinates)

CRASH_3Q = cam((3.3, 4.0, 2.3), (-0.45, 0.75, 0.9), 23.0)                        # (car) frame 1: front right, above the hood
CORNER_TOP = cam((15.5, -27.0, 19.0), (9.5, -9.5, 0.5), 22.0)                     # (world) high over the corner: the rig, the car under it
HOOD = cam((1.90, 0.90, 1.15), (-0.15, 1.45, 0.92), 27.0)                         # (car) the passenger side: the duals in the hood
TIGHT_TOP = cam((4.0, -38.0, 30.0), (13.0, -12.0, 0.0), 24.0)                     # (world) high over the corner, from the south
CORNER_LOW = cam((16.0, -16.2, 0.85), (9.5, -12.0, 1.0), 26.0)                    # (world) on the plaza: the tandem cutting in
CURB_HIGH = cam((13.5, -17.5, 7.5), (8.0, -12.0, 0.4), 30.0)                      # (world) over the corner's plaza, close: the
                                                                                  # tandem rolling a hand's width off the curb (line 7)
TRACKS_TOP = cam((10.0, -30.0, 34.0), (16.0, -10.0, 0.0), 26.0)                   # (world) high: the three tracks
OFFTRACK_TOP = cam((22.0, -32.0, 28.0), (13.0, -10.0, 0.0), 26.0)                 # (world) high from the south-east
CURB_LOW = cam((3.20, 1.20, 0.42), (1.15, 3.67, 0.50), 30.0)                      # (trailer) low beside the duals: climbing the curb
SWING_BEHIND = cam((9.0, -88.0, 13.0), (3.0, -40.0, 0.0), 32.0)                   # (world) high behind: the rig moving left
JUG_TOP = cam((-6.0, -52.0, 40.0), (5.0, -18.0, 0.0), 24.0)                       # (world) high: the jug handle's track
GAP_HIGH = cam((10.5, -55.0, 7.5), (4.5, -22.0, 0.0), 32.0)                       # (world) behind on the right: the lit gap
DASH = (0.05, 0.56, 1.30)                    # (car) an onboard camera on the roof's front edge, above the windshield (inside,
                                             # the roof, the frit and the dash filled half the picture)
POV_GAP = cam(DASH, _aim(DASH, 14.0, -1.5), 28.0)                                 # (car) the onboard camera: the trailer, the open lane
CHASE = cam((-2.2, -7.5, 2.4), (0.8, 5.0, 0.8), 28.0)                             # (car) behind the car, slipping in
DRONE = cam((2.0, -7.0, 7.0), (-0.5, 16.0, 0.0), 26.0)                            # (car) above and behind: the trailer, the cab turning
POV_HIT = cam(DASH, _aim(DASH, -18.0, -4.0), 26.0)                                # (car) the onboard camera: the tandem coming
HOOK_TOP = cam((8.0, -36.0, 34.0), (14.0, -10.0, 0.0), 24.0)                      # (world) high: the button hook's tracks
CAB_WIDE = cam((31.0, 9.0, 6.0), (20.0, -1.0, 1.2), 26.0)                         # (world) from the far corner: the cab swinging
SIGN = cam((1.05, -2.3, 1.95), (0.58, 0.0, 2.08), 38.0)                           # (trailer) behind the right door: the sign
ROOM_HIGH = cam((11.5, -48.0, 9.0), (4.5, -20.0, 0.0), 30.0)                      # (world) the gap again
WAIT_VIEW = cam((9.5, -44.0, 3.0), (5.0, -28.0, 1.2), 30.0)                       # (world) the car waiting behind the truck
REPLAY = cam((2.60, 3.20, 0.90), (-0.20, 1.20, 0.90), 26.0)                       # (car) low, front right: the hit from outside
LOOP_WIDE = cam((5.8, 7.4, 3.8), (-0.45, 0.75, 0.9), 22.0)                        # (car) the crash, wider and higher

# Each shot: label, cue, lines, scenario and its clock (knots), the camera's frame and keys, what is drawn (tracks, the off-tracking,
# the gap), the car, effects, the cut out of it, the part it closes in on, the subject.
SHOTS = [
    # 1
    dict(label="A1-crash", cue=0.0, lines=(1,), scen="crash", frame="car", clock=[("start", AFTER)],
         cam=[("start", CRASH_3Q), ("end", push(CRASH_3Q, 0.06, 2.0))], part=None, subject=["car", "tandem_R"]),
    dict(label="A2-corner", cue=(1, "and"), lines=(1,), scen="crash", frame="world", clock=[("start", AFTER)],
         cam=[("start", CORNER_TOP), ("end", push(CORNER_TOP, 0.06, 2.0))], fx=[("circle", 0.25, "end", "hit")], part=None,
         subject=["car", "trailer"]),
    dict(label="A3-hood", cue=(1, "rolled"), lines=(1,), scen="crash", frame="car", clock=[("start", AFTER)],
         cam=[("start", HOOD), ("end", push(HOOD, 0.08, 3.0))], part={"name": "the trailer's tyres on the hood", "groups": ["pair_hit"]},
         subject=["pair_hit"]),
    # 2
    dict(label="B1-tight", cue=(2,), lines=(2,), scen="tight", frame="world", car=False, clock=[("start", 0.5), ("end", 7.5)],
         cam=[("start", TIGHT_TOP), ("end", push(TIGHT_TOP, 0.06, 2.0))],
         tracks={"path": "tight", "which": ("steer_in", "trailer_in"), "from": 80.0}, part=None, subject=["rig"]),
    dict(label="B2-inside", cue=(2, "they"), lines=(2,), scen="tight", frame="world", car=False, clock=[("start", 7.5), ("end", 10.5)],
         cam=[("start", CORNER_LOW), ("end", push(CORNER_LOW, 0.05, 2.0))],
         tracks={"path": "tight", "which": ("steer_in", "trailer_in"), "from": 80.0}, part=None, subject=["tandem_R"]),
    dict(label="B3-longer", cue=(2, "and"), lines=(2,), scen="tight", frame="world", car=False,
         clock=[("start", 13.0), ("end", 16.0)], cam=[("start", TRACKS_TOP), ("end", push(TRACKS_TOP, 0.05, 2.0))],
         tracks={"path": "tight", "which": ("steer_in", "drive_in", "trailer_in"), "from": 80.0, "full": True}, part=None,
         subject=["tracks"]),
    # 3
    dict(label="C1-offtrack", cue=(3,), lines=(3,), scen="tight", frame="world", car=False, clock=[("start", 16.0), ("end", 18.0)],
         cam=[("start", OFFTRACK_TOP), ("end", push(OFFTRACK_TOP, 0.05, 2.0))],
         tracks={"path": "tight", "which": ("steer_in", "trailer_in"), "from": 80.0, "full": True}, offtrack=True, part=None,
         subject=["tracks"]),
    dict(label="C2-curb", cue=(3, "and"), lines=(3,), scen="tight", frame="trailer", car=False,
         clock=[("start", 3.9), (1.0, 4.9), ("end", 6.3)], cam=[("start", CURB_LOW), ("end", push(CURB_LOW, 0.06, 2.0))],
         part={"name": "the trailer's tyres on the curb", "groups": ["tandem_R"]}, subject=["tandem_R"]),
    # 4
    dict(label="D1-swing", cue=(4,), lines=(4,), scen="jug", frame="world", car=False, clock=[("start", -20.0), ("end", -11.0)],
         cam=[("start", SWING_BEHIND), ("end", push(SWING_BEHIND, 0.04, 2.0))], part=None, subject=["rig"]),
    # 5
    dict(label="E1-jug", cue=(5,), lines=(5,), scen="jug", frame="world", car=False, clock=[("start", -12.0), ("end", -9.0)],
         cam=[("start", JUG_TOP), ("end", push(JUG_TOP, 0.05, 2.0))],
         tracks={"path": "jug", "which": ("steer_in",), "from": 55.0}, part=None, subject=["rig"]),
    dict(label="E2-gap", cue=(5, "and"), lines=(5,), scen="jug", frame="world", car=False, clock=[("start", -9.0), ("end", -7.6)],
         cam=[("start", GAP_HIGH), ("end", push(GAP_HIGH, 0.05, 2.0))], gap={"kind": "green", "fade": 0.3}, part=None,
         subject=["rig", "gap"]),
    dict(label="E3-lane", cue=(5, "that"), lines=(5,), scen="crash", frame="car", onboard=True, clock=[("start", -9.4), ("end", -7.9)],
         cam=[("start", POV_GAP), ("end", push(POV_GAP, 0.0, 3.0))], gap={"kind": "green", "fade": 0.0}, part=None, subject=["trailer"],
         drift=POV_DRIFT),
    # 6
    dict(label="F1-slip", cue=(6,), lines=(6,), scen="crash", frame="car", clock=[("start", -6.2), ("end", -3.6)],
         cam=[("start", CHASE), ("end", push(CHASE, 0.06, 2.0))], part=None, subject=["car", "trailer"]),
    dict(label="F2-turns", cue=(6, "the"), lines=(6,), scen="crash", frame="car", clock=[("start", -3.6), ("end", -1.5)],
         cam=[("start", DRONE), ("end", push(DRONE, 0.05, 2.0))], part=None, subject=["car", "trailer"]),
    dict(label="F3-pov", cue=(6, "and"), lines=(6,), scen="crash", frame="car", onboard=True, shutter=0.25,
         clock=[("start", -1.5), (1.4, -0.40), ("end", -0.02)], cam=[("start", POV_HIT), ("end", push(POV_HIT, 0.0, 4.0))],
         fx=[("shake", ("end", -0.10), 0.9), ("flash", "end")], part=None, subject=["tandem_R"], drift=POV_DRIFT),
    # 7
    dict(label="G1-hook", cue=("w_end", 6, "gap", 0.03), lines=(7,), scen="hook", frame="world", car=False, clock=[("start", 0.0), ("end", 7.0)],
         cam=[("start", HOOK_TOP), ("end", push(HOOK_TOP, 0.05, 2.0))],
         tracks={"path": "hook", "which": ("steer_in", "trailer_in"), "from": 80.0}, part=None, subject=["rig"]),
    dict(label="G2-tight", cue=(7, "keep"), lines=(7,), scen="hook", frame="world", car=False, clock=[("start", 4.6), ("end", 8.0)],
         cam=[("start", CURB_HIGH), ("end", push(CURB_HIGH, 0.06, 3.0))],
         tracks={"path": "hook", "which": ("trailer_in",), "from": 80.0}, part=None, subject=["tandem_R"]),
    dict(label="G3-finish", cue=(7, "and"), lines=(7,), scen="hook", frame="world", car=False, clock=[("start", 7.5), ("end", 11.0)],
         cam=[("start", CAB_WIDE), ("end", push(CAB_WIDE, 0.05, 2.0))], part=None, subject=["tractor"]),
    # 8
    dict(label="H1-sign", cue=(8,), lines=(8,), scen="hook", frame="trailer", car=False, clock=[("start", -3.0), ("end", -1.2)],
         cam=[("start", SIGN), ("end", push(SIGN, 0.10, 4.0))], part={"name": "the wide right turns sign", "groups": ["sign"]},
         subject=["sign"]),
    dict(label="H2-room", cue=(8, "that"), lines=(8,), scen="jug", frame="world", car=False, clock=[("start", -8.6), ("end", -7.2)],
         cam=[("start", ROOM_HIGH), ("end", push(ROOM_HIGH, 0.05, 2.0))], gap={"kind": "red", "fade": 0.3}, part=None,
         subject=["rig", "gap"]),
    dict(label="H3-wait", cue=(8, "never"), lines=(8,), scen="hook", frame="world", car="wait", clock=[("start", 2.0), ("end", 5.0)],
         cam=[("start", WAIT_VIEW), ("end", push(WAIT_VIEW, 0.05, 2.0))], part=None, subject=["car", "trailer"]),
    # 9
    dict(label="J1-again", cue=(9,), lines=(9,), scen="crash", frame="car", shutter=0.25,
         clock=[("start", -1.0), (0.45, -0.30), ("end", 0.0)], cam=[("start", REPLAY), ("end", push(REPLAY, 0.06, 3.0))],
         fx=[("flash", "end")], part=None, subject=["car", "tandem_R"]),
    dict(label="J2-loop", cue=("w_end", 9, "anyway", 0.02), lines=(9,), scen="crash", frame="car", clock=[("start", AFTER)],
         cam=[("start", LOOP_WIDE), (0.6, LOOP_WIDE), ("last", "opening")], fx=[("shake", 0.0, 0.5)], loop=True, part=None,
         subject=["car", "tandem_R"]),
]


# ---------------------------------------------------------------- the narration's clock

def _plan_beats() -> list:
    return json.loads((AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]


@functools.lru_cache(maxsize=None)
def _audio() -> dict:
    p = AUDIO_DIR / "audio-validation.json"
    if p.exists():
        return json.loads(p.read_text())
    beats = _plan_beats()
    return {"beats": [{"narration_en": b["narration_en"], "start": b["start"]} for b in beats], "seconds": beats[-1]["end"] + 0.6,
            "provisional": True}


def provisional() -> bool:
    return bool(_audio().get("provisional"))


@functools.lru_cache(maxsize=None)
def _capture() -> dict:
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def _split(words: list, s: float, lead: float) -> tuple:
    out = []
    for w in words:
        parts = w["text"].split()
        a, b = s + w["start"] - lead, s + w["end"] - lead
        n = sum(len(q) + 1 for q in parts)
        c = 0
        for q in parts:
            out.append({"text": q, "start": round(a + (b - a) * c / n, 6), "end": round(a + (b - a) * (c + len(q) + 1) / n, 6)})
            c += len(q) + 1
    return tuple(out)


@functools.lru_cache(maxsize=None)
def words(line: int) -> tuple:
    s = line_starts()[line - 1]
    if provisional():
        b = _plan_beats()[line - 1]
        ws = b["narration_en"].split()
        n = sum(len(w) + 1 for w in ws)
        a, e = b["start"], b["end"]
        out, c = [], 0
        for w in ws:
            out.append({"text": w, "start": a + (e - a) * c / n, "end": a + (e - a) * (c + len(w) + 1) / n})
            c += len(w) + 1
        return tuple(out)
    from benchmarks.wide_turn.build_audio import onset_words, tighten_words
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


def at(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return max(0.0, line_starts()[st - 1] - 0.06)
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    if st[0] == "w_end":                       # ("w_end", line, word, offset): just after a word ends (a cut in the pause after it)
        return word_end(st[1], st[2]) + st[3]
    return word_at(*st) - 0.04


def word_end(line: int, word: str, k: int = 1) -> float:
    hits = [w["end"] for w in words(line) if _norm(w["text"]) == word]
    if len(hits) < k:
        raise ValueError(f"line {line} has no word {word!r} #{k}")
    return hits[k - 1]


def _t(ref, t0: float, t1: float) -> float:
    if ref == "start":
        return t0
    if ref == "end":
        return t1
    if ref == "last":
        return (frame_count() - 1) / FPS
    if isinstance(ref, tuple) and ref and ref[0] == "w":
        return word_at(ref[1], ref[2], ref[3]) + ref[4]
    if isinstance(ref, tuple) and ref and ref[0] == "end":
        return t1 + ref[1]
    return t0 + float(ref)


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def film_seconds() -> float:
    return frame_count() / FPS


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": min(at(b), film_seconds())} for txt, a, b in CARDS]


@functools.lru_cache(maxsize=None)
def segments() -> tuple:
    tt = [at(s["cue"]) for s in SHOTS] + [total_seconds()]
    return tuple({"label": s["label"], "t0": tt[i], "t1": tt[i + 1], "lines": s["lines"], "part": s.get("part"), "shot": s, "index": i}
                 for i, s in enumerate(SHOTS))


def blink_hz() -> float:
    """1.5 flashes a second, nudged so a whole number of them fills the film (the blinker's phase runs on across the loop)."""
    T = film_seconds()
    return max(1, round(1.5 * T)) / T


# ---------------------------------------------------------------- curves

def _knots(seg, pts_spec) -> tuple[list[float], list]:
    pts = [(_t(w, seg["t0"], seg["t1"]), float(v)) for w, v in pts_spec]
    xs = [p[0] for p in pts]
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ValueError(f"{seg['label']}: knots out of order {xs}")
    return xs, [p[1] for p in pts]


def clock_at(seg, t: float) -> float:
    xs, ys = _knots(seg, seg["shot"]["clock"])
    if len(xs) == 1:
        return float(ys[0])
    return _pchip(xs, ys, t, extrapolate=True)


def _car(sh: dict, scen: str, tau: float) -> dict | None:
    """The car in this shot (or None): slipping in or crashed (clock "crash"), waiting behind the truck ("wait")."""
    want = sh.get("car", scen == "crash")
    if not want:
        return None
    if want == "wait":
        return {"x": WAIT_CAR[0], "y": WAIT_CAR[1], "h": WAIT_CAR[2], "dist": 0.0, "after": False, "wait": True}
    return dict(TS.car_pose(tau), wait=False)


def _unit_pose(scen: str, tau: float, unit: str) -> tuple[float, float, float]:
    fl = TS.path(TS.SCEN[scen][0])
    s = TS.CRASH["s"] if (scen == "crash" and tau > 0.0) else TS.scen_s(scen, tau)
    i = TS.s_index(fl, s)
    a = int(math.floor(i))
    b = min(a + 1, len(fl["s"]) - 1)
    w = i - a
    fn = TS.trailer_origin if unit == "trailer" else TS.tractor_origin
    (oa, ha), (ob, hb) = fn(fl, a), fn(fl, b)
    return float(oa[0] * (1 - w) + ob[0] * w), float(oa[1] * (1 - w) + ob[1] * w), float(ha * (1 - w) + hb * w)


def _frame_origin(seg, t: float) -> tuple[float, float, float, float]:
    """The camera frame's origin (x, y, z) and heading (clockwise from north) at film time t."""
    sh = seg["shot"]
    fr = sh.get("frame", "world")
    if fr == "world":
        return 0.0, 0.0, 0.0, 0.0
    tau = clock_at(seg, t)
    if fr == "car":
        c = _car(dict(sh, car=sh.get("car", True)), sh["scen"], tau)
        return c["x"], c["y"], 0.0, c["h"]
    x, y, h = _unit_pose(sh["scen"], tau, fr)
    return x, y, 0.0, h


def _to_world(p, o) -> tuple:
    x, y, z, h = o
    c, s = math.cos(h), math.sin(h)
    return (x + p[0] * c + p[1] * s, y - p[0] * s + p[1] * c, z + p[2])


@functools.lru_cache(maxsize=None)
def _opening_cam() -> dict:
    a1 = segments()[0]
    return _cam_keys(a1, -1.0 / FPS)


def _cam_keys(seg, t: float) -> dict:
    keys = [(_t(k[0], seg["t0"], seg["t1"]), _opening_cam() if k[1] == "opening" else k[1], k[2] if len(k) > 2 else "io")
            for k in seg["shot"]["cam"]]
    if t <= keys[0][0]:
        return dict(keys[0][1])
    for (ta, ca, _), (tb, cb, ease) in zip(keys, keys[1:]):
        if t <= tb:
            u = _ease((t - ta) / (tb - ta), ease)
            return {"loc": tuple(a + (b - a) * u for a, b in zip(ca["loc"], cb["loc"])),
                    "target": tuple(a + (b - a) * u for a, b in zip(ca["target"], cb["target"])),
                    "lens": ca["lens"] + (cb["lens"] - ca["lens"]) * u, "roll": ca["roll"] + (cb["roll"] - ca["roll"]) * u,
                    "fstop": _fstop_mix(ca["fstop"], cb["fstop"], u),
                    "focus": (ca["focus"] + (cb["focus"] - ca["focus"]) * u) if ca.get("focus") and cb.get("focus") else None}
    return dict(keys[-1][1])


def _drift(t: float, amp: float) -> tuple[float, float, float]:
    T = film_seconds()
    out = []
    for ks, ph in (((7, 11, 17), (0.3, 1.7, 2.9)), ((5, 13, 19), (2.1, 0.4, 1.1)), ((3, 9, 15), (1.3, 2.2, 0.6))):
        out.append(amp * sum(math.sin(2 * math.pi * k * t / T + p) / (j + 1) for j, (k, p) in enumerate(zip(ks, ph))) / 1.83)
    return out[0], out[1], 0.4 * out[2]


def _camera(seg, t: float) -> dict:
    sh = seg["shot"]
    c = _cam_keys(seg, t)
    yaw, pitch, roll = _drift(t, sh.get("drift", DRIFT))
    for e in sh.get("fx", []):
        if e[0] == "shake":
            y2, p2, r2 = _shake(t, _t(e[1], seg["t0"], seg["t1"]), e[2])
            yaw, pitch, roll = yaw + y2, pitch + p2, roll + r2
    o = _frame_origin(seg, t)
    c = dict(c, loc=_to_world(c["loc"], o), target=_to_world(c["target"], o))
    return _turn(c, yaw, pitch, roll)


# ---------------------------------------------------------------- one frame

TRANS_FRAMES = 3
DRAWN = ("circle",)
FLASH_FRAMES = 4


def _fx(segs, i: int, f: int) -> dict:
    seg = segs[i]
    t = f / FPS
    sh = seg["shot"]
    fx = {"flash": 0.0, "trans": None, "draw": []}
    for e in sh.get("fx", []):
        if e[0] in DRAWN:
            a, b = _t(e[1], seg["t0"], seg["t1"]), _t(e[2], seg["t0"], seg["t1"])
            if a <= t < b + 1e-9:
                fx["draw"].append({"kind": e[0], "on": e[3], "progress": round(_ease((t - a) / 0.32, "out"), 5), "age": round(t - a, 4)})
    # the hit's white flash: the shot's last frames and the next shot's first ones (the cut hides the jump to the crash)
    n_end = int(math.ceil(seg["t1"] * FPS - 1e-9))
    if any(e[0] == "flash" for e in sh.get("fx", [])):
        k = n_end - f
        if 0 < k <= 2:
            fx["flash"] = max(fx["flash"], 0.55 if k == 2 else 0.9)
    if i > 0 and any(e[0] == "flash" for e in segs[i - 1]["shot"].get("fx", [])):
        k = f - int(math.ceil(seg["t0"] * FPS - 1e-9))
        if 0 <= k < FLASH_FRAMES:
            fx["flash"] = max(fx["flash"], (1.0, 0.7, 0.4, 0.15)[k])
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


def _shutter(seg, t: float) -> float:
    sh = seg["shot"]
    if sh.get("loop"):
        a = SHOTS[0].get("shutter", 0.5)
        u = min(1.0, max(0.0, (t - (seg["t1"] - 0.6)) / 0.6))
        return 0.5 + (a - 0.5) * _ease(u, "io")
    return sh.get("shutter", 0.5)


def _tracks_state(sh: dict, scen: str, tau: float) -> dict | None:
    tr = sh.get("tracks")
    if not tr:
        return None
    s_now = TS.scen_s(scen, tau)
    return {"path": tr["path"], "which": list(tr["which"]), "start": tr.get("from", 70.0),
            "reveal": 1e9 if tr.get("full") else round(s_now, 5)}


def frame_state(f: int, segs=None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    i = next((j for j, x in enumerate(segs) if x["t0"] <= ft < x["t1"]), len(segs) - 1)
    seg = segs[i]
    sh = seg["shot"]
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    kd = next((k for k in cards() if k["t0"] <= ft < k["t1"]), None)
    scen = sh["scen"]
    tau = clock_at(seg, ft)
    taus = [clock_at(seg, ft - SHUTTER / 2), clock_at(seg, ft + SHUTTER / 2)]
    after = scen == "crash" and tau > 0.0
    car = _car(sh, scen, tau)
    gap = sh.get("gap")
    gap_state = None
    if gap:
        k = 1.0 if gap.get("fade", 0.0) <= 0 else min(1.0, (ft - seg["t0"]) / gap["fade"])
        gap_state = {"kind": gap["kind"], "opacity": round(_ease(k, "out"), 5)}
    st = {"frame": f, "film_t": ft, "segment": seg["label"], "u": round(u, 5), "t": round(ft - seg["t0"], 5),
          "part": sh.get("part"), "card": kd["text"] if kd else None, "card_age": round(ft - kd["t0"], 5) if kd else None,
          "subject": list(sh.get("subject", [])), "cam": _camera(seg, ft),
          "cam_sh": [_camera(seg, ft - SHUTTER / 2), _camera(seg, ft + SHUTTER / 2)], "fx": _fx(segs, i, f),
          "caption_low": seg["label"] in CAPTION_LOW, "shutter": _shutter(seg, ft),
          "light": {"ev": float(sh.get("ev", 0.0)), "sun_yaw": float(sh.get("sun_yaw", 0.0)), "fill": sh.get("fill")},
          "scen": scen, "path": TS.SCEN[scen][0], "tau": round(tau, 7), "tau_sh": [round(x, 7) for x in taus],
          "s": round(TS.CRASH["s"] if after else TS.scen_s(scen, tau), 5), "after": after,
          "s_sh": [round(TS.CRASH["s"] if (scen == "crash" and x > 0) else TS.scen_s(scen, x), 5) for x in taus],
          "car": car, "car_sh": [_car(sh, scen, x) for x in taus], "glass": sh.get("glass", "dark"),
          "brakes": bool(car and (car["after"] or car.get("wait") or (scen == "crash" and tau > -0.6))),
          "tracks": _tracks_state(sh, scen, tau), "offtrack": bool(sh.get("offtrack")), "gap": gap_state,
          "blink": (ft * blink_hz()) % 1.0 < 0.5}
    return st


# ---------------------------------------------------------------- gates decided from the timeline alone

def pace(segs=None) -> dict:
    from benchmarks.hook_gate import length_rule, opening_rule
    segs = segs or segments()
    a = _audio()
    n_words = sum(len(b["narration_en"].split()) for b in a["beats"])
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
    for k_, st in enumerate(line_starts(), 1):
        seg = next((x for x in segs if x["t0"] <= st + 0.05 < x["t1"]), None)
        rows.append({"line": k_, "cue_s": round(st, 2), "segment": seg["label"] if seg else None})
        if seg is None or k_ not in seg["lines"]:
            problems.append(f"line {k_} at {st:.2f}s shows {seg['label'] if seg else 'nothing'}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": rows}


def _sts(segs, label):
    s = next(x for x in segs if x["label"] == label)
    return [frame_state(f, segs) for f in range(int(math.ceil(s["t0"] * FPS)), int(math.ceil(s["t1"] * FPS)))]


def visible_action(segs=None) -> dict:
    """What each line says is on screen while it is said: the crash at frame 0 (line 1), the trailer's track inside the steer
    tyres' (2), the tandem over the curb (3), the rig moving left (4), the gap beside the jug-handled rig (5), the car slipping in and
    the hit (6), the button hook's trailer on the road (7), the sign and a car waiting behind (8), the hit again and the loop (9)."""
    segs = segs or segments()
    problems = []

    def need(ok, what):
        if not ok:
            problems.append(what)
    a1 = _sts(segs, "A1-crash")
    need(all(x["after"] and x["car"] and x["car"]["after"] for x in a1), "line 1: the opening is not the crash")
    rep = TS.report("tight")
    need(rep["trailer_in"]["min_to_curb_m"] < -0.5 and rep["offtrack_ft"] > 15, "line 2-3: the tight turn's trailer does not cut in")
    c2 = _sts(segs, "C2-curb")
    fl = TS.path("tight")
    d = [float(TS.corner_dist(fl["wheels"]["trailer_in"][int(round(TS.s_index(fl, x["s"])))][None, :])[0]) for x in c2]
    need(min(d) < -0.2 and max(d) > 0.0, "line 3: the tandem does not climb the curb in C2")
    d1 = _sts(segs, "D1-swing")
    flj = TS.path("jug")
    xs = [float(flj["F"][int(round(TS.s_index(flj, x["s"])))][0]) for x in d1]
    need(xs[0] - xs[-1] > 2.5, "line 4: the rig does not move out to the left")
    e2 = _sts(segs, "E2-gap")
    need(all(x["gap"] for x in e2), "line 5: the gap is not lit")
    f3 = _sts(segs, "F3-pov")
    need(f3[-1]["tau"] > -0.05 and all(TS.car_clearance(x["tau"])["car_tyres"] > -0.01 for x in f3),
         "line 6: the trailer does not reach the car, or it goes through it before the hit")
    g2 = _sts(segs, "G2-tight")
    rh = TS.report("hook")
    need(rh["trailer_in"]["min_to_curb_m"] > 0.0, "line 7: the button hook's trailer goes over the curb")
    h1 = _sts(segs, "H1-sign")
    need(any(x["blink"] for x in h1) and any(not x["blink"] for x in h1), "line 8: the blinker does not blink on the sign shot")
    h3 = _sts(segs, "H3-wait")
    need(all(x["car"] and x["car"].get("wait") for x in h3), "line 8: no car waiting behind the truck")
    j1 = _sts(segs, "J1-again")
    need(j1[-1]["tau"] > -0.05, "line 9: the replay does not reach the hit")
    need(len(g2) > 0, "line 7: no shot of the tandem by the curb")
    return {"status": "FAIL" if problems else "PASS", "problems": problems}


def loop_seam() -> dict:
    n = frame_count()
    a, z = frame_state(0), frame_state(n - 1)
    a1 = segments()[0]
    cam0 = _camera(dict(a1), -1.0 / FPS)
    problems = []
    if z["segment"] != SHOTS[-1]["label"] or not (z["after"] and a["after"]):
        problems.append("the last shot is not the opening's scene")
    d = max(max(abs(p - q) for p, q in zip(z["cam"]["loc"], cam0["loc"])), max(abs(p - q) for p, q in zip(z["cam"]["target"], cam0["target"])),
            abs(z["cam"]["lens"] - cam0["lens"]) / 100)
    if d > 5e-3:
        problems.append(f"the last frame's camera is {d:.4f} off the opening's")
    if z["blink"] == a["blink"] and frame_state(n - 2)["blink"] != z["blink"] and frame_state(1)["blink"] != a["blink"]:
        problems.append("the blinker flickers at the seam")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "camera_off": round(d, 5)}


def every_frame(segs=None) -> dict:
    segs = segs or segments()
    problems = []
    for f in range(frame_count()):
        try:
            frame_state(f, segs)
        except Exception as e:                                   # noqa: BLE001 (every failure is reported, with its frame)
            problems.append(f"frame {f}: {e}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems[:10], "failed": len(problems)}


def points(st, ctx=None) -> dict:
    """The overlay's world points: the tyre on the hood (A2's circle)."""
    return {"hit": tuple(ctx["hit_point"]) if ctx and ctx.get("hit_point") else None}


if __name__ == "__main__":
    sg = segments()
    from benchmarks.hook_gate import first_second
    print(json.dumps({"provisional": provisional(), "frames": frame_count(), "every_frame": every_frame(sg),
                      "first_second": first_second(cards(), first_word_s()), "pace": pace(sg), "alignment": scene_alignment(sg),
                      "action": visible_action(sg), "loop": loop_seam(),
                      "cards": [(k_["text"], round(k_["t0"], 2), round(k_["t1"], 2)) for k_ in cards()],
                      "shots": [(x["label"], round(x["t0"], 3), round(x["t1"] - x["t0"], 2)) for x in sg]}, indent=None))
