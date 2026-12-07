"""EP.54 timeline (pure data): electric door handles, told as a real case (what happened, why, the fix), with the owner's rule of
2026-12-05: when a line explains a part, the shot closes in on that part (hook_gate.part_closeup).

Lines and shots:
1. In 2025, U.S. regulators opened a probe into 174,000 Teslas, | because parents couldn't open the door | to get their kids out.
   A1 outside the rear door: the flush handle pressed, nothing; a child in the child seat behind the window.  A2 the whole red car
   parked in the lot ("174,000").  A3 close on the handle, pressed again: the door stays shut.  A4 the child behind the glass.
2. On these cars, the outside handle | is just a switch, and a | small motor inside the door | pops the latch.
   B1 pushing in on the handle.  B2 see-through: the microswitch behind it clicks.  B3 the latch's motor spins.  B4 macro, slow: the
   pawl lifts and the fork lets go of the striker.
3. That motor runs on the small 12-volt battery, | and when it ran low, | there was no warning at all.
   C1 pushing in to the battery inside the front of the car.  C2 its charge draining.  C3 the whole car, parked: nothing looks wrong.
4. So the handle did nothing, | with a child still inside, | and four parents had to smash a window.
   D1 the handle pressed again: nothing.  D2 the child behind the glass.  D3 the window crazes into pieces.
5. There is a mechanical release inside, | but it's tucked away, | and a small child can't find it or pull it.
   E1 inside, close on the pocket, its mat away: the release loop, its cable glowing.  E2 the mat back over it: hidden low in
   the pocket.  E3 from behind the child in the seat: the release low and far forward.
6. Now China is banning these handles: | from 2027, every door | must open with a cable, | even with no power.
   F1 the flush handle.  F2 the car's doors ("2027").  F3 see-through: the cables to the latch, glowing.  F4 (reveal) macro: the cable
   lifts the pawl with the battery flat; the fork lets go.
7. So learn where your car's manual release is, | before you ever need it.
   G1 inside: the loop pulled, the cable glowing.  G2 outside: the door swings open, the child behind it.

Door-set shots ("set": "door") run door_model (case, its time sim0 + rate * shot time) and take their cameras in the set's
coordinates (door_geom). Every shot is in the door set now (v3): the narration's subject is on screen in each."""
from __future__ import annotations

import json
from pathlib import Path

from benchmarks.doorhandle import door_geom as g
from benchmarks.doorhandle import door_model as dm

FPS = 24
AUDIO_DIR = Path(__file__).resolve().parents[2] / "examples/episodes/ep54-audio"
CARDS = [("174,000", (1, "174,000"), (1, "because")), ("2027", (6, "from"), (6, "must"))]
REVEAL = "F4-cable-opens"
PARK = {"x": -6.2, "y": 40.0, "psi": 0.0}       # the whole car, parked on the shoulder (road shots)


def cam(mode, loc, target, lens, fstop=0.0):
    return {"mode": mode, "loc": tuple(loc), "target": tuple(target), "lens": lens, "fstop": fstop}


def scam(loc, target, lens, fstop=0.0):
    return cam("set", loc, target, lens, fstop)


def rcam(loc, target, lens, fstop=0.0):
    """A road camera, in the parked car's frame (x right, y forward, z up, from its front axle)."""
    return cam("car", loc, target, lens, fstop)


