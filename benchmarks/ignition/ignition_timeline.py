"""EP.53 timeline (pure data): the 2014 GM ignition switch recall, told as a real case (what happened, why, the fix), with the owner's
rule of 2026-12-05: when a line explains a part, the shot zooms in until that part fills the picture (hook_gate.part_closeup).

Lines and shots:
1. In 2014, GM recalled 2.6 million | cars because a | heavy key ring could switch them off.
   A1 the key in the ignition, a heavy bunch of keys hanging from it; the car hits a bump and the key snaps back (slow motion).
   A2 the red car driving up a country road ("2.6 MILLION").  A3 over the wheel: the key ring swings, the key turns, the rev needle falls.
2. Inside the ignition switch, | one tiny spring pushes a | plunger into a notch, | and that's all that holds the key in run.
   B1 pushing in on the lock as its housing turns see-through: the switch.  B2 macro: the spring.  B3 macro: the plunger snapping into
   the RUN notch as the key turns into RUN.  B4 the key in RUN, the bunch hanging, its pull drawn as a glowing line.
3. But GM's spring was too weak, | so on a bumpy road, a | heavy key ring could | tug the key back to accessory.
   C1 macro: the thin spring, the plunger chattering on the road's buzz.  C2 low at the road: the car over the ridge.  C3 the bunch
   jumping.  C4 macro, very slow: the plunger climbs over the hump and drops into the ACCESSORY notch.
4. The engine cut out, | the steering and brakes went heavy, | and the airbags were switched off.
   D1 the rev counter falling to zero, the warning lamps on.  D2 behind the car: it drifts toward the shoulder.  D3 see-through hub of
   the steering wheel: the airbag's glow goes out.
5. GM's fund paid claims for 124 deaths, | and every switch got a stronger spring.
   E1 the car rolling off the road into the field toward the trees ("124").  E2 macro: the new, thick spring.
6. Now the same bump | just shakes the keys, and the key stays in run.
   F1 the car (the fixed switch) over the same ridge.  F2 the bunch swinging hard, the key in RUN.  F3 macro: the plunger stays in
   its notch.
7. So keep your key ring light: | everything hanging from it is pulling on your ignition switch.
   G1 (reveal) the key with a light ring over the bump: barely moves.  G2 the heavy bunch, its pull glowing, pushing into the switch.

Cockpit shots ("set": "cockpit") run the key model (key_motion: switch, ring, its time sim0 + rate * shot time) and take their cameras
in the set's coordinates (cockpit_geom; "col" points are in the column frame). Road shots ("set": "road") run car_path and take their
cameras from the car as EP.52's: "follow", "anchor", "world"."""
from __future__ import annotations

import json
import math
from pathlib import Path

from benchmarks.ignition import car_path as cp
from benchmarks.ignition import cockpit_geom as g
from benchmarks.ignition import key_motion as km

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep53-audio"
CARDS = [("2.6 MILLION", (1, "2.6"), (1, "because")), ("124", (5, "124"), (5, "and"))]
REVEAL = "G1-light"


