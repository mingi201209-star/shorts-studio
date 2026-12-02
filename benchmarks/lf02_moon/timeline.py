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
TITLES = ["Twenty-five thousand miles an hour", "The passenger", "Letting go", "Hitting the air", "The skip", "Eleven parachutes",
          "Splashdown", "The twist", "Proof, with people"]
LEAD_IN = 0.6
GAP_LINE = 0.75
GAP_CHAPTER = 3.4
TAIL = 4.0
CUT_LEAD = 0.18                   # a shot starts this long before its line's first word
HOLD = {(0, 5): 2.2, (2, 2): 1.2, (3, 9): 1.0, (3, 14): 1.6, (4, 2): 1.0, (4, 3): 1.0, (5, 2): 0.8, (5, 4): 1.4, (6, 1): 1.2,
        (6, 3): 1.8, (7, 1): 1.2, (8, 4): 1.0, (8, 8): 0.8}    # (chapter, line): extra seconds after that line

S = lambda shot, at=None, **p: {"shot": shot, "at": at, **p}               # noqa: E731

# One list per line: the first shot starts with the line, the others at their word.
SHOTS = [
    [  # 0 cold open
        [S("entry:hero")],
        [S("entry:trail")],
        [S("entry:far"), S("chutes:mains_wide", at="bicycle")],
        [S("entry:shield")],
        [S("ocean:splash")],
        [S("lab:reveal")],
    ],
    [  # 1 the passenger
        [S("space:moon")],
        [S("space:flyby")],
        [S("space:wide_moon")],
        [S("space:selfie")],
        [S("space:far")],
        [S("cabin:empty")],
        [S("cabin:manikin")],
        [S("cabin:close")],
        [S("lab:bumper_crossed")],
    ],
    [  # 2 letting go
        [S("space:stack")],
        [S("space:sep")],
        [S("space:drift")],
        [S("space:turn")],
        [S("space:over_us")],
        [S("space:iss")],
        [S("space:inbound")],
        [S("entry:flare")],
        [S("space:limb")],
    ],
    [  # 3 hitting the air
        [S("entry:ei", glow=0.0)],
        [S("entry:ei", glow="rise")],
        [S("entry:cone"), S("entry:profile", at="blunt")],
        [S("entry:shock_side")],
        [S("entry:wake")],
        [S("lab:shield_clean")],
        [S("entry:pileup")],
        [S("entry:standoff")],
        [S("entry:hot")],
        [S("entry:plasma_close")],
        [S("entry:shield_face")],
        [S("cut:avcoat")],
        [S("cut:layers")],
        [S("cabin:glow")],
        [S("ground:dish"), S("entry:far", at="blackout")],
    ],
    [  # 4 the skip
        [S("entry:wide2")],
        [S("skip:down")],
        [S("skip:up")],
        [S("lake:skip")],
        [S("entry:tilt")],
        [S("skip:arc")],
        [S("entry:refall")],
    ],
    [  # 5 eleven parachutes
        [S("chutes:fall")],
        [S("chutes:fbc")],
        [S("chutes:drogue")],
        [S("chutes:pilot")],
        [S("chutes:mains_wide")],
        [S("chutes:under")],
        [S("lab:bumper_shrug")],
    ],
    [  # 6 splashdown
        [S("ocean:descent")],
        [S("ocean:splash")],
        [S("ocean:float")],
        [S("ocean:wide")],
        [S("ocean:divers")],
        [S("ocean:ship")],
        [S("ocean:well_deck")],
    ],
    [  # 7 the twist
        [S("lab:arrive")],
        [S("lab:pits")],
        [S("lab:pit_macro")],
        [S("lab:pits_wide")],
        [S("lab:bolts")],
        [S("lab:scan")],
        [S("cut:avcoat"), S("entry:profile", at="shape"), S("skip:arc", at="path")],
        [S("arcjet:test")],
        [S("arcjet:crack")],
        [S("lab:two_blocks")],
        [S("cut:gas")],
        [S("cut:pressure")],
        [S("cut:pop")],
        [S("cabin:four_seats")],
    ],
    [  # 8 proof, with people
        [S("space:a2")],
        [S("entry:hero", a2=True)],
        [S("skip:direct")],
        [S("skip:direct_arc")],
        [S("lab:nine")],
        [S("ocean:sunset")],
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