H, SWT, LT, MO, BA, LP, CH, GH = g.HANDLE, g.SWITCH, g.LATCH, g.MOTOR, g.BATTERY, g.LOOP, g.CHILD, g.GLASS_HIT
DOOR = dict(set="door")
ROAD = dict(set="road", sim0=0.0, rate=0.0)
SHOTS = [
    ("A1-handle", 0.0, scam((-0.52, 0.4, 1.06), (-0.56, -0.5, 1.02), 30.0, 4.0), scam((-0.53, 0.37, 1.06), (-0.56, -0.5, 1.02), 30.0, 4.0),
     dict(DOOR, case="flat", sim0=0.0, rate=0.35, overlay="press"), (1,), None),
    ("A2-car", (1, "174,000"), scam((1.0, 1.55, 1.15), (-0.45, 0.0, 0.95), 30.0), scam((0.9, 1.4, 1.13), (-0.45, 0.0, 0.95), 30.0),
     dict(DOOR, case="flat", sim0=0.0, rate=0.0), (1,), None),
    ("A3-handle-stuck", (1, "because"), scam((-0.45, 0.62, 1.04), (-0.76, 0.0, 0.92), 40.0), scam((-0.6, 0.36, 0.98), (-0.76, 0.0, 0.91), 40.0),
     dict(DOOR, case="flat", sim0=0.1, rate=0.5, overlay="press", push=True), (1,), "handle"),
    ("A4-child", (1, "to"), scam((-0.38, 0.55, 1.16), (-0.42, -0.62, 1.08), 45.0, 2.8), scam((-0.38, 0.48, 1.15), (-0.42, -0.62, 1.08), 45.0, 2.8),
     dict(DOOR, case="flat", sim0=2.0, rate=0.0), (1,), "child"),
    ("B1-handle", 2, scam((-0.5, 0.75, 1.05), (-0.76, 0.0, 0.9), 40.0), scam((-0.72, 0.2, 0.93), (-0.76, 0.0, 0.9), 40.0),
     dict(DOOR, case="healthy", sim0=0.0, rate=0.3, push=True), (2,), "handle"),
    ("B2-switch", (2, "just"), scam((-0.64, 0.2, 0.97), (-0.70, -0.027, 0.9), 45.0), scam((-0.693, 0.045, 0.91), (-0.70, -0.027, 0.9), 70.0),
     dict(DOOR, case="healthy", sim0=0.15, rate=0.4, xray=1.0, overlay="press", push=True), (2,), "switch"),
    ("B3-motor", (2, "small"), scam((-0.75, 0.16, 0.91), (-0.84, -0.07, 0.86), 55.0), scam((-0.76, 0.145, 0.905), (-0.84, -0.07, 0.86), 55.0),
     dict(DOOR, case="healthy", sim0=0.27, rate=0.2, xray=1.0, overlay="power"), (2,), "motor"),
    ("B4-latch", (2, "pops"), scam((-0.85, 0.12, 0.85), (-0.905, -0.065, 0.80), 55.0), scam((-0.86, 0.1, 0.845), (-0.905, -0.065, 0.80), 55.0),
     dict(DOOR, case="healthy", sim0=0.33, rate=0.12, xray=1.0), (2,), "latch"),
    ("C1-battery", 3, scam((1.35, 1.3, 1.2), BA, 40.0), scam((1.9, 0.12, 0.92), BA, 40.0),
     dict(DOOR, case="healthy", sim0=0.0, rate=0.0, xray=(0.0, 1.0), push=True, overlay="power"), (3,), "battery"),
    ("C2-drain", (3, "when"), scam((1.93, 0.05, 0.9), BA, 42.0), scam((1.94, 0.02, 0.89), BA, 42.0),
     dict(DOOR, case="flat", sim0=0.0, rate=0.0, xray=1.0, soc=(0.85, 0.12), overlay="power"), (3,), "battery"),
    ("C3-normal", (3, "there"), scam((-1.7, 1.45, 1.1), (-0.35, 0.0, 0.92), 30.0), scam((-1.6, 1.35, 1.09), (-0.35, 0.0, 0.92), 30.0),
     dict(DOOR, case="flat", sim0=0.0, rate=0.0), (3,), None),
    ("D1-handle-dead", 4, scam((-0.95, 0.5, 1.02), (-0.76, 0.0, 0.91), 42.0), scam((-0.88, 0.36, 0.99), (-0.76, 0.0, 0.91), 42.0),
     dict(DOOR, case="flat", sim0=0.1, rate=0.6, overlay="press"), (4,), "handle"),
    ("D2-child", (4, "with"), scam((-0.46, 0.42, 1.12), (-0.42, -0.62, 1.1), 50.0, 2.8), scam((-0.46, 0.36, 1.12), (-0.42, -0.62, 1.1), 50.0, 2.8),
     dict(DOOR, case="flat", sim0=2.0, rate=0.0), (4,), "child"),
    ("D3-smash", (4, "four"), scam((-0.35, 0.95, 1.2), (-0.6, 0.0, 1.16), 32.0), scam((-0.37, 0.88, 1.2), (-0.6, 0.0, 1.16), 32.0),
     dict(DOOR, case="flat", sim0=2.0, rate=0.0, smash=True), (4,), "window"),
    ("E1-release", 5, scam((-0.25, -0.34, 0.83), (-0.245, -0.15, 0.61), 38.0), scam((-0.245, -0.28, 0.75), (-0.24, -0.155, 0.605), 40.0),
     dict(DOOR, case="flat", sim0=2.0, rate=0.0, inside=True, mat=1.0, overlay="cable", push=True), (5,), "release"),
    ("E2-pocket", (5, "tucked"), scam((-0.245, -0.28, 0.75), (-0.24, -0.155, 0.605), 40.0), scam((-0.25, -0.3, 0.77), (-0.24, -0.155, 0.605), 40.0),
     dict(DOOR, case="flat", sim0=2.0, rate=0.0, inside=True, mat=0.0), (5,), "release"),
    ("E3-child-view", (5, "small"), scam((-0.1, -1.3, 1.15), (-0.36, -0.2, 0.78), 24.0), scam((-0.11, -1.25, 1.14), (-0.36, -0.2, 0.78), 24.0),
     dict(DOOR, case="flat", sim0=2.0, rate=0.0, inside=True, mat=0.0, child=True), (5,), "child"),
    ("F1-handle", 6, scam((-0.55, 0.6, 1.0), (-0.76, 0.0, 0.9), 42.0), scam((-0.6, 0.48, 0.98), (-0.76, 0.0, 0.9), 42.0),
     dict(DOOR, case="cable", sim0=0.0, rate=0.0), (6,), "handle"),
    ("F2-doors", (6, "from"), scam((-0.05, 1.45, 1.15), (-0.5, -0.45, 0.95), 26.0), scam((-0.08, 1.35, 1.14), (-0.5, -0.45, 0.95), 26.0),
     dict(DOOR, case="cable", sim0=0.0, rate=0.0), (6,), None),
    ("F3-cables", (6, "open", 1), scam((-0.45, 0.95, 0.85), (-0.55, -0.07, 0.72), 30.0), scam((-0.47, 0.82, 0.84), (-0.56, -0.07, 0.72), 30.0),
     dict(DOOR, case="cable", sim0=0.0, rate=0.6, xray=1.0, overlay="cable"), (6,), "cable"),
    ("F4-cable-opens", (6, "even"), scam((-0.85, 0.12, 0.85), (-0.905, -0.065, 0.80), 55.0), scam((-0.86, 0.1, 0.845), (-0.905, -0.065, 0.80), 55.0),
     dict(DOOR, case="cable", sim0=0.36, rate=0.2, xray=1.0, overlay="cable"), (6,), "latch"),
    ("G1-pull", 7, scam((-0.27, -0.34, 0.75), (-0.24, -0.15, 0.62), 40.0), scam((-0.26, -0.3, 0.73), (-0.24, -0.15, 0.62), 40.0),
     dict(DOOR, case="cable", sim0=0.2, rate=0.5, inside=True, mat=1.0, overlay="cable"), (7,), "release"),
    ("G2-open", (7, "before"), scam((-0.05, 1.35, 1.15), (-0.55, -0.45, 0.95), 26.0), scam((-0.1, 1.25, 1.14), (-0.55, -0.45, 0.95), 26.0),
     dict(DOOR, case="cable", sim0=0.6, rate=0.3, swing=True), (7,), None),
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
        return v[0] + (v[1] - v[0]) * _ease((u - 0.15) / 0.35)
    return float(v)


def resolve_cam(c: dict) -> dict:
    if c["mode"] == "set":
        return {"loc": g.world(c["loc"]), "target": g.world(c["target"]), "lens": c["lens"], "fstop": c["fstop"]}

    def w(p):
        return (PARK["x"] + p[0], PARK["y"] + p[1], p[2])
    return {"loc": w(c["loc"]), "target": w(c["target"]), "lens": c["lens"], "fstop": c["fstop"]}


def frame_state(f: int, segs: list[dict] | None = None) -> dict:
    segs = segs or segments()
    ft = f / FPS
    seg = next((s for s in segs if s["t0"] <= ft < s["t1"]), segs[-1])
    u = min(1.0, max(0.0, (ft - seg["t0"]) / (seg["t1"] - seg["t0"])))
    sc = seg["scene"]
    t = sc["sim0"] + sc["rate"] * (ft - seg["t0"])
    a, b = resolve_cam(seg["cam_a"]), resolve_cam(seg["cam_b"])
    # a push: most of the way in by half the shot, then still creeping in to the end (never a frozen frame)
    ue = _ease(u) if not sc.get("push") else 0.88 * _ease(min(1.0, u / 0.5)) ** 1.4 + 0.12 * u
    c = {"loc": tuple(x + (y - x) * ue for x, y in zip(a["loc"], b["loc"])),
         "target": tuple(x + (y - x) * ue for x, y in zip(a["target"], b["target"])), "lens": a["lens"] + (b["lens"] - a["lens"]) * ue,
         "fstop": a["fstop"], "roll": 0.0}
    st = {"frame": f, "film_t": ft, "segment": seg["label"], "set": sc["set"], "t": t, "cam": c, "u": round(u, 5),
          "reveal": seg["reveal"], "overlay": sc.get("overlay"), "part": seg["part"],
          "card": next((k["text"] for k in cards() if k["t0"] <= ft < k["t1"]), None)}
    if sc["set"] == "door":
        d = dm.state(sc["case"], max(0.0, t))
        if "soc" in sc:
            d = dict(d, soc=round(_ramp(sc["soc"], u), 4))
        swing = dm.SWING_DEG * _ease((u - 0.2) / 0.6) if sc.get("swing") and d["released"] else 0.0
        st.update(door=d, xray=round(_ramp(sc.get("xray", 0.0), u), 4), mat=round(_ramp(sc.get("mat", 0.0), u), 4),
                  inside=bool(sc.get("inside")), child=bool(sc.get("child")), smash=round(_ease((u - 0.12) / 0.45), 4) if sc.get("smash") else 0.0,
                  swing_deg=round(swing, 3), powered=sc["case"] == "healthy")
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
