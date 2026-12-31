"""EP.82: the script's gates and numbers, one parts list per shot, the axle's seats and its lift, captions, the graphics card, the shared detail
package, the sound, and a workflow that no push can make render the film. No Blender."""

import functools
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import hook_gate, part_contact  # noqa: E402
from benchmarks.detail import gpu_guard as GG  # noqa: E402
from benchmarks.lift_axle import lift_axle_assets as assets  # noqa: E402
from benchmarks.lift_axle import lift_axle_geom as G  # noqa: E402
from benchmarks.lift_axle import lift_axle_say_show as say  # noqa: E402
from benchmarks.lift_axle import lift_axle_sim as sim  # noqa: E402
from benchmarks.lift_axle import lift_axle_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/lift_axle"
RENDERER = (PACKAGE / "render_lift_axle_film.py").read_text()
SET = (PACKAGE / "lift_axle_set.py").read_text()
FACTS = ROOT / "examples/episodes/ep82-facts/README.md"
PLAN = ROOT / "docs/episodes/ep82-plan.md"
WORKFLOW = ROOT / ".github/workflows/ep82-lift-axle-film.yml"
EXPERIMENTS = "examples/experiments/"
NOT_YET = ("lift-axle-film-request", "lift-axle-review-reel")  # requests that are for a later stage, and the owner's
LABELS = [s["label"] for s in tl.SHOTS]
BRIDGE = ("D3-bridge", "D4-spacing", "E3-span")  # the film's own truck, small, on a bridge
ROAD, STAGE = {k for k, v in tl.SET_OF.items() if v == "road"}, {k for k, v in tl.SET_OF.items() if v == "stage"}
GATES = ["first_twist", "new_info", "pace", "real_truck_first", "opening_hook", "first_second", "part_closeup", "caption_clear", "cards_clear", "scene_alignment", "manifest_check", "visible_action", "no_strobe", "loop_seam"]


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


@functools.lru_cache(maxsize=None)
def every_frame():
    segs = tl.segments()
    return [tl.frame_state(f, segs) for f in range(tl.frame_count())]


def rows_of(label):
    return [st for st in every_frame() if st["segment"] == label]


# ---------------------------------------------------------------- the script

SCRIPT = [
    "A heavy truck rolls past with a wheel hanging in the air. Why haul it?",
    "It's not being hauled. Loaded, that wheel drops down and carries its share.",
    "Up to 13,500 pounds \u2014 about four Toyota RAV4s.",
    "On U.S. interstates, one axle may carry only 20,000 pounds. The Bridge Formula then ties legal weight to axle count and spacing.",
    "So a loaded truck drops an extra axle \u2014 the weight spreads over more wheels and a longer span.",
    "Empty, why leave it down? Extra wheels drag \u2014 burning fuel and wearing out tires.",
    "Bigger tires? The limit is per axle, not the tire. Take it off? You need it loaded.",
    "So air does the lift: ride springs vent. That's the ride spring. Lift springs fill. That's the lift spring.",
    "The beam pivots up on its hanger, and the wheels rise eight and a half inches clear of the road.",
    "That's a lift axle. So why haul a wheel in the air? Because a loaded truck needs it down \u2014 and an empty truck doesn't\u2026",
]


def test_script():
    lines = say.LINES
    assert [b["narration_en"] for b in json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]] == SCRIPT, "the ten lines, word for word"
    assert sum(len(line.replace("\u2014", " ").split()) for line in SCRIPT) == sum(len(line.split()) for line in lines) == 170
    assert 55.0 <= tl.total_seconds() <= 60.0
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    assert hook_gate.length_rule(tl.total_seconds()) == [], "the ordinary limit, not the extended one"
    assert hook_gate.opening_rule(tl.segments(), tl.line_starts()[1]) == []
    assert gate("pace")["payoff_at"] >= 0.70 and gate("pace")["cuts_per_min"] >= 18 and gate("pace")["closeup_share"] >= 0.65
    for name in ("the ride spring", "the lift spring", "a lift axle"):
        assert f"That's {name}." in " ".join(lines), name


def test_the_name_is_kept_for_the_tenth_line():
    """Not said, not on a card or its small line, and not on a caption before it."""
    assert not any("lift axle" in line.lower() for line in say.LINES[:9]) and "lift axle" in say.LINES[9].lower()
    start = tl.line_starts()[9]
    for c in tl.cards():
        if "LIFT AXLE" in c["text"]:
            assert c["t0"] >= start - 0.06
        else:
            assert "LIFT AXLE" not in tl.SUBLINES.get(c["text"], "").upper()
    audio, text = burned()
    early = " ".join(c["text"] for c in audio["cues"] if c["end"] <= start).replace(r"\N", " ").lower()
    assert "lift axle" not in early and "lift axle" in " ".join(c["text"] for c in audio["cues"]).replace(r"\N", " ").lower()
    assert not any(re.search(rf"\b{w}", SCRIPT[0].lower()) for w in tl.HIDDEN), "and the first line gives no part away"


def test_the_name_gate_would_catch_an_early_name():
    lines = list(say.LINES)
    lines[3] = "This lift axle helps. " + lines[3]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]
    lines = [line.replace("That's the ride spring.", "") for line in say.LINES]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]


@pytest.mark.parametrize("at,ok", [(3.99, False), (4.0, True), (6.0, True), (6.01, False)])
def test_the_first_twist_starts_four_to_six_seconds_in(at, ok, monkeypatch):
    """The owner's rule of 2026-12-29, read off the recording."""
    r = gate("first_twist")
    assert r["status"] == "PASS" and r["measured"] and abs(r["line_2_starts"] - tl.line_starts()[1]) < 1e-9
    assert abs(r["line_2_starts"] - 4.255) < 0.002 and abs(r["loaded_at"] - 5.291) < 0.002 and abs(r["drops_at"] - 6.111) < 0.002, "the frozen take's own times"
    starts = tl.line_starts()
    monkeypatch.setattr(tl, "line_starts", lambda: [starts[0], at, *starts[2:]])
    assert (tl.first_twist()["status"] == "PASS") is ok


def test_four_to_ten_seconds_are_mostly_new(monkeypatch):
    r = gate("new_info")
    assert r["measured"] and r["share"] >= 0.60 and abs(r["share"] - 0.878) < 0.002
    monkeypatch.setattr(tl, "INFO_LINES", (3,))
    assert tl.new_info()["status"] == "FAIL"


def test_the_numbers_are_the_sources():
    text, facts = " ".join(say.LINES), FACTS.read_text()
    assert set(re.findall(r"(?<![A-Za-z])\d(?:[\d,.]*\d)?", text)) == {"13,500", "20,000"} and "eight and a half inches" in text, "a new number needs a source"
    for quote in ("Capacity: 13,500 pounds", "Lift: 8.5 +/- 1 inch", "Curb weight (lb.) 3370", "20,000 pounds", "12N + 36", "MORE THAN 15 MPH", "51,000 lb", "58,500 lb"):
        assert quote in facts, quote
    assert (sim.CAPACITY, sim.RAV4, sim.CAP, G.LIFT_IN) == (13500.0, 3370.0, 20000.0, 8.5)
    assert 4 * sim.RAV4 == 13480 and round(sim.CAPACITY / sim.RAV4) == 4, "about four"
    assert sim.bridge_formula(20, 3) == 51000 and round(sim.bridge_formula(25, 4) / 500) * 500 == 58500, "12N + 36: the FHWA's own example, and the diagram's second one"
    assert tl.SUBLINES == {"13,500 LB CAPACITY": "HENDRICKSON EXS13", "\u2248 4 RAV4s": "3,370 LB EACH", "BRIDGE FORMULA": "W = 500 [LN/(N\u22121) + 12N + 36]", "8.5 IN LIFT": "HENDRICKSON EXS13 \u00b7 \u00b11 IN"}
    assert not re.search(r"lifts? (?:up to )?13,500|\bmpg\b|percent|%|\bpsi\b|always|every truck", text), "a capacity, not a lifted weight; no figure nobody gave"
    assert "On U.S. interstates" in text and "Up to" in text and "about four" in text, "the hedges"


def test_every_sentence_has_a_source():
    facts = FACTS.read_text()
    tags = set(re.findall(r"^\* \[(\w)\]", facts, re.M))
    table = re.findall(r"^\| (\d+)([a-z]) \u00b7 ([^|]+)\| ([^|]+)\| ([^|]+)\|", facts, re.M)
    spoken = [(i, k.strip()) for i, line in enumerate(SCRIPT, 1) for k in re.findall(r"(?:[^.!?\u2026]|\.(?=\d)|(?<=U)\.|(?<=\.S)\.)+[.!?\u2026]", line)]
    assert [(int(i), text.strip()) for i, _, text, _, _ in table] == spoken, "each sentence word for word"
    rows = {f"{i}{k}": basis for i, k, _, basis, _ in table}
    questions = {"1b", "2a", "6a", "7a", "7c", "10b"}
    excerpt = set(re.findall(r"^\* \[(\w)\][^\n]*\n  \u2014 \*\*Excerpt only", facts, re.M))
    assert excerpt == {"O"}, "what was only seen in part says so"
    for k, basis in rows.items():
        named = set(re.findall(r"\[([A-Z])\]", basis))
        assert named <= tags and (named - excerpt or k in questions), f"{k} names no source that was read"
    assert "Andrew" in facts and "Christopher" in facts and "separate round" in facts, "whose voice this is"
    for part in ("Where the documents disagree", "What the film must not draw or claim", "Left out"):
        assert f"\n## {part}\n" in facts, part


# ---------------------------------------------------------------- the cut


