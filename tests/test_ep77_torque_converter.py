"""EP.77: the script's gates and numbers, the converter's parts and seats, captions, the graphics card, the package's files. No Blender."""

import functools
import hashlib
import json
import math
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import hook_gate, part_contact  # noqa: E402
from benchmarks.torque_converter import torque_assets as assets  # noqa: E402
from benchmarks.torque_converter import torque_geom as G  # noqa: E402
from benchmarks.torque_converter import torque_say_show as say  # noqa: E402
from benchmarks.torque_converter import torque_sim as sim  # noqa: E402
from benchmarks.torque_converter import torque_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/torque_converter"
FACTS = ROOT / "examples/episodes/ep77-facts/README.md"
PLAN = ROOT / "docs/episodes/ep77-plan.md"
REQUESTS = ("torqueconverter-silent-review", "torqueconverter-film-request", "torqueconverter-review-reel", "torqueconverter-review-stills")
GATES = ["pace", "opening_hook", "first_second", "part_closeup", "caption_clear", "scene_alignment", "visible_action", "no_strobe", "loop_seam"]


def state(label, share=0.6):
    s = next(q for q in tl.segments() if q["label"] == label)
    return tl.frame_state(math.ceil((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS - 1e-9))


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


# ---------------------------------------------------------------- the script

SCRIPT = [
    "Put it in Drive. Hold the brakes. This donut multiplies torque up to 2.5 times \u2014 through oil alone.",
    "A clutch can't. Connect the engine straight to the wheels \u2014 it stalls when you stop.",
    "In 1905, Hermann F\u00f6ttinger patented a way to link a ship's turbine to its propeller with water. Drop the guide vanes: a fluid coupling \u2014 two bladed wheels facing each other in oil. Engine turns the pump. That's the pump. Oil drives the turbine. That's the turbine. Idle in gear, no stall.",
    "But a fluid coupling is 1 to 1. It can't multiply torque.",
    "So add a third wheel \u2014 held by a one-way clutch. It throws the returning oil back into the pump. That's the stator. Torque out equals torque in, plus the stator's share. Up to 2.5 times at stall.",
    "At speed, oil hits the back of the stator. Around 85 percent speed ratio, it spins free \u2014 multiplication ends. But slip stays: say, 2,500 rpm in, 2,375 out. Five percent, lost as heat.",
    "So a plate clamps the pump to the turbine. No slip. That's the lock-up clutch. About 4 percent better fuel economy at cruising speeds. Packard's 1949 Ultramatic was the first production car transmission with one.",
    "But locked at a stop, it stalls the engine. Packard's let go below 13 mph.",
    "Oil spins it. A stator multiplies it. A clutch locks it. That's the torque converter.",
]


def planned():
    return [b["narration_en"] for b in json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]


def test_script():
    lines = say.LINES
    assert planned() == SCRIPT, "the corrected nine lines, word for word"
    assert sum(len(line.replace("\u2014", " ").split()) for line in SCRIPT) == sum(len(line.split()) for line in lines) == 231
    assert 60 <= tl.total_seconds() <= 85
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    assert hook_gate.length_rule(tl.total_seconds(), extended=True) == []
    assert "torque converter" not in " ".join(lines[:8]).lower(), "the name comes last"
    assert gate("pace")["payoff_at"] >= 0.70 and gate("pace")["cuts_per_min"] >= 18
    for name in ("pump", "turbine", "stator", "lock-up clutch", "torque converter"):
        assert f"That's the {name}." in " ".join(lines), name


def test_the_name_gate_would_catch_an_early_name():
    lines = list(say.LINES)
    lines[1] = "This torque converter slips. " + lines[1]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]
    lines = [line.replace("That's the stator.", "") for line in say.LINES]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]


def test_the_numbers_are_the_sources():
    text, facts = " ".join(say.LINES), FACTS.read_text()
    said = set(re.findall(r"\d(?:[\d,.]*\d)?", text))
    assert said == {"2.5", "1905", "1", "85", "2,500", "2,375", "4", "1949", "13"}, "a new number needs a source"
    assert G.STALL_RATIO == 2.5 and tl.COUPLED == 0.85 and (sim.RPM_IN, sim.RPM_OUT) == (2500, 2375) and abs(1 - sim.RPM_OUT / sim.RPM_IN - 0.05) < 1e-9
    assert abs(tl.LETS_GO * G.MPH_FULL - 13) < 1e-9
    for quote in ("up to 2.5:1", "SR = 0.85", "2,375 rpm", "around 4 % at cruising speeds", "first regular-production automotive application", "might only turn 2,375 rpm", "below 13 mph", "1905-06-23", "without change in torque"):
        assert quote in facts, quote
    assert "up to 2.5" in text and "Around 85" in text and "About 4" in text, "the sources say 'up to', 'typically' and 'around'"
    assert "percent better fuel economy at cruising speeds" in text and "stays: say, 2,500 rpm" in text and "patented a way to link" in text, "the sources' own conditions"
    assert "first production car transmission" in text and "had the first" not in text and "1978" not in text


