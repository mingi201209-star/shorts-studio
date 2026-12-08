"""EP.55 timeline (pure data): the accelerator pad that soap let slide off, told as a real case (what happened, why, the fix), with
the owner's rules: every line's shot shows what the line says, and when a line explains a part the shot closes in on it
(hook_gate.part_closeup).

Lines and shots (v2, owner 2026-12-08: "the hook is weak": frame 0 is the thumbnail's picture, and line 1 names the jam and the soap):
1. This Cybertruck gas pedal could jam pressed down, | and the cause was soap.
   A0-hook (held) the footwell: the pedal jammed down with no foot on it, its pad under the trim, a soap bottle beside it, a red glow.
   A0-soap the soap bottle, close.
2. In 2024, Tesla recalled every Cybertruck built so far, | 3,878 trucks, to fix it.
   A1 the truck, whole, parked.  A2 the lot: the same truck in rows.  A3 high over the rows ("3,878").
3. A hard push | could slide the pedal's long | metal pad up | and wedge it under the trim above, | holding the pedal down.
   B2 the sneaker pushes hard (a glowing push).  B1 the pad, close.  B3 the pad sliding up its arm (a glowing arrow).  B4 macro: its
   top edge under the trim's lip.  B5 the foot lifts away: the pedal stays down.
4. The soap had been used to help slide the pad on, | in a change that was never approved.
   C1 (reveal) the factory bench: a pump bottle of soap, its foam on the arm.  C2 the pad slid on over the foam.  C3 the bench, the
   soap crossed out in red.
5. The leftover soap made the pad slippery, | so it barely held on.
   D1 macro: the soap film and bubbles at the pad's edge.  D2 each push shoves the pad a little.
6. The good news is that pressing the brake | cuts the motors' power | even with both pedals down, | so the truck still stops.
   E1 the sneaker on the brake.  E2 under the truck: the drive unit's power line goes dark.  E3 both pedals down.  E4 the truck
   braking to a stop, its brake light on.
7. No crashes were reported, | and the fix is a rivet | that pins the pad on for good.
   F1 the truck driving along.  F2 macro: the rivet punched through the pad.  F3 a hard push: the riveted pad stays put.
8. So if a pedal ever sticks, | stand on the brake.
   G1 the jammed pedal.  G2 the sneaker stamps on the brake: the truck stops.

Sets: "truck" (the whole truck; road shots run pedal_model.drive), "lot", "foot" (pedal_model at sim0 + rate * shot time), "bench"."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.pedal import pedal_geom as g
from benchmarks.pedal import pedal_model as pm

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep55-audio"
CARDS = [("3,878", (2, "3,878"), (3,))]
REVEAL = "C1-soap"


def cam(mode, loc, target, lens, fstop=0.0):
    return {"mode": mode, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


def tcam(loc, target, lens, fstop=0.0):
    return cam("truck", loc, target, lens, fstop)


def fcam(loc, target, lens, fstop=0.0):
    return cam("foot", loc, target, lens, fstop)


def bcam(loc, target, lens, fstop=0.0):
    return cam("bench", loc, target, lens, fstop)


PAD_C = g.along(sum(g.PAD_S) / 2)
LIP = g.along(g.LIP_S)
TRUCK = dict(set="truck")
FOOT = dict(set="foot")
BENCH = dict(set="bench")
SHOTS = [
    ("A0-hook", 0.0, fcam((0.12, -0.38, 0.2), (0.26, 0.02, 0.16), 30.0), fcam((0.13, -0.36, 0.195), (0.27, 0.02, 0.16), 33.0),
     dict(FOOT, case="soapy", sim0=2.2, rate=0.0, foot="off", bottle=True, glow=True, overlay="stuck"), (1,), "pedal"),
    ("A0-soap", (1, "and"), fcam((-0.06, -0.2, 0.16), (0.1, 0.06, 0.12), 40.0), fcam((-0.04, -0.18, 0.155), (0.1, 0.06, 0.12), 44.0),
     dict(FOOT, case="soapy", sim0=2.2, rate=0.0, foot="off", bottle=True, glow=True), (1,), "bottle"),
    ("A1-truck", 2, tcam((5.9, -3.9, 1.15), (0.1, 0.0, 0.85), 28.0), tcam((5.5, -3.6, 1.12), (0.1, 0.0, 0.85), 28.0),
     dict(TRUCK, drive=None), (2,), None),
    ("A2-lot", (2, "every"), tcam((9.0, -6.5, 3.2), (-12.0, 5.0, 0.6), 24.0), tcam((8.4, -6.0, 3.6), (-12.0, 5.0, 0.6), 24.0),
     dict(TRUCK, drive=None, lot=True), (2,), None),
    ("A3-lot-high", (2, "3,878"), tcam((6.0, -3.0, 16.0), (-18.0, 6.0, 0.0), 26.0), tcam((5.0, -2.6, 17.5), (-18.0, 6.0, 0.0), 26.0),
     dict(TRUCK, drive=None, lot=True), (2,), None),
    ("B2-push", 3, fcam((0.06, -0.39, 0.26), (0.29, 0.02, 0.17), 42.0), fcam((0.09, -0.38, 0.25), (0.29, 0.02, 0.17), 48.0),
     dict(FOOT, case="soapy", sim0=0.18, rate=0.3, foot="accel", overlay="push"), (3,), "pad"),
    ("B1-pad", (3, "slide"), fcam((0.02, -0.2, 0.3), PAD_C, 34.0), fcam((0.12, -0.12, 0.25), PAD_C, 40.0),
     dict(FOOT, case="soapy", sim0=0.3, rate=0.0, foot="off", push=True), (3,), "pad"),
    ("B3-slide", (3, "metal"), fcam((0.12, -0.2, 0.34), (0.36, 0.0, 0.25), 40.0), fcam((0.16, -0.17, 0.33), (0.38, 0.0, 0.27), 44.0),
     dict(FOOT, case="soapy", sim0=0.42, rate=0.27, foot="accel", overlay="slide"), (3,), "pad"),
    ("B4-wedge", (3, "wedge"), fcam((0.2, -0.16, 0.38), LIP, 50.0), fcam((0.24, -0.12, 0.36), LIP, 55.0),
     dict(FOOT, case="soapy", sim0=0.64, rate=0.35, foot="accel", overlay="slide"), (3,), "lip"),
    ("B5-held", (3, "holding"), fcam((-0.02, -0.40, 0.34), (0.3, 0.06, 0.2), 22.0), fcam((0.03, -0.39, 0.31), (0.31, 0.05, 0.2), 25.0),
     dict(FOOT, case="soapy", sim0=1.15, rate=0.8, foot="accel", overlay="stuck"), (3,), "pedal"),
    ("C1-soap", 4, bcam((-0.05, -0.3, 0.2), (0.17, 0.16, 0.09), 42.0), bcam((0.0, -0.26, 0.18), (0.19, 0.18, 0.09), 48.0),
     dict(BENCH, slide_on=0.0, foam=True), (4,), "soap"),
    ("C2-slide-on", (4, "help"), bcam((-0.1, -0.36, 0.22), (-0.15, 0.0, 0.02), 30.0), bcam((-0.12, -0.32, 0.2), (-0.15, 0.0, 0.02), 32.0),
     dict(BENCH, slide_on=(0.0, 1.0), foam=True), (4,), "pad"),
    ("C3-unapproved", (4, "in"), bcam((-0.25, -0.55, 0.4), (0.05, 0.08, 0.06), 30.0), bcam((-0.22, -0.5, 0.38), (0.05, 0.08, 0.06), 31.0),
     dict(BENCH, slide_on=1.0, foam=True, overlay="reject"), (4,), None),
    ("D1-film", 5, fcam((0.16, -0.17, 0.2), (0.32, -0.03, 0.15), 40.0), fcam((0.19, -0.14, 0.19), (0.32, -0.03, 0.15), 45.0),
     dict(FOOT, case="soapy", sim0=0.0, rate=0.0, foot="off", soap=True), (5,), "pad"),
    ("D2-barely", (5, "slippery"), fcam((0.06, -0.24, 0.3), PAD_C, 34.0), fcam((0.1, -0.2, 0.28), PAD_C, 36.0),
     dict(FOOT, case="soapy", sim0=0.0, rate=0.0, foot="off", soap=True, wiggle=True, overlay="slide"), (5,), "pad"),
    ("E1-brake", 6, fcam((0.04, -0.39, 0.3), (0.34, 0.16, 0.24), 34.0), fcam((0.08, -0.37, 0.29), (0.34, 0.17, 0.24), 40.0),
     dict(FOOT, case="soapy", sim0=2.0, rate=0.0, foot="brake", brake=(0.0, 1.0), overlay="brake"), (6,), "brake"),
    ("E2-power", (6, "cuts"), tcam((-0.95, -1.35, 0.12), (-1.8, 0.0, 0.36), 36.0), tcam((-1.1, -1.25, 0.12), (-1.8, 0.0, 0.36), 40.0),
     dict(TRUCK, drive=None, power=(1.0, 0.0), overlay="power"), (6,), "motor"),
    ("E3-both", (6, "even"), fcam((-0.02, -0.40, 0.34), (0.32, 0.12, 0.22), 26.0), fcam((0.02, -0.39, 0.32), (0.32, 0.12, 0.22), 28.0),
     dict(FOOT, case="soapy", sim0=2.0, rate=0.0, foot="brake", brake=1.0, overlay="brake"), (6,), "pedals"),
    ("E4-stops", (6, "so"), tcam((1.5, -7.5, 1.1), (0.0, 0.0, 0.8), 30.0), tcam((1.2, -7.2, 1.08), (0.0, 0.0, 0.8), 30.0),
     dict(TRUCK, drive=(8.0, 0.15)), (6,), None),
    ("F1-calm", 7, tcam((5.5, -5.2, 1.0), (0.0, 0.0, 0.85), 30.0), tcam((5.2, -4.9, 1.0), (0.0, 0.0, 0.85), 30.0),
     dict(TRUCK, drive=(9.0, None)), (7,), None),
    ("F2-rivet", (7, "fix"), bcam((-0.05, -0.22, 0.2), (-0.145, 0.0, 0.07), 60.0), bcam((-0.07, -0.2, 0.18), (-0.145, 0.0, 0.07), 68.0),
     dict(BENCH, slide_on=1.0, foam=False, rivet=(0.0, 1.0)), (7,), "rivet"),
    ("F3-holds", (7, "that"), fcam((0.06, -0.39, 0.26), (0.29, 0.02, 0.17), 42.0), fcam((0.09, -0.38, 0.25), (0.29, 0.02, 0.17), 48.0),
     dict(FOOT, case="riveted", sim0=0.15, rate=0.8, foot="accel", overlay="push"), (7,), "pad"),
    ("G1-stuck", 8, fcam((0.0, -0.40, 0.33), (0.3, 0.05, 0.2), 23.0), fcam((0.04, -0.39, 0.31), (0.31, 0.05, 0.2), 26.0),
     dict(FOOT, case="soapy", sim0=2.2, rate=0.0, foot="off", overlay="stuck"), (8,), "pedal"),
    ("G2-brake", (8, "stand"), fcam((0.04, -0.39, 0.3), (0.34, 0.16, 0.24), 34.0), fcam((0.08, -0.37, 0.29), (0.34, 0.17, 0.24), 40.0),
     dict(FOOT, case="soapy", sim0=2.2, rate=0.0, foot="brake", brake=(0.0, 1.0), overlay="brake"), (8,), "brake"),
]


def _audio() -> dict:
    return json.loads((AUDIO_DIR / "audio-validation.json").read_text())


def _capture() -> dict:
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
    return [{"label": label, "t0": t[i], "t1": t[i + 1], "cam_a": ca, "cam_b": cb, "scene": scene, "lines": lines, "part": part,
             "reveal": label == REVEAL} for i, (label, _, ca, cb, scene, lines, part) in enumerate(SHOTS)]


def frame_count() -> int:
    return int(round(total_seconds() * FPS))


def cards() -> list[dict]:
    return [{"text": txt, "t0": at(a), "t1": at(b)} for txt, a, b in CARDS]


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def _ramp(v, u: float) -> float:
    if isinstance(v, tuple):
        return v[0] + (v[1] - v[0]) * _ease((u - 0.15) / 0.55)
    return float(v)


def resolve_cam(c: dict) -> dict:
    origin = {"truck": g.TRUCK_ORIGIN, "foot": g.FOOT_ORIGIN, "bench": g.BENCH_ORIGIN}[c["mode"]]
    return {"loc": g.world(origin, c["loc"]), "target": g.world(origin, c["target"]), "lens": c["lens"], "fstop": c["fstop"]}


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    seg = next((s for s in segs if s["t0"] <= ft < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    st_ = ft - seg["t0"]
    sc = seg["scene"]
    a, b = resolve_cam(seg["cam_a"]), resolve_cam(seg["cam_b"])
    ue = _ease(u) if not sc.get("push") else 0.88 * _ease(min(1.0, u / 0.5)) ** 1.4 + 0.12 * u
    c = {"loc": tuple(x + (y - x) * ue for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * ue for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * ue,
         "fstop": a["fstop"], "roll": 0.0}
    st = {"frame": f, "film_t": ft, "segment": seg["label"], "set": sc["set"], "cam": c, "u": round(u, 5), "reveal": seg["reveal"],
          "overlay": sc.get("overlay"), "part": seg["part"], "lot": bool(sc.get("lot")), "t": round(st_, 5),
          "card": next((k["text"] for k in cards() if k["t0"] <= ft < k["t1"]), None)}
    if sc["set"] == "truck":
        dr = sc.get("drive")
        if dr is None:
            run = {"v": 0.0, "x": 0.0, "brake": False, "torque": 0.0}
        else:
            v0, brake_t = dr
            run = pm.drive(st_, v0, None if brake_t is None else brake_t)
        st.update(run=run, power=round(_ramp(sc.get("power", 0.0), u), 4))
        if "power" in sc:
            st["run"] = dict(run, torque=st["power"], brake=st["power"] < 0.5)
    elif sc["set"] == "foot":
        t = sc["sim0"] + sc["rate"] * st_
        d = pm.state(sc["case"], max(0.0, t))
        wig = 0.0
        if sc.get("wiggle"):
            k = (st_ * 2.2) % 1.0                                       # a push every ~0.45 s: the pad shoved, then settling
            wig = 0.006 * (_ease(k / 0.3) if k < 0.3 else 1.0 - 0.5 * _ease((k - 0.3) / 0.7)) + 0.004 * int(st_ * 2.2)
        st.update(bottle=bool(sc.get("bottle")), glow=bool(sc.get("glow")))
        st.update(foot=d, foot_pose=sc.get("foot", "off"), brake=round(_ramp(sc.get("brake", 0.0), u), 4), soap=bool(sc.get("soap")) or sc["case"] == "soapy",
                  wiggle=round(min(0.03, wig), 5))
    else:
        st.update(slide_on=round(_ramp(sc.get("slide_on", 0.0), u), 4), foam=bool(sc.get("foam")), rivet=round(_ramp(sc.get("rivet", 0.0), u), 4))
    return st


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
    if secs > 45.0:
        problems.append(f"narration {secs:.2f} s long (the real-case format: at most 45 s)")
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
                      "shots": [(x["label"], round(x["t0"], 2), round(x["t1"] - x["t0"], 2), x["part"]) for x in s]}, indent=None))