def cam(mode, loc, target, lens, fstop=0.0):
    return {"mode": mode, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


def ccam(loc, target, lens, fstop=0.0):
    """A cockpit camera, both points in the column frame."""
    return cam("set", g.col(*loc), g.col(*target), lens, fstop)


def scam(loc, target, lens, fstop=0.0):
    """A cockpit camera, both points in set coordinates."""
    return cam("set", loc, target, lens, fstop)


SW = g.SWITCH_Y
KEY = dict(set="cockpit")
SHOTS = [
    ("A1-key", 0.0, ccam((0.075, -0.125, -0.06), (-0.02, 0.0, -0.045), 35.0, 5.6), ccam((0.07, -0.117, -0.057), (-0.02, 0.0, -0.045), 35.0, 5.6),
     dict(KEY, nowheel=True, switch="weak", ring="heavy", sim0=0.55, rate=0.45), (1,), None),
    ("A2-car", (1, "million"), cam("anchor", (5.5, 10.0, 0.9), (0.0, 0.0, 0.7), 40.0), cam("anchor", (5.3, 8.5, 0.85), (0.0, -1.0, 0.7), 40.0),
     dict(set="road", car="weak", sim0=0.0, rate=1.0, t_ref=0.6), (1,), None),
    ("A3-dash", (1, "heavy"), ccam((0.15, -0.05, -0.02), (-0.03, 0.0, -0.045), 30.0, 4.0), ccam((0.14, -0.045, -0.022), (-0.03, 0.0, -0.045), 30.0, 4.0),
     dict(KEY, nowheel=True, switch="weak", ring="heavy", sim0=0.62, rate=0.5), (1,), None),
    ("B1-switch", 2, ccam((0.09, -0.15, -0.05), (0.0, SW - 0.01, 0.0), 40.0), ccam((0.032, SW + 0.052, 0.03), (0.0, SW, 0.009), 40.0),
     dict(KEY, nowheel=True, switch="weak", ring="heavy", sim0=0.2, rate=0.3, xray=(0.0, 1.0), push=True), (2,), "switch"),
    ("B2-spring", (2, "one"), ccam((0.006, SW + 0.032, 0.026), (0.0, SW, 0.0225), 55.0), ccam((0.005, SW + 0.027, 0.025), (0.0, SW, 0.0225), 55.0),
     dict(KEY, switch="weak", ring="heavy", sim0=0.0, rate=0.0, xray=1.0, turn=(0.0, 0.0)), (2,), "spring"),
    ("B3-plunger", (2, "plunger"), ccam((0.004, SW + 0.026, 0.013), (0.0, SW, 0.0115), 55.0), ccam((0.003, SW + 0.023, 0.012), (0.0, SW, 0.011), 55.0),
     dict(KEY, switch="weak", ring="heavy", sim0=0.0, rate=0.0, xray=1.0, turn=(-km.ACC_DEG, 0.0)), (2,), "plunger"),
    ("B4-run", (2, "and"), ccam((0.115, -0.165, -0.05), (-0.015, 0.0, -0.03), 35.0, 5.6), ccam((0.108, -0.158, -0.048), (-0.015, 0.0, -0.03), 35.0, 5.6),
     dict(KEY, nowheel=True, switch="weak", ring="heavy", sim0=0.0, rate=0.0, xray=0.55, turn=(0.0, 0.0), overlay="pull"), (2,), "key"),
    ("C1-weak", 3, ccam((-0.006, SW + 0.03, 0.027), (0.0, SW, 0.022), 55.0), ccam((-0.005, SW + 0.026, 0.025), (0.0, SW, 0.021), 55.0),
     dict(KEY, switch="weak", ring="heavy", sim0=0.0, rate=0.45, xray=1.0), (3,), "spring"),
    ("C2-bump", (3, "so"), cam("world", (cp.XM + 1.9, 5.0, 0.32), (cp.XM - 0.2, -4.0, 0.45), 30.0),
     cam("world", (cp.XM + 1.9, 5.0, 0.32), (cp.XM - 0.4, -1.0, 0.5), 30.0), dict(set="road", car="weak", sim0=0.45, rate=0.7), (3,), None),
    ("C3-ring", (3, "heavy"), ccam((0.055, -0.115, -0.085), (-0.025, 0.0, -0.065), 35.0, 4.0), ccam((0.052, -0.108, -0.083), (-0.025, 0.0, -0.065), 35.0, 4.0),
     dict(KEY, nowheel=True, switch="weak", ring="heavy", sim0=0.97, rate=0.25, overlay="pull"), (3,), "key ring"),
    ("C4-tug", (3, "tug"), ccam((0.003, SW + 0.024, 0.0115), (0.0, SW, 0.0095), 55.0), ccam((0.003, SW + 0.022, 0.011), (0.0, SW, 0.0095), 55.0),
     dict(KEY, switch="weak", ring="heavy", sim0=0.99, rate=0.04, xray=1.0), (3,), "plunger"),
    ("D1-revs", 4, scam((-0.06, 0.5, 1.075), (-0.085, 0.74, 1.04), 35.0), scam((-0.065, 0.52, 1.07), (-0.085, 0.74, 1.04), 35.0),
     dict(KEY, switch="weak", ring="heavy", sim0=0.95, rate=0.5), (4,), "tach"),
    ("D2-drift", (4, "the", 2), cam("follow", (0.9, -7.5, 1.6), (0.0, 4.0, 0.6), 32.0), cam("follow", (0.9, -7.0, 1.55), (0.0, 4.0, 0.6), 32.0),
     dict(set="road", car="weak", sim0=2.0, rate=0.6), (4,), None),
    ("D3-airbag", (4, "and", 2), scam((0.02, 0.17, 1.06), (0.0, 0.40, 0.95), 40.0), scam((0.015, 0.2, 1.05), (0.0, 0.40, 0.95), 40.0),
     dict(KEY, switch="weak", ring="heavy", sim0=0.9, rate=0.3, xray_hub=True), (4,), "airbag"),
    ("E1-field", 5, cam("follow", (-3.0, -7.5, 2.0), (0.6, 2.0, 0.5), 32.0),
     cam("follow", (-2.8, -7.0, 1.9), (0.6, 2.0, 0.5), 32.0), dict(set="road", car="weak", sim0=4.0, rate=0.6), (5,), None),
    ("E2-new-spring", (5, "and"), ccam((0.008, SW + 0.034, 0.027), (0.0, SW, 0.0225), 55.0), ccam((0.005, SW + 0.027, 0.025), (0.0, SW, 0.0225), 55.0),
     dict(KEY, switch="fixed", ring="heavy", sim0=0.3, rate=1.0, xray=1.0), (5,), "spring"),
    ("F1-same-bump", 6, cam("world", (cp.XM - 2.0, 4.2, 0.35), (cp.XM + 0.2, -3.0, 0.45), 28.0),
     cam("world", (cp.XM - 2.0, 4.2, 0.35), (cp.XM + 0.4, -0.5, 0.5), 28.0), dict(set="road", car="fixed", sim0=0.55, rate=0.7), (6,), None),
    ("F2-shakes", (6, "shakes"), ccam((0.06, -0.12, -0.09), (0.0, 0.0, -0.075), 32.0, 4.0), ccam((0.058, -0.115, -0.088), (0.0, 0.0, -0.075), 32.0, 4.0),
     dict(KEY, nowheel=True, switch="fixed", ring="heavy", sim0=0.98, rate=0.35, overlay="pull"), (6,), "key ring"),
    ("F3-stays", (6, "and"), ccam((0.003, SW + 0.024, 0.0115), (0.0, SW, 0.0095), 55.0), ccam((0.003, SW + 0.022, 0.011), (0.0, SW, 0.0095), 55.0),
     dict(KEY, switch="fixed", ring="heavy", sim0=1.0, rate=0.12, xray=1.0), (6,), "plunger"),
    ("G1-light", 7, ccam((0.075, -0.125, -0.06), (-0.02, 0.0, -0.045), 35.0, 5.6), ccam((0.07, -0.118, -0.057), (-0.02, 0.0, -0.045), 35.0, 5.6),
     dict(KEY, nowheel=True, switch="weak", ring="light", sim0=0.85, rate=0.45), (7,), None),
    ("G2-pull", (7, "everything"), ccam((0.105, -0.18, -0.075), (-0.02, 0.0, -0.04), 33.0), ccam((0.032, SW + 0.052, 0.03), (0.0, SW, 0.009), 40.0),
     dict(KEY, nowheel=True, switch="weak", ring="heavy", sim0=0.2, rate=0.15, xray=(0.2, 1.0), overlay="pull", push=True), (7,), "switch"),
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


def car_place(car: str, t: float) -> dict:
    s = cp.state(car, t)
    return {"x": s["x"], "y": s["front_y"], "psi": s["psi"]}


def resolve_cam(c: dict, sc: dict, t: float) -> dict:
    if c["mode"] == "set":
        return {"loc": g.world(c["loc"]), "target": g.world(c["target"]), "lens": c["lens"], "fstop": c["fstop"]}
    if c["mode"] == "world":
        return {"loc": c["loc"], "target": c["target"], "lens": c["lens"], "fstop": c["fstop"]}
    ref = car_place(sc["car"], sc.get("t_ref", sc["sim0"]))
    pos = ref if c["mode"] == "anchor" else car_place(sc["car"], t)
    ps = (pos if c["mode"] == "follow" else ref)["psi"]
    rx, ry = math.cos(ps), -math.sin(ps)                 # the car's right (psi positive: turned right)
    fx, fy = math.sin(ps), math.cos(ps)

    def w(p):
        return (pos["x"] + p[0] * rx + p[1] * fx, pos["y"] + p[0] * ry + p[1] * fy, p[2])
    return {"loc": w(c["loc"]), "target": w(c["target"]), "lens": c["lens"], "fstop": c["fstop"]}


def _xray(sc: dict, u: float) -> float:
    x = sc.get("xray", 0.0)
    if isinstance(x, tuple):
        return x[0] + (x[1] - x[0]) * _ease((u - 0.15) / 0.35)
    return float(x)


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    seg = next((s for s in segs if s["t0"] <= ft < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    sc = seg["scene"]
    t = sc["sim0"] + sc["rate"] * (ft - seg["t0"])
    a, b = resolve_cam(seg["cam_a"], sc, t), resolve_cam(seg["cam_b"], sc, t)
    # a push into the lock: most of the way in by half the shot, then still creeping in to the end (never a frozen frame)
    ue = _ease(u) if not sc.get("push") else 0.88 * _ease(min(1.0, u / 0.5)) ** 1.4 + 0.12 * u
    c = {"loc": tuple(x + (y - x) * ue for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * ue for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * ue,
         "fstop": a["fstop"], "roll": 0.0}
    st = {"frame": f, "film_t": ft, "segment": seg["label"], "set": sc["set"], "t": t, "cam": c, "u": round(u, 5),
          "reveal": seg["reveal"], "overlay": sc.get("overlay"), "part": seg["part"],
          "card": next((k["text"] for k in cards() if k["t0"] <= ft < k["t1"]), None)}
    if sc["set"] == "cockpit":
        st.update(switch=sc["switch"], ring=sc["ring"], xray=round(_xray(sc, u), 4), xray_hub=bool(sc.get("xray_hub")),
                  nowheel=bool(sc.get("nowheel")))
        ks = km.state(sc["switch"], sc["ring"], max(0.0, t))
        if "turn" in sc:                                   # the key turned by hand (no road), the bunch hanging still
            a0, a1 = sc["turn"]
            th = a0 + (a1 - a0) * _ease((u - 0.2) / 0.45)
            ks = dict(ks, theta_deg=th, beta_deg=0.0, column_g=1.0, position="RUN" if th > -0.5 * km.ACC_DEG else "ACC")
        st["key"] = ks
    else:
        st.update(car=sc["car"], road=cp.state(sc["car"], t))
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
