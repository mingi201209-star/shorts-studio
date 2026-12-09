"""EP.57 timeline (pure data): the rubber hairs on a new tyre (vent spews). Every shot shows what its words say; when a line explains
a part the shot closes in on it (hook_gate.part_closeup). Hook rules 3-4: a card from frame 0, the voice at once.

Lines and shots:
1. Those tiny rubber hairs on a new tire? | They don't add grip. | They're scars from air the tire had to squeeze out.
   A0 (held) low sun through the hairs standing up off a new tyre's tread ("WHY HAIRS?").  A1 the whole new tyre on the asphalt.
   A2 the cutaway: a thread of rubber rising up a vent bore.
2. A tire is baked in a hot steel mold, | while a rubber bladder inflates | and presses it into the tread.
   B1 the press: nine tread segments close round the tyre, the top plate comes down ("MOLD").  B2 the cutaway: the bladder pushes the
   rubber up.  B3 the rubber pressed into the mould's ribs.
3. But air gets trapped between the rubber and the steel, | and the tread would come out full of air pockets.
   C1 the cutaway: the air trapped in the corners glows ("AIR").  C2 the mould lifts off a tread full of hollows.
4. So the mold is drilled with tiny vent holes, | and the air escapes through them.
   D1 the open mould's tread face, its vent holes ("VENTS").  D2 the cutaway: the air streams up the vent bore.
5. But the soft rubber chases the air into every hole. | When it cures, | it sets into a thin hair. | They're called vent spews.
   E1 the rubber climbing the bore.  E2 the thread, close, cured.  E3 (reveal) the segments pull back: the tyre comes out hairy.
   E4 a hair, close ("VENT SPEWS").
6. They don't help grip or cut noise. | They just prove the mold let the air out, | and they wear off in your first few miles.
   F1 the rolling tyre's contact patch: the hairs fold flat ("NO GRIP").  F2 the open mould: each hair beside the hole it came from.
   F3 the tyre rolling on: the hairs wear away.
7. Then why do some new tires have none? | Some molds use spring vents: | a tiny valve that lets air out, | then snaps shut when the rubber arrives.
   G1 a new tyre with no hairs.  G2 the spring vent in cutaway ("SPRING VENT").  G3 the air out round the open head.  G4 the rubber
   arrives and the head snaps shut.
8. Others just trim the hairs off. | Hairs or no hairs, | the tire grips the same.
   H1 the trimmer: the tyre turns under a fixed blade ("TRIMMED").  H2 shaved and hairy tread side by side.  H3 the tyre rolling away.

Camera frames: "t" the yard tyre (axle = y, the top of the tread at (0, 0, R), the road at z = GROUND_Z; moves as it rolls), "p" the
press's tyre (same axes), "m" the trimmer's tyre (same axes; does not turn with it), "s" the cutaway (x across the tread, z out of the
tyre, the cut face at y = 0, the mould's face near z = 0), "v" the spring vent (the mould face at z = 0, the cut at y = 0)."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep57-audio"
CARDS = [("WHY HAIRS?", 0.0, (1, "they")), ("MOLD", (2, "mold"), (2, "while")), ("AIR", (3, "air"), (3, "and")),
         ("VENTS", (4, "vent"), (4, "and")), ("VENT SPEWS", (5, "they're"), (6,)), ("NO GRIP", (6, "grip"), (6, "they", 2)),
         ("SPRING VENT", (7, "spring"), (7, "a")), ("TRIMMED", (8, "trim"), (8, "hairs", 2))]
REVEAL = "E3-demould"

R = 0.31722                     # hair_geom.R (repeated so the timeline stays pure data)
GZ = -R + 0.004                 # the road in the yard tyre's frame


def cam(mode, loc, target, lens, fstop=0.0):
    return {"mode": mode, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


def part(name, mode, lo, hi):
    return {"name": name, "mode": mode, "pts": [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]}


def t(*a, **k):
    return cam("t", *a, **k)


def p(*a, **k):
    return cam("p", *a, **k)


def m(*a, **k):
    return cam("m", *a, **k)


def s(*a, **k):
    return cam("s", *a, **k)


def v(*a, **k):
    return cam("v", *a, **k)


TOP_HAIRS = part("hairs", "t", (-0.02, -0.02, R - 0.001), (0.02, 0.02, R + 0.012))       # the patch in focus at f/4
TYRE = part("tyre", "t", (-R, -0.115, GZ), (R, 0.115, R))
BORE = part("bore", "s", (-0.0012, 0.0, -0.004), (0.0012, 0.0, 0.009))
CAVITY = part("cavity", "s", (-0.062, 0.0, -0.009), (-0.032, 0.0, 0.0005))
RIBS = part("ribs", "s", (-0.045, 0.0, -0.012), (0.045, 0.0, 0.003))
VALVE = part("valve", "v", (-0.0017, 0.0, -0.0012), (0.0017, 0.0, 0.0065))
HEAD = part("head", "v", (-0.0014, 0.0, -0.0012), (0.0014, 0.0, 0.0012))
# the press, seen in world axes centred on the tyre (lying flat, axle = z); segment 0 opens along (0.342, -0.9397) (20 deg off the front)
def seg(k, j=0.0, z=0.0):
    return (round(k * 0.34202 + j * 0.93969, 4), round(k * -0.93969 + j * 0.34202, 4), z)


SEG_FACE = {"name": "holes", "mode": "p", "pts": [seg(R + 0.0904, j, z) for j in (-0.025, 0.025) for z in (-0.025, 0.025)]}
PAIR = {"name": "pair", "mode": "p", "pts": [seg(k, j, z) for k in (R - 0.002, R + 0.0904) for j in (-0.02, 0.02) for z in (-0.02, 0.02)]}
CONTACT = part("contact", "t", (-0.08, -0.11, GZ), (0.08, 0.11, GZ + 0.03))
BLADE = part("blade", "m", (-0.03, -0.1, R - 0.004), (0.03, 0.1, R + 0.016))

YARD = dict(set="yard")
PRESS = dict(set="press")
SECT = dict(set="sect")
VALVE_S = dict(set="valve")
TRIM = dict(set="trim")

SHOTS = [
    # 1
    ("A0-hook", 0.0, t((0.004, 0.13, R + 0.013), (0.0, 0.0, R + 0.006), 60.0, 4.0), t((0.004, 0.12, R + 0.012), (0.0, 0.0, R + 0.006), 64.0, 4.0),
     dict(YARD), (1,), TOP_HAIRS),
    ("A1-tyre", (1, "they"), t((0.95, -0.9, 0.05), (0.0, 0.0, 0.02), 40.0), t((0.85, -0.82, 0.04), (0.0, 0.0, 0.02), 42.0),
     dict(YARD), (1,), TYRE),
    ("A2-scar", (1, "they're"), s((0.012, -0.027, 0.012), (0.0, 0.002, 0.002), 62.0), s((0.010, -0.023, 0.010), (0.0, 0.002, 0.002), 66.0),
     dict(SECT, level=0.0, spew=(0.1, 0.8), overlay="vent_air"), (1,), BORE),
    # 2
    ("B1-press", 2, p((0.55, -0.75, 0.4), (0.0, 0.0, 0.0), 34.0), p((0.5, -0.68, 0.36), (0.0, 0.0, 0.0), 36.0),
     dict(PRESS, open=(1.0, 0.0), hairs=0.0), (2,), part("mould", "p", (-0.37, -0.37, -0.14), (0.37, 0.37, 0.14))),   # green: no hairs yet
    ("B2-bladder", (2, "while"), s((0.0, -0.17, -0.004), (0.0, 0.0, -0.006), 42.0), s((0.0, -0.16, -0.004), (0.0, 0.0, -0.006), 44.0),
     dict(SECT, level=(-0.018, -0.009), spew=0.0), (2,), part("layers", "s", (-0.06, 0.0, -0.03), (0.06, 0.0, 0.012))),
    ("B3-press-in", (2, "presses"), s((0.0, -0.11, -0.002), (0.0, 0.0, -0.004), 46.0), s((0.0, -0.1, -0.002), (0.0, 0.0, -0.004), 48.0),
     dict(SECT, level=(-0.009, -0.0045), spew=0.0), (2,), RIBS),
    # 3
    ("C1-air", 3, s((-0.047, -0.06, -0.002), (-0.047, 0.0, -0.003), 50.0), s((-0.047, -0.055, -0.002), (-0.047, 0.0, -0.003), 54.0),
     dict(SECT, level=-0.0042, spew=0.0, overlay="air"), (3,), CAVITY),
    ("C2-pockets", (3, "and"), s((-0.02, -0.07, 0.03), (-0.02, 0.0, -0.002), 44.0), s((-0.02, -0.065, 0.028), (-0.02, 0.0, -0.002), 46.0),
     dict(SECT, level=-0.0042, spew=0.0, lift=(0.0, 1.0), cured=1.0), (3,), part("tread", "s", (-0.055, 0.0, -0.009), (0.015, 0.0, 0.0))),
    # 4
    ("D1-holes", 4, p(seg(0.3, 0.0, 0.03), seg(R + 0.09, 0.0, 0.0), 40.0), p(seg(0.31, 0.0, 0.028), seg(R + 0.09, 0.0, 0.0), 42.0),
     dict(PRESS, open=1.0, tyre=0.0, hairs=0.0, dim=0.35), (4,), SEG_FACE),           # the empty mould
    ("D2-out", (4, "and"), s((0.012, -0.027, 0.01), (0.0, 0.002, 0.0015), 62.0), s((0.01, -0.024, 0.009), (0.0, 0.002, 0.0015), 66.0),
     dict(SECT, level=(-0.0036, -0.0012), spew=0.0, overlay="vent_air"), (4,), BORE),
    # 5
    ("E1-chase", 5, s((0.01, -0.028, 0.006), (0.0, 0.002, 0.002), 60.0), s((0.009, -0.025, 0.006), (0.0, 0.002, 0.003), 64.0),
     dict(SECT, level=(-0.0012, 0.0), spew=(0.0, 0.6)), (5,), BORE),
    ("E2-cure", (5, "when"), s((0.007, -0.02, 0.011), (0.0, 0.001, 0.005), 66.0), s((0.0065, -0.018, 0.0105), (0.0, 0.001, 0.0055), 70.0),
     dict(SECT, level=0.0, spew=(0.6, 1.0), cured=(0.0, 1.0)), (5,), part("thread", "s", (-0.0008, 0.0, 0.0), (0.0008, 0.0, 0.009))),
    ("E3-demould", (5, "sets"), p((0.5, -0.7, 0.42), (0.0, 0.0, 0.03), 36.0), p((0.45, -0.63, 0.38), (0.0, 0.0, 0.03), 38.0),
     dict(PRESS, open=(0.0, 1.0)), (5,), part("tyre", "p", (-R, -R, -0.115), (R, R, 0.115))),
    ("E4-hair", (5, "they're"), t((0.004, 0.07, R + 0.011), (0.0, 0.0, R + 0.006), 70.0, 11.0), t((0.0035, 0.065, R + 0.0105), (0.0, 0.0, R + 0.006), 75.0, 11.0),
     dict(YARD), (5,), part("hair", "t", (-0.012, -0.012, R), (0.012, 0.012, R + 0.012))),
    # 6
    ("F1-flat", 6, t((0.5, -0.14, GZ + 0.03), (0.0, 0.0, GZ + 0.06), 40.0), t((0.46, -0.13, GZ + 0.028), (0.0, 0.0, GZ + 0.06), 42.0),
     dict(YARD, roll=(0.0, 0.5)), (6,), CONTACT),
    ("F2-proof", (6, "they", 2), p(seg(R + 0.045, -0.06, 0.09), seg(R + 0.045, 0.0, 0.0), 28.0), p(seg(R + 0.045, -0.056, 0.085), seg(R + 0.045, 0.0, 0.0), 30.0),
     dict(PRESS, open=1.0, dim=0.45), (6,), PAIR),
    ("F3-wear", (6, "and"), t((0.06, 0.16, R + 0.07), (0.0, 0.0, R + 0.002), 40.0, 8.0), t((0.055, 0.15, R + 0.065), (0.0, 0.0, R + 0.002), 42.0, 8.0),
     dict(YARD, roll=(0.5, 3.2), wear=(0.0, 1.0)), (6,), part("tread", "t", (-0.035, -0.04, R - 0.004), (0.035, 0.06, R + 0.01))),
    # 7
    ("G1-none", 7, t((0.004, 0.13, R + 0.013), (0.0, 0.0, R + 0.006), 60.0, 4.0), t((0.004, 0.12, R + 0.012), (0.0, 0.0, R + 0.006), 64.0, 4.0),
     dict(YARD, wear=1.0), (7,), TOP_HAIRS),
    ("G2-spring", (7, "some", 2), v((0.005, -0.016, 0.004), (0.0, 0.0, 0.0028), 50.0), v((0.0045, -0.0145, 0.0038), (0.0, 0.0, 0.0028), 54.0),
     dict(VALVE_S, level=-0.004), (7,), VALVE),
    ("G3-open", (7, "a"), v((0.003, -0.012, 0.0), (0.0, 0.0, -0.0001), 58.0), v((0.0027, -0.0105, 0.0), (0.0, 0.0, -0.0001), 62.0),
     dict(VALVE_S, level=(-0.004, -0.0012), overlay="valve_air"), (7,), HEAD),
    ("G4-shut", (7, "then", 2), v((0.003, -0.012, 0.0), (0.0, 0.0, 0.0), 58.0), v((0.0028, -0.011, 0.0), (0.0, 0.0, 0.0), 62.0),
     dict(VALVE_S, level=(-0.0012, 0.0)), (7,), HEAD),
    # 8
    ("H1-trim", 8, m((0.26, -0.39, R + 0.17), (0.0, 0.0, R - 0.02), 40.0), m((0.235, -0.35, R + 0.155), (0.0, 0.0, R - 0.02), 42.0),
     dict(TRIM, spin=(0.0, 1.4)), (8,), BLADE),
    ("H2-side", (8, "hairs", 2), m((0.0, -0.22, R + 0.012), (0.0, 0.0, R + 0.005), 60.0), m((0.0, -0.21, R + 0.012), (0.0, 0.0, R + 0.005), 63.0),
     dict(TRIM, spin=(1.4, 1.9)), (8,), BLADE),
    ("H3-roll", (8, "the", 2), t((1.0, -1.2, 0.15), (0.0, 0.0, 0.05), 40.0), t((0.95, -1.15, 0.14), (0.0, 0.0, 0.05), 41.0),
     dict(YARD, roll=(3.2, 6.0), wear=1.0), (8,), TYRE),
]


def _audio():
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


def _capture():
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def first_word_s() -> float:
    """When the narrator's first word starts in the film (the capture's own offset into line 1)."""
    return line_starts()[0] + _capture()["beats"][0]["words"][0]["start"] - _lead(1)


def _lead(line: int) -> float:
    """How much of the capture's leading silence the build trimmed off (it keeps 0.06 s before the first word)."""
    return _capture()["beats"][line - 1]["words"][0]["start"] - 0.06