def test_every_sentence_has_a_source():
    facts = FACTS.read_text()
    tags = set(re.findall(r"^\* \[(\w)\]", facts, re.M))
    table = re.findall(r"^\| (\d)([a-z]) · ([^|]+)\| ([^|]+)\|", facts, re.M)
    spoken = [(i, k.strip()) for i, line in enumerate(SCRIPT, 1) for k in re.findall(r"(?:[^.!?]|\.(?=\d))+[.!?]+", line)]
    assert [(int(i), text.strip()) for i, _, text, _ in table] == spoken, "each sentence word for word"
    rows = {f"{i}{k}": basis for i, k, _, basis in table}
    for k, basis in rows.items():
        assert set(re.findall(r"\b([A-Z])\b", basis)) & tags or any(q in rows for q in re.findall(r"\b\d[a-z]\b", basis)), f"{k} names no source"
    excerpt = set(re.findall(r"^\* \[(\w)\][^\n]*\n  — \*\*Excerpt only\*\*", facts, re.M))
    assert excerpt == {"F", "G", "H"}, "what was only seen as a snippet says so"
    for k, basis in rows.items():
        assert not set(re.findall(r"\b([A-Z])\b", basis)) & tags or set(re.findall(r"\b([A-Z])\b", basis)) & tags - excerpt, f"{k} rests on an excerpt alone"
    assert "Andrew" in facts and "Christopher" in facts and "separate round" in facts, "whose voice this is"


# ---------------------------------------------------------------- the cut


@pytest.mark.parametrize("name", GATES)
def test_timeline_gate(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_the_cut_runs_on_the_recording():
    assert not tl.estimated() and tl.frame_count() == round(tl.total_seconds() * tl.FPS)


def test_cards():
    cards = tl.cards()
    assert [c["text"] for c in cards] == ["2.5\u00d7 TORQUE", "1905", "STATOR", "2.5\u00d7 TORQUE", "85%", "5% SLIP", "LOCK-UP CLUTCH", "1949", "13 MPH", "TORQUE CONVERTER"]
    assert cards[0]["t0"] == 0.0 and cards[0]["t1"] >= 1.0 and tl.frame_state(0)["card"] == "2.5\u00d7 TORQUE"
    assert cards[-1]["t0"] >= 0.70 * tl.total_seconds()
    assert tl.frame_state(tl.frame_count() - 1)["card"] is None and tl.film_seconds() - cards[-1]["t1"] > 0.3, "the name is gone before the last frame"
    for at in ("PUMP", "TURBINE"):
        assert at not in {c["text"] for c in cards}, "in the captions only"
    thirteen = next(c for c in cards if c["text"] == "13 MPH")
    lets_go = next(f for f in range(tl.frame_count()) if tl.frame_state(f)["segment"] == "H2-13" and not tl.frame_state(f)["events"]["locked"])
    assert thirteen["t0"] > lets_go / tl.FPS + 0.2, "the plate has let go before the card comes up"
    shut = next(f for f in range(tl.frame_count()) if tl.frame_state(f)["segment"] == "G4-1949" and tl.frame_state(f)["events"]["locked"])
    assert tl.frame_state(shut)["card"] == "1949", "the year stands over the plate as it closes"
    first = shot_rows("G4b-first")
    assert all(r["card"] == "1949" for r in first) and tl.frame_state(first[-1]["frame"] + 1)["card"] is None, "the year stays through 'the first ... with one', and goes with it"


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert {label for _, label in frames} == {s["label"] for s in tl.segments()}
    assert frames[0][0] == 0 and frames[-1][0] == tl.frame_count() - 1
    assert all(tl.frame_state(f)["segment"] == label for f, label in frames)


def test_the_still_check_asks_for_this_cut():
    request = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    if request["renderer"].endswith("render_torque_film.py"):
        assert set(request["frames"]) == {f for f, _ in tl.still_frames()} | {0, 1}
        assert request["prepare"] == ["benchmarks.torque_converter.torque_assets"] and request["fx"] is True
        assert not request.get("stills_only", False)


def test_the_review_stills_are_this_cuts():
    from benchmarks.torque_converter import review_request as rr

    path = ROOT / rr.STILLS_PATH
    if path.exists():
        request = json.loads(path.read_text())
        frames = rr.stills(request)
        assert set(frames) <= set(range(tl.frame_count())) and request["samples"] == 32 and request["res_scale"] == 0.5
        shown = {tl.frame_state(f)["segment"] for f in frames}
        assert {"A1-hook", "C4-pump", "C5-turbine", "E2-oneway", "E3-redirect", "F4-slip", "G1-lockup", tl.REVEAL, tl.LOOP} <= shown
        assert set(range(24)) <= set(frames) and set(range(tl.frame_count() - 9, tl.frame_count())) <= set(frames), "the opening and the loop can be measured"


def test_say_show_prediction():
    from benchmarks.say_show import say_show

    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in say.rows()]
    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= 9, "events that never happen are caught"


def test_the_loop_meets_itself():
    n = tl.frame_count()
    turns = n * tl.pump_step() / 360
    assert abs(turns - round(turns)) < 1e-9, "whole turns over the film"
    first, last = tl.frame_state(0), tl.frame_state(n - 1)
    assert np.allclose(first["cam"]["loc"], last["cam"]["loc"], atol=1e-4) and abs(first["cam"]["lens"] / last["cam"]["lens"] - 1) < 1e-3
    assert abs((first["spin"] - last["spin"]) % 360 - tl.pump_step()) < 1e-6, "frame 0 is the next step of the last frame"
    assert first["drift"] - last["drift"] == 1 and len(sim.arrows(first)) == len(sim.arrows(last)) == 16
    # the arrow nearest to each of frame 0's stands one step behind it on the last frame
    A, B = (np.array([m[:3, 3] for m, _ in sim.arrows(s)]) / sim.K for s in (first, last))
    gap = np.linalg.norm(A[:, None] - B[None], axis=2).min(1)
    assert 0.8 < gap.min() <= gap.max() < 1.05


def test_events_happen_on_their_words():
    for line, word, label, key in ((7, "clamps", "G1-lockup", "plate"), (6, "lost", "F5-heat", "hot"), (3, "drop", "C2-vanes", "vanes"), (2, "clutch", "B1-clutch", "clamp"), (7, "ultramatic", "G4-1949", "plate")):
        t = tl.word_at(line, word)
        end = next(s["t1"] for s in tl.segments() if s["label"] == label)
        before, after = tl.frame_state(int((t - 0.3) * tl.FPS)), tl.frame_state(math.ceil(end * tl.FPS - 1e-9) - 1)
        assert after["segment"] == label and after[key] > 0.8, label
        assert before["segment"] != label or before[key] < 0.05, label


