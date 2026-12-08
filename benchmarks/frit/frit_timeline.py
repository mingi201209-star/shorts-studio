"""EP.56 timeline (pure data): the black dots on a windshield, in the format learned from the owner's reference Short (an everyday
thing's secret; a big keyword card at each new idea; a re-hook every few lines: "But", "Then why", "And"; a closing summary), with the
owner's rules: every shot shows what its line says, and when a line explains a part the shot closes in on it (hook_gate.part_closeup).

Lines and shots:
1. See the black dots on the edge of your windshield? | They're doing three jobs at once.
   A0 (held) the driver's view: the windshield's corner, its band and dots black against the street.  A1 the dots, close, against the
   sky ("3 JOBS").
2. That black border is called the frit. | It's ceramic paint, | baked right into the glass.
   B1 the whole glass from outside, an orange line tracing the black band round it.  B2 the band's edge, close ("FRIT").  B2b a squeegee printing the black paint onto a flat
   windshield.  B3 the furnace: the flat windshield glowing as its paint bakes.
3. Your windshield isn't bolted in. | It's glued, | with a thick bead of urethane | all the way around.
   C1 outside: the glass's corner on the body.  C2 the glass lifts off: under it, the black bead ("GLUE").  C4 the glass set
   aside: a caulking nozzle squeezing the bead out down the opening's side.
4. But sunlight eats that glue. | Its UV rays | slowly break it down.
   D1 the sun's rays shining down onto the bare bead.  D2 the rays, close ("UV").  D3 the bead turning chalky and cracking.
5. So the black band blocks the sun, | hides the glue line, | and gives the glue a rough surface to grip.
   E1 the glass back on: the rays stop at the band.  E2 from outside, the glowing glue line vanishes as the band covers it.  E3 the glass pressing down onto the bead (a yellow line traces it).
6. Then why fade into dots? | Because when the glass is bent in an oven, | the black paint heats up faster than the clear glass.
   F1 the dots shrinking, close.  F2 (reveal) the furnace: the glass sags over the bending ring ("OVEN").  F3 the band glowing hotter.
7. A hard edge between hot and cooler glass | would warp it into a wavy line, | like a lens.
   G1 a band with no dots in the furnace: a hard hot edge.  G2 through that glass: straight stripes bent into waves.  G3 the waves,
   close ("LENS").
8. The shrinking dots spread that heat out, | so the glass stays clear and straight.
   H1 the band with its dots in the furnace: the glow fades out across them.  H2 through that glass: the stripes run straight.
9. And the patch of dots behind your mirror? | That's the third visor, | filling the gap between your two sun visors.
   I1 outside: the patch of dots behind the mirror.  I2 the driver looking up: the two visors folding down, the patch between them ("THIRD VISOR").  I3 the
   low sun in the gap between the visors, dimmed by the dots.
10. So those dots hold the glue, | block the sun, | and keep your view straight.
   J1 the lower corner, a yellow line tracing the glue bead hidden under the band.  J2 the rays stopped at the band.  J3 the driver's view again: the corner, the dots, the street.

Sets: "wind" (the car's windshield; cameras in world metres, "g" cameras in the glass's own coordinates), "oven", "lens"."""
from __future__ import annotations

import json
from pathlib import Path

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep56-audio"
CARDS = [("3 JOBS", (1, "three"), (2,)), ("FRIT", (2, "frit"), (2, "baked")), ("GLUE", (3, "glued"), (3, "all")),
         ("UV", (4, "uv"), (5,)), ("OVEN", (6, "oven"), (6, "black")), ("LENS", (7, "lens"), (8,)),
         ("THIRD VISOR", (9, "third"), (10,))]
REVEAL = "F2-oven"

# the glass's own numbers (frit_set; repeated here so the timeline stays pure data)
W, H, BAND, BAND_TOP, FADE, BEAD_IN = 1.40, 0.95, 0.075, 0.05, 0.032, 0.032
EYE = (-0.38, 1.12, 1.2)                     # the driver's eye (world)