def word_at(line: int, word: str, k: int = 1) -> float:
    b = _audio()["beats"][line - 1]
    words = _capture()["beats"][line - 1]["words"]
    lead = _lead(line)
    hits = [b["start"] + w["start"] - lead for w in words if w["text"].split()[0].strip(".,!?:").lower() == word]
    return hits[k - 1]


def at(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return max(0.0, line_starts()[st - 1] - 0.06)
    if len(st) == 1:
        return max(0.0, line_starts()[st[0] - 1] - 0.06)
    return word_at(*st) - 0.04


def segments() -> list[dict]:
    tt = [at(r[1]) for r in SHOTS] + [total_seconds()]
    return [{"label": label, "t0": tt[i], "t1": tt[i + 1], "cam_a": ca, "cam_b": cb, "scene": scene, "lines": lines, "part": pt,
             "reveal": label == REVEAL} for i, (label, _, ca, cb, scene, lines, pt) in enumerate(SHOTS)]


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": at(b)} for txt, a, b in CARDS]


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def _ramp(val, u: float, linear=False) -> float:
    if isinstance(val, tuple):
        k = min(1.0, max(0.0, u)) if linear else _ease((u - 0.08) / 0.8)
        return val[0] + (val[1] - val[0]) * k
    return float(val)


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    seg = next((x for x in segs if x["t0"] <= ft < x["t1"]), segs[-1])
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    sc = seg["scene"]
    a, b = seg["cam_a"], seg["cam_b"]
    ue = _ease(u)
    c = {"mode": a["mode"], "loc": tuple(x + (y - x) * ue for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * ue for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * ue,
         "fstop": a["fstop"]}
    lin = lambda k, d: round(_ramp(sc.get(k, d), u, linear=True), 5)
    sm = lambda k, d: round(_ramp(sc.get(k, d), u), 5)
    return {"frame": f, "film_t": ft, "segment": seg["label"], "set": sc["set"], "cam": c, "u": round(u, 5), "t": round(ft - seg["t0"], 5),
            "reveal": seg["reveal"], "overlay": sc.get("overlay"), "part": seg["part"],
            "card": next((k["text"] for k in cards() if k["t0"] <= ft < k["t1"]), None),
            "roll": lin("roll", 0.0), "wear": lin("wear", 0.0), "open": sm("open", 0.0), "hairs": sm("hairs", 1.0), "tyre": sm("tyre", 1.0),
            "level": sm("level", 0.0), "spew": sm("spew", 0.0), "lift": sm("lift", 0.0), "cured": sm("cured", 0.0),
            "spin": lin("spin", 0.0), "dim": float(sc.get("dim", 1.0))}


def pace(segs: list[dict]) -> dict:
    from benchmarks.hook_gate import opening_rule
    a = _audio()
    words = sum(len(b["narration_en"].split()) for b in a["beats"])
    secs = total_seconds()
    wpm = 60 * words / secs
    cuts = 60 * len(segs) / secs
    problems = opening_rule(segs, line_starts()[1])
    if cuts < 18:
        problems.append(f"{cuts:.0f} cuts a minute (rule: at least 18)")
    if not 150 <= wpm <= 200:
        problems.append(f"narration at {wpm:.0f} words a minute (rule: 150-200)")
    if secs > 60.0:
        problems.append(f"narration {secs:.2f} s long (this format: at most 60 s)")
    short = [x["label"] for x in segs if x["t1"] - x["t0"] < 0.9]
    if short:
        problems.append(f"shots under 0.9 s: {short}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cuts_per_min": round(cuts, 1), "wpm": round(wpm),
            "seconds": secs}


def scene_alignment(segs: list[dict]) -> dict:
    problems, rows = [], []
    for k, st in enumerate(line_starts(), 1):
        seg = next((x for x in segs if x["t0"] <= st + 0.05 < x["t1"]), None)
        rows.append({"line": k, "cue_s": round(st, 2), "segment": seg["label"] if seg else None})
        if seg is None or k not in seg["lines"]:
            problems.append(f"line {k} at {st:.2f}s shows {seg['label'] if seg else 'nothing'}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": rows}


if __name__ == "__main__":
    sg = segments()
    print(json.dumps({"frames": frame_count(), "first_word_s": round(first_word_s(), 3), "pace": pace(sg), "alignment": scene_alignment(sg),
                      "cards": [(k["text"], round(k["t0"], 2), round(k["t1"], 2)) for k in cards()],
                      "shots": [(x["label"], round(x["t0"], 2), round(x["t1"] - x["t0"], 2)) for x in sg]}, indent=None))