# ---------------------------------------------------------------- the picture says what the words say: each gate measures it, and a wrong picture fails


def shot_rows(label):
    return [st for st in (tl.frame_state(f) for f in range(tl.frame_count())) if st["segment"] == label]


@functools.lru_cache(maxsize=None)
def every_frame():
    return tuple(tl.frame_state(f) for f in range(tl.frame_count()))


FAKES = {
    "a turbine that turns at stall": ("A1-hook", lambda r, u: dict(spin_t=30 * u)),
    "an output bar that stays short": ("A2-donut", lambda r, u: dict(share=0.0)),
    "a bar that ends at 2.2": ("E6-stall", lambda r, u: dict(share=1.2)),
    "a coupling that multiplies": ("D1-oneone", lambda r, u: dict(share=0.3)),
    "an engine that runs on": ("B3-stall", lambda r, u: dict(left=tl.IDLE)),
    "vanes that stay": ("C2-vanes", lambda r, u: dict(vanes=0.0)),
    "a stator that turns with the oil": ("E3-redirect", lambda r, u: dict(spin_s=40 * u)),
    "a stator that slips backward for good": ("E2-oneway", lambda r, u: dict(jerk=7.0)),
    "a stator that never lets go": ("F2-85", lambda r, u: dict(spin_s=0.0, loose=0.0)),
    "80 percent": ("F2-85", lambda r, u: dict(left=min(r["left"], 0.80))),
    "2,300 rpm out": ("F4-slip", lambda r, u: dict(right=2300 / 3000 if u > 0.5 else r["right"])),
    "vanes that stop halfway, still in the picture": ("C2-vanes", lambda r, u: dict(vanes=min(r["vanes"], 0.4))),
    "a held turbine that turns at idle": ("C6-idle", lambda r, u: dict(spin_t=40 * u)),
    "a turbine that stands at speed": ("F1a-speed", lambda r, u: dict(spin_t=0.0)),
    "a turbine at speed in another view": ("F1a-speed", lambda r, u: dict(cam=tl.look("unit", (0, 0, 2), 28, 8, 140, 0.09))),
    "a coupling whose output grows beside its input": ("D2-nomult", lambda r, u: dict(share=0.5 * u)),
    "a coupling that is said not to multiply and shows no bars": ("D2-nomult", lambda r, u: dict(cam=tl.look("unit", (3, 0, 27), -20, 6, 60, 0.08))),
    "a needle that stands at 2,500 from the start": ("F4b-in", lambda r, u: dict(left=2500 / 3000)),
    "a needle that never gets there": ("F4b-in", lambda r, u: dict(left=min(r["left"], 2300 / 3000))),
    "a needle that falls back": ("F4b-in", lambda r, u: dict(left=2400 / 3000 if 0.6 < u < 0.7 else r["left"])),
    "a plate shut before the year is said": ("G4-1949", lambda r, u: dict(plate=1.0)),
    "a plate that never shuts": ("G4-1949", lambda r, u: dict(plate=0.0)),
    "a lock that slips": ("G4-1949", lambda r, u: dict(spin_t=0.95 * r["spin_t"])),
    "a locked pair that slips at cruising speed": ("G3b-cruise", lambda r, u: dict(spin_t=0.95 * r["spin_t"])),
    "a cruise at 12 mph": ("G3b-cruise", lambda r, u: dict(right=12 / 40)),
    "a cruise that slows down": ("G3b-cruise", lambda r, u: dict(right=0.75 - 0.2 * u)),
    "a cruise without its dial": ("G3b-cruise", lambda r, u: dict(props=())),
    "eight percent": ("G3-4pct", lambda r, u: dict(fuel=r["fuel"] - (0.04 * sim.FUEL_FULL if u > 0.6 else 0))),
    "a plate that lets go at 18 mph": ("H2-13", lambda r, u: dict(right=max(r["right"], 18 / 40))),
}


@pytest.mark.parametrize("name", FAKES)
def test_a_wrong_picture_fails_its_gate(name):
    label, fake = FAKES[name]
    rows = [dict(r) for r in every_frame()]
    mine = [r for r in rows if r["segment"] == label]
    for r in mine:
        r.update(fake(r, r["u"]))
        r["events"] = tl.events(r)
    assert any(p.startswith(label) for p in tl.visible_action(rows)["problems"]), name


def test_the_bars_add_up():
    """Torque out = torque in + the stator's share, end to end as drawn, and 2.5 at stall."""
    assert tl.bar_lengths(state("D1-oneone")) == {"in": 1.0, "stator": 0.0, "out": 1.0}
    b = tl.bar_lengths(state("E6-stall"))
    assert (b["in"], b["stator"], b["out"]) == (1.0, 1.5, 2.5)
    P, k = sim.pose(state("E6-stall")), G.UNIT_LEN * sim.K
    starts = {n: P[f"Bar {n}"][0, 3] / k for n in ("in", "stator", "out")}
    assert abs(starts["stator"] - starts["in"] - 1.0) < 1e-6 and abs(starts["out"] - starts["in"]) < 1e-9


def test_the_needles_stand_where_the_source_says():
    st = state("F4c-out")
    P = sim.pose(st)
    turn = lambda n: math.degrees(math.atan2(P[n][0, 2], P[n][2, 2]))  # noqa: E731
    a, b = turn("Needle left"), turn("Needle right")
    assert abs(((a - b) % 360) - 270 * 125 / 3000) < 1e-6 and "Gap band" in P, "125 rpm of 3,000 on three quarters of a turn"
    assert "Gap band" not in sim.pose(state("G2-noslip", 0.95)), "locked, the band is gone"