def cam(mode, loc, target, lens, fstop=0.0):
    return {"mode": mode, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


def wcam(loc, target, lens, fstop=0.0):
    return cam("w", loc, target, lens, fstop)


def gcam(loc, target, lens, fstop=0.0):
    return cam("g", loc, target, lens, fstop)


def ocam(loc, target, lens, fstop=0.0):
    return cam("o", loc, target, lens, fstop)


def lcam(loc, target, lens, fstop=0.0):
    return cam("l", loc, target, lens, fstop)


def part(name, mode, pts):
    return {"name": name, "mode": mode, "pts": [tuple(p) for p in pts]}


def gbox(name, u0, u1, v0, v1, w0=0.0, w1=0.0):
    return part(name, "g", [(u, v, w) for u in (u0, u1) for v in (v0, v1) for w in (w0, w1)])


DOTS_L = gbox("dots", -0.62, -0.5, BAND, BAND + FADE)
BAND_B = gbox("band", -0.42, -0.18, 0.0, BAND)
BEAD = gbox("bead", -0.62, -0.46, BEAD_IN - 0.008, BEAD_IN + 0.008, -0.017, -0.005)
PATCH = gbox("patch", -0.2, 0.2, H - BAND_TOP - 0.15, H - BAND_TOP)
SHEET = part("band", "o", [(x, y, 0.57) for x in (-0.7, -0.35) for y in (-0.48, -0.36)])
WAVE = part("waves", "l", [(x, y, 0.0) for x in (-0.12, 0.12) for y in (BAND - 0.03, BAND + 0.03)])

WIND = dict(set="wind")
OVEN = dict(set="oven")
LENS = dict(set="lens")
SHOTS = [
    # 1
    ("A0-hook", 0.0, gcam((-0.44, 0.44, -0.14), (-0.68, 0.37, 0.0), 34.0), gcam((-0.445, 0.42, -0.135), (-0.68, 0.36, 0.0), 36.0),
     dict(WIND), (1,), gbox("dots", -0.68, -0.608, 0.24, 0.398)),
    ("A1-dots", (1, "they're"), gcam((-0.27, 0.12, -0.075), (-0.27, 0.1, 0.0), 46.0), gcam((-0.25, 0.12, -0.07), (-0.25, 0.1, 0.0), 52.0),
     dict(WIND), (1,), gbox("dots", -0.28, -0.22, 0.0846, BAND + FADE)),
    ("B1-band", 2, gcam((-0.15, 0.2, 1.45), (0.0, 0.46, 0.0), 26.0), gcam((-0.12, 0.22, 1.32), (0.0, 0.46, 0.0), 27.0),
     dict(WIND, overlay="trace_band"), (2,), gbox("band", -0.7, 0.7, 0.0, H)),
    ("B2-frit", (2, "frit"), gcam((0.32, 0.1, -0.06), (0.0, 0.085, 0.0), 40.0), gcam((0.3, 0.1, -0.055), (0.0, 0.085, 0.0), 44.0),
     dict(WIND), (2,), gbox("band", 0.05, 0.17, 0.04, BAND + FADE)),
    ("B2b-paint", (2, "ceramic"), ocam((-0.08, -0.78, 0.92), (-0.05, -0.42, 0.56), 32.0), ocam((-0.04, -0.76, 0.9), (-0.02, -0.42, 0.56), 34.0),
     dict(OVEN, heat=0.0, sag=0.0, dots=1, paint=(0.3, 0.65)), (2,), part("band", "o", [(x, y, 0.57) for x in (-0.2, 0.15) for y in (-0.48, -0.38)])),
    ("B3-baked", (2, "baked"), ocam((-0.3, -2.3, 0.95), (0.0, 0.0, 0.56), 34.0), ocam((-0.25, -2.15, 0.93), (0.0, 0.0, 0.56), 35.0),
     dict(OVEN, heat=0.7, sag=0.0, dots=1), (2,), part("sheet", "o", [(x, y, 0.57) for x in (-0.7, 0.7) for y in (-0.48, 0.48)])),
    # 3
    ("C1-corner", 3, gcam((-0.35, 0.35, 0.75), (-0.62, 0.12, 0.0), 30.0), gcam((-0.38, 0.32, 0.68), (-0.62, 0.12, 0.0), 30.0),
     dict(WIND), (3,), None),
    ("C2-lift", (3, "it's"), gcam((-0.75, -0.2, 0.22), (-0.5, 0.06, 0.06), 34.0), gcam((-0.78, -0.18, 0.2), (-0.5, 0.06, 0.08), 38.0),
     dict(WIND, lift=(0.0, 1.0)), (3,), BEAD),
    ("C4-around", (3, "bead"), gcam((-0.6, 0.55, 0.62), (-0.668, 0.5, 0.0), 30.0), gcam((-0.6, 0.48, 0.58), (-0.668, 0.45, 0.0), 32.0),
     dict(WIND, lift=1.0, off=True, bead=(0.82, 0.97)), (3,), gbox("bead", -0.7, -0.64, 0.2, 0.695, -0.017, -0.005)),
    ("D1-sun", 4, gcam((-0.38, -0.06, 0.42), (-0.5, 0.035, -0.01), 40.0), gcam((-0.4, -0.04, 0.38), (-0.5, 0.035, -0.01), 46.0),
     dict(WIND, lift=1.0, frit=0, beam=True, off=True), (4,), BEAD),
    ("D2-uv", (4, "its"), gcam((-0.48, -0.03, 0.14), (-0.55, BEAD_IN, -0.011), 46.0), gcam((-0.46, -0.03, 0.13), (-0.54, BEAD_IN, -0.011), 50.0),
     dict(WIND, lift=1.0, frit=0, beam=True), (4,), BEAD),
    ("D3-age", (4, "slowly"), gcam((-0.5, -0.01, 0.1), (-0.55, BEAD_IN, -0.011), 54.0), gcam((-0.5, 0.0, 0.09), (-0.55, BEAD_IN, -0.011), 58.0),
     dict(WIND, lift=1.0, frit=0, age=(0.0, 1.0), beam=True), (4,), gbox("bead", -0.62, -0.508, BEAD_IN - 0.008, BEAD_IN + 0.008, -0.017, -0.005)),
    ("E1-block", 5, gcam((-0.38, -0.04, 0.2), (-0.46, 0.04, 0.0), 40.0), gcam((-0.4, -0.03, 0.18), (-0.46, 0.04, 0.0), 44.0),
     dict(WIND, overlay="uv_block"), (5,), gbox("band", -0.638, -0.44, 0.0, BAND)),
    ("E2-hides", (5, "hides"), gcam((-0.42, 0.16, 0.58), (-0.5, 0.06, 0.0), 34.0), gcam((-0.43, 0.15, 0.54), (-0.5, 0.06, 0.0), 37.0),
     dict(WIND, frit=(0.0, 1.0), overlay="fade_bead"), (5,), gbox("band", -0.64, -0.36, 0.0, BAND)),
    ("E3-grip", (5, "gives"), gcam((-0.42, -0.16, 0.3), (-0.55, 0.035, 0.0), 36.0), gcam((-0.43, -0.15, 0.28), (-0.55, 0.035, 0.0), 40.0),
     dict(WIND, lift=(0.3, 0.0), overlay="trace_bead"), (5,), gbox("bead", -0.66, -0.46, BEAD_IN - 0.008, BEAD_IN + 0.008, -0.017, -0.005)),
    ("F1-why", 6, gcam((0.35, H - 0.13, -0.07), (0.35, H - BAND_TOP - 0.01, 0.0), 46.0), gcam((0.37, H - 0.13, -0.07), (0.37, H - BAND_TOP - 0.01, 0.0), 52.0),
     dict(WIND), (6,), gbox("dots", 0.324, 0.408, H - BAND_TOP - FADE + 0.0064, H - BAND_TOP)),
    ("F2-oven", (6, "bent"), ocam((1.3, -1.7, 1.35), (0.0, 0.0, 0.5), 28.0), ocam((1.1, -1.5, 1.2), (0.0, 0.0, 0.5), 30.0),
     dict(OVEN, heat=0.8, sag=(0.0, 1.0), dots=1), (6,), part("sheet", "o", [(x, y, z) for x in (-0.7, 0.7) for y in (-0.48, 0.48) for z in (0.45, 0.57)])),
    ("F3-hot", (6, "black"), ocam((-0.36, -0.43, 1.0), (-0.36, -0.41, 0.5), 34.0), ocam((-0.34, -0.43, 0.95), (-0.34, -0.41, 0.5), 38.0),
     dict(OVEN, heat=(0.2, 1.0), sag=1.0, dots=1), (6,), part("band", "o", [(x, y, z) for x in (-0.46, -0.18) for y in (-0.48, -0.36) for z in (0.46, 0.52)])),
    # 7
    ("G1-hard", 7, ocam((-0.32, -0.43, 0.88), (-0.32, -0.395, 0.5), 60.0), ocam((-0.32, -0.43, 0.86), (-0.32, -0.395, 0.5), 66.0),
     dict(OVEN, heat=1.0, sag=1.0, dots=0), (7,), part("band", "o", [(x, y, z) for x in (-0.37, -0.27) for y in (-0.42, -0.37) for z in (0.48, 0.5)])),
    ("G2-warp", (7, "would"), lcam((0.0, -0.5, BAND + 0.01), (0.0, 0.6, BAND), 40.0), lcam((0.0, -0.46, BAND + 0.01), (0.0, 0.6, BAND), 42.0),
     dict(LENS, warped=True, dots=0), (7,), WAVE),
    ("G3-lens", (7, "wavy"), lcam((0.05, -0.3, BAND + 0.025), (0.05, 0.6, BAND + 0.025), 50.0), lcam((0.05, -0.28, BAND + 0.025), (0.05, 0.6, BAND + 0.025), 54.0),
     dict(LENS, warped=True, dots=0), (7,), part("waves", "l", [(x, y, 0.0) for x in (-0.05, 0.15) for y in (BAND - 0.01, BAND + 0.06)])),
    # 8
    ("H1-spread", 8, ocam((0.32, -0.43, 0.88), (0.32, -0.395, 0.5), 60.0), ocam((0.32, -0.43, 0.86), (0.32, -0.395, 0.5), 66.0),
     dict(OVEN, heat=1.0, sag=1.0, dots=1), (8,), part("band", "o", [(x, y, z) for x in (0.27, 0.37) for y in (-0.42, -0.37) for z in (0.48, 0.5)])),
    ("H2-straight", (8, "so"), lcam((0.0, -0.5, BAND + 0.01), (0.0, 0.6, BAND), 40.0), lcam((0.0, -0.46, BAND + 0.01), (0.0, 0.6, BAND), 42.0),
     dict(LENS, warped=False, dots=1), (8,), WAVE),
    # 9
    ("I1-patch", 9, gcam((-0.12, 0.5, -0.3), (0.0, H - 0.11, 0.0), 32.0), gcam((-0.1, 0.52, -0.28), (0.0, H - 0.11, 0.0), 36.0),
     dict(WIND, overlay="ring"), (9,), gbox("patch", -0.12, 0.12, 0.78, 0.9)),
    ("I2-third", (9, "that's"), wcam(EYE, (0.1, 0.62, 1.4), 24.0), wcam(EYE, (0.12, 0.64, 1.42), 27.0),
     dict(WIND, overlay="ring", visors=(0.0, 1.0)), (9,), PATCH),
    ("I3-gap", (9, "filling"), wcam(EYE, (0.17, 0.66, 1.42), 30.0), wcam(EYE, (0.17, 0.68, 1.43), 34.0),
     dict(WIND, sun=True, visors=True), (9,), PATCH),
    # 10
    ("J1-hold", 10, gcam((0.62, -0.22, 0.5), (0.42, 0.12, 0.0), 30.0), gcam((0.6, -0.2, 0.46), (0.42, 0.12, 0.0), 33.0),
     dict(WIND, overlay="trace_bead"), (10,), gbox("band", 0.3, 0.68, 0.0, 0.3)),
    ("J2-block", (10, "block"), gcam((-0.85, 0.02, 0.2), (-0.5, 0.04, 0.0), 34.0), gcam((-0.83, 0.02, 0.18), (-0.5, 0.04, 0.0), 37.0),
     dict(WIND, overlay="uv_block"), (10,), gbox("band", -0.66, -0.44, 0.0075, BAND)),
    ("J3-view", (10, "keep"), wcam(EYE, (-0.25, -1.0, 1.0), 20.0), wcam(EYE, (-0.25, -1.0, 1.0), 23.0),
     dict(WIND), (10,), gbox("band", -0.7, 0.42, 0.0, 0.665)),
]


def _audio():
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


def _capture():
    return json.loads((AUDIO_DIR / "capture/capture.json").read_text())


def line_starts() -> list[float]:
    return [b["start"] for b in _audio()["beats"]]


def total_seconds() -> float:
    return _audio()["seconds"]


def word_at(line: int, word: str, k: int = 1) -> float:
    b = _audio()["beats"][line - 1]
    words = _capture()["beats"][line - 1]["words"]
    lead = words[0]["start"] - 0.06
    hits = [b["start"] + w["start"] - lead for w in words if w["text"].split()[0].strip(".,!?:").lower() == word]
    return hits[k - 1]


def at(st) -> float:
    if isinstance(st, float):
        return st
    if isinstance(st, int):
        return line_starts()[st - 1] - 0.06
    if len(st) == 1:
        return line_starts()[st[0] - 1] - 0.06
    return word_at(*st) - 0.04


def segments() -> list[dict]:
    t = [at(r[1]) for r in SHOTS] + [total_seconds()]
    return [{"label": label, "t0": t[i], "t1": t[i + 1], "cam_a": ca, "cam_b": cb, "scene": scene, "lines": lines, "part": pt,
             "reveal": label == REVEAL} for i, (label, _, ca, cb, scene, lines, pt) in enumerate(SHOTS)]


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": at(b)} for txt, a, b in CARDS]


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def _ramp(v, u: float) -> float:
    if isinstance(v, tuple):
        return v[0] + (v[1] - v[0]) * _ease((u - 0.1) / 0.7)
    return float(v)


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    seg = next((s for s in segs if s["t0"] <= ft < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    sc = seg["scene"]
    a, b = seg["cam_a"], seg["cam_b"]
    ue = _ease(u)
    c = {"mode": a["mode"], "loc": tuple(x + (y - x) * ue for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * ue for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * ue,
         "fstop": a["fstop"]}
    return {"frame": f, "film_t": ft, "segment": seg["label"], "set": sc["set"], "cam": c, "u": round(u, 5), "t": round(ft - seg["t0"], 5),
            "reveal": seg["reveal"], "overlay": sc.get("overlay"), "part": seg["part"],
            "card": next((k["text"] for k in cards() if k["t0"] <= ft < k["t1"]), None),
            "lift": round(_ramp(sc.get("lift", 0.0), u), 4), "frit": round(_ramp(sc.get("frit", 1), u), 4), "dots": int(sc.get("dots", 1)),
            "age": round(_ramp(sc.get("age", 0.0), u), 4), "heat": round(_ramp(sc.get("heat", 0.0), u), 4),
            "sag": round(_ramp(sc.get("sag", 0.0), u), 4), "warped": bool(sc.get("warped", False)), "sun": bool(sc.get("sun", False)),
            "visors": round(_ramp(float(sc["visors"]) if isinstance(sc.get("visors"), bool) else sc.get("visors", 0.0), u), 4),
            "off": bool(sc.get("off", False)), "paint": round(_ramp(sc.get("paint", 1.0), u), 4),
            "bead": round(_ramp(sc.get("bead", 1.0), u), 4), "beam": bool(sc.get("beam", False))}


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
    short = [s["label"] for s in segs if s["t1"] - s["t0"] < 0.9]
    if short:
        problems.append(f"shots under 0.9 s: {short}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "cuts_per_min": round(cuts, 1), "wpm": round(wpm),
            "seconds": secs}


def scene_alignment(segs: list[dict]) -> dict:
    problems, rows = [], []
    for k, st in enumerate(line_starts(), 1):
        seg = next((s for s in segs if s["t0"] <= st + 0.05 < s["t1"]), None)
        rows.append({"line": k, "cue_s": round(st, 2), "segment": seg["label"] if seg else None})
        if seg is None or k not in seg["lines"]:
            problems.append(f"line {k} at {st:.2f}s shows {seg['label'] if seg else 'nothing'}")
    return {"status": "FAIL" if problems else "PASS", "problems": problems, "lines": rows}


if __name__ == "__main__":
    s = segments()
    print(json.dumps({"frames": frame_count(), "pace": pace(s), "alignment": scene_alignment(s), "cards": cards(),
                      "shots": [(x["label"], round(x["t0"], 2), round(x["t1"] - x["t0"], 2)) for x in s]}, indent=None))
