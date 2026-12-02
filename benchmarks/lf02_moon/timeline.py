"""Long-form 2 timeline (pure data): the narration laid out line by line, and the shot that shows each line.

Every line gets the shot that shows what it says (owner rule); a line that names several things cuts on the word ("at"). Shots are
named "set:kind": the set module (benchmarks/lf02_moon/sets_*.py) owns the scene and the cameras of each kind, so this file holds only
the order and the timing. Film time t is seconds from frame 0."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

FPS = 24
ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "examples/longform/lf02-capture"
CHAPTERS = ["lf02_ch0_open", "lf02_ch1_passenger", "lf02_ch2_letgo", "lf02_ch3_air", "lf02_ch4_skip", "lf02_ch5_chutes",
            "lf02_ch6_splash", "lf02_ch7_twist", "lf02_ch8_proof"]
TITLES = ["Coming home from the Moon", "The passenger", "Letting go", "Hitting the air", "The skip", "Eleven parachutes",
          "Splashdown", "The twist", "Proof, with people"]
LEAD_IN = 0.4
GAP_LINE = 0.75
GAP_CHAPTER = 3.4                 # room for the chapter card before each chapter's first line
TAIL = 4.0
CUT_LEAD = 0.18                   # a shot starts this long before its line's first word
HOLD = {(0, 0): 1.2, (0, 6): 1.0, (1, 2): 0.8, (2, 2): 1.2, (3, 11): 0.6, (3, 12): 1.4, (3, 17): 1.6, (4, 2): 1.0, (4, 3): 1.0,
        (5, 2): 1.4, (5, 4): 1.8, (6, 1): 2.4, (6, 3): 1.8, (6, 7): 1.2, (7, 1): 1.6, (8, 5): 1.2, (8, 9): 0.8}
# (chapter, line): extra seconds after that line; the real footage's own sound carries the holds

S = lambda shot, at=None, **p: {"shot": shot, "at": at, **p}               # noqa: E731
NASA_V = {"type": "credit", "text": "Footage: NASA"}
NASA_P = {"type": "credit", "text": "Photo: NASA"}


def L(text, at, box, t0=0.4, t1=None):
    return {"type": "label", "text": text, "at": at, "box": box, "t0": t0, "t1": t1}


def HUD(mph, alt, t0=0.3):
    return {"type": "hud", "mph": mph, "alt_ft": alt, "t0": t0}


# One list per line: the first shot starts with the line, the others at their word. "nasa:<clip>" is real footage or a photo
# (benchmarks/lf02_moon/footage.py); "gfx" is the long-form graphics layer (benchmarks/longform/graphics.py).
SHOTS = [
    [  # 0 cold open: the real thing first
        [S("nasa:window_glow", gfx=[NASA_V])],
        [S("entry:hero", gfx=[HUD((24600, 24500), (312000, 300000))])],
        [S("entry:trail")],
        [S("entry:far"), S("nasa:splash_mains", at="bicycle", gfx=[NASA_V])],
        [S("entry:shield", gfx=[L("Heat shield", (0.47, 0.5), (0.68, 0.3))])],
        [S("nasa:splash_hit", gfx=[NASA_V])],
        [S("nasa:a1_shield", gfx=[NASA_P])],
    ],
    [  # 1 the passenger
        [S("space:moon")],
        [S("space:flyby")],
        [S("nasa:selfie_moon", gfx=[NASA_P])],
        [S("space:wide_moon")],
        [S("nasa:selfie_earth", gfx=[NASA_P])],
        [S("space:far")],
        [S("cabin:empty")],
        [S("nasa:campos", gfx=[NASA_P])],
        [S("nasa:campos_close", gfx=[NASA_P])],
        [S("lab:bumper_crossed")],
    ],
    [  # 2 letting go
        [S("space:stack", gfx=[L("Crew module", (0.5, 0.25), (0.68, 0.16)), L("Service module", (0.5, 0.55), (0.3, 0.62), t0=0.9),
                               L("Solar wing", (0.22, 0.62), (0.16, 0.8), t0=1.4)])],
        [S("space:sep")],
        [S("space:drift")],
        [S("space:turn")],
        [S("space:over_us", gfx=[HUD((24600, 24600), (2_950_000, 2_900_000))])],
        [S("space:iss", gfx=[{"type": "stat", "big": "17,500", "small": "mph, coming home from low orbit", "t0": 0.5, "pos": (0.5, 0.2)}])],
        [S("space:inbound", gfx=[{"type": "stat", "big": "25,000", "small": "mph, coming home from the Moon", "t0": 0.5, "pos": (0.5, 0.2)}])],
        [S("entry:flare", gfx=[{"type": "stat", "big": "x2", "small": "the energy, pound for pound", "t0": 1.0, "pos": (0.3, 0.4)}])],
        [S("space:limb")],
    ],
    [  # 3 hitting the air
        [S("entry:ei", glow=0.0, gfx=[HUD((24600, 24600), (400000, 390000))])],
        [S("entry:ei", glow="rise", gfx=[HUD((24600, 24600), (390000, 375000))])],
        [S("entry:cone"), S("entry:profile", at="blunt")],
        [S("entry:shock_side", gfx=[L("Shock wave", (0.62, 0.5), (0.78, 0.25), t0=1.2)])],
        [S("entry:wake")],
        [S("lab:shield_clean", gfx=[L("16.5 feet", (0.6, 0.35), (0.8, 0.2), t0=0.8)])],
        [S("cut:honeycomb")],
        [S("lab:blocks", gfx=[L("About 180 Avcoat blocks", (0.5, 0.5), (0.72, 0.25), t0=1.0)])],
        [S("entry:pileup")],
        [S("entry:standoff", gfx=[L("About a foot", (0.5, 0.55), (0.7, 0.3), t0=0.8)])],
        [S("entry:hot")],
        [S("entry:plasma_close")],
        [S("nasa:window_streaks", gfx=[NASA_V])],
        [S("entry:shield_face", gfx=[{"type": "stat", "big": "5,000 \u00b0F", "small": "the shield's face", "t0": 0.6, "pos": (0.5, 0.18)}])],
        [S("cut:avcoat")],
        [S("cut:layers", gfx=[L("Char", (0.5, 0.33), (0.75, 0.2), t0=0.6), L("Avcoat", (0.5, 0.58), (0.75, 0.62), t0=1.1),
                              L("Structure", (0.5, 0.8), (0.25, 0.88), t0=1.6)])],
        [S("nasa:window_inside", gfx=[NASA_V])],
        [S("ground:dish"), S("entry:far", at="blackout")],
    ],
    [  # 4 the skip
        [S("entry:wide2")],
        [S("skip:down", gfx=[HUD((24500, 21000), (400000, 200000))])],
        [S("skip:up", gfx=[HUD((21000, 17000), (200000, 295000))])],
        [S("lake:skip")],
        [S("entry:tilt", gfx=[L("Center of mass, off center", (0.48, 0.52), (0.7, 0.22), t0=0.8)])],
        [S("skip:arc")],
        [S("entry:refall")],
    ],
    [  # 5 eleven parachutes
        [S("chutes:fall")],
        [S("chutes:fbc")],
        [S("nasa:window_drogues", gfx=[NASA_V])],
        [S("chutes:pilot")],
        [S("nasa:window_mains", gfx=[NASA_V, {"type": "stat", "big": "116 ft", "small": "across, each", "t0": 1.2, "pos": (0.5, 0.82)}])],
        [S("chutes:under", gfx=[{"type": "count", "value": 11, "caption": "parachutes", "t0": 0.3, "pos": (0.5, 0.4)}])],
        [S("lab:bumper_shrug")],
    ],
    [  # 6 splashdown
        [S("nasa:splash_mains", gfx=[NASA_V])],
        [S("nasa:splash_hit", gfx=[NASA_V])],
        [S("nasa:window_splash", gfx=[NASA_V])],
        [S("ocean:float")],
        [S("nasa:rec_divers", gfx=[NASA_V])],
        [S("nasa:rec_stern", gfx=[NASA_V])],
        [S("nasa:rec_welldeck", gfx=[NASA_V]), S("nasa:rec_cradle", at="cradle", gfx=[NASA_V])],
        [S("ocean:sunset")],
    ],
    [  # 7 the twist
        [S("nasa:a1_capsule", gfx=[NASA_P])],
        [S("nasa:a1_shield_close", gfx=[NASA_P])],
        [S("lab:pit_macro")],
        [S("lab:pits_wide", gfx=[{"type": "count", "value": 103, "caption": "spots where the char broke away", "t0": 0.6, "pos": (0.5, 0.42)}])],
        [S("lab:bolts", gfx=[L("Separation bolt", (0.5, 0.5), (0.72, 0.25), t0=1.0)])],
        [S("lab:scan")],
        [S("cut:avcoat"), S("entry:profile", at="shape"), S("skip:arc", at="path")],
        [S("arcjet:test")],
        [S("arcjet:crack", gfx=[{"type": "count", "value": 121, "caption": "tests", "t0": 0.4, "pos": (0.25, 0.4)}])],
        [S("lab:two_blocks")],
        [S("cut:gas")],
        [S("cut:pressure")],
        [S("cut:pop")],
        [S("cabin:four_seats")],
    ],
    [  # 8 proof, with people
        [S("space:a2")],
        [S("entry:hero", a2=True)],
        [S("nasa:g3_jet", gfx=[NASA_V])],
        [S("skip:direct", gfx=[HUD((24600, 18000), (400000, 150000))])],
        [S("skip:direct_arc")],
        [S("nasa:a2_shield", gfx=[NASA_P, {"type": "compare", "left": ("ARTEMIS I", "103"), "right": ("ARTEMIS II", "9"),
                                          "caption": "spots of char loss", "t0": 1.0}])],
        [S("nasa:a2_inspection", gfx=[NASA_P])],
        [S("cut:breathe")],
        [S("skip:arc", a3=True)],
        [S("entry:hero_end")],
        [S("lab:bumper_end")],
    ],
]


@lru_cache(maxsize=1)
def captures() -> list[dict]:
    out = []
    for ch in CHAPTERS:
        c = json.loads((CAPTURE / ch / "capture.json").read_text())
        out.append(c)
    return out


@lru_cache(maxsize=1)
def lines() -> list[dict]:
    """Every line: chapter, index, text, the mp3 to place, when the mp3 starts (t_audio), when speech starts and ends, its words in
    film time."""
    out, t = [], LEAD_IN
    for ci, (ch, cap) in enumerate(zip(CHAPTERS, captures())):
        if ci:
            t += GAP_CHAPTER - GAP_LINE
        for li, b in enumerate(cap["beats"]):
            onset = b["words"][0]["start"]
            t_audio = t - onset
            words = [{"text": w["text"], "start": round(t_audio + w["start"], 3), "end": round(t_audio + w["end"], 3)} for w in b["words"]]
            out.append({"chapter": ci, "line": li, "text": b["text"], "mp3": str(CAPTURE / ch / f"beat_{li + 1:02}.mp3"),
                        "t_audio": round(t_audio, 3), "start": words[0]["start"], "end": words[-1]["end"], "words": words})
            t = words[-1]["end"] + GAP_LINE + HOLD.get((ci, li), 0.0)
    return out


def total_seconds() -> float:
    return round(lines()[-1]["end"] + TAIL, 3)


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def _word_start(line: dict, word: str) -> float:
    key = word.lower()
    for w in line["words"]:
        if w["text"].strip(".,?!:;'\"").lower() == key:
            return w["start"]
    raise KeyError(f"'{word}' not in: {line['text']}")


@lru_cache(maxsize=1)
def segments() -> list[dict]:
    ls = lines()
    flat = []
    for ln in ls:
        for k, s in enumerate(SHOTS[ln["chapter"]][ln["line"]]):
            t0 = 0.0 if not flat else (ln["start"] - CUT_LEAD if k == 0 else _word_start(ln, s["at"]) - 0.1)
            st, kind = s["shot"].split(":")
            flat.append({"t0": round(t0, 3), "set": st, "kind": kind, "chapter": ln["chapter"], "line": ln["line"],
                         "params": {k2: v for k2, v in s.items() if k2 not in ("shot", "at")}})
    end = total_seconds()
    for i, s in enumerate(flat):
        s["t1"] = flat[i + 1]["t0"] if i + 1 < len(flat) else end
        s["label"] = f"{i:03d}-{s['set']}-{s['kind']}"
    return flat


def frame_state(f: int) -> dict:
    t = f / FPS
    segs = segments()
    seg = next((s for s in segs if s["t0"] <= t < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (t - seg["t0"]) / max(1e-6, seg["t1"] - seg["t0"])))
    return {"frame": f, "film_t": t, "segment": seg["label"], "set": seg["set"], "kind": seg["kind"], "u": u,
            "shot_t": t - seg["t0"], "shot_len": seg["t1"] - seg["t0"], "params": seg["params"], "chapter": seg["chapter"],
            "line": seg["line"]}


def check() -> list[str]:
    p = []
    if [len(c) for c in SHOTS] != [len(c["beats"]) for c in captures()]:
        p.append(f"shot lists {[len(c) for c in SHOTS]} do not match the recorded lines {[len(c['beats']) for c in captures()]}")
    segs = segments()
    short = [s["label"] for s in segs if s["t1"] - s["t0"] < 1.0]
    if short:
        p.append(f"shots under a second: {short}")
    return p


if __name__ == "__main__":
    segs = segments()
    print(json.dumps({"seconds": total_seconds(), "frames": frame_count(), "shots": len(segs), "problems": check(),
                      "sets": sorted({s["set"] for s in segs})}, indent=1))