def test_the_cruise_is_told_from_the_letting_go():
    """N5: "at cruising speeds" has its own dial, whole in the picture over the captions, its needle far past the red 13 and beside no wheel."""
    st = state("G3b-cruise")
    P = sim.pose(st)
    assert tl.CRUISE * G.MPH_FULL == 30 and tl.CRUISE > 2 * tl.LETS_GO and "Needle right" in P and "Needle left" not in P
    dial, turbine, pump = (say.box01(st, n) for n in ("speed dial", "turbine", "pump"))
    assert dial[0] > max(turbine[1], pump[1]) and dial[1] < 1 and dial[2] > 1 - 1160 / 1920, "clear of the wheels, the picture's edge and the captions"


def test_the_garage_has_no_car():
    """N1: what stands behind the set is built here; the car file the workflows pass is not opened."""
    src = (PACKAGE / "torque_set.py").read_text()
    assert "parked_car" not in src and "libraries.load" not in src and "SystemExit" not in (PACKAGE / "render_torque_film.py").read_text().split("def film_light(")[0]


def test_the_same_wheel_stands_on_the_same_side_everywhere():
    """Pump toward the gearbox (+x, the picture's right), turbine toward the engine: in the section and pulled apart, seen from in front of the cut."""
    for label in ("A1-hook", "C1a-1905", "C2-vanes", "C3a-coupling", "C3b-facing", "C6-idle", "E1-thirdwheel", "F1a-speed", "F1-backside", "I2-stator"):
        st = state(label)
        pump, turbine = (say.project(st["cam"], sim.group_points(st, n))[0][:, 0].mean() for n in ("pump", "turbine"))
        assert pump > turbine, label
    for label, name, side in (("C4-pump", "Pump wheel", 1), ("C5-turbine", "Turbine wheel", -1)):
        assert side * (sim.pose(state(label))[name][0, 3] / sim.K - G.STATIONS["pair"][0]) > 0, label


def test_the_ships_parts_are_in_1905_only():
    shown = {s["label"] for s in tl.segments() if "Propeller" in sim.pose(state(s["label"])) or "Steam turbine" in sim.pose(state(s["label"]))}
    assert shown == {"C1a-1905", "C1a2-ship", "C1b-propeller"}
    P = sim.pose(state("C1b-propeller"))
    assert np.allclose(P["Propeller"], P["Turbine wheel"]) and np.allclose(P["Steam turbine"], P["Pump wheel"]), "each turns with the shaft it sits on"
    assert "Pump crank" not in P, "a ship's turbine turns the pump, not a crank"


def test_nothing_of_the_vanes_is_left_in_sight():
    rows = shot_rows("C2-vanes")
    assert tl.left_in_sight(rows[0]) > 0.9 and tl.left_in_sight(rows[-1], "guide vanes and their stand") == 0.0


def test_the_oil_turns_the_way_the_words_say():
    """With the pump's turning counted as forward: the oil comes back from a held turbine against it, the stator sends it off with it; at speed it
    comes back with it, onto the blade's other side."""
    def swirl(path, q):
        p, d = sim.along(path, q)
        forward = (G.rot("x", math.radians(1.0)) @ (0, p[1], p[2])) - (0, p[1], p[2])
        return float(d @ forward / np.linalg.norm(forward)), d[0]
    for k in sim.CASCADE:
        (a, xa), (b, xb) = swirl(f"guided {k}", 0.10), swirl(f"guided {k}", 0.90)
        assert a < -0.3 and b > 0.5 and xa > 0 and xb > 0, "in against the pump, out with it, from the turbine to the pump"
        assert swirl(f"strike {k}", 0.5)[0] > 0.5
        x, q = sim.back_of_blade(k)
        end = sim.along(f"strike {k}", 1.0)[0]
        assert abs(end[0] - x) < 0.1
    # the face the held stator is pushed on and the back lie on the blade's two sides: forward of it is the pressure side
    r = np.hypot(*sim.along("strike 9", 1.0)[0][1:])
    assert r > G.STATOR_TIP, "over the tips, where the lens sees them"


def test_the_one_way_clutch_wedges_and_lets_go():
    """Its rollers touch both races only when they are wedged; pushed on, the pocket is wider than they are."""
    c = G.RACE_IN + G.ROLLER_R + 0.02
    step = 2 * math.pi / G.ROLLERS
    wedged, loose = (float(G.ramp(np.array([step * G.ROLLER_AT + math.radians(d)]))[0]) for d in (0.0, G.FREE_DEG))
    assert abs(wedged - (c + G.ROLLER_R)) < 0.03 and loose > wedged + 0.25
    first, last = state("E2-oneway", 0.0), state("E2-oneway", 0.97)
    assert first["loose"] == 1 and last["loose"] == 0 and last["jerk"] == 0 and last["spin_s"] == 0
    a, b = (sim.pose(s) for s in (first, last))
    assert np.allclose(a["Rollers"], b["Rollers"]) and not np.allclose(a["Stator"], b["Stator"]), "the stator gives, the rollers stay: that is what wedges them"


def test_the_wheels_never_touch():
    """1c: through oil alone. Pump and turbine keep their gap in the unit, blades and shells."""
    X = lambda n: np.asarray(G.parts()[n][0][0])[:, 0]  # noqa: E731
    assert X("Pump blades").min() >= G.FACE - 1e-6 and X("Turbine blades").max() <= -G.FACE + 1e-6 and X("Turbine shell").max() <= -G.FACE + 1e-6
    r = np.hypot(*np.asarray(G.parts()["Unit stator blades"][0][0])[:, 1:].T)
    assert r.max() < G.CV - G.CR, "the stator stays inside the core"