@pytest.mark.parametrize("name", GATES)
def test_timeline_gate(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_the_cut_runs_on_the_recording():
    assert tl.measured() and not tl.estimated() and tl.frame_count() == round(tl.total_seconds() * tl.FPS) == 1371


def test_frame_zero_is_the_real_truck():
    """The owner, 2026-12-30: the first picture is the part on its truck on the road, not a model on a bench; the cutaway comes second."""
    first, second, st = tl.SHOTS[0], tl.SHOTS[1], tl.frame_state(0)
    assert first["label"] == "A1-hook" and first["subject"] == "truck" and first["close"] is False and st["set"] == "road"
    assert second["label"] == "A2-dive" and second["close"] and tl.frame_state(math.ceil(tl.segments()[1]["t0"] * tl.FPS))["set"] == "cut"
    shown = set(sim.pose(st))
    assert {"Cab paint", "Container", "Drive wheel 1L", "Lift wheel L", "Road scenery"} <= shown and not shown & ({"Garage", "Slab", "Cut frame"} | set(sim.SAWN_WHEEL) | set(sim.FRONT_WHEEL)), "nothing of the bench"
    assert st["card"] == "13,500 LB CAPACITY" and len({r["spin"] for r in rows_of("A1-hook")}) == 1 and rows_of("A1-hook")[-1]["roll"] != st["roll"], "the raised wheel stands still while the others roll"
    foot = sim.group_points(st, "wheel")[:, 2].min() / G.IN
    assert 7.5 <= foot <= 9.5, f"{foot:.2f} in between the tyre and the road"
    low, high = say.project(st["cam"], np.array([[G.OUTER_X * -1, st["travel"] + G.YL, 0.0], [G.OUTER_X * -1, st["travel"] + G.YL, foot * G.IN]]))[0]
    assert 0.03 <= (low[1] - high[1]) / 1920 <= 0.07, "daylight one can see: a few hundredths of the picture's height"


def test_cards():
    cards = tl.cards()
    assert [c["text"] for c in cards] == ["13,500 LB CAPACITY", "13,500 LB CAPACITY", "\u2248 4 RAV4s", "20,000 LB PER AXLE", "BRIDGE FORMULA", "DRAG + WEAR", "20,000 LB PER AXLE", "RIDE SPRING", "LIFT SPRING", "8.5 IN LIFT", "LIFT AXLE"]
    assert cards[0]["t0"] == 0.0 and cards[0]["t1"] >= 1.0
    assert all(b["t0"] >= a["t1"] - 1e-9 for a, b in zip(cards, cards[1:])), "never two at once"
    assert cards[-1]["t0"] >= 0.70 * tl.total_seconds() and tl.frame_state(tl.frame_count() - 1)["card"] is None


def test_the_cards_fit():
    from benchmarks.lift_axle import lift_axle_overlay as ov

    for text in {c["text"] for c in tl.cards()}:
        at = ov.card_boxes(text)
        assert at["card"][2] <= 900 and ("sub" in at) == (text in tl.SUBLINES)
        if "sub" in at:
            assert at["sub"][2] <= 900 and at["sub"][1] - at["sub"][0] / 2 >= at["card"][1] + at["card"][0] / 2, "under the card, not on it"


def test_a_card_on_the_marks_is_caught(monkeypatch):
    """Four shots once had their card, or its small line, on the cap line, the lamps or the gauge's face."""
    from benchmarks.lift_axle import lift_axle_overlay as ov

    assert set(tl.CARD_OFF) <= set(LABELS) and all(n in sim.PARTS for names in tl.CARD_OFF.values() for n in names)
    assert min(tl.cards_clear()["room_px"].values()) >= 12
    monkeypatch.setattr(ov, "CARD_Y", ov.CARD_Y + 90)
    r = tl.cards_clear()
    assert r["status"] == "FAIL" and {p.split(":")[0] for p in r["problems"]} >= {"C2-rav4", "D2-20000", "D3-bridge", "D4-spacing"}


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert [label for _, label in frames] == LABELS and frames[0][0] == 0 and frames[-1][0] == tl.frame_count() - 1
    assert all(tl.frame_state(f)["segment"] == label for f, label in frames)


def test_the_still_check_asks_for_this_cut():
    """Once the shared request is this film's, it asks for every shot of this cut in the way the plan says."""
    r = json.loads((ROOT / EXPERIMENTS / "still-check-request.json").read_text())
    if "lift_axle" not in r["renderer"]:
        pytest.skip("the shared request still belongs to another film")
    assert r["renderer"] == "benchmarks/lift_axle/render_lift_axle_film.py" and r["prepare"] == ["benchmarks.lift_axle.lift_axle_assets"]
    assert {f for f, _ in tl.still_frames()} <= set(r["frames"]) and max(r["frames"]) < tl.frame_count()
    assert {k: r[k] for k in ("board_shards", "fx", "trees", "samples", "clip_every", "scan_shards", "scan_budget")} == dict(board_shards=4, fx=True, trees=False, samples=8, clip_every=24, scan_shards=3, scan_budget=360)


def test_the_review_stills_are_this_cuts():
    path = ROOT / EXPERIMENTS / "lift-axle-review-stills.json"
    if not path.exists():
        pytest.skip("not asked for yet")
    from benchmarks.lift_axle import review_request as rr

    r = json.loads(path.read_text())
    assert (r["res_scale"], r["samples"]) == (0.5, 32) and {f for f, _ in tl.still_frames()} <= set(r["stills"]) and set(rr.stills(r)) <= set(range(tl.frame_count()))


def test_what_later_stages_ask_for_is_not_here():
    """No film request, no reel and no verdict yet: those are not this stage's to make (the silent review was asked for on take 12)."""
    assert not [n for n in NOT_YET if (ROOT / EXPERIMENTS / f"{n}.json").exists()]
    assert not (ROOT / "docs/episodes/ep82-level-c.json").exists()


def test_say_show_prediction():
    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    assert {c["line"] if isinstance(c, dict) else c[0] for c in say.CLAIMS} == set(range(1, 11)), "a claim from every line"


# ---------------------------------------------------------------- the loop and the lift


def test_the_loop_meets_itself():
    n, end = tl.frame_count(), tl.film_seconds()
    a, b, c = tl.frame_state(n - 1), tl.frame_state(0), tl.frame_state(1)
    assert (tl.DASHES, tl.BOBS) == (227, 11), "whole numbers of the lane line's dashes and of the wheels' sway over the film"
    for f in (tl.road_phase, tl.bob):
        assert abs(math.remainder(f(end) - f(0.0), 1.0)) < 1e-6
    assert abs(tl.road_speed() * end / tl.DASH - 227) < 1e-9 and abs(tl.road_phase(end - 1 / tl.FPS) + tl.road_phase(1 / tl.FPS) - 1) < 1e-6
    assert a["segment"] == "J4-loop" and b["segment"] == "A1-hook" and a["show"] == b["show"] and a["card"] is None
    for k in ("travel", "roll"):
        assert abs((b[k] - a[k]) - (c[k] - b[k])) < 1e-6, "the last frame is one step before the first"
    assert abs(a["arc"] - b["arc"]) < 0.02 and a["gap"] == b["gap"] == G.LIFT_IN and a["spin"] == b["spin"]


def test_the_beam_lifts_the_wheels_as_high_as_the_source_says():
    """42 in from the pivot to the axle (the drawing's own), so 8.5 in of lift is asin(8.5/42), and any gap is 42 sin(arc)."""
    assert abs(math.degrees(G.UP) - 11.68) < 0.01 and abs(sim.UP_DEG - math.degrees(math.asin(8.5 / 42))) < 1e-9
    for arc in (0.0, 3.0, 7.5, sim.UP_DEG):
        assert abs(sim.gap_in(arc) - 42 * math.sin(math.radians(arc))) < 1e-9 and abs(sim.arc_for(sim.gap_in(arc)) - arc) < 1e-9
    down, up = rows_of("F1-empty")[-1], rows_of("I3-clear")[-1]
    foot = [sim.group_points(st, "wheel")[:, 2].min() + (0 if st["set"] == "road" else G.SLAB[4]) for st in (down, up)]
    assert abs(foot[0]) < 1e-3 and abs((foot[1] - foot[0]) / G.IN - 8.5) < 0.06, "in the meshes too"


def test_the_axle_moves_only_while_the_truck_stands_or_creeps():
    """OM-H754: not above 15 mph. And never backward."""
    for a, b in zip(every_frame(), every_frame()[1:]):
        if a["segment"] == b["segment"]:
            mph = (b["travel"] - a["travel"]) * tl.FPS / tl.MPH
            assert -1e-9 <= mph <= 15.0, a["segment"]
            if abs(b["gap"] - a["gap"]) > 1e-6 and a["segment"] != "J4-loop":
                assert mph == 0, a["segment"]


# ---------------------------------------------------------------- one parts list per shot


def fake_scene():
    """Every object the renderer builds, each with its own switch."""
    return dict(objs={n: NS(name=n, hide_render=False) for n in sim.PARTS}, yards={n: [NS(hide_render=False) for _ in range(3)] for n in sim.SCENERY})


def test_every_shot_declares_its_parts():
    assert set(tl.MANIFEST) == set(LABELS) and len(LABELS) == len(set(LABELS)) == 32
    known = set(sim.PARTS) | set(sim.SCENERY)
    for label, parts in tl.MANIFEST.items():
        assert parts and len(parts) == len(set(parts)) and set(parts) <= known, label
        assert ("Road scenery" in parts) == (label in ROAD) and ("Garage" in parts) == (label not in ROAD), f"{label}: the place its camera stands in, and no other"


def test_a_list_fits_its_camera_and_what_happens():
    """The shot's subject and what its sentence names are on its list; the truck's shots carry the truck, the cutaway's the cutaway, the diagrams' neither."""
    truck, bench = {"Truck frame", "Container", "Cab paint"}, {"Cut frame", "Slab", "Hanger"}
    for label, parts in tl.MANIFEST.items():
        have, st = set(parts), rows_of(label)[len(rows_of(label)) // 2]
        for name in say.SUBJECTS[label]:
            assert {o for o, _ in sim.group(st, name)} & have, f"{label}: its {name} is not on its list"
        assert (truck <= have) == (label in ROAD or label in BRIDGE) and (bench <= have) == (label not in ROAD | STAGE), label
        assert not (label in ROAD | STAGE and have & {"Cut frame", "Slab", *sim.SAWN_WHEEL}) and not (label not in ROAD and label not in BRIDGE and have & truck), label
        assert bool(have & set(sim.GAP_LINE)) == (label in ("I2-rise", "I3-clear")) and ("Cargo" in have) == (label in ("J3-loaded", "E3-span")) and ("Drag" in have) == (label == "F2-drag"), label
        assert ("Spring cups" in have) == ("Drive springs" in have and label not in ROAD | set(BRIDGE)), f"{label}: a cup without its spring, or a spring without its cup"
        assert bool(have & set(sim.FRONT_WHEEL)) == (label == "A2-dive") and ("Arc arrow" in have) == (label == "I1-pivot") and ("Bar over" in have) == (label == "G3-takeoff"), label
        for st in rows_of(label):
            assert not max(st["load"], st["press"]) > 0.02 or have & {*sim.LOAD, "Cargo"} or label in ("C1-13500", "D2-20000"), f"{label}: a load that is not drawn"


def test_what_is_shown_is_the_list_and_nothing_else():
    """The renderer's own switch, on a scene that has every part of the film in it: on every third frame what is left on is the shot's list, less only
    what the list's own action has not brought yet, and nothing of the shot before stays behind (EP.81's third round had such a part)."""
    from benchmarks.lift_axle import render_lift_axle_film as R

    ctx, seen = fake_scene(), {}
    for st in [st for st in every_frame() if st["frame"] % 3 == 0 or st["frame"] in {f + d for s in tl.segments() for f in [math.ceil(s["t0"] * tl.FPS - 1e-9)] for d in (-1, 0)}]:
        R.show_only(ctx, sim.pose(st))
        shown = set(R.shown_names(ctx))
        assert shown == set(sim.pose(st)) and not shown - set(tl.MANIFEST[st["segment"]]), (st["frame"], st["segment"], sorted(shown - set(tl.MANIFEST[st["segment"]])))
        seen.setdefault(st["segment"], set()).update(shown)
    assert seen == {k: set(v) for k, v in tl.MANIFEST.items()}, "and every part that is declared does come"


def test_the_renderer_has_one_switch_and_one_list():
    """hide_render is set in one function; it is given the pose, and the pose walks the shot's list."""
    assert len(re.findall(r"\.hide_render = ", RENDERER)) == 1 and len(re.findall(r"\b_show\(o, name in names\)", RENDERER)) == 2 and len(re.findall(r"\b_show\(", RENDERER)) == 3
    body = RENDERER[RENDERER.index("def pose_only("):RENDERER.index("def _aim(")]
    assert "P = sim.pose(st)" in body and "show_only(ctx, P)" in body
    pose = (PACKAGE / "lift_axle_sim.py").read_text()
    pose = pose[pose.index("def pose("):]
    assert 'show = {}, st["show"]' in pose and "for name in show:" in pose and "MANIFEST" in (PACKAGE / "lift_axle_timeline.py").read_text()
    assert "hide_render = " not in SET.replace("visible_shadow", ""), "the set shows and hides nothing by itself"


@pytest.mark.parametrize("label,extra", [("A1-hook", "Big tyre"), ("D1-limit", "Dial"), ("J1-name", "Gap line"), ("H3-ridestamp", "Load 1")])
def test_another_shots_part_is_caught(label, extra, monkeypatch):
    """In the gate on the timeline, and in the one on what was rendered."""
    from benchmarks.lift_axle import assemble_lift_axle_film as film

    st = rows_of(label)[len(rows_of(label)) // 2]
    good = [dict(frame=st["frame"], segment=label, parts=[dict(shown=sorted(sim.pose(st)))])]
    assert film.parts_declared(good)["status"] == "PASS" and extra not in tl.MANIFEST[label]
    bad = [dict(good[0], parts=[dict(shown=[*good[0]["parts"][0]["shown"], extra])])]
    lost = [dict(good[0], parts=[dict(shown=good[0]["parts"][0]["shown"][1:])])]
    assert all(film.parts_declared(r)["status"] == "FAIL" for r in (bad, lost, [dict(good[0], parts=[{}])])) and extra in film.parts_declared(bad)["problems"][0]
    pose = sim.pose
    monkeypatch.setattr(sim, "pose", lambda s: {**pose(s), extra: np.eye(4)})
    r = tl.manifest_check([st["frame"]])
    assert r["status"] == "FAIL" and extra in r["problems"][0]


def test_an_empty_or_unknown_list_is_caught(monkeypatch):
    for wrong in ({**tl.MANIFEST, "B1-drop": ()}, {**tl.MANIFEST, "B1-drop": (*tl.MANIFEST["B1-drop"], "Glove")}, {k: v for k, v in tl.MANIFEST.items() if k != "B1-drop"}):
        monkeypatch.setattr(tl, "MANIFEST", wrong)
        assert tl.manifest_check([0])["status"] == "FAIL"


# ---------------------------------------------------------------- a wrong picture fails its gate

FAKES = {
    "B2-loaded": lambda r: r.update(gap=G.LIFT_IN, events=dict(r["events"], drop=False, down=False)), "C1-13500": lambda r: r.update(gauge=12000.0), "C2-rav4": lambda r: r.update(cars=min(r["cars"], 3.0)), "D2-20000": lambda r: r.update(bar=min(r["bar"], 0.8), events=dict(r["events"], at_cap=False)),
    "B1-drop": lambda r: r.update(load=0.0), "D1-limit": lambda r: r.update(press=0.0),
    "D4-spacing": lambda r: r.update(axles=3, events=dict(r["events"], four_axles=False)), "E3-span": lambda r: r.update(extra=0.0), "F2-drag": lambda r: r.update(travel=0.0), "G2-notire": lambda r: r.update(bar=0.7), "G3-takeoff": lambda r: r.update(bar=0.9), "H2-vent": lambda r: r.update(ride_p=1.0), "H4-fill": lambda r: r.update(lift_p=0.0),
    "I2-rise": lambda r: r.update(gap=0.0), "J3-loaded": lambda r: r.update(load=0.0), "J4-loop": lambda r: r.update(gap=0.0), "A1-hook": lambda r: r.update(spin=r["roll"]),
}


@pytest.mark.parametrize("label", FAKES)
def test_a_wrong_picture_fails(label):
    rows = [dict(r) for r in every_frame()]
    for r in rows:
        if r["segment"] == label:
            FAKES[label](r)
    r = tl.visible_action(rows)
    assert r["status"] == "FAIL" and any(p.startswith(label) for p in r["problems"]), label


# ---------------------------------------------------------------- the parts


@pytest.mark.parametrize("name", list(sim.PARTS))
def test_meshes_are_usable(name):
    V, F, slots = sim.mesh(name)
    V = np.asarray(V, float)
    assert len(V) and np.isfinite(V).all() and all(0 <= i < len(V) for f in F for i in f) and all(len(set(f)) == len(f) >= 3 for f in F)
    assert slots is None or len(slots) == len(F)


def twice(V, F, least=0.001) -> list:
    """Pairs of a mesh's flat, square-on faces that look the same way and lie in one place (over more than `least` metres both ways)."""
    V, planes, out = np.asarray(V, float), {}, []
    for f in F:
        P = V[list(f)]
        k = int(np.argmin(np.ptp(P, axis=0)))
        if len(f) == 4 and np.ptp(P[:, k]) < 1e-7:
            a, b = (i for i in range(3) if i != k)
            planes.setdefault((k, np.cross(P[1] - P[0], P[2] - P[0])[k] > 0, round(float(P[0, k]), 6)), []).append((P[:, (a, b)].min(0), P[:, (a, b)].max(0)))
    for plane, R in planes.items():
        out += [(plane, i, j) for i in range(len(R)) for j in range(i) if (np.minimum(R[i][1], R[j][1]) - np.maximum(R[i][0], R[j][0]) > least).all()]
    return out


@pytest.mark.parametrize("name", ["Bar frame", "W case", "Fuel frame", "Fuel pump", "Lift bracket"])
def test_no_two_faces_of_a_part_lie_in_one_place(name):
    """Which of two such faces is seen is the rounding's choice, and each stands in the other's light: the fuel gauge had brown squares at its corners."""
    V, F, _ = sim.mesh(name)
    assert not twice(V, F)
    assert twice(*G.merged(G.box((0, 0, 0), (1, 1, 1)), G.box((0.5, 0, 0.5), (2, 1, 2)))), "(two boxes that run into each other are caught)"


def test_the_drum_sits_on_the_hub_and_not_in_it():
    """On the sawn face the two overlapped by a wedge. It was black in most frames and iron in others, as the machine that drew them rounded."""
    drum = np.asarray(G.drums()[0])
    face, bore = drum[:, 0].max(), np.hypot(drum[:, 1], drum[:, 2]).min()
    hub = np.array(G.hub_loop())  # (radius, along the axle)
    assert 0 < hub[hub[:, 0] > bore, 1].min() - face < 5e-4, "the flange's back is flat against the drum"
    assert hub[hub[:, 1] < face, 0].max() < bore - 2e-4, "and its neck goes through the drum's bore"


def test_the_load_is_broken_pieces_in_a_heap():
    """Closed pieces with their faces outward, each partly in the heap, all inside the walls and under the arrows that press on them."""
    rng = np.random.default_rng(3)
    for corners in (9, 12, 15):
        for _ in range(20):
            P, T = G.lump(rng, corners)
            edges = [e for t in T for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))]
            assert len(edges) == len(set(edges)) and all((b, a) in set(edges) for a, b in edges), "every edge is used once each way"
            assert sum(P[a] @ np.cross(P[b], P[c]) for a, b, c in T) > 0
    V, F, slots = G.cargo()
    piece = V[sorted({i for f, k in zip(F, slots) if k for i in f})]
    assert np.abs(piece[:, 0]).max() < G.WALL_X - 0.020 and G.BODY[0] + 0.075 < piece[:, 1].min() and piece[:, 1].max() < G.BODY[1] - 0.005
    assert G.WALL_Z + 0.4 < V[:, 2].max() < G.WALL_Z + 0.8, "it stands over the walls, so that a low lens sees it"
    st = tl.frame_state(1284)
    P = sim.pose(st)
    for i in range(len(sim.CARGO_AT)):  # (each arrow ends just over the highest piece under it)
        tip = P[f"Load {i + 1}"][2, 3]
        assert 0 < tip - sim.cargo_top(i) < 0.05


def test_joints_and_seats_name_real_parts():
    parts = {p for _, _, p in sim.PARTS.values()} | set(sim.ANCHORS)
    assert {q for j in sim.JOINTS for q in (j["a"], j["b"])} <= parts and {q for pair in sim.SEATS for q in pair} <= parts
    st = rows_of("F1-empty")[-1]
    joints = [part_contact.joint(**j) for j in sim.joints(st)]
    assert any({j["a"], j["b"]} == {"lift_wheels", "slab"} for j in sim.joints(st)), "the wheels stand on the road when the axle is down"
    assert not any({j["a"], j["b"]} == {"lift_wheels", "slab"} for j in sim.joints(rows_of("B1-drop")[0])), "and hang when it is up"
    assert part_contact.judge(["beam", "bushing", "pivot", "hanger", "frame", "stand", "slab", "floor"], {("bushing", "pivot"): 0.0}, joints, sim.ANCHORS), "a beam with nothing to hold it is a problem"


def test_the_springs_have_room():
    """Pressed flat the rubber stands out farthest, and the axle's tube is cranked up beside it: at every angle and every filling it keeps clear of the tube, the
    ride spring's air line stays under the rail and over the rubber, and the hoops stay on their necks. (The first build had them crossing in every shot.)"""
    half = [(-x, z) for x, z in [(0.68, G.AXLE_Z), (0.632, G.AXLE_Z), (0.560, G.DROP_Z)]] + [(x, z) for x, z in [(0.560, G.DROP_Z), (0.632, G.AXLE_Z), (0.68, G.AXLE_Z)]]
    line = G.bend([(x, 0.0, z) for x, z in half], 0.07, 8)
    way = np.concatenate([a + (b - a) * np.linspace(0, 1, 60)[:, None] for a, b in zip(line, line[1:])])
    for arc in (0.0, 4.0, 8.0, sim.UP_DEG):
        low = np.array([(x, *G.turned_point(y, z, math.radians(arc))) for x, y, z in way])
        for fill in (0.0, 0.5, 1.0):
            V = sim._shaped("Ride bellows", (arc, fill))
            near = min(np.sqrt(((low - v) ** 2).sum(1).min()) for v in V[V[:, 0] > G.BEAM_X + 0.05][::7])
            assert near > 0.0635 + 0.004, (arc, fill, near)
            ends = V[np.abs(V[:, 0] - G.BEAM_X) < 0.5]
            assert ends[:, 2].max() < G.RIDE_PORT - 0.0128, "the air line goes in over the rubber"
    hose = np.asarray(G.DG.hose_path(G.hose_ways()["ride"], 12.0)) / 1000
    under = hose[np.abs(hose[:, 0]) < 0.4402 + 0.0085]
    assert len(under) and under[:, 2].max() + 0.0152 <= G.RAIL[0], "under the rail, its nuts and all"


def test_the_boards_stand_behind_what_they_measure():
    """The bridge's two boards on their posts, and the gauge behind the four cars: nothing goes through the deck, the truck or a car."""
    st = rows_of("D4-spacing")[-1]
    P = sim.pose(st)
    y = lambda n: (np.asarray(sim.verts(n, st)) @ P[n][:3, :3].T + P[n][:3, 3])[:, 1]  # noqa: E731
    assert min(y(n).min() for n in ("Counter post", "Counter", "W case", "W back")) > max(y(n).max() for n in ("Bridge", "Piers", "Container", "Mirrors", "Lift wheel R"))
    st = rows_of("C2-rav4")[-1]
    P = sim.pose(st)
    post = np.asarray(sim.verts("Dial post")) @ P["Dial post"][:3, :3].T + P["Dial post"][:3, 3]
    middle, foot = post[:, :2].mean(0), np.hypot(*(post[:, :2] - post[:, :2].mean(0)).T).max()
    for i in range(4):
        V = sim.group_points(st, "rav4", {f"Car {i + 1}": P[f"Car {i + 1}"]})
        assert np.hypot(*(V[:, :2] - middle).T).min() > foot + 0.05, f"car {i + 1} stands clear of the gauge's post"
    (a, b), (_, d) = G.SCALE_X, G.SCALE_Y
    assert a + sim.AT_X < middle[0] - foot and middle[1] + foot < d and dict(a="dial", b="scale_deck") in sim.joints(st), "which stands on the weighbridge itself"
    assert y("Dial").max() < 2.75, "and the gauge under the open sky, before the garage's roof begins"


@pytest.mark.parametrize("label", ["B2-loaded", "B3-share", "E1-drops", "F1-empty", "G3-takeoff"])
def test_the_loads_arrows_stand_clear_of_the_wheel(label):
    """Seen from in front, the sawn wheel hid one of them but for a stump over the tyre: they stand in a row on the near rail now, in the picture."""
    rows = [st for st in rows_of(label) if st["load"] > 0.5]
    for st in rows[:: max(1, len(rows) // 4)]:
        P, eye = sim.pose(st), np.asarray(st["cam"]["loc"])
        place = lambda n: sim.verts(n, st) @ P[n][:3, :3].T + P[n][:3, 3]  # noqa: E731
        tyre = place("Sawn tyre")
        flat, far = say.project(st["cam"], tyre)[0], np.linalg.norm(tyre - eye, axis=1)
        arrows = [n for n in sim.LOAD if n in P]
        assert len(arrows) >= 3
        for n in arrows:
            V = place(n)
            lo, hi = (px := say.project(st["cam"], V)[0]).min(0), px.max(0)
            over = np.all((flat > lo) & (flat < hi), axis=1) & (far < np.linalg.norm(V - eye, axis=1).mean())
            assert not over.any() and lo[0] > -20 and hi[0] < 1100 and lo[1] > 0, (st["frame"], n)


def across(label, names):
    """How far left and right these parts reach in a shot, in pixels of 1080."""
    out = []
    rows = rows_of(label)
    for st in {id(st): st for st in (*rows[:: max(1, len(rows) // 5)], rows[-1])}.values():
        P = sim.pose(st)
        out += [say.project(st["cam"], sim.verts(n, st) @ P[n][:3, :3].T + P[n][:3, 3])[0][:, 0] for n in names]
    return min(x.min() for x in out), max(x.max() for x in out)


@pytest.mark.parametrize("label", ["B1-drop", "B2-loaded", "B3-share", "E1-drops", "F1-empty", "G3-takeoff"])
def test_the_sawn_wheel_is_whole_in_the_picture(label):
    lo, hi = across(label, ["Sawn tyre"])
    assert lo > 0 and hi < 1080


def test_the_name_is_said_over_the_whole_assembly():
    """Hanger, beam, both springs, axle and wheels: the lift spring, named ten seconds before, had been out of this picture."""
    lo, hi = across("J1-name", [*sim.ASSEMBLY, "Sawn tyre"])
    assert lo > 0 and hi < 1080 and hi - lo > 0.70 * 1080


def test_the_lens_has_something_to_focus_on_in_every_frame():
    """C2 begins with an empty scale: the renderer found no car to focus on in frames 262 to 267 and stopped. No still had asked for one of them. The
    lens is set to where all four will stand, from the shot's first frame on, so that a new car does not pull it either."""
    from benchmarks.lift_axle import render_lift_axle_film as R

    boxes = {}
    for st in {st["frame"]: st for st in (*every_frame()[::3], *rows_of("C2-rav4"))}.values():
        name = "wheel" if st["set"] == "road" else st["subject"][0]
        lo, hi = R.focus_box({"points": {name: sim.group_points(st, name)}}, st)
        assert np.isfinite([lo, hi]).all() and (hi > lo).all(), (st["frame"], st["segment"])
        boxes.setdefault(st["segment"], []).append(np.concatenate([lo, hi]))
    first, last = rows_of("C2-rav4")[0], rows_of("C2-rav4")[-1]
    assert not len(sim.group_points(first, "rav4")) and tl.settled("C2-rav4")["frame"] == last["frame"]
    assert np.ptp(np.array(boxes["C2-rav4"]), axis=0).max() < 1e-9
    assert "lo, hi = focus_box(ctx, st)" in RENDERER.split("def hero(")[1].split("\ndef ")[0]


def test_a_car_stands_on_the_scale_from_its_first_frame():
    """The four cars came down through the air, and the review stills' own check failed frame 270 for it (`no_floating`). No still check had asked for
    such a frame. They grow where they stand now, and the renderer's check lets nothing be in the air in any frame of the film."""
    seen = {}
    for st in rows_of("C2-rav4"):
        P = sim.pose(st)
        for i in range(len(G.CAR_AT)):
            if f"Car {i + 1}" in P:
                low = sim.group_points(st, "rav4", {f"Car {i + 1}": P[f"Car {i + 1}"]})[:, 2].min()
                assert 0 < low - G.SCALE_TOP < 5e-4, (st["frame"], i, low - G.SCALE_TOP)
                seen.setdefault(i, []).append(np.linalg.norm(P[f"Car {i + 1}"][:3, 0]))
    assert sorted(seen) == [0, 1, 2, 3]
    for size in seen.values():
        assert size[0] < 0.4 and abs(size[-1] - 1) < 1e-9 and (np.diff(size) >= -1e-9).all(), "it grows, and stays"
    assert not hasattr(sim, "free") and "free=" not in RENDERER and dict(a="cars", b="scale_deck") in sim.JOINTS


def test_an_arrow_of_air_that_starts_over_is_not_smeared_over_the_picture():
    """At a hose's end an arrow starts over at the other end. The shutter reads the frames beside this one, and drew it half a metre long between them."""
    from benchmarks.lift_axle import render_lift_axle_film as R

    segs, over = tl.segments(), 0
    for st in every_frame():
        if max(st["fill"], st["vent"]) <= 0.01:
            continue
        for g in (st["frame"] - 1, st["frame"] + 1):
            plain = tl.frame_state(*(lambda a: (a[0], segs, a[1]))(tl.beside(st["frame"], g, segs)))
            for kind in ("Fill", "Vent"):
                for i in range(sim.AIR):
                    now, then, bare = (sim.air(s, kind, i) for s in (st, R.blurred(st, plain), plain))
                    if now is None or then is None:
                        continue
                    assert np.linalg.norm(now[:3, 3] - then[:3, 3]) < 0.03, (st["frame"], g, kind, i)
                    over += bare is not None and np.linalg.norm(now[:3, 3] - bare[:3, 3]) > 0.3
    assert over > 10, "(there are such frames)"
    assert "blurred(st, tl.frame_state(g, segs, shot))" in RENDERER


def test_no_hand_no_person_no_liquid():
    names = " ".join([*sim.PARTS, *(p for _, _, p in sim.PARTS.values()), *sim.GROUPS]).lower()
    assert not re.search(r"hand(?!le)|glove|finger|driver\b|person|foot\b|shoe|arm\b(?<!lift arm)|water|oil|liquid|spark|smoke|flame", names)
    code = "".join(p.read_text() for p in PACKAGE.glob("*.py"))
    assert not re.search(r"mantaflow|fluid_type|FLUID|bpy\.ops\.fluid|LIQUID", code), "no fluid simulation"


def test_only_the_marks_shine():
    """Four colours shine and nothing else: the load's amber, the air's pale blue, the dimension lines' white, and the cap line's red, the only red."""
    glows = dict(re.findall(r'"(glow [\w ]+)": \((\w+), ', SET))
    assert glows == {"glow amber": "AMBER", "glow air": "AIR", "glow line": "LINE", "glow cap line": "CAP"}
    assert len(re.findall(r"TS\.shine\(", SET)) == 1 and not re.search(r"ShaderNodeEmission|Emission (Color|Strength)", SET)
    made = made_of()
    shining = {n: m for n, m in made.items() if any(k.startswith("glow") for k in m)}
    assert {n for n, m in shining.items() if "glow cap line" in m} == {"Bar cap", "Bar over"} and {n for n, m in shining.items() if "glow air" in m} == {*sim.FILL, *sim.VENT}
    assert {n for n, m in shining.items() if "glow amber" in m} == {*sim.LOAD, *sim.PATCHES, "Dial band", "Bar fill", "W fill", "L more", "Fuel fill", *(f"Count {i}" for i in range(1, 5))}
    assert all(sim.PARTS[n][2] == "graphic" for n in shining), "a mark of the diagram, never a part"
    tones = {m: tuple(float(v) for v in t.split(",")) for m, t in re.findall(r'(\w+), AIR, LINE, CAP = \(([\d., ]+)\)', SET)}
    assert tones["AMBER"][1] > 0.15, "amber, not red"


def test_the_lamp_behind_the_cars_does_not_burn_their_roofs():
    from benchmarks.lift_axle import render_lift_axle_film  # noqa: F401  (the set needs Blender: its text is read)

    assert re.search(r'ON_THE_SCALE = tuple\(f"Car \{i \+ 1\}" for i in range\(4\)\)', SET) and "for n in (*OVER_THE_WHEELS, *ON_THE_SCALE):" in SET


def test_the_lamp_behind_a_wheel_does_not_light_the_box_over_it():
    names = set(re.findall(r'"([\w ]+)"', re.search(r"OVER_THE_WHEELS = \((.*)\)", SET).group(1)))
    assert names == {"Container", "Container irons", "Hoist", "Truck frame", "Cargo"} <= {*sim.TRUCK, "Cargo"}
    assert 'link_state = "EXCLUDE"' in SET and 'LS.spare(ctx["realism"].rim.obj, objs)' in RENDERER


def test_a_shots_own_light_is_for_a_shot_that_is_there():
    """The lamp behind the hero is turned down in five shots (its glare on the garage's floor, a tyre like chalk, a frame burned white behind H3's card)."""
    from benchmarks.lift_axle import render_lift_axle_film as R

    assert {*R.RIM, *R.EXPOSE, *R.FILL} <= set(LABELS) - ROAD and all(0 < k < 1 for k in R.RIM.values()) and all(abs(k) <= 0.5 for k in R.EXPOSE.values())
    assert {"G2-notire", "H2-vent", "H3-ridestamp"} <= set(R.RIM) and 'RIM.get(st["segment"], 1.0)' in RENDERER


def test_nothing_is_written_but_the_cards():
    from benchmarks.lift_axle import assemble_lift_axle_film as film

    assert film.text_on_screen()["status"] == "PASS", film.text_on_screen()["problems"]
    for name in ("lift_axle_set.py", "lift_axle_geom.py", "lift_axle_sim.py", "render_lift_axle_film.py"):
        assert not re.search(r"text_add|type=.FONT|curves\.new\([^)]*FONT|\.text\(|TextCurve", (PACKAGE / name).read_text()), name


@functools.lru_cache(maxsize=None)
def made_of() -> dict:
    """The set's table of materials, read in a process of its own that has a stand-in for Blender."""
    code = ("import sys, json; from unittest.mock import MagicMock as M\n"
            "for m in ('bpy', 'bpy_extras', 'bpy_extras.object_utils', 'mathutils', 'mathutils.bvhtree', 'mathutils.noise', 'bmesh'): sys.modules[m] = M()\n"
            "from benchmarks.lift_axle import lift_axle_set as LS\nprint('TABLE ' + json.dumps(LS.MADE_OF))")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout.split("TABLE ", 1)[1])


def test_every_part_has_its_materials():
    made = made_of()
    assert set(made) == set(sim.PARTS)
    keys = set(re.findall(r'"([\w ]+)": ', SET[SET.index("def suspension("):SET.index("# ---------------------------------------------------------------- which part")])) | set(re.findall(r'"(glow [\w ]+)": \(', SET))
    assert {k for m in made.values() for k in m} <= keys
    for name, mats in made.items():
        slots = sim.mesh(name)[2]
        assert name == "Slab" or name.startswith("Hose ") or len(mats) == (max(slots) + 1 if slots is not None else 1), name


# ---------------------------------------------------------------- the shared detail package


def test_the_detail_package_makes_the_metals_the_parts_and_the_garage():
    """Its materials at their real size, its fasteners, bearings and hoses, and its garage: used, not only imported."""
    assert all(f"from benchmarks.detail import {m} as {a}" in SET for m, a in (("geom", "DG"), ("look", "DL"), ("params", "DP"), ("props", "DD"))) and "U = DP.MM" in SET
    for name in ("cast_iron", "turned_steel", "plated_steel", "aged_bronze", "aged_brass", "sawn_steel", "as_sawn", "old_rubber", "braided_hose_material", "tyre_rack", "tool_chest_paint"):
        assert f"DL.{name}" in SET, name
    assert "DG.braided_hose_parts(" in SET and "DD.build(" in SET and "DD.garage_detail_materials()" in SET
    geom = (PACKAGE / "lift_axle_geom.py").read_text()
    for name in ("hex_bolt", "hex_nut", "washer", "roller_bearing", "hose_path"):
        assert f"DG.{name}(" in geom, name
    made = made_of()
    for part, what in {"Beam": "beam iron", "Hanger": "hanger iron", "Valve": "valve", "Pivot": "pivot steel", "Axle": "axle steel", "Bushing": "bronze", "Fittings": "brass", "Ride bellows": "bellows", "Lift bellows": "bellows", "Hanger bolts": "bolt steel"}.items():
        assert made[part] == [what], part
    assert all(any(k.startswith("sawn") for k in made[f"Sawn {p}"]) for p in ("tyre", "rim", "hub", "bearings", "cap", "drum", "nuts")), "a saw's own face on whatever it cut"
    assert (ROOT / "benchmarks/detail/look.py").exists() and not re.search(r"def (cast_iron|turned_steel|steady|force_gpu|require_gpu)\(", SET + RENDERER), "none of it written again"


def test_every_material_is_held_steady():
    """look.steady() on every material there is, after the realism pass has laid its wear, before the card is taken: no metal's roughness crosses the mirror's edge."""
    build = RENDERER[RENDERER.index("def build("):RENDERER.index("def film_light(")]
    line = re.search(r'ctx\["steady"\] = \{mt\.name: n for mt in bpy\.data\.materials if \(n := DL\.steady\(mt\)\)\}', build)
    assert line and build.index("RL.upgrade(") < build.index("RL.wear_all(") < build.index("LS.fades(objs)") < line.start() < build.index("GG.guard_after_reset(sc)")
    assert '"steady": ctx["steady"]' in RENDERER, "and the render's record says which it reached"


def test_steady_holds_a_rough_metal_on_its_side():
    """The package's function on a material whose roughness hangs on a texture, through a stand-in for Blender's node trees (its own tests cover the maths)."""
    look = (ROOT / "benchmarks/detail/look.py").read_text()
    assert "def steady(mt) -> int:" in look and "0.274" in look + (ROOT / "benchmarks/detail/params.py").read_text() + (ROOT / "docs/detail-assets.md").read_text()


# ---------------------------------------------------------------- the renderer and the graphics card


def test_renderer_reads_without_blender():
    from benchmarks.lift_axle import render_lift_axle_film as R

    assert len(R.sources_sha()) == 64 and len(R.JOINTS) == len(sim.JOINTS) and R.tl is tl
    hashed = {Path(f).name for f in re.findall(r'"([./\w]+)"', RENDERER[RENDERER.index("files = ["):RENDERER.index("return hashlib")])}
    drawn = "".join((PACKAGE / f"{n}.py").read_text() for n in ("render_lift_axle_film", "lift_axle_set", "lift_axle_geom", "lift_axle_sim"))
    used = set(re.findall(r"^\s*from benchmarks(?:\.\w+)? import (\w+)", drawn, re.M))
    assert {"geom", "look", "params", "props", "gpu_guard"} <= hashed and used <= hashed, used - hashed
    assert not hashed & {"lift_axle_overlay", "assemble_lift_axle_film", "lift_axle_sfx"}, "what is laid over a frame later is not in it"
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "show_only", "main"):
        assert callable(getattr(R, name))


def test_look_is_the_quality_tier():
    from benchmarks.lift_axle.render_lift_axle_film import DAYLIGHT
    from benchmarks.realism.params import quality_report

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    assert 'world="keep"' in RENDERER and "R=DAYLIGHT" in RENDERER


def test_a_frame_is_measured_once():
    after = RENDERER[RENDERER.index("def main("):].split("info, real = render_one(")[1]
    assert "pose_only(ctx, st)" in after and not re.search(r"(?<!\w)place\(", after) and after.index("pose_only(ctx, st)") < after.index("clip_check(ctx, st)") < after.index("contact_check(ctx, st)")


class Cards(list):
    """Blender's Cycles preferences on a machine with these devices."""

    compute_device_type = "NONE"
    devices = property(lambda self: self)

    def __init__(self, *kinds):
        super().__init__(NS(name=f"{k} device", type=k, use=False) for k in kinds)

    def get_devices_for_type(self, kind):
        return [d for d in self if d.type in (kind, "CPU")]


def machine(*kinds):
    cards = Cards(*kinds)
    return cards, NS(addons={"cycles": NS(preferences=cards)}), NS(cycles=NS(device="CPU", denoiser="OPENIMAGEDENOISE", adaptive_threshold=0.005, adaptive_min_samples=0))


def test_the_renderer_keeps_the_card():
    """The package's own reading of the source: taken again after the factory settings and in main(), and asked for before the first frame."""
    assert GG.check_renderer_gpu_order(RENDERER) == []
    assert GG.check_renderer_gpu_order(RENDERER.replace('ctx["cards"] = cards = GG.guard_after_reset(sc)', 'ctx["cards"] = cards = []')) != []
    assert GG.check_renderer_gpu_order(RENDERER.replace("        GG.require_gpu(cards)\n", "        pass\n")) != []
    build = RENDERER[RENDERER.index("def build("):RENDERER.index("def film_light(")]
    after = [ln.strip() for ln in build[build.index("GG.guard_after_reset(sc)"):].splitlines()[1:] if ln.strip()]
    assert len(after) == 2 and after[0].startswith("print(") and after[1] == "return ctx", "the last thing done to the scene"
    assert "**GG.device_record(ctx)" in RENDERER and '"device": GG.device_record(ctx)' in RENDERER, "every record says what it was traced on"


@pytest.mark.parametrize("kinds,want", [(("CPU", "CUDA", "OPTIX"), "OPTIX"), (("CPU", "CUDA"), "CUDA"), (("CPU",), None)])
def test_a_graphics_card_is_taken_again(kinds, want):
    cards, prefs, sc = machine(*kinds)
    found = [f"{want} device"] if want else []
    assert GG.guard_after_reset(sc, prefs) == found and sc.cycles.device == ("GPU" if want else "CPU")
    sc.cycles.device, cards.compute_device_type = "CPU", "NONE"  # (what the factory settings do)
    for d in cards:
        d.use = False
    assert GG.force_gpu(sc, prefs) == found and [d.type for d in cards if d.use] == ([want] if want else [])
    assert GG.device_record(dict(sc=sc, cards=found))["cards"] == found


class Reached(Exception):
    """main() came to the first frame."""


@pytest.mark.parametrize("light", [False, True])
@pytest.mark.parametrize("cards", [[], ["RTX device"]])
@pytest.mark.parametrize("asked", [False, True])
def test_a_rented_card_that_is_not_there_ends_the_run(asked, cards, light, monkeypatch, tmp_path):
    """--require-gpu: no card, no frame, and an exit code that a script sees. Without the option the CPU keeps the work."""
    from benchmarks.lift_axle import render_lift_axle_film as R

    def force(sc, preferences=None):
        sc.cycles.device = "GPU" if cards else "CPU"
        return list(cards)

    def first_frame(*args):
        raise Reached

    sc = NS(cycles=NS(device="CPU", samples=0), render=NS())
    monkeypatch.setattr(R, "build", lambda *a, **k: dict(sc=sc, cards=[], realism=NS(R=None)))
    monkeypatch.setattr(R.GG, "force_gpu", force)
    monkeypatch.setattr(R, "render_one", first_frame)
    monkeypatch.setattr("sys.argv", ["blender", "-b", "--", "--out", str(tmp_path / "out"), *["--require-gpu"] * asked, *["--film-light"] * light])
    with pytest.raises(SystemExit if asked and not cards else Reached) as end:
        R.main()
    if end.type is SystemExit:
        assert "--require-gpu" in str(end.value.code), "a text: Python prints it and ends with 1"
    assert not list((tmp_path / "out").iterdir()), "no frame, no record"


def test_a_film_off_the_wrong_device_fails(monkeypatch):
    from benchmarks.lift_axle import assemble_lift_axle_film as film

    frames = lambda *rows: [dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(rows)]  # noqa: E731
    assert film.devices(frames(("GPU", ["x"]), ("GPU", ["x"])), "GPU")["status"] == "PASS"
    for rows, planned in (([("CPU", [])], "GPU"), ([("GPU", ["x"]), ("CPU", [])], None), ([("GPU", [])], None), ([("CPU", ["x"])], "CPU"), ([(None, [])], None)):
        assert film.devices(frames(*rows), planned)["status"] == "FAIL", rows
    for ci, want in (("true", "CPU"), ("", "GPU")):
        monkeypatch.setenv("GITHUB_ACTIONS", ci)
        assert film.planned_device() == want


# ---------------------------------------------------------------- captions and sound


@functools.lru_cache(maxsize=None)
def burned():
    from benchmarks.lift_axle import assemble_lift_axle_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    return audio, film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text(encoding="utf8"))


def test_captions_fit_and_carry_no_dash():
    from benchmarks.identity import captions
    from benchmarks.lift_axle import lift_axle_overlay as ov

    audio, text = burned()
    r = ov.caption_check(audio, text)
    assert r["status"] == "PASS" and r["widest_px"] <= captions.MAX_LINE_PX == 900, r
    assert not any(c in " ".join(say.LINES) + text for c in "\u2014\u2013")
    rows = ov.caption_lines(text)
    assert rows and all(1 <= len(c) <= 2 for c in rows)
    assert not any(row.strip() in ("-", ",", ".") or row.startswith(("-", ",")) for c in rows for row in c), "no mark stands alone"
    whole = [" ".join(c) for c in rows]
    assert any("lift axle." in t for t in whole) and any("ride spring." in t for t in whole) and any("13,500 pounds" in t for t in whole), "a name and a number are never parted"


@pytest.mark.parametrize("spoil,problem", [(lambda t, w: t.replace(w, w + "\u2014", 1), "dash"), (lambda t, w: t.replace(w, w + " and a great many more words than one row can hold", 1), "px wide"),
                                           (lambda t, w: t.replace(w, w + r"\N\N" + w, 1), "row")])
def test_a_broken_caption_fails(spoil, problem):
    from benchmarks.lift_axle import lift_axle_overlay as ov

    audio, text = burned()
    word = next(row for c in ov.caption_lines(text) for row in c).split()[0]
    head, _, events = text.partition("[Events]")
    r = ov.caption_check(audio, head + "[Events]" + spoil(events, word))
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_the_audio_is_the_frozen_take():
    from benchmarks.lift_axle import assemble_lift_axle_film as film
    from benchmarks.lift_axle.build_audio import spoken_text

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    capture = json.loads((tl.AUDIO_DIR / "capture/capture.json").read_text())
    assert [b["text"] for b in capture["beats"]] == SCRIPT and {b["rate"] for b in capture["beats"]} == {"-8%"} and {b["voice"] for b in capture["beats"]} == {"en-US-AndrewNeural"}
    assert all(hashlib.sha256((tl.AUDIO_DIR / f"capture/beat_{i:02d}.mp3").read_bytes()).hexdigest() == b["audio_sha256"] for i, b in enumerate(capture["beats"], 1))
    assert [spoken_text(line) for line in SCRIPT] == say.LINES == [b["narration_en"] for b in audio["beats"]]
    assert hashlib.sha256((tl.AUDIO_DIR / "narration.wav").read_bytes()).hexdigest() == audio["narration_sha256"]
    assert all((tl.AUDIO_DIR / f"voice_{i:02d}.wav").exists() for i in range(1, 11))
    if shutil.which("ffmpeg"):  # (it measures where the voice begins in the recording; the repository's test run has no ffmpeg)
        assert film.voice_onset(audio)["status"] == "PASS"


def test_sound_cues_sit_on_the_picture():
    from benchmarks.lift_axle import lift_axle_sfx as sfx

    plan = PLAN.read_text()
    assert set(sfx.CUES) == set(LABELS) and all(f"| {k} | {v} |" in plan for k, v in sfx.CUES.items()), "the plan prints this table"
    segs, rows = sfx._states()
    assert [label for _, label in sfx._onsets(rows, "down")] == ["B2-loaded", "D4-spacing", "E1-drops"], "the two landings, and the small truck's axle between them"
    assert 'name in ("drop", "down") and label == "D4-spacing"' in (PACKAGE / "lift_axle_sfx.py").read_text(), "which is heard as the counter's tick alone"
    assert [label for _, label in sfx._onsets(rows, "at_cap")][0] == "D2-20000" and [label for _, label in sfx._onsets(rows, "over")] == ["G3-takeoff"]
    assert sfx.SCENE_DUCK_DB <= -8 and sfx.HIT_DUCK_DB <= -16 and tl.REVEAL == "J1-name"


def test_every_word_stands_over_the_sound(tmp_path, monkeypatch):
    """Word by word on this recording: at least 6 dB over the effects and the music. That needs no meter; the loudness does (ffmpeg's)."""
    from benchmarks.lift_axle import lift_axle_sfx as sfx

    meter = shutil.which("ffmpeg") is not None
    if not meter:
        monkeypatch.setattr(sfx, "lufs", lambda path: (-15.0, -2.5))
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["word_margins"]["under_6db_mean"] == [], r["word_margins"]
    assert r["speech_over_effects_db_min"] >= 8
    if meter:
        assert -16.5 <= r["mix_lufs"] <= -13.5 and r["mix_true_peak_dbfs"] <= -1.0
    sting = [e for e in json.loads((tmp_path / "sfx-events.json").read_text()) if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL


# ---------------------------------------------------------------- what the first review of the stills sent back


def test_the_lift_axle_has_one_tyre_a_side():
    """The bulletin's lift axles are EXS13s: single wheels, dished in, 13,500 lb. The first build gave them the drive axles' dual wheels."""
    tyre, one, two = (np.asarray(m[0]) for m in (G.TG.tyre(), G.single_wheel()["tyre"], G.whole_wheel()["tyre"]))
    assert len(one) == len(tyre) and len(two) == 2 * len(tyre)
    wide = lambda name: float(np.ptp(np.asarray(sim.mesh(name)[0])[:, 0]))  # noqa: E731
    assert wide("Drive wheel 1L") > 0.60 and np.ptp(one[:, 0]) < 0.32 and sim.PARTS["Lift wheel L"][0] is sim.PARTS["Lift wheel R"][0] is sim.single and sim.PARTS["Drive wheel 1L"][0] is sim.dual
    disc = np.asarray(G.single_wheel()["rim"][0])
    face = disc[np.hypot(disc[:, 1], disc[:, 2]) < 0.12][:, 0]
    assert face.max() < np.asarray(one)[:, 0].max() - 0.09, "dished in: its bolted face stands well inside the tyre"
    sawn = np.asarray(sim.mesh("Sawn tyre")[0])
    assert np.ptp(sawn[:, 0]) < 0.32 and np.ptp(np.asarray(sim.mesh("Tyre steel")[0])[:, 0]) < 0.32, "one tyre in the cut, one set of belts and beads"
    assert len(sim.PATCH_AT) == 10 and [p for p in sim.PATCH_AT if abs(p[1]) < 1e-9] == [(-G.OUTER_X, 0.0), (G.OUTER_X, 0.0)], "two footprints of its own, eight of the drive axles'"
    model = np.asarray(G.model_axle()["tyres"][0]) / G.MODEL_K
    assert all(np.ptp(model[model[:, 0] * s > 0][:, 0]) < 0.32 for s in (-1, 1)), "and the model of one axle is the same"


@pytest.mark.parametrize("i", range(len(LABELS)), ids=LABELS)
def test_a_shot_can_be_held_past_its_own_cuts(i):
    """The shutter asks for the frames next to a frame, past the shot's own first and last too: every number there is a real one, and the parts can be
    posed. (B1's load was a power of a negative number one frame on, and the review stills' run stopped at 125.)"""
    segs = tl.segments()
    first, last = rows_of(LABELS[i])[0]["frame"], rows_of(LABELS[i])[-1]["frame"]
    for f in (first - 1, last + 1, last + 2):
        st = tl.frame_state(f, segs, i)
        assert st["segment"] == LABELS[i]
        numbers = [v for v in st.values() if isinstance(v, (int, float, complex)) and not isinstance(v, bool)]
        assert len(numbers) > 10 and all(isinstance(v, (int, float)) and math.isfinite(v) for v in numbers), (f, st)
        assert all(np.isfinite(np.asarray(M, float)).all() for M in sim.pose(st).values())


def test_the_first_twist_is_not_a_still_picture():
    """3.83 to 5.29 s did not move at all. The load comes on from "not", and the word "Loaded" finds it half there."""
    rows = [st for st in rows_of("B1-drop") if st["t"] >= tl.word_at(2, "not")]
    load = [st["load"] for st in rows]
    assert min(np.diff(load)) >= 0 and max(load) < 0.5 and load[-1] > 0.4 and sum(np.diff(load) > 0) >= 0.9 * (len(load) - 1)
    b1, b2 = rows_of("B1-drop")[-1], rows_of("B2-loaded")[0]
    assert abs(b2["load"] - b1["load"]) < 0.02 and not b2["events"]["loaded"], "it goes on over the cut"
    assert gate("first_twist")["still_frames"] <= tl.STILL_MAX and tl.longest_still(29.0, 29.2) >= 0
    assert {"Load 1", "Load 2", "Load 3"} <= set(sim.pose(b1))


def test_the_tyre_is_in_the_picture_when_it_is_said_not_to_matter():
    """ "Not the tire" stood over a picture with four fifths of the tyre outside it. It swells beside the bar, whole, and the bar stays at its cap."""
    rows = rows_of("G2-notire")
    for st in rows:
        P = sim.pose(st)
        px, _ = say.project(st["cam"], np.concatenate([np.asarray(sim.verts(n, st)) @ P[n][:3, :3].T + P[n][:3, 3] for n in ("Big tyre", "Bar frame")]))
        assert px.min() >= 0 and px[:, 0].max() <= 1080, st["frame"]
    assert rows[-1]["big"] > 1.12 * rows[0]["big"] and {st["bar"] for st in rows} == {1.0}
    assert any(c["word"] == "tire" and "tire" in c["subjects"] for c in say.CLAIMS), "and the sentence's check looks for it"


def test_the_bridge_carries_the_films_own_truck():
    """A cut-out of blue board on toy wheels stood for it. Every part of the truck is on the bridge now, at one size, its tyres on the deck."""
    for label in BRIDGE:
        for st in (rows_of(label)[0], rows_of(label)[-1]):
            P = sim.pose(st)
            assert set(sim.TRUCK) - {"Road scenery"} <= set(P), label
            size = {round(float(np.linalg.norm(P[n][:3, 0])), 6) for n in set(sim.TRUCK) - {"Road scenery"}}
            assert size == {G.TRUCK_K}, "one size"
            foot = lambda n: float((np.asarray(sim.verts(n, st)) @ P[n][:3, :3].T + P[n][:3, 3])[:, 2].min())  # noqa: E731
            assert all(0 <= foot(n) - G.DECK_Z < 5e-4 for n in (*sim.WHEELS, "Steer wheel L", "Steer wheel R")), label
            lift = (foot("Lift wheel L") - G.DECK_Z) / G.TRUCK_K / G.IN
            assert abs(lift - st["gap"]) < 0.06 and dict(a="drive_wheels", b="bridge") in sim.joints(st)
    d3, d4, e3 = (rows_of(k) for k in BRIDGE)
    assert {r["gap"] for r in d3} == {G.LIFT_IN} and {r["axles"] for r in d3} == {3} and d4[0]["gap"] == G.LIFT_IN and d4[-1]["gap"] == 0 and d4[-1]["axles"] == 4
    assert all(abs(r[k] - d4[-1][k]) < 1e-9 for r in e3 for k in ("feet", "axles", "legal", "gap")), "and E3 begins where D4 ended: nothing on the board runs back"
    assert not any("odel truck" in n or n.startswith(("Bridge axle", "Lift arm")) for n in sim.PARTS) and "model paint" not in SET


def test_the_trucks_wear_shrinks_with_it():
    """A paint looks a fixed distance round itself for the edges it is worn at. On the bridge, at the truck's own reach, the container's 5 mm walls were
    all edge and the green box came out brown."""
    code = re.search(r"def to_size\(.*?\n\n\n", SET, re.S).group(0)
    names = {"G": G}
    exec(code, names)  # (the set itself needs Blender to be read)
    socket = NS(default_value=0.004)
    node = NS(inputs={"Distance": socket})
    for place, far in (("stage", 0.004 * G.TRUCK_K), ("road", 0.004), ("stage", 0.004 * G.TRUCK_K), ("cut", 0.004)):
        names["to_size"]([(node, 0.004)], {"set": place})
        assert socket.default_value == pytest.approx(far), place
    pose = RENDERER[RENDERER.index("def pose_only("):RENDERER.index("def _aim(")]
    assert 'LS.to_size(ctx["rays"], st)' in pose and RENDERER.index("LS.fades(objs)") < RENDERER.index('LS.rays(objs, ctx["fades"])') < RENDERER.index("def pose_only(")


@pytest.mark.parametrize("label", BRIDGE)
def test_the_span_is_taken_from_the_axles_themselves(label):
    """The dimension line hangs under the deck: its ends stand under the middles of the wheels it measures, as the lens sees them."""
    st = rows_of(label)[-1]
    P = sim.pose(st)
    near = np.array([-0.04 - G.OUTER_X, 0.0, 0.0])
    middle = lambda n: say.project(st["cam"], (P[n] @ np.array([0.04 if n.startswith("Steer") else 0.0, 0, 0, 1.0]))[:3])[0][0]  # noqa: E731
    last = "Drive wheel 2L" if label == "D3-bridge" else "Lift wheel L"
    for tick, wheel in (("L tick 1", "Steer wheel L"), ("L tick 2", last)):
        V = np.asarray(sim.verts(tick)) @ P[tick][:3, :3].T + P[tick][:3, 3]
        px = say.project(st["cam"], V)[0]
        assert abs(px[:, 0].mean() - middle(wheel)[0]) < 14 and px[:, 1].max() < 1160, (label, tick, near.shape)


def test_the_springs_are_black_rubber():
    """An empty ride spring stood there straight, in a grey skin with bright steel hoops: an oil drum. It keeps its lobes, and its bands are rubber."""
    assert "hoop steel" not in SET and made_of()["Ride hoops"] == made_of()["Lift hoops"] == ["band rubber"] and made_of()["Ride bellows"] == ["bellows"]
    tones = {k: [float(v) for v in re.search(rf'"{k}": dull\(DL\.old_rubber\(.*?tone=\(([\d., ]+)\)', SET).group(1).split(",")] for k in ("bellows", "band rubber")}
    assert max(tones["bellows"]) <= 0.016 and max(tones["band rubber"]) <= 0.010, "black, both"
    for kind, arc in (("ride", 0.0), ("lift", sim.UP_DEG)):
        V, _, rings = G.bellows(kind, math.radians(arc), 0.0)
        r = np.hypot(V[:, 0] - G.BEAM_X, V[:, 1] - (0.0 if kind == "ride" else G.NOSE_Y))
        neck = (G.RIDE if kind == "ride" else G.LIFT)["neck"]
        assert len(rings) == (2 if kind == "ride" else 1) and r.max() > 1.15 * neck, f"{kind}: folds, not a tube"


def test_the_four_cars_are_cars_at_their_own_size():
    """Four toys of a hand's length on two shelves, their windows cut in steps. They stand 1:1 on a weighbridge: a RAV4's length, width, height and wheelbase."""
    V, F, slots, N = G.suv()
    body = V[np.unique(np.array([f for f, s in zip(F, slots) if G.CAR_SLOTS[s] == "paint"]))]
    assert abs(np.ptp(V[:, 0]) - G.LONG) < 0.03 and abs(np.ptp(body[(np.abs(body[:, 0]) < 0.6) & (body[:, 2] < 0.94)][:, 1]) - G.BROAD) < 0.03 and 1.68 < V[:, 2].max() < 1.76 and abs(G.CAR_X[1] - G.CAR_X[0] - G.BASE) < 1e-9
    assert set(slots) == set(range(6)) and N.shape == V.shape and np.abs(np.linalg.norm(N, axis=1) - 1).max() < 1e-6
    st = rows_of("C2-rav4")[-1]
    P = sim.pose(st)
    for i in range(4):
        assert abs(np.linalg.norm(P[f"Car {i + 1}"][:3, 0]) - 1) < 1e-9, "1:1"
        lo, hi = (px := say.project(st["cam"], sim.group_points(st, "rav4", {f"Car {i + 1}": P[f"Car {i + 1}"]}))[0]).min(0), px.max(0)
        assert hi[0] - lo[0] >= 350 and hi[1] < 1160 and lo[0] > -15 and hi[0] < 1095, (i, lo, hi)


def test_a_cars_windows_have_smooth_edges():
    """Their edge runs along a curve: no corner of it turns by more than a step of the curve itself."""
    V, F, slots, _ = G.suv()
    glass = np.array([f for f, s in zip(F, slots) if G.CAR_SLOTS[s] == "glass"])
    side = glass[(np.abs(V[glass][:, :, 1]).min(1) > 0.5) & (np.abs(V[glass][:, :, 0] - 0.2).max(1) < 0.62)]
    key = np.unique(np.round(V[side].reshape(-1, 3), 6), axis=0, return_inverse=True)[1].reshape(-1, 3)
    P = np.unique(np.round(V[side].reshape(-1, 3), 6), axis=0)
    E = np.concatenate([key[:, [0, 1]], key[:, [1, 2]], key[:, [2, 0]]])
    one = {tuple(sorted(e)): 0 for e in E.tolist()}
    for e in E.tolist():
        one[tuple(sorted(e))] += 1
    edge = np.array([e for e, n in one.items() if n == 1])
    run = P[edge[:, 1]] - P[edge[:, 0]]
    flat = np.abs(run[:, 2]) < 0.02 * np.linalg.norm(run, axis=1)
    level = np.unique(np.round(P[edge[flat]][:, :, 2], 2))
    assert len(edge) > 40 and np.linalg.norm(run, axis=1).max() < 0.05 and len(level) < 12, "no stairs"


def test_no_cut_jumps():
    """From one shot to the next in one place the view turns by some 30 degrees, or the picture grows or shrinks by half, or it looks at another spot."""
    def view(st):
        c = st["cam"]
        d = np.subtract(c["target"], c["loc"])
        far = np.linalg.norm(d)
        return d / far, far * 36 / c["lens"], np.array(c["target"])

    for p, q in zip(LABELS, LABELS[1:]):
        a, b = rows_of(p)[-1], rows_of(q)[0]
        if a["set"] != b["set"]:
            continue
        (d0, w0, t0), (d1, w1, t1) = view(a), view(b)
        turn = math.degrees(math.acos(min(1.0, float(d0 @ d1))))
        assert turn >= 29.5 or max(w0 / w1, w1 / w0) >= 1.45 or np.linalg.norm(t0 - t1) >= 0.8 * min(w0, w1), (p, q, round(turn, 1), round(max(w0 / w1, w1 / w0), 2))


# ---------------------------------------------------------------- files, reviews, the workflow


def test_assets_are_pinned_and_listed():
    plan = PLAN.read_text()
    assert "CC0" in assets.LICENSE and any(assets.SKY in k for k in assets.PINS)
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and sha in plan and Path(name).name in plan, name
    ignored = subprocess.run(["git", "ls-files", "assets/polyhaven"], cwd=ROOT, capture_output=True, text=True).stdout
    assert not any(ln.endswith(tuple(Path(n).name for n in assets.PINS)) for ln in ignored.splitlines()), "fetched, never committed"


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.lift_axle import lift_axle_overlay as ov

    im = Image.new("RGB", (270, 480), (90, 86, 80))
    for label in LABELS:
        assert ov.frame(im, [], rows_of(label)[-1], {}, im).size == im.size


def test_the_silent_review_writes_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.lift_axle import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    review.picture(Image.new("RGB", review.SIZE, (80, 80, 80)), tl.frame_state(0), {})


def test_the_silent_review_reads_the_rendered_records():
    """The assembled frames carry the renderer's record (the shot's own numbers and a say-show row under "show"), not a timeline state:
    visible_action has to read those too (the first silent review's assembly stopped there on the pose keys it does not carry)."""
    from benchmarks.lift_axle import assemble_lift_axle_film as film

    keys = ("t", "cam", "set", "segment", "u", "card", "events", "measure", "flow", *tl.ACTS)
    frames = [dict(frame=f, segment=st["segment"], parts=[dict({k: st[k] for k in keys}, show={"said": []}, shown=(), points={})])
              for f, st in enumerate(every_frame())]
    assert film.visible_action(frames, tl.segments())["status"] == "PASS"


def test_review_request_plans_whole_shots():
    from benchmarks.lift_axle import review_request as rr

    assert set(rr.shots()) == set(LABELS) and set(rr.boundary()) <= set(range(tl.frame_count()))
    wanted = sorted({*rr.boundary(), *(f for f, _ in tl.still_frames())})
    asked = rr.plan(rr.STILLS_PATH, dict(stills=wanted, res_scale=0.5, samples=32))
    assert asked["film"] is False and asked["samples"] == 32 and asked["res_scale"] == 0.5
    jobs = asked["jobs"]  # one wave of runners, not a job for every cut; every still once, each job's in film order and named by its first
    assert len(jobs) == 20 and sorted(f for j in jobs for f in j) == wanted and all(j == sorted(j) for j in jobs) and len({j[0] for j in jobs}) == 20
    assert max(map(len, jobs)) - min(map(len, jobs)) <= 1 and rr.deal([5, 9]) == [[5], [9]]
    for path in (rr.FILM_PATH, rr.REVIEW_PATH):
        with pytest.raises(ValueError):
            rr.plan(path, {})


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.lift_axle.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == "docs/episodes/ep82-level-c.json"
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep82-lift-axle", head_sha="a" * 40, path=".github/workflows/ep82-lift-axle-film.yml", id=42)
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, EXPERIMENTS + "lift-axle-film-request.json", run, [dict(name="ep82-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
    assert delivery_request(request, *args)["film"] is True
    for bad in (dict(film=False), dict(samples=32), dict(res_scale=0.5), dict(approved_review_run=7)):
        with pytest.raises(ValueError):
            delivery_request({**request, **bad}, *args)
    for i, wrong in ((1, EXPERIMENTS + "lift-axle-silent-review.json"), (2, dict(run, head_branch="ep79-synchronizer")), (3, []), (5, dict(verdict, verdict="반려"))):
        with pytest.raises(ValueError):
            delivery_request(request, *args[:i], wrong, *args[i + 1:])
    monkeypatch.setattr(tl, "estimated", lambda: True)
    with pytest.raises(ValueError, match="recorded narration"):
        delivery_request(request, *args)


def block(text, head, stop):
    """The lines under `head` down to the next line that is indented no deeper."""
    lines = text.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln == head)
    deep = len(head) - len(head.lstrip())
    out = []
    for ln in lines[i + 1:]:
        if ln.strip() and not ln.lstrip().startswith("#") and len(ln) - len(ln.lstrip()) <= deep:
            break
        out.append(ln)
    return [ln for ln in out if stop is None or stop in ln]


def test_no_push_can_start_the_full_render():
    """Approval pushes of EP.78 and EP.79 woke 232 full-size jobs on Actions' CPUs. Here the film's request and the verdict wake nothing, the film
    needs a run started by hand with film_request ticked, and even then renders nothing while EP82_CI_CPU_FILM is 'deny'."""
    w = WORKFLOW.read_text()
    paths = [ln.strip()[2:] for ln in block(w, "    paths:", "- ")]
    assert paths == [EXPERIMENTS + f"lift-axle-{k}.json" for k in ("silent-review", "review-reel", "review-stills")], "what a push may ask for"
    assert "film-request" not in " ".join(paths) and "level-c" not in " ".join(paths)
    assert [ln.strip() for ln in block(w, "      film_request:", None)][1:] == ["type: boolean", "default: false"] and "  workflow_dispatch:" in w.splitlines()
    assert not re.search(r"^  (schedule|pull_request|workflow_run|repository_dispatch|workflow_call):", w, re.M), "no third way in"
    assert re.findall(r"^  EP82_CI_CPU_FILM: '(\w+)'$", w, re.M) == ["deny"] and w.count("EP82_CI_CPU_FILM:") == 1, "off unless somebody writes allow"
    by_hand = "github.event_name == 'workflow_dispatch' && inputs.film_request == true && needs.plan.outputs.cpu_film == 'allow'"
    frames, final = ([ln.strip() for ln in block(w, head, "    if: ")][0] for head in ("  frames:", "  final:"))
    assert frames == "if: ${{ needs.plan.outputs.film == 'false' || (" + by_hand + ") }}"
    assert by_hand in final and "needs.plan.outputs.film == 'true'" in final and "||" not in final
    jobs = re.findall(r"^  ([\w-]+):$", w[w.index("\njobs:"):], re.M)
    assert jobs == ["plan", "frames", "review-reel", "review-stills", "silent-review", "final"], "a new job needs its own look at this rule"
    assert w.count("render_lift_axle_film.py") == w[w.index("  plan:"):w.index("  frames:")].count("render_lift_axle_film.py") and w.count("blender\" -b -t 4") == 1, "one job renders"
    try:
        import yaml
    except ModuleNotFoundError:
        return
    y = yaml.safe_load(w)
    assert set(y[True]) == {"push", "workflow_dispatch"} and y[True]["push"]["paths"] == paths and y[True]["workflow_dispatch"]["inputs"]["film_request"]["default"] is False and y["env"]["EP82_CI_CPU_FILM"] == "deny"


def test_what_a_run_may_open():
    from benchmarks.lift_axle import review_request as rr

    assert [rr.kind_of("push", False, [p]) for p in (rr.REVIEW_PATH, rr.REEL_PATH, rr.STILLS_PATH)] == ["review", "reel", "stills"]
    assert rr.kind_of("workflow_dispatch", True, [rr.FILM_PATH]) == "film"
    for event, ticked, changed in (("push", False, [rr.FILM_PATH]), ("push", False, [rr.FILM_PATH, rr.STILLS_PATH]), ("push", True, [rr.STILLS_PATH]), ("push", False, []), ("push", False, [rr.REEL_PATH, rr.STILLS_PATH]),
                                   ("workflow_dispatch", False, [rr.FILM_PATH]), ("workflow_dispatch", True, [rr.STILLS_PATH]), ("workflow_dispatch", True, []), ("schedule", True, [rr.FILM_PATH])):
        with pytest.raises(ValueError):
            rr.kind_of(event, ticked, changed)
    assert [rr.cpu_film(v) for v in ("allow", "deny", "", "true", "ALLOW", "allow ")] == ["allow", "deny", "deny", "deny", "deny", "deny"]


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
@pytest.mark.parametrize("event,ticked,request_name,opens", [("push", "false", "lift-axle-review-stills", True), ("push", "false", "lift-axle-film-request", False), ("push", "true", "lift-axle-film-request", False),
                                                             ("workflow_dispatch", "false", "lift-axle-film-request", False), ("workflow_dispatch", "true", "lift-axle-film-request", False)])
def test_the_plan_step_itself(event, ticked, request_name, opens, tmp_path):
    """The workflow's own script, run on a small repository: a push for stills plans stills; the film's request stops it, by push or by hand (there with no
    verdict behind it), and "film=true" is never written."""
    w = WORKFLOW.read_text()
    script = "\n".join(ln[10:] for ln in w[w.index("python3 - <<'PY'"):w.index("\n          PY\n")].splitlines()[1:])
    for name in ("benchmarks", "shorts_studio", "assets"):
        (tmp_path / name).symlink_to(ROOT / name)
    (tmp_path / "examples/episodes").mkdir(parents=True)
    (tmp_path / "examples/experiments").mkdir()
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=tmp_path, check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731
    git("init", "-q")
    (tmp_path / "a").write_text("a")
    git("add", "a")
    git("commit", "-qm", "a")
    git("commit", "-qm", "b", "--allow-empty")
    before = git("rev-parse", "HEAD")
    stills = dict(stills=[0, 68], res_scale=0.5, samples=32)
    (tmp_path / EXPERIMENTS / f"{request_name}.json").write_text(json.dumps(stills if opens else dict(film=True, approved_review_run=1, approved_review_sha=before)))
    git("add", "examples")
    git("commit", "-qm", "request")
    env = dict(os.environ, EVENT=event, FILM_REQUEST=ticked, CPU_FILM="deny", BRANCH="ep82-lift-axle", BEFORE=before, GITHUB_REPOSITORY="o/r", GH_TOKEN="", PATH=os.environ["PATH"])
    r = subprocess.run([sys.executable, "-"], input=script, cwd=tmp_path, env=env, capture_output=True, text=True)
    said = dict(ln.split("=", 1) for ln in r.stdout.splitlines() if "=" in ln)
    assert (r.returncode == 0) is opens, r.stderr[-600:]
    assert said.get("film") != "true"
    if opens:
        assert (said["film"], said["stills"], said["review"], said["cpu_film"]) == ("false", "true", "false", "deny") and json.loads(said["matrix"])["include"][0]["script"] == "render_lift_axle_film.py"
        assert [(x["start"], x["end"], x["list"]) for x in json.loads(said["matrix"])["include"]] == [(0, 0, "0"), (68, 68, "68")] and "format('--list {0}', matrix.list)" in w


def test_workflow_and_docs():
    w = WORKFLOW.read_text()
    assert w.startswith("name: EP82 lift axle (silent review or approved film)\n") and "branches: [ep82-lift-axle]" in w and "benchmarks/lift_axle/assemble_lift_axle_film.py" in w
    assert {"ep82-review-stills", "ep82-silent-review", "ep82-review", "ep82-film-final", "ep82-review-reel"} <= set(re.findall(r"^          name: (\S+)$", w, re.M))
    assert not re.search(r"synchronizer(?!/sync_assets)|ep7[4-9]|EP7[4-9]", w) and "secrets." not in w
    for name in ("still-check", "andrew-narration"):
        assert "'ep82-lift-axle'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = PLAN.read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and all(f"## {h}" in plan for h in ("Decisions", "Assets", "Sound", "Review log")) and "**Not claimed.**" in plan
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists(), link