def test_the_lockup_plate_meets_the_cover_when_it_closes():
    V = np.asarray(G.parts()["Lock-up plate"][0][0])
    open_, shut = (sim.pose(dict(state("G1-lockup"), plate=p))["Lock-up plate"][0, 3] / sim.K for p in (0.0, 1.0))
    assert V[:, 0].min() + open_ - G.COVER_X > 2.5 and 0 < V[:, 0].min() + shut - G.COVER_X < 0.2


def test_blade_numbers_and_steps():
    assert (G.PUMP_BLADES, G.TURBINE_BLADES, G.STATOR_BLADES) == (21, 19, 13)
    for step, n in ((sim.PUMP_STEP, 21), (sim.TURBINE_STEP, 19), (sim.STATOR_STEP, 13)):
        assert step <= sim.STEP_SHARE * 360 / n
    assert tl.pump_step() <= sim.PUMP_STEP


def test_arrows_stand_apart_on_one_loop():
    for f, label in tl.still_frames():
        st = tl.frame_state(f)
        if st["set"] == "unit" and st["flows"]:
            marks = sim.arrows(st)
            assert 14 <= len(marks) <= 18, (label, len(marks))
            P = np.array([m[:3, 3] for m, _ in marks]) * 1000 / G.SCALE
            near = np.linalg.norm(P[:, None] - P[None], axis=2) + 1e9 * np.eye(len(P))
            assert near.min() >= 13 / 2.5, label
            y = (P[:, 1]) / 1.0
            assert (y >= 0).all(), "behind the sawn face"
    assert len(max((sim.arrows(tl.frame_state(f)) for f, _ in tl.still_frames()), key=len)) < sim.ARROWS, "none is dropped"


def test_cuts_on_one_part_change_the_angle():
    segs = tl.segments()
    for a, b in zip(segs, segs[1:]):
        if b["label"] in tl.ONE_MOVE or not (a["shot"]["part"] and b["shot"]["part"]) or a["shot"]["part"]["name"] != b["shot"]["part"]["name"]:
            continue
        ends = [tl.frame_state(math.ceil(a["t1"] * tl.FPS - 1e-9) - 1)["cam"], tl.frame_state(math.ceil(b["t0"] * tl.FPS - 1e-9))["cam"]]
        d = [np.subtract(c["loc"], c["target"]) for c in ends]
        turn = math.degrees(math.acos(np.clip(d[0] @ d[1] / np.linalg.norm(d[0]) / np.linalg.norm(d[1]), -1, 1)))
        assert turn >= 30, f"{a['label']} to {b['label']}: {turn:.1f} degrees"


def test_the_silent_gaps_have_the_low_caption_band():
    from benchmarks.torque_converter import assemble_torque_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    assert {film.caption_band(f / tl.FPS, audio) for f in range(0, tl.frame_count(), 5)} == {(1160, 1480)}


# ---------------------------------------------------------------- the parts


@pytest.mark.parametrize("name", list(G.parts()))
def test_meshes_are_usable(name):
    (V, F, fm), station, part, mats = G.parts()[name]
    assert np.isfinite(V).all() and 0 <= min(map(min, F)) and max(map(max, F)) < len(V) and len(fm) == len(F)
    assert max(fm) < len(mats) and station in (*G.STATIONS, "prop", "world")


def shared_faces(mesh) -> list:
    """Pairs of flat faces of two separate bodies in one mesh that lie in one plane, look the same way and overlap: where they do, the picture
    draws either one by chance (black bands). [(plane's normal, its offset, the overlap's depth)]"""
    V, F = np.asarray(mesh[0], float), mesh[1]
    root = list(range(len(V)))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i

    for f in F:
        for i in f[1:]:
            root[find(i)] = find(f[0])
    planes = {}
    for f in F:
        P = V[list(f)]
        n = np.cross(P, np.roll(P, -1, 0)).sum(0)
        if np.linalg.norm(n) < 1e-9:
            continue
        n = n / np.linalg.norm(n)
        d = P @ n
        turn = np.cross(np.roll(P, -1, 0) - P, np.roll(P, -2, 0) - np.roll(P, -1, 0)) @ n
        if np.ptp(d) < 1e-6 and turn.min() > -1e-9:  # (flat and convex)
            planes.setdefault((*np.round(n, 4) + 0.0, round(float(d.mean()), 3)), []).append((find(f[0]), P, n))
    out = []
    for key, faces in planes.items():
        for i, (a, P, n) in enumerate(faces):
            for b, Q, _ in faces[i + 1:]:
                if a == b:
                    continue
                depth = math.inf
                for R in (P, Q):
                    for e in np.roll(R, -1, 0) - R:
                        if np.linalg.norm(e) > 1e-9:
                            w = np.cross(n, e) / np.linalg.norm(e)
                            p, q = P @ w, Q @ w
                            depth = min(depth, p.max() - q.min(), q.max() - p.min())
                if depth > 0.05:  # (units: an eighth of a millimetre)
                    out.append((key[:3], key[3], round(float(depth), 3)))
    return out


def test_no_two_bodies_of_a_part_share_a_face():
    """Level C review 2, N2: the calliper's bridge had its sides in its legs' own planes, and black bands ran along them."""
    legs, bridge = G.box((74.0, -9.5, 20.6), (80.42, 9.5, 36.0), 2.0), G.box((74.0, -9.5, 32.0), (93.0, 9.5, 38.5), 2.0)
    assert shared_faces(G.join(legs, bridge)), "the old calliper is caught"
    assert shared_faces(G.calliper()) == []


def test_the_flexplate_is_closed_at_the_cut():
    """N3: the round plate and its rim stand still, a half with a sawn face in another steel; only the bolts turn, and only they are left out in front."""
    V, F, fm = G.flexplate()
    caps = [f for f, m in zip(F, fm) if m == G.CUT]
    assert len(caps) == 2 and all(np.abs(np.asarray(V)[list(f), 1]).max() < 1e-9 for f in caps) and np.asarray(V)[:, 1].min() > -1e-9
    assert G.parts()["Flexplate"][3] == ("flexplate", "sawn steel") and G.parts()["Flexplate bolts"][3] == ("flexplate bolts",)
    assert "Flexplate bolts" in sim.CLIPPED and "Flexplate" not in sim.CLIPPED
    a, b = (sim.pose(tl.frame_state(f)) for f in (0, 5))
    assert np.allclose(a["Flexplate"], b["Flexplate"]) and not np.allclose(a["Flexplate bolts"], b["Flexplate bolts"])
    assert np.allclose(b["Flexplate bolts"], b["Pump blades"]), "the bolts turn with the pump"
    src = (PACKAGE / "torque_set.py").read_text()
    assert '"flexplate": machined(' in src and '"flexplate bolts": section(machined(' in src


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    real = {p for _, _, p, _ in G.parts().values()}
    every = sim.JOINTS + sim.UNIT_JOINTS
    assert {q for j in every for q in (j["a"], j["b"])} <= real and {q for p in sim.SEATS for q in p} <= real
    assert real - {q for j in every for q in (j["a"], j["b"])} == set(), "every part has its seat"
    joints = [part_contact.joint(**j) for j in every]
    assert all(j["clearance"] == 0.0 for j in joints), "nothing on the bench is declared free"
    near = {("bench", "unit_stand"): 0.0, ("support", "unit_stand"): 0.0}
    shown = ["bench", "unit_stand", "support"]
    ask = [part_contact.joint(**j) for j in sim.joints(state("A1-hook"))]
    assert part_contact.judge(shown, near, ask, sim.ANCHORS) == []
    assert part_contact.judge(shown, {**near, ("support", "unit_stand"): 0.00075}, ask, sim.ANCHORS), "three quarters of a millimetre off its block"


def test_nothing_is_written_on_the_dials():
    """No number is printed on a dial, a bar or a gauge: strokes and one red mark only."""
    src = "".join((PACKAGE / f"{n}.py").read_text() for n in ("torque_geom", "torque_set", "torque_sim"))
    assert not re.search(r"text_add|TextCurve|\"FONT\"|curves\.new", src)


# ---------------------------------------------------------------- captions and sound


@functools.lru_cache(maxsize=None)
def burned():
    from benchmarks.torque_converter import assemble_torque_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    return audio, film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text())


def test_captions_fit_and_carry_no_dash():
    from benchmarks.identity import captions
    from benchmarks.torque_converter import torque_overlay as ov

    audio, text = burned()
    r = ov.caption_check(audio, text)
    assert r["status"] == "PASS" and r["widest_px"] <= captions.MAX_LINE_PX == 900, r
    assert not any(c in " ".join(say.LINES) + text for c in "\u2014\u2013")
    rows = ov.caption_lines(text)
    assert rows and all(1 <= len(c) <= 2 for c in rows)
    assert not any(row.strip() in ("-", ",", ".") or row.startswith(("-", ",")) for c in rows for row in c), "no mark stands alone"
    text_of = [" ".join(c) for c in rows]
    assert "torque converter." in text_of and "lock-up clutch." in text_of, "a name is never parted"


@pytest.mark.parametrize("spoil,problem", [(lambda t, w: t.replace(w, w + "\u2014", 1), "dash"), (lambda t, w: t.replace(w, w + " and a great many more words than one row can hold", 1), "px wide"),
                                           (lambda t, w: t.replace(w, w + r"\N\N" + w, 1), "row")])
def test_a_broken_caption_fails(spoil, problem):
    from benchmarks.torque_converter import torque_overlay as ov

    audio, text = burned()
    word = next(row for c in ov.caption_lines(text) for row in c).split()[0]
    head, _, events = text.partition("[Events]")
    r = ov.caption_check(audio, head + "[Events]" + spoil(events, word))
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_the_audio_is_the_frozen_take():
    from benchmarks.torque_converter.build_audio import spoken_text

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    capture = json.loads((tl.AUDIO_DIR / "capture/capture.json").read_text())
    assert [b["text"] for b in capture["beats"]] == SCRIPT and {b["rate"] for b in capture["beats"]} == {"-8%"} and {b["voice"] for b in capture["beats"]} == {"en-US-AndrewNeural"}
    assert all(hashlib.sha256((tl.AUDIO_DIR / f"capture/beat_{i:02d}.mp3").read_bytes()).hexdigest() == b["audio_sha256"] for i, b in enumerate(capture["beats"], 1))
    assert [spoken_text(line) for line in SCRIPT] == say.LINES == [b["narration_en"] for b in audio["beats"]]
    assert hashlib.sha256((tl.AUDIO_DIR / "narration.wav").read_bytes()).hexdigest() == audio["narration_sha256"]
    assert all((tl.AUDIO_DIR / f"voice_{i:02d}.wav").exists() for i in range(1, 10))


def test_sound_cues_sit_on_the_picture():
    from benchmarks.torque_converter import torque_sfx as sfx

    labels = {s["label"] for s in tl.segments()}
    plan = PLAN.read_text()
    assert set(sfx.CUES) <= labels and all(f"| {k} | {v} |" in plan for k, v in sfx.CUES.items())
    segs, rows = sfx._states()
    shut, let_go = sfx._onsets(rows, "locked"), sfx._onsets(rows, "locked", False)
    assert [label for _, label in shut] == ["G1-lockup", "G4-1949", "I3-clutch"] and [label for _, label in let_go] == ["H2-13"]
    assert abs(shut[0][0] - tl.word_at(7, "clamps")) < 0.25 and abs(shut[1][0] - tl.word_at(7, "ultramatic")) < 0.25 and abs(let_go[0][0] - tl.word_at(8, "go")) < 0.25
    assert [label for _, label in sfx._onsets(rows, "clamped")] == ["B1-clutch"] and [label for _, label in sfx._onsets(rows, "wedged", False)] == ["F2-85"]
    assert sfx.SCENE_DUCK_DB <= -8 and sfx.HIT_DUCK_DB <= -16


@pytest.mark.parametrize("meter", [False, pytest.param(True, marks=pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)"))])
def test_every_word_stands_over_the_sound(tmp_path, monkeypatch, meter):
    """Word by word on this recording: at least 6 dB over the effects and the music. That needs no meter; the loudness does."""
    from benchmarks.torque_converter import torque_sfx as sfx

    if not meter:
        monkeypatch.setattr(sfx, "lufs", lambda path: (-15.0, -2.5))
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["word_margins"]["under_6db_mean"] == [], r["word_margins"]
    assert r["speech_over_effects_db_min"] >= 8
    if meter:
        assert -16.5 <= r["mix_lufs"] <= -13.5 and r["mix_true_peak_dbfs"] <= -1.0


# ---------------------------------------------------------------- the renderer


def test_renderer_reads_without_blender():
    from benchmarks.torque_converter import render_torque_film as R

    assert len(R.sources_sha()) == 64 and len(R.JOINTS) == len(sim.JOINTS) and R.tl is tl
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))


def test_look_is_the_quality_tier():
    from benchmarks.realism.params import quality_report
    from benchmarks.torque_converter.render_torque_film import DAYLIGHT

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    src = (PACKAGE / "render_torque_film.py").read_text()
    assert 'world="keep"' in src and "R=DAYLIGHT" in src
    assert not re.search(r"mantaflow|fluid_type|FLUID|bpy\.ops\.fluid", "".join(p.read_text() for p in PACKAGE.glob("*.py"))), "no fluid simulation"
    assert not re.search(r"shine\(|ShaderNodeEmission|Emission (Color|Strength)\"\]", (PACKAGE / "torque_set.py").read_text()), "nothing shines by itself"


def test_no_bar_or_dial_is_bright_paint():
    """The bars, the fuel column, the needles, the red marks and the oil's arrows: worn metal and dull oxide, no toy colours."""
    import colorsys

    src = (PACKAGE / "torque_set.py").read_text()
    tone = {k: tuple(float(v) for v in t.split(",")) for k, t in re.findall(r'"((?:bar|dial|needle|gauge)[ \w]*)": (?:brushed|R\.pbr|cast)\("[^"]+", \(([^)]+)\)', src)}
    assert {"bar in", "bar stator", "bar out", "bar fuel", "dial red", "needle blue", "gauge back"} <= set(tone)
    for name in ("bar in", "bar stator", "bar out", "bar fuel"):
        assert f'"{name}": brushed(' in src, name
    for name, limit in (("bar in", 0.2), ("bar out", 0.2), ("bar fuel", 0.2), ("needle blue", 0.45), ("bar stator", 0.7)):
        assert colorsys.rgb_to_hsv(*tone[name])[1] <= limit, name
    assert max(tone["dial red"]) <= 0.25 and max(sim.GOLD) <= 0.7 and max(sim.HEATED) <= 0.5 and max(sim.WATER) <= 0.5
    assert not (G.fuel_gauge()[0][:, 2] > 26.0 + G.FUEL_H + 7.01).any(), "no icon stands on the fuel gauge"


class Cards(list):
    """Blender's Cycles preferences on a machine with these devices."""

    compute_device_type = "NONE"
    devices = property(lambda self: self)

    def __init__(self, *kinds):
        super().__init__(NS(name=f"{k} device", type=k, use=False) for k in kinds)

    def get_devices_for_type(self, kind):
        return [d for d in self if d.type in (kind, "CPU")]


def scene(*kinds):
    cards = Cards(*kinds)
    return cards, NS(addons={"cycles": NS(preferences=cards)}), NS(cycles=NS(device="CPU", denoiser="OPENIMAGEDENOISE", adaptive_threshold=0.005, adaptive_min_samples=0))


@pytest.mark.parametrize("kinds,want", [(("CPU", "CUDA", "OPTIX"), "OPTIX"), (("CPU", "CUDA"), "CUDA")])
def test_a_graphics_card_is_taken(kinds, want):
    from benchmarks.torque_converter import render_torque_film as R

    cards, prefs, sc = scene(*kinds)
    assert R.force_gpu(sc, prefs) == [f"{want} device"]
    assert sc.cycles.device == "GPU" and cards.compute_device_type == want and [d.type for d in cards if d.use] == [want]


def test_without_a_card_the_cpu_keeps_the_work():
    from benchmarks.torque_converter import render_torque_film as R

    cards, prefs, sc = scene("CPU")
    assert R.force_gpu(sc, prefs) == [] and sc.cycles.device == "CPU" and cards.compute_device_type == "NONE"


def test_the_card_is_forced_again_after_build_whatever_the_profile():
    """EP.74: build() starts from Blender's factory settings, which forget the card, and the film was traced on the CPU."""
    src = (PACKAGE / "render_torque_film.py").read_text()
    build = src[src.index("def build("):src.index("def film_light(")]
    assert build.index("read_factory_settings") < build.index("RL.upgrade(") < build.index('ctx["cards"] = force_gpu(sc)'), "last, after everything that sets the CPU"
    main = src[src.index("def main("):]
    line = '\n    ctx["cards"] = force_gpu(ctx["sc"])'
    assert main.index("ctx = build(") < main.index(line) < main.index("if a.film_light:"), "outside the light film's branch"


def test_every_record_names_its_device():
    from benchmarks.torque_converter import assemble_torque_film as film
    from benchmarks.torque_converter import render_torque_film as R

    _, prefs, sc = scene("CPU", "OPTIX")
    ctx = dict(sc=sc, cards=R.force_gpu(sc, prefs))
    assert R.device_record(ctx)["device"] == "GPU" and R.device_record(ctx)["cards"] == ["OPTIX device"]
    src = (PACKAGE / "render_torque_film.py").read_text()
    assert "**device_record(ctx)" in src[src.index("def render_one("):src.index("def still_camera_picture(")]

    def frames(*rows):
        return [dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(rows)]

    assert film.devices(frames(("GPU", ["x"]), ("GPU", ["x"])))["status"] == "PASS" and film.devices(frames(("CPU", [])))["status"] == "PASS"
    for bad in ([("CPU", ["x"])], [("GPU", ["x"]), ("CPU", [])], [(None, [])]):
        assert film.devices(frames(*bad))["status"] == "FAIL", bad


# ---------------------------------------------------------------- files, reviews, workflow


def test_assets_are_pinned_listed_and_used():
    plan, used = PLAN.read_text(), (PACKAGE / "torque_set.py").read_text() + (ROOT / "benchmarks/turbocharger/turbo_set.py").read_text()
    assert "CC0" in assets.LICENSE and f"{assets.SKY}_4k.exr" in assets.PINS
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and assets.url(name).startswith("https://dl.polyhaven.org/")
        assert sha in plan and Path(name).name in plan, name
        if name.endswith(".jpg"):
            scan, kind = re.fullmatch(r"(.+?)_(diff|nor_gl|rough)_2k", Path(name).stem).groups()
            assert f'"{scan}", "{kind}"' in used, f"{name} is fetched but never used"


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.torque_converter import assemble_torque_film as film
    from benchmarks.torque_converter import torque_overlay

    assert film.text_on_screen()["status"] == "PASS"
    im = Image.new("RGB", (270, 480), (90, 86, 80))
    for s in tl.segments():
        assert torque_overlay.frame(im, [], state(s["label"], 0.96), {}, im).size == im.size


def test_the_silent_review_writes_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.torque_converter import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    review.picture(Image.new("RGB", review.SIZE, (80, 80, 80)), tl.frame_state(0), {})


def test_review_request_plans_whole_shots():
    from benchmarks.torque_converter import review_request as rr

    assert set(rr.shots()) == {s["label"] for s in tl.segments()} and set(rr.boundary()) <= set(range(tl.frame_count()))
    jobs = rr.plan(rr.STILLS_PATH, dict(stills=[f for f, _ in tl.still_frames()], res_scale=0.5, samples=32))
    assert jobs["film"] is False and jobs["samples"] == 32 and jobs["res_scale"] == 0.5
    with pytest.raises(ValueError):
        rr.plan("examples/experiments/torqueconverter-film-request.json", {})


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.torque_converter.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == "docs/episodes/ep77-level-c.json" and not (ROOT / VERDICT_PATH).exists() or not tl.estimated()
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep77-torque-converter", head_sha="a" * 40, path=".github/workflows/ep77-torque-converter-film.yml", id=42)
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, "examples/experiments/torqueconverter-film-request.json", run, [dict(name="ep77-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
    assert delivery_request(request, *args)["film"] is True
    for bad in (dict(film=False), dict(samples=32), dict(res_scale=0.5), dict(approved_review_run=7)):
        with pytest.raises(ValueError):
            delivery_request({**request, **bad}, *args)
    with pytest.raises(ValueError):
        delivery_request(request, *args[:2], dict(run, head_branch="ep76-turbocharger"), *args[3:])
    monkeypatch.setattr(tl, "estimated", lambda: True)
    with pytest.raises(ValueError, match="recorded narration"):
        delivery_request(request, *args)


def test_workflow_and_docs():
    w = (ROOT / ".github/workflows/ep77-torque-converter-film.yml").read_text()
    assert "branches: [ep77-torque-converter]" in w and "render_torque_film.py" in w and "benchmarks/torque_converter/assemble_torque_film.py" in w and "ep77-review-stills" in w
    assert not re.search(r"tanker|baffle|ep7[2-5]", w, re.I)
    for name in REQUESTS:
        assert f"examples/experiments/{name}.json" in w
    for name in ("still-check", "andrew-narration"):
        assert "'ep77-torque-converter'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = PLAN.read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and all(f"## {h}" in plan for h in ("Decisions", "Assets", "Sound", "Review log"))
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()


def test_only_a_subjects_own_parts_are_let_through_its_view():
    """The ray casts skip a subject's own shell, rim or needle and nobody else's part, and a wheel in the section is measured at the cut."""
    whose = {"pump": "Pump", "turbine": "Turbine", "stator": "Stator"}
    for name, parts in sim.OWN.items():
        assert name in sim.GROUPS
        if name in whose:
            assert all(p.startswith(whose[name]) for p in parts), name
        elif name == "both wheels":
            assert set(parts) == {"Pump shell", "Turbine shell"}
        else:
            assert name.endswith("dial") and all(p.startswith(("Dial ", "Needle ")) for p in parts), name
    st = next(s for s in map(tl.frame_state, range(tl.frame_count())) if s["set"] == "unit")
    y = sim.group_points(st, "pump")[:, 1] / sim.K
    assert G.CUT_BLADES < y.min() and y.max() < sim.SAWN <= 20.0
