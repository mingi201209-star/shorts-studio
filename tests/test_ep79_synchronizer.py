"""EP.79: the script's gates and numbers, the synchronizer's parts and seats, captions, the graphics card, the package's files. No Blender."""

import functools
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import hook_gate, part_contact  # noqa: E402
from benchmarks.synchronizer import sync_assets as assets  # noqa: E402
from benchmarks.synchronizer import sync_geom as G  # noqa: E402
from benchmarks.synchronizer import sync_say_show as say  # noqa: E402
from benchmarks.synchronizer import sync_sim as sim  # noqa: E402
from benchmarks.synchronizer import sync_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/synchronizer"
FACTS = ROOT / "examples/episodes/ep79-facts/README.md"
PLAN = ROOT / "docs/episodes/ep79-plan.md"
REQUESTS = ("synchronizer-silent-review", "synchronizer-film-request", "synchronizer-review-reel", "synchronizer-review-stills")
GATES = ["pace", "opening_hook", "first_second", "part_closeup", "caption_clear", "scene_alignment", "visible_action", "no_strobe", "loop_seam"]


def state(label, share=0.6):
    s = next(q for q in tl.segments() if q["label"] == label)
    return tl.frame_state(math.ceil((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS - 1e-9))


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


# ---------------------------------------------------------------- the script

SCRIPT = [
    "A brass ring can match a spinning gear in 0.27 seconds \u2014 before the teeth can grind.",
    "The gear you pick spins at a different speed than its shaft. Shove the teeth in \u2014 clash.",
    "So a brass ring presses onto the gear's cone. Friction drags the gear to the shaft's speed. That's the blocker ring.",
    "But it also holds the teeth back. Its roof-cut teeth block the sleeve. Push harder \u2014 the cone grips harder, and the sleeve can't pass. Speeds match \u2014 it lets go. That's the shift sleeve.",
    "Low gears need more grip. Add a steel ring between the cones. On a test rig, a double cone matched five times the spinning mass \u2014 in 0.27 seconds. That's the intermediate ring.",
    "The ring's biggest killer isn't in the gearbox: a clutch that doesn't fully release. It needs a 0.050-inch gap \u2014 or the shaft keeps dragging, and the ring grinds away.",
    "A blocker ring. An intermediate ring. 0.27 seconds. That's the synchronizer. Now you know what stops the grind.",
]


def planned():
    return [b["narration_en"] for b in json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]


def test_script():
    lines = say.LINES
    assert planned() == SCRIPT, "the seven lines, word for word"
    assert sum(len(line.replace("\u2014", " ").split()) for line in SCRIPT) == sum(len(line.split()) for line in lines) == 166
    assert 55.0 <= tl.total_seconds() <= 60.0
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    assert hook_gate.length_rule(tl.total_seconds()) == [], "the ordinary limit, not the extended one"
    assert "synchronizer" not in " ".join(lines[:6]).lower(), "the name comes last"
    assert gate("pace")["payoff_at"] >= 0.70 and gate("pace")["cuts_per_min"] >= 18 and gate("pace")["closeup_share"] >= 0.65
    for name in ("blocker ring", "shift sleeve", "intermediate ring", "synchronizer"):
        assert f"That's the {name}." in " ".join(lines), name


def test_the_name_gate_would_catch_an_early_name():
    lines = list(say.LINES)
    lines[1] = "This synchronizer slips. " + lines[1]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]
    lines = [line.replace("That's the shift sleeve.", "") for line in say.LINES]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]


def test_the_numbers_are_the_sources():
    text, facts = " ".join(say.LINES), FACTS.read_text()
    assert set(re.findall(r"\d(?:[\d,.]*\d)?", text)) == {"0.27", "0.050"}, "a new number needs a source"
    for quote in ("measured (EXP) 0.27 s", "0.9 kg\u00b7m\u00b2", "0.17 kg\u00b7m\u00b2", "0.050-inch air gap", "5.29 times", "1st and 2nd gears", "not real values"):
        assert quote in facts, quote
    assert abs(0.9 / 0.17 - 5.29) < 0.005 and "five times the spinning mass" in text and "On a test rig" in text, "the rig's own conditions"
    assert tl.SNAP_S == 0.27 and abs(G.GAP_IN / 25.4 - 0.050) < 1e-9, "the needles meet in the measured time; the clutch opens by the source's gap"
    assert G.PLATES == 5 and G.SMALL_R == G.DISC_R and abs(G.PLATES * G.PLATE_T5 / G.SMALL_T - 0.9 / 0.17) < 1e-9, "one plate beside five of its own radius, of the two tests' inertias"
    wide = [np.ptp(np.asarray(G.parts()[n][0][0], float)[:, 1]) for n in ("Rig output", "Small disc")]
    assert abs(wide[0] - wide[1]) < 1e-6 and abs(wide[0] - 2 * G.DISC_R) < 0.02, "as large round as each other, in the meshes too"
    assert not re.search(r"2\.5|faster|0\.2 |0\.69|always", text), "the two tests are not compared"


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
    assert excerpt == {"J"}, "what was only seen as a snippet says so"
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
    assert [c["text"] for c in cards] == ["0.27 SEC", "BLOCKER RING", "SHIFT SLEEVE", "0.27 SEC", "INTERMEDIATE RING", "0.050 IN", "SYNCHRONIZER"]
    assert cards[0]["t0"] == 0.0 and cards[0]["t1"] >= tl.word_end(1, "grind") and tl.frame_state(0)["card"] == "0.27 SEC"
    assert all(b["t0"] >= a["t1"] - 1e-9 for a, b in zip(cards, cards[1:])), "never two at once"
    assert 0.8 <= cards[3]["t1"] - cards[3]["t0"] <= 1.4, "the number comes back as a flash"
    assert cards[-1]["t0"] >= 0.70 * tl.total_seconds()
    assert tl.frame_state(tl.frame_count() - 1)["card"] is None and tl.film_seconds() - cards[-1]["t1"] > 0.3, "the name is gone before the last frame"


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert {label for _, label in frames} == {s["label"] for s in tl.segments()}
    assert frames[0][0] == 0 and frames[-1][0] == tl.frame_count() - 1
    assert all(tl.frame_state(f)["segment"] == label for f, label in frames)


def still_to_be_asked_for() -> bool:
    """The review log says that the requests on disk are the last round's and that this picture's are still to come. (Once that line is gone,
    every request has to be this picture's.)"""
    return "of this picture are still to be asked for" in PLAN.read_text()


def second_look() -> set:
    """The shots a review sent back, as the plan's own line names them: only they are asked for again, whole, with the cuts round them."""
    return set(re.findall(r"`([A-G]\d-\w+)`", next((line for line in PLAN.read_text().splitlines() if line.startswith("- **A second look at")), "")))


def test_the_still_check_asks_for_this_cut():
    request = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    if request["renderer"].endswith("render_sync_film.py") and not still_to_be_asked_for():
        assert set(request["frames"]) == {f for f, _ in tl.still_frames()} | {0, 1}
        assert request["prepare"] == ["benchmarks.synchronizer.sync_assets"] and request["fx"] is True
        assert not request.get("stills_only", False)


def test_the_review_stills_are_this_cuts():
    from benchmarks.synchronizer import review_request as rr

    path = ROOT / rr.STILLS_PATH
    if path.exists() and not still_to_be_asked_for():
        request = json.loads(path.read_text())
        frames, spans = rr.stills(request), rr.shots()
        assert set(frames) <= set(range(tl.frame_count())) and request["samples"] == 32 and request["res_scale"] == 0.5
        if {tl.frame_state(f)["segment"] for f in frames} == set(spans):  # (the whole film)
            assert set(range(24)) <= set(frames) and set(range(tl.frame_count() - 9, tl.frame_count())) <= set(frames), "the opening and the loop can be measured"
        else:
            inside = {k for k, (a, b) in spans.items() if any(a + 2 <= f <= b - 2 for f in frames)}
            assert inside == second_look(), "just the shots the last review sent back"
            for a, b in (spans[k] for k in inside):
                assert {a - 2, a - 1, a, a + 1, b - 1, b, b + 1, b + 2} <= set(frames), "both its cuts, two frames to either side"
                mine = [f for f in frames if a <= f <= b]
                assert max(y - x for x, y in zip(mine, mine[1:])) <= 3, "and nothing in it can hide between two stills"


def test_say_show_prediction():
    from benchmarks.say_show import say_show

    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in say.rows()]
    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= 9, "events that never happen are caught"


def test_the_loop_meets_itself():
    n = tl.frame_count()
    teeth = n * tl.gear_step() / G.PITCH
    assert abs(teeth - round(teeth)) < 1e-9 and round(teeth) % 2 == 0, "whole teeth over the film, half as many for the shaft"
    first, last = tl.frame_state(0), tl.frame_state(n - 1)
    assert np.allclose(first["cam"]["loc"], last["cam"]["loc"], atol=1e-6) and abs(first["cam"]["lens"] / last["cam"]["lens"] - 1) < 1e-3 and first["cam"]["roll"] == last["cam"]["roll"] == 8.0
    assert abs(first["spin"] - last["spin"] - tl.gear_step()) < 1e-6 and abs(first["spin_s"] - last["spin_s"] - tl.gear_step() / 2) < 1e-6, "frame 0 is the next step of the last frame"
    assert all(first[k] == last[k] for k in tl.ACTS if k != "spin_s") and first["props"] == last["props"], "the needles stand where they stood"
    reveal, hook = (next(s for s in tl.SHOTS if s["label"] == k) for k in (tl.REVEAL, "A1-hook"))
    assert reveal["cam"] == hook["cam"]


def test_events_happen_on_their_words():
    for line, word, label, name in ((3, "presses", "C1-press", "on_cone"), (4, "push", "D3-push", "pressed"), (4, "speeds", "D5-letsgo", "synced"), (4, "go", "D5-letsgo", "unblocked"), (5, "grip", "E1-notenough", "hot"), (5, "steel", "E2-addring", "steel_in"),
                                    (5, "0.27", "E4-027", "stopped"), (6, "fully", "F2-release", "lifting"), (6, "needs", "F3-gap", "released"), (6, "0.050-inch", "F3-gap", "feeler_in"), (6, "grinds", "F5-grind", "grinding"), (7, "0.27", tl.REVEAL, "synced")):
        flips = [b["t"] for a, b in zip(every_frame(), every_frame()[1:]) if a["segment"] == b["segment"] == label and b["events"][name] and not a["events"][name]]
        assert len(flips) == 1 and tl.word_at(line, word) - 0.10 <= flips[0] <= tl.word_end(line, word) + 0.25, (label, flips)


# ---------------------------------------------------------------- the picture says what the words say: each gate measures it, and a wrong picture fails


def shot_rows(label):
    return [st for st in (tl.frame_state(f) for f in range(tl.frame_count())) if st["segment"] == label]


@functools.lru_cache(maxsize=None)
def every_frame():
    return tuple(tl.frame_state(f) for f in range(tl.frame_count()))


FAKES = {
    "a gear as slow as its shaft from the start": ("A1-hook", lambda r, u: dict(spin=r["spin_s"])),
    "a sleeve that is already through": ("A1-hook", lambda r, u: dict(travel=sim.FULL)),
    "the rig's 0.27 s on a single cone": ("A1-hook", lambda r, u: dict(ring="single")),
    "the same on a single cone, a shot later": ("A2-snap", lambda r, u: dict(ring="single")),
    "needles that never meet": ("A2-snap", lambda r, u: dict(left=tl.FAST)),
    "a gear that is never dragged down": ("C2-friction", lambda r, u: dict(spin=2 * r["spin_s"])),
    "a clash with a ring in the way": ("B1-gearbox", lambda r, u: dict(ring="single")),
    "a sleeve that slips in without a ring": ("B3-clash", lambda r, u: dict(travel=sim.FULL * u)),
    "a ring that never gets there": ("C1-press", lambda r, u: dict(apart=max(r["apart"], 5.0))),
    "a sleeve that goes through the ring's teeth": ("D2-roof", lambda r, u: dict(travel=r["travel"] + 4.0 * u)),
    "a push that gets the sleeve further": ("D3-push", lambda r, u: dict(travel=r["travel"] + 2.0 * u)),
    "a push that only warms the cone": ("D3-push", lambda r, u: dict(press=0.0)),
    "a ram that stops half way": ("D3-push", lambda r, u: dict(press=0.6 * r["press"])),
    "a block with the needles together": ("D4-nopass", lambda r, u: dict(left=r["right"])),
    "a sleeve that goes before the ring has turned back": ("D5-letsgo", lambda r, u: dict(index=G.INDEX)),
    "a ring that lets go before the speeds match": ("D5-letsgo", lambda r, u: dict(left=tl.FAST if u < 0.95 else r["left"])),
    "a sleeve that stops short": ("D6-sleeve", lambda r, u: dict(travel=min(r["travel"], 15.0))),
    "one cone that is enough": ("E1-notenough", lambda r, u: dict(left=r["right"] if u > 0.8 else r["left"])),
    "a needle that hardly moves": ("E1-notenough", lambda r, u: dict(left=tl.FAST - 0.03 * u)),
    "a low gear that does not say so": ("E1-notenough", lambda r, u: dict(engraved=False)),
    "a brass ring that closes first": ("E2-addring", lambda r, u: dict(apart=0.0 if u > 0.05 else r["apart"])),
    "five plates with nothing beside them": ("E4-mass", lambda r, u: dict(hide=("small_disc", "small_stand"))),
    "0.6 seconds": ("E4-027", lambda r, u: dict(sweep=G.TIMER_STOP * min(1.0, u * 2.21 / 0.6))),
    "a clutch that slips": ("F1-clutch", lambda r, u: dict(spin_s=0.9 * r["spin"])),
    "a clutch that is open before it is spoken of": ("F1-clutch", lambda r, u: dict(open=0.3 * u)),
    "a clutch that hardly moves": ("F2-release", lambda r, u: dict(open=0.3 * r["open"])),
    "a clutch that does release": ("F2-release", lambda r, u: dict(open=r["open"] / tl.PART_WAY)),
    "a disc that stops while the plate still drags it": ("F2-release", lambda r, u: dict(spin_s=r["spin_s"] * (1 - 0.5 * u))),
    "a disc that spins on": ("F3-gap", lambda r, u: dict(spin_s=r["spin"])),
    "a blade that stays outside": ("F3-gap", lambda r, u: dict(blade=tl.BLADE[0])),
    "a blade pushed into a turning clutch": ("F3-gap", lambda r, u: dict(blade=tl.BLADE[1])),
    "a disc that stands": ("F4-drag", lambda r, u: dict(spin_s=0.0)),
    "a ring that does not wear": ("F5-grind", lambda r, u: dict(wear=0.0)),
    "a ring that sheds nothing": ("F5-grind", lambda r, u: dict(thrown=())),
    "a ring that hardly moves": ("F5-grind", lambda r, u: dict(index=G.INDEX - 0.3 * (G.INDEX - r["index"]))),
    "a number over needles that stay apart": (tl.REVEAL, lambda r, u: dict(left=tl.FAST)),
    "an answer on a single cone": (tl.REVEAL, lambda r, u: dict(ring="single")),
    "a last picture that is not the first": (tl.LOOP, lambda r, u: dict(heat=0.2)),
    "needles that never part again": (tl.LOOP, lambda r, u: dict(left=r["right"])),
}


@pytest.mark.parametrize("name", FAKES)
def test_a_wrong_picture_fails_its_gate(name):
    label, fake = FAKES[name]
    rows = [dict(r) for r in every_frame()]
    mine = [r for r in rows if r["segment"] == label]
    for r in mine:
        r.update(fake(r, r["u"]))
        r["events"] = tl.events(r, 0.0 if r["segment"] != "B3-clash" else tl.CLASH_AT * 2 * r["u"])
    assert any(p.startswith(label) for p in tl.visible_action(rows)["problems"]), name


def test_teeth_never_run_into_each_other():
    """Sleeve on ring and sleeve on gear, frame by frame, off the numbers the picture is drawn from."""
    for r in every_frame():
        if r["set"] in ("unit", "rig"):
            assert tl.tooth_gap(r) > -1e-6, (r["frame"], r["segment"])
            if r["travel"] > G.DOG_TIP - G.SLEEVE_X - 0.2 and r["ring"] != "none":  # (between the gear's teeth)
                assert abs(float(G.tooth(r["spin"] - r["spin_s"]))) < 0.05, r["segment"]
    assert sim.blocked_at(0.0) is None and 0 < sim.BLOCKED < G.DOG_TIP - G.SLEEVE_X < sim.FULL, "indexed it blocks short of the gear's teeth; turned back it lets through"


def test_no_hand_no_liquid_no_spark():
    """No person, no pedal, no simulation, no glow, no spark; the oil is a still film in a material."""
    src = "".join(p.read_text() for p in PACKAGE.glob("sync_*.py")) + (PACKAGE / "render_sync_film.py").read_text()
    names = " ".join([*G.parts(), *(p for _, _, p, _ in G.parts().values())]).lower()
    assert not re.search(r"hand|glove|finger|person|foot pedal|shoe|spark|arrow", names.replace("timer hand", ""))
    assert not re.search(r"mantaflow|fluid_type|bpy\.ops\.fluid|particle_system|ShaderNodeEmission", src)
    from benchmarks.synchronizer.render_sync_film import device_record  # noqa: F401  (the module reads without Blender)


def test_heat_is_a_temper_colour():
    src = (PACKAGE / "sync_set.py").read_text()
    straw, bronze, violet = (tuple(float(v) for v in t.split(",")) for t in re.search(r"STRAW, BRONZE, VIOLET = \(([^)]+)\), \(([^)]+)\), \(([^)]+)\)", src).groups())
    assert sum(straw) > sum(bronze) > sum(violet) and all(a > b > c for a, b, c in (straw, bronze)), "straw first, then darker bronze"
    assert violet[2] > violet[0] > violet[1], "and violet where it is hottest: nothing hot has the ring's own colour"
    assert float(re.search(r'"sawn gear": temper\(.*?, 0\.36\), ([\d.]+)\)', src).group(1)) <= 1.5, "a skin on the sawn cone, not a stain through the wheel"
    grey = [tuple(float(v) for v in t.split(",")) for t in re.findall(r'(?:machined\("S(?:leeve steel|awn sleeve teeth)", |sleeve=)\(([^)]+)\)', src)]
    assert len(grey) == 3 and all(max(t) / min(t) < 1.25 for t in grey), "the sleeve is grey steel, not blue"
    assert '"Emission' not in src.split("def emitters")[0]


def test_every_object_whose_material_reads_its_colour_is_told_its_state():
    """The two rings of the double cone were left out of the list: at Blender's own white they were drawn worn out, like wood (review 1)."""
    from benchmarks.synchronizer import render_sync_film as R

    src = (PACKAGE / "sync_set.py").read_text()
    table = src[src.index("def materials()"):src.index("def painted(")]
    made = dict(re.findall(r'"([a-z ]+)": ((?:(?!"[a-z ]+": ).)+)', table, re.S))
    readers = {name for name, how in made.items() if re.search(r"\bbrass\(|\btemper\(|window=True", how)}
    assert readers == {"brass", "sawn brass", "cone", "sawn gear", "sleeve"} and src.count("info_colour(mt)") == 2 and src.count('"ShaderNodeObjectInfo"') == 1, "nothing else reads it"
    assert {n for n, (_, _, _, mats) in G.parts().items() if set(mats) & readers} <= set(R.STATED) <= set(G.parts())
    assert {"Wide ring", "Wide ring cut", "Mid ring"} <= set(R.STATED)


def test_wear_stays_on_the_roofs_of_the_rings_teeth():
    """Not over the whole ring, never more than a third of the way to bare metal, and none at all at wear 0."""
    src = (PACKAGE / "sync_set.py").read_text()
    body = src[src.index("def brass("):src.index("def oiled(")]
    assert float(re.search(r"^WORN = ([\d.]+)", src, re.M).group(1)) <= 0.35
    assert re.search(r"wear = TS\.mul\(mt, WW\._sep\(mt, TS\.info_colour\(mt\)\)\[1\], roof, hair, WORN\)", body), "a product: at wear 0 there is none"
    assert "G.RING_TIP" in body and "G.ROOT" in body


def test_the_garage_has_no_car():
    """N1: what stands behind the set is built here; the car file the workflows pass is not opened."""
    src = (PACKAGE / "sync_set.py").read_text()
    assert "parked_car" not in src and "libraries.load" not in src and "SystemExit" not in (PACKAGE / "render_sync_film.py").read_text().split("def film_light(")[0]


def test_the_gear_stands_on_the_right_everywhere():
    for label in ("A1-hook", "B1-gearbox", "C1-press", "D1-holdback", "E2-addring", tl.REVEAL):
        st = state(label)
        gear, sleeve = (say.project(st["cam"], sim.group_points(st, n))[0][:, 0].mean() for n in ("gear", "shift sleeve"))
        assert gear > sleeve, label


def test_steps_between_teeth():
    assert G.TEETH == 29 and sim.GEAR_STEP <= sim.STEP_SHARE * G.PITCH and tl.gear_step() <= sim.STEP_SHARE * G.PITCH
    shares = gate("no_strobe")["share"]
    assert max(shares.values()) <= 0.4


def test_cuts_on_one_part_change_the_angle():
    segs = tl.segments()
    for a, b in zip(segs, segs[1:]):
        if b["label"] in tl.ONE_MOVE or not (a["shot"]["part"] and b["shot"]["part"]) or a["shot"]["part"]["name"] != b["shot"]["part"]["name"]:
            continue
        ends = [tl.frame_state(math.ceil(a["t1"] * tl.FPS - 1e-9) - 1)["cam"], tl.frame_state(math.ceil(b["t0"] * tl.FPS - 1e-9))["cam"]]
        d = [np.subtract(c["loc"], c["target"]) for c in ends]
        turn = math.degrees(math.acos(np.clip(d[0] @ d[1] / np.linalg.norm(d[0]) / np.linalg.norm(d[1]), -1, 1)))
        assert turn >= 15, f"{a['label']} to {b['label']}: {turn:.1f} degrees"


def test_the_two_discs_are_seen_from_another_side_than_the_rig():
    """E3 to E4 kept its angle to within 7 degrees and read as a jump (review 1)."""
    a, b = (next(s for s in tl.SHOTS if s["label"] == k)["cam"] for k in ("E3-rig", "E4-mass"))
    d = [np.subtract(c["loc"], c["target"]) for c in (a, b)]
    assert math.degrees(math.acos(d[0] @ d[1] / np.linalg.norm(d[0]) / np.linalg.norm(d[1]))) >= 25


def test_the_silent_gaps_have_the_low_caption_band():
    from benchmarks.synchronizer import assemble_sync_film as film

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
    a, b = G.box((0, -5, 0), (10, 5, 10)), G.box((5, -5, 5), (15, 5, 15))
    assert shared_faces(G.join(a, b)), "two boxes flush side by side are caught"
    for name in ("Fork", "Fork rail", "Small disc", "Actuator", "Unit stand", "Clutch stand", "Clutch cover", "Bearing", "Feeler", "Rig frame", "Small stand", "Ring stand"):
        assert shared_faces(G.parts()[name][0]) == [], name


def test_sawn_faces_close_round_bodies():
    """A sawn body's faces are plates a fraction of a millimetre deep just behind the two cuts; they slide with it and never turn. (The sill of
    the sleeve's window lies lower: test_the_open_window_ends_in_solid_steel.)"""
    for name in (n for n in G.parts() if n.endswith(" cut") and n != "Sill cut"):
        V = np.asarray(G.parts()[name][0][0])
        up, flat = V[:, 2] > 0.5, V[:, 2] < 0
        assert up.any() and flat.any() and 0 < V[up, 1].min() and V[up, 1].max() < 0.31 and -0.31 < V[flat, 2].min(), name
        assert name not in sim.CLIPPED
    a, b = (sim.pose(tl.frame_state(f)) for f in (0, 5))
    assert np.allclose(a["Gear cut"], b["Gear cut"]) and not np.allclose(a["Gear"], b["Gear"])


def test_the_saw_takes_one_quarter():
    k = sim.K
    P = np.array([(0, -1, G.AXIS + 1), (0, 1, G.AXIS + 1), (0, -1, G.AXIS - 1), (0, -50, G.AXIS - 5), (0, -43, G.AXIS - 5)]) * k
    assert sim.left_out(P, "Sleeve").tolist() == [True, False, False, False, False]
    assert sim.left_out(P, "Sleeve", True).tolist() == [True, False, False, True, False], "the window takes the sleeve's wall and leaves its teeth"
    assert sim.left_out(P, "Ring", True).tolist() == [True, False, False, False, False]


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    real = {p for _, _, p, _ in G.parts().values()}
    every = sim.JOINTS + sim.SHOW_JOINTS
    assert {q for j in every for q in (j["a"], j["b"])} <= real and {q for p in sim.SEATS for q in p} <= real
    assert real - {q for j in every for q in (j["a"], j["b"])} == set(), "every part has its seat"
    joints = [part_contact.joint(**j) for j in every]
    assert all(j["clearance"] == 0.0 for j in joints), "nothing on the bench is declared free by itself"
    near = {("bench", "stand"): 0.0, ("shaft", "stand"): 0.0}
    ask = [part_contact.joint(**j) for j in sim.joints(state("A1-hook"))]
    assert part_contact.judge(["bench", "stand", "shaft"], near, ask, sim.ANCHORS) == []
    assert part_contact.judge(["bench", "stand", "shaft"], {**near, ("shaft", "stand"): 0.00075}, ask, sim.ANCHORS), "three quarters of a millimetre off its block"


def test_only_a_ring_on_its_way_and_a_chip_in_the_air_leave_their_seats():
    """A steel ring that is still sliding on stands off the cone by what is left of its way; a chip that has broken off falls. Nothing else, ever."""
    for st in every_frame()[::3]:
        off = {(j["a"], j["b"]): j["clearance"] for j in sim.joints(st) if j.get("clearance")}
        if st["steel"] > 0:
            assert list(off) == [("intermediate_ring", "gear")] and off["intermediate_ring", "gear"] <= (st["steel"] * G.CONE + G.LIFT) * sim.K, st["segment"]
        else:
            assert off == {}, st["segment"]
        flying = any(age > 0 for _, age, _ in st["thrown"])
        assert sim.free(st) == (("flakes",) if flying else ()) and (not flying or st["segment"] == "F5-grind")
        seats = {frozenset((j["a"], j["b"])) for j in sim.joints(st)}
        assert st["set"] == "show" or (frozenset(("flakes", "blocker_ring")) in seats) == (not flying)


def test_the_chips_come_off_the_ring_and_fall_clear_of_it():
    """Each curls out of a tooth and goes round with the ring; once off it flies outward and down, between the sleeve's end and the gear's web."""
    rows, base = shot_rows("F5-grind"), np.asarray(G.STATIONS["unit"], float)
    low, high = G.CHIP_X
    for k, name in enumerate(sim.CHIPS):
        path = [(st["thrown"][k][1], sim.pose(st)[name][:3, 3] / sim.K - base) for st in rows if name in sim.shown(st)]
        assert path and all(low < at[0] - G.chip_radius(k) and at[0] + G.chip_radius(k) < high for _, at in path), name
        held = [math.hypot(at[1], at[2]) for age, at in path if age <= 0]
        assert all(G.TIP < r < G.TIP + 2.2 for r in held), f"{name} grows on the ring's rim"
        flown = [(age, at) for age, at in path if age > 0]
        assert all(math.hypot(*b[1][1:]) >= math.hypot(*a[1][1:]) - 0.6 for a, b in zip(flown, flown[1:])), f"{name} never comes back to the ring"
        assert all(at[1] < -38 for _, at in path), f"{name} stays on the lens's side"
    last = [sum(age > 0 for _, age, _ in st["thrown"]) for st in rows]
    fallen = sum(sim.pose(rows[-1])[n][2, 3] / sim.K - base[2] < -30 for n in sim.CHIPS)
    assert last == sorted(last) and last[0] == 0 and last[-1] == G.CHIPS and fallen >= 3
    assert min(np.ptp(say.project(rows[-8]["cam"], G.verts(n) @ sim.pose(rows[-8])[n][:3, :3].T + sim.pose(rows[-8])[n][:3, 3])[0], axis=0).max() for n in sim.CHIPS) > 60, "big enough to be seen"


def test_a_worn_ring_is_blunt():
    """The ridge of each roof is ground to a flat; its flanks, where the sleeve's roofs lie, stay where they were."""
    new, old = (np.asarray(G.blocker_ring(False, w)[0], float) for w in (0.0, 1.0))
    assert new.shape == old.shape and 0.99 * G.BLUNT < (old - new)[:, 0].max() <= G.BLUNT + 1e-9 and np.abs((old - new)[:, 1:]).max() < 1e-9
    a = np.degrees(np.arctan2(new[:, 1], new[:, 2]))
    moved = (old - new)[:, 0] > 1e-6
    flat = math.degrees(G.BLUNT / G.ROOF / G.TIP)
    assert np.abs(G.tooth(a[moved], G.PITCH / 2)).max() <= flat + 0.01 < 1.5, "only the ridge"


def test_the_fork_bends_and_stays_bolted():
    """Its shoe stays in the sleeve's groove and its foot goes with the rail's clamp."""
    straight, bent = (np.asarray(G.fork(b)[0], float) for b in (0.0, G.PUSH))
    away = math.hypot(G.RAIL_Y, G.RAIL_Z)
    out = (bent[:, 1] * G.RAIL_Y + bent[:, 2] * G.RAIL_Z) / away
    shift = (bent - straight)[:, 0]
    foot = out > G.ARM[1] - 1.0
    assert foot.any() and np.allclose(shift[foot], G.PUSH, atol=0.05) and shift.min() >= -1e-9
    assert np.allclose(shift[np.hypot(bent[:, 1], bent[:, 2]) < G.S_OUT + 1.0], 0.0), "nothing in the groove moves"


def test_the_sleeves_sawn_steel_is_not_blue():
    """Under a blue sky a tone that leans to blue comes out slate (review 1: "fluorescent blue"; the first stills after it: still a quarter bluer than the gear)."""
    source = (ROOT / "benchmarks/synchronizer/sync_set.py").read_text()
    tones = [re.search(r"SAW = dict\(.*?sleeve=\(([^)]*)\)", source), *(re.search(rf'machined\("{n}", \(([^)]*)\)', source) for n in ("Sawn sleeve teeth", "Sawn sill"))]
    for m in tones:
        red, green, blue = (float(v) for v in m[1].split(","))
        assert red >= green >= blue > 0.9 * red


def test_the_open_window_ends_in_solid_steel():
    """Where the sleeve's wall is left out in front, a thin plate closes the wall below: without it one looked into a hollow shell, half black, half sky."""
    V = G.verts("Sill cut") / sim.K
    r = np.hypot(V[:, 1], V[:, 2])
    assert -G.WINDOW_LOW - 0.31 < V[:, 2].min() and V[:, 2].max() < -G.WINDOW_LOW and V[:, 1].max() < 0
    assert G.S_ROOT - 0.01 < r.min() and r.max() < G.S_OUT + 0.3, "inside the wall it closes"
    for label in (s["label"] for s in tl.segments()):
        shown = sim.shown(shot_rows(label)[-1])
        assert ("Sill cut" in shown) == ("Sleeve teeth" in shown), label


def test_the_discs_springs_are_coils_in_windows():
    """They were solid barrels, and one's end stood under F3's gap like a white ball."""
    def closed(mesh):
        edges = {}
        for f in mesh[1]:
            for a, b in zip(f, (*f[1:], f[0])):
                edges[frozenset((a, b))] = edges.get(frozenset((a, b)), 0) + 1
        return set(edges.values()) == {2}

    coil = np.asarray(G.damper_spring()[0])
    x, z = coil[:, 0] - G.DISC_T / 2, coil[:, 2] - 27.0
    lo, hi, half = G.DAMPERS
    assert np.hypot(x, z).min() > 1.0 and np.hypot(x, z).max() < 2.6, "wire round a hollow"
    assert lo < 27.0 + z.min() and 27.0 + z.max() < hi and np.abs(coil[:, 1]).max() < 27.0 * math.sin(math.radians(half))
    assert closed(G.damper_spring()) and closed(G.windowed(17.0, lo, hi, 55.2, 2.0, 3.0, 6, half, G.DAMPER_AT))
    for st in shot_rows("F3-gap")[-20:]:
        M = sim.pose(st)["Friction disc"]
        at = math.degrees(math.atan2(M[2, 1], M[1, 1]))
        behind = min((G.DAMPER_AT + 60.0 * k - at) % 360.0 for k in range(6))
        assert 20.0 < behind < 40.0, "at rest the saw goes between two springs"


def test_no_dial_stands_in_the_forks_drive():
    """E1's dial had its foot in the ram's (still check take 5): every dial's box stays clear of the ram's, the rail's and the fork's."""
    for label in tl.DIALS:
        for st in (shot_rows(label)[0], shot_rows(label)[-1]):
            P = sim.pose(st)
            box = {n: (W.min(0), W.max(0)) for n in P if n.startswith(("Dial", "Timer", "Fork", "Actuator")) for W in [(G.verts(n) @ P[n][:3, :3].T + P[n][:3, 3]) / sim.K]}
            for a in (n for n in box if n.startswith(("Dial", "Timer"))):
                for b in ("Fork", "Fork rail", "Actuator"):
                    gap = np.maximum(np.maximum(box[b][0] - box[a][1], box[a][0] - box[b][1]), 0)
                    assert np.linalg.norm(gap) > 2.0, (label, st["frame"], a, b)


def test_nothing_is_written_on_the_dials():
    """No number is printed on a dial, a bar or a gauge: strokes and one red mark only."""
    src = "".join((PACKAGE / f"{n}.py").read_text() for n in ("sync_geom", "sync_set", "sync_sim"))
    assert not re.search(r"text_add|TextCurve|\"FONT\"|curves\.new", src)


def test_the_low_gear_says_which_one_it_is():
    """E1 speaks of low gears and showed none (review 2): "1ST" is engraved in the sawn face of its gear, three drawn outlines in one plane with
    it, and nowhere else in the film. It is the one thing written on a part."""
    (V, F, _), station, part, mats = G.parts()["Gear mark"]
    V, edges = np.asarray(V), {}
    for f in F:
        for a, b in zip(f, (*f[1:], f[0])):
            edges[frozenset((a, b))] = edges.get(frozenset((a, b)), 0) + 1
    assert (station, part, mats) == ("unit", "gear", ("engraving",)) and set(edges.values()) == {2}, "closed bodies"
    assert sum(np.dot(V[f[0]], np.cross(V[f[i]], V[f[i + 1]])) for f in F for i in range(1, len(f) - 1)) > 0, "their faces look outward"
    letter = list(range(len(V)))
    for a, b in (sorted(e) for e in sorted(edges, key=sorted)):  # (points that share an edge belong to one letter)
        a, b = letter[a], letter[b]
        letter = [a if k == b else k for k in letter] if a != b else letter
    each = [V[[k == n for k in letter]] for n in sorted(set(letter), key=lambda n: V[letter.index(n), 0])]
    assert len(each) == 3 and all(1.6 < b[:, 0].min() - a[:, 0].max() < 2.0 for a, b in zip(each, each[1:])), "three letters, side by side"
    assert all(np.ptp(P[:, 2]) == pytest.approx(12.0) for P in each), "twelve units high"
    # flush: a few hundredths of a unit proud of the cut plate, its back inside the plate
    plate = G.verts("Gear cut")[:, 1] / sim.K
    face = plate[plate > 0].min()
    assert 0.02 <= face - V[:, 1].min() <= 0.05 and face < V[:, 1].max() < plate.max()
    # on solid steel, a unit at least from every edge of the sawn section
    loop = np.asarray(G.gear_loop(G.ROOT, G.DOG_TIP, G.GEAR_ROOT, 7.5), float)
    a, b = loop, np.roll(loop, -1, 0)
    for p in np.unique(V[:, [0, 2]], axis=0):
        t = np.clip(((p - a) * (b - a)).sum(1) / np.maximum(((b - a) ** 2).sum(1), 1e-12), 0, 1)
        over = (a[:, 1] > p[1]) != (b[:, 1] > p[1])
        crossed = p[0] < a[over, 0] + (p[1] - a[over, 1]) / (b[over, 1] - a[over, 1]) * (b[over, 0] - a[over, 0])
        assert crossed.sum() % 2 == 1 and np.linalg.norm(a + t[:, None] * (b - a) - p, axis=1).min() > 1.0, p
    for st in shot_rows("E1-notenough"):
        x0, x1, y0, y1 = say.box01(st, "gear number")
        assert 0 < x0 < x1 < 1 and 0.34 < y0 < y1 < 1 and (x1 - x0) * 1080 > 300 and (y1 - y0) * 1920 > 180, "whole in the picture, over the captions, large enough for a phone"
        assert np.allclose(sim.pose(st)["Gear mark"], sim.pose(st)["Gear cut"]), "it stands where the cut face stands, and does not turn"
    from benchmarks.synchronizer import assemble_sync_film as film

    assert {st["segment"] for st in every_frame() if "Gear mark" in sim.shown(st)} == set(film.ENGRAVED) == {"E1-notenough"}
    assert film.text_on_screen()["status"] == "PASS" and film.text_on_screen()["scene_text"] == {}, "no text object anywhere"


def test_a_dragging_clutch_moves_where_one_can_see_it():
    """At 0.30 of the gap the plate moved 11 to 13 pixels and the shot read as a still (review 2). The release bearing behind it goes further."""
    a = shot_rows("F2-release")
    shut, open_ = dict(a[-1], open=0.0), a[-1]
    moved = {}
    for name in ("Plate cut", "Bearing"):
        p, q = (say.project(open_["cam"], G.verts(name) @ sim.pose(st)[name][:3, :3].T + sim.pose(st)[name][:3, 3])[0] for st in (shut, open_))
        moved[name] = float(np.median(np.linalg.norm(q - p, axis=1)))
    assert moved["Plate cut"] >= 14 and moved["Bearing"] >= 25 and 0.4 <= tl.PART_WAY < 0.5, moved


def test_the_gap_is_a_dark_slot():
    """Its lamp shows that there are walls, no more: at 1.3 the slot came out as a white plate between two grey ones (review 2)."""
    lamp = float(re.search(r"^GAP_LAMP = ([\d.]+)", (PACKAGE / "sync_set.py").read_text(), re.M)[1])
    assert 0.05 <= lamp <= 0.2


# ---------------------------------------------------------------- captions and sound


@functools.lru_cache(maxsize=None)
def burned():
    from benchmarks.synchronizer import assemble_sync_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    return audio, film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text())


def test_captions_fit_and_carry_no_dash():
    from benchmarks.identity import captions
    from benchmarks.synchronizer import sync_overlay as ov

    audio, text = burned()
    r = ov.caption_check(audio, text)
    assert r["status"] == "PASS" and r["widest_px"] <= captions.MAX_LINE_PX == 900, r
    assert not any(c in " ".join(say.LINES) + text for c in "\u2014\u2013")
    rows = ov.caption_lines(text)
    assert rows and all(1 <= len(c) <= 2 for c in rows)
    assert not any(row.strip() in ("-", ",", ".") or row.startswith(("-", ",")) for c in rows for row in c), "no mark stands alone"
    text_of = [" ".join(c) for c in rows]
    assert any("intermediate ring." in t for t in text_of) and any("synchronizer." in t for t in text_of) and any("blocker ring." in t for t in text_of), "a name is never parted"


@pytest.mark.parametrize("spoil,problem", [(lambda t, w: t.replace(w, w + "\u2014", 1), "dash"), (lambda t, w: t.replace(w, w + " and a great many more words than one row can hold", 1), "px wide"),
                                           (lambda t, w: t.replace(w, w + r"\N\N" + w, 1), "row")])
def test_a_broken_caption_fails(spoil, problem):
    from benchmarks.synchronizer import sync_overlay as ov

    audio, text = burned()
    word = next(row for c in ov.caption_lines(text) for row in c).split()[0]
    head, _, events = text.partition("[Events]")
    r = ov.caption_check(audio, head + "[Events]" + spoil(events, word))
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_the_audio_is_the_frozen_take():
    from benchmarks.synchronizer.build_audio import spoken_text

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    capture = json.loads((tl.AUDIO_DIR / "capture/capture.json").read_text())
    assert [b["text"] for b in capture["beats"]] == SCRIPT and {b["rate"] for b in capture["beats"]} == {"-8%"} and {b["voice"] for b in capture["beats"]} == {"en-US-AndrewNeural"}
    assert all(hashlib.sha256((tl.AUDIO_DIR / f"capture/beat_{i:02d}.mp3").read_bytes()).hexdigest() == b["audio_sha256"] for i, b in enumerate(capture["beats"], 1))
    assert [spoken_text(line) for line in SCRIPT] == say.LINES == [b["narration_en"] for b in audio["beats"]]
    assert hashlib.sha256((tl.AUDIO_DIR / "narration.wav").read_bytes()).hexdigest() == audio["narration_sha256"]
    assert all((tl.AUDIO_DIR / f"voice_{i:02d}.wav").exists() for i in range(1, 8))


def test_sound_cues_sit_on_the_picture():
    from benchmarks.synchronizer import sync_sfx as sfx

    labels = {s["label"] for s in tl.segments()}
    plan = PLAN.read_text()
    assert set(sfx.CUES) <= labels and all(f"| {k} | {v} |" in plan for k, v in sfx.CUES.items())
    segs, rows = sfx._states()
    assert [label for _, label in sfx._onsets(rows, "synced")] == ["A2-snap", "C2-friction", "D5-letsgo", "E4-027", tl.REVEAL]
    assert [label for _, label in sfx._onsets(rows, "lifting")] == ["F2-release"] and [label for _, label in sfx._onsets(rows, "released")] == ["F3-gap"]
    assert [label for _, label in sfx._onsets(rows, "clash")] == ["B3-clash"] and [label for _, label in sfx._onsets(rows, "engaged")] == ["D6-sleeve"]
    events = sfx.render(int(tl.film_seconds() * sfx.SR))[1]
    for name, what in (("synced", "the needles meet"), ("engaged", "the sleeve is home"), ("released", "the spring lets the plate go")):
        heard = [e["film_s"] for e in events if e["sound"].startswith(what)]
        assert np.allclose(heard, [t - 0.02 for t, _ in sfx._onsets(rows, name)], atol=0.002), what
    assert sfx.SCENE_DUCK_DB <= -8 and sfx.HIT_DUCK_DB <= -16


@pytest.mark.parametrize("meter", [False, pytest.param(True, marks=pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)"))])
def test_every_word_stands_over_the_sound(tmp_path, monkeypatch, meter):
    """Word by word on this recording: at least 6 dB over the effects and the music. That needs no meter; the loudness does."""
    from benchmarks.synchronizer import sync_sfx as sfx

    if not meter:
        monkeypatch.setattr(sfx, "lufs", lambda path: (-15.0, -2.5))
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["word_margins"]["under_6db_mean"] == [], r["word_margins"]
    assert r["speech_over_effects_db_min"] >= 8
    if meter:
        assert -16.5 <= r["mix_lufs"] <= -13.5 and r["mix_true_peak_dbfs"] <= -1.0


# ---------------------------------------------------------------- the renderer


def test_renderer_reads_without_blender():
    from benchmarks.synchronizer import render_sync_film as R

    assert len(R.sources_sha()) == 64 and len(R.JOINTS) == len(sim.JOINTS) and R.tl is tl
    src = (PACKAGE / "render_sync_film.py").read_text()
    hashed = {Path(f).name for f in re.findall(r'"([./\w]+)"', src[src.index("files = ["):src.index("return hashlib")])}
    drawn = "".join((PACKAGE / f"{n}.py").read_text() for n in ("render_sync_film", "sync_set", "sync_geom", "sync_sim"))
    used = set(re.findall(r"^\s*from benchmarks(?:\.\w+)? import (\w+)", drawn, re.M)) | set(re.findall(r"^\s*from benchmarks\.\w+\.(\w+) import", drawn, re.M))
    assert {"door_real", "wheel_world", "wheel_set", "common", "look"} <= used <= hashed, used - hashed
    assert not hashed & {"sync_overlay", "assemble_sync_film", "sync_sfx"}, "what is laid over a frame later is not in it"
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))


def test_the_lamp_behind_leaves_real_parts_alone_in_real_shots():
    from benchmarks.synchronizer import render_sync_film as R

    assert set(R.RIM_OFF) | {n for names in R.RIM_OFF_IN.values() for n in names} <= set(G.parts())
    assert set(R.RIM_OFF_IN) <= {s["label"] for s in tl.SHOTS}
    assert R.DAYLIGHT.rim_w > 60, "the tier's own floor, in every shot"


def test_a_frame_is_measured_once():
    """After the render only the pose is put back: measuring it all again cost seconds a frame and changed nothing (review 1)."""
    src = (PACKAGE / "render_sync_film.py").read_text()
    after = src[src.index("def main("):].split("info, real = render_one(")[1]
    assert "pose_only(ctx, st)" in after and not re.search(r"(?<!\w)place\(", after) and after.index("pose_only(ctx, st)") < after.index("clip_check(ctx, st)") < after.index("contact_check(ctx, st)")


def test_look_is_the_quality_tier():
    from benchmarks.realism.params import quality_report
    from benchmarks.synchronizer.render_sync_film import DAYLIGHT

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    src = (PACKAGE / "render_sync_film.py").read_text()
    assert 'world="keep"' in src and "R=DAYLIGHT" in src
    assert not re.search(r"mantaflow|fluid_type|FLUID|bpy\.ops\.fluid", "".join(p.read_text() for p in PACKAGE.glob("*.py"))), "no fluid simulation"
    assert not re.search(r"shine\(|ShaderNodeEmission|Emission (Color|Strength)\"\]", (PACKAGE / "sync_set.py").read_text()), "nothing shines by itself"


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
    from benchmarks.synchronizer import render_sync_film as R

    cards, prefs, sc = scene(*kinds)
    assert R.force_gpu(sc, prefs) == [f"{want} device"]
    assert sc.cycles.device == "GPU" and cards.compute_device_type == want and [d.type for d in cards if d.use] == [want]


def test_without_a_card_the_cpu_keeps_the_work():
    from benchmarks.synchronizer import render_sync_film as R

    cards, prefs, sc = scene("CPU")
    assert R.force_gpu(sc, prefs) == [] and sc.cycles.device == "CPU" and cards.compute_device_type == "NONE"


def test_the_card_is_forced_again_after_build_whatever_the_profile():
    """EP.74: build() starts from Blender's factory settings, which forget the card, and the film was traced on the CPU."""
    src = (PACKAGE / "render_sync_film.py").read_text()
    build = src[src.index("def build("):src.index("def film_light(")]
    assert build.index("read_factory_settings") < build.index("RL.upgrade(") < build.index('ctx["cards"] = force_gpu(sc)'), "last, after everything that sets the CPU"
    main = src[src.index("def main("):]
    line = '\n    ctx["cards"] = force_gpu(ctx["sc"])'
    assert main.index("ctx = build(") < main.index(line) < main.index("if a.film_light:"), "outside the light film's branch"


class Reached(Exception):
    """main() came to the first frame."""


@pytest.mark.parametrize("light", [False, True])
@pytest.mark.parametrize("cards", [[], ["RTX device"]])
@pytest.mark.parametrize("asked", [False, True])
def test_a_rented_card_that_is_not_there_ends_the_run(asked, cards, light, monkeypatch, tmp_path):
    """--require-gpu: no card, no frame, and an exit code that a script sees. Without the option nothing changes: the CPU keeps the work."""
    from benchmarks.synchronizer import render_sync_film as R

    def force(sc, preferences=None):
        sc.cycles.device = "GPU" if cards else "CPU"
        return list(cards)

    def first_frame(*args):
        raise Reached

    sc = NS(cycles=NS(device="CPU", samples=0), render=NS())
    monkeypatch.setattr(R, "build", lambda *a, **k: dict(sc=sc, cards=[], realism=NS(R=None)))
    monkeypatch.setattr(R, "force_gpu", force)
    monkeypatch.setattr(R, "render_one", first_frame)
    monkeypatch.setattr("sys.argv", ["blender", "-b", "--", "--out", str(tmp_path / "out"), *["--require-gpu"] * asked, *["--film-light"] * light])
    with pytest.raises(SystemExit if asked and not cards else Reached) as end:
        R.main()
    if end.type is SystemExit:
        assert end.value.code == "--require-gpu: no graphics card found (would fall back to CPU)", "a text: Python prints it and ends with 1"
    assert not list((tmp_path / "out").iterdir()), "no frame, no record"


def test_the_card_can_be_asked_for():
    from benchmarks.synchronizer import render_sync_film as R

    assert R.require_gpu(["RTX device"]) == ["RTX device"]
    for none in ([], None):
        with pytest.raises(SystemExit, match="no graphics card found"):
            R.require_gpu(none)
    flag = subprocess.run([sys.executable, "-c", "from benchmarks.synchronizer import render_sync_film as R; R.require_gpu([])"], cwd=ROOT, capture_output=True, text=True)
    assert flag.returncode == 1 and "no graphics card found" in flag.stderr
    source = (PACKAGE / "render_sync_film.py").read_text()
    main = source[source.index("def main("):]
    assert main.index("film_light(ctx)") < main.index("require_gpu(ctx[") < main.index("for f in frames:"), "after the last time the cards are looked for, before the first frame"


def test_every_record_names_its_device():
    from benchmarks.synchronizer import assemble_sync_film as film
    from benchmarks.synchronizer import render_sync_film as R

    _, prefs, sc = scene("CPU", "OPTIX")
    ctx = dict(sc=sc, cards=R.force_gpu(sc, prefs))
    assert R.device_record(ctx)["device"] == "GPU" and R.device_record(ctx)["cards"] == ["OPTIX device"]
    src = (PACKAGE / "render_sync_film.py").read_text()
    assert "**device_record(ctx)" in src[src.index("def render_one("):src.index("def still_camera_picture(")]

    def frames(*rows):
        return [dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(rows)]

    assert film.devices(frames(("GPU", ["x"]), ("GPU", ["x"])))["status"] == "PASS" and film.devices(frames(("CPU", [])))["status"] == "PASS"
    for bad in ([("CPU", ["x"])], [("GPU", ["x"]), ("CPU", [])], [(None, [])]):
        assert film.devices(frames(*bad))["status"] == "FAIL", bad
    # with what was planned: the same films
    assert film.devices(frames(("GPU", ["x"]), ("GPU", ["x"])), "GPU")["status"] == "PASS" and film.devices(frames(("CPU", []), ("CPU", [])), "CPU")["status"] == "PASS"


@pytest.mark.parametrize("rows,planned,problem", [
    ([("GPU", ["x"]), (None, None)], None, "1 frames without a device, from 1"),
    ([("GPU", ["x"]), ("OPTIX", ["x"])], None, "without a device"),
    ([("GPU", [])], None, "name no graphics card"),
    ([("GPU", ["x"]), ("GPU", None)], None, "name no graphics card"),
    ([("CPU", ["x"]), ("CPU", ["x"])], "CPU", "had a graphics card (x)"),
    ([("GPU", ["x"]), ("CPU", [])], None, "mixed devices"),
    ([("GPU", ["x"]), ("GPU", ["y"])], "GPU", "mixed devices"),
    ([("GPU", ["x"]), ("GPU", ["x", "y"])], "GPU", "mixed devices"),
    ([("CPU", []), ("CPU", [])], "GPU", "2 frames were rendered on the CPU, the plan was the GPU, from 0"),
    ([("GPU", ["x"])], "CPU", "the plan was the CPU"),
    ([], "GPU", "no frames"),
])
def test_a_film_off_the_wrong_device_fails(rows, planned, problem):
    from benchmarks.synchronizer import assemble_sync_film as film

    r = film.devices([dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(rows)], planned)
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_a_frame_without_the_realism_pass_has_no_device():
    from benchmarks.synchronizer import assemble_sync_film as film

    good = dict(realism=dict(device="GPU", cards=["x"]))
    assert film.devices([dict(frame=0, parts=[good]), dict(frame=1, parts=[{}])], "GPU")["status"] == "FAIL"


def test_the_plan_is_the_card_but_in_ci(monkeypatch):
    """GitHub's runners have none: a film rendered there on the CPU still passes, and one that fell back to the CPU anywhere else does not."""
    from benchmarks.synchronizer import assemble_sync_film as film

    cpu = [dict(frame=i, parts=[dict(realism=dict(device="CPU", cards=[]))]) for i in range(3)]
    for ci, want, status in (("true", "CPU", "PASS"), ("", "GPU", "FAIL")):
        monkeypatch.setenv("GITHUB_ACTIONS", ci)
        assert film.planned_device() == want and film.devices(cpu, film.planned_device())["status"] == status
    source = (PACKAGE / "assemble_sync_film.py").read_text()
    assert "default=planned_device()" in source and '"devices": devices(frames, a.device)' in source


# ---------------------------------------------------------------- files, reviews, workflow


def test_assets_are_pinned_listed_and_used():
    plan, used = PLAN.read_text(), (PACKAGE / "sync_set.py").read_text() + (ROOT / "benchmarks/turbocharger/turbo_set.py").read_text()
    assert "CC0" in assets.LICENSE and f"{assets.SKY}_4k.exr" in assets.PINS
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and assets.url(name).startswith("https://dl.polyhaven.org/")
        assert sha in plan and Path(name).name in plan, name
        if name.endswith(".jpg"):
            scan, kind = re.fullmatch(r"(.+?)_(diff|nor_gl|rough)_2k", Path(name).stem).groups()
            assert f'"{scan}", "{kind}"' in used, f"{name} is fetched but never used"


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.synchronizer import assemble_sync_film as film
    from benchmarks.synchronizer import sync_overlay

    assert film.text_on_screen()["status"] == "PASS"
    im = Image.new("RGB", (270, 480), (90, 86, 80))
    for s in tl.segments():
        assert sync_overlay.frame(im, [], state(s["label"], 0.96), {}, im).size == im.size


def test_the_silent_review_writes_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.synchronizer import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    review.picture(Image.new("RGB", review.SIZE, (80, 80, 80)), tl.frame_state(0), {})


def test_review_request_plans_whole_shots():
    from benchmarks.synchronizer import review_request as rr

    assert set(rr.shots()) == {s["label"] for s in tl.segments()} and set(rr.boundary()) <= set(range(tl.frame_count()))
    jobs = rr.plan(rr.STILLS_PATH, dict(stills=[f for f, _ in tl.still_frames()], res_scale=0.5, samples=32))
    assert jobs["film"] is False and jobs["samples"] == 32 and jobs["res_scale"] == 0.5
    with pytest.raises(ValueError):
        rr.plan("examples/experiments/synchronizer-film-request.json", {})


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.synchronizer.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == "docs/episodes/ep79-level-c.json" and not (ROOT / VERDICT_PATH).exists() or not tl.estimated()
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep79-synchronizer", head_sha="a" * 40, path=".github/workflows/ep79-synchronizer-film.yml", id=42)
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, "examples/experiments/synchronizer-film-request.json", run, [dict(name="ep79-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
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
    w = (ROOT / ".github/workflows/ep79-synchronizer-film.yml").read_text()
    assert "branches: [ep79-synchronizer]" in w and "render_sync_film.py" in w and "benchmarks/synchronizer/assemble_sync_film.py" in w and "ep79-review-stills" in w
    assert not re.search(r"tanker|baffle|ep7[2-5]", w, re.I)
    for name in REQUESTS:
        assert f"examples/experiments/{name}.json" in w
    for name in ("still-check", "andrew-narration"):
        assert "'ep79-synchronizer'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = PLAN.read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and all(f"## {h}" in plan for h in ("Decisions", "Assets", "Sound", "Review log"))
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()


def test_only_a_subjects_own_parts_are_let_through_its_view():
    """The ray casts skip a subject's own needles, faces and rings and nobody else's part, and a wheel in the section is measured where the saw left it."""
    names = {n: p for n, (_, _, p, _) in G.parts().items()}
    allowed = {"gap dial": {"dials"}, "timer": {"timer"}, "blocker ring": {"blocker_ring"}, "roof teeth": {"blocker_ring"}, "gear": {"gear"}, "gear cone": {"gear"}, "dog teeth": {"gear"}, "intermediate ring": {"intermediate_ring"}, "hub": {"hub"},
               "pressure plate": {"pressure_plate"}, "friction disc": {"friction_disc"}, "air gap": {"pressure_plate", "friction_disc", "feeler"}, "clutch": {"flywheel", "clutch_cover", "friction_disc", "pressure_plate"}, "synchronizer": {"hub", "struts", "gear", "blocker_ring"}}
    assert set(sim.OWN) == set(allowed)
    for name, parts in sim.OWN.items():
        assert name in sim.GROUPS and {names[p] for p in parts} <= allowed[name], name
    st = state("A1-hook")
    W = sim.group_points(st, "synchronizer")
    assert not sim.left_out(W).any() and W[:, 1].max() / sim.K < sim.SAWN


def test_a_dog_tooth_stands_straight_from_its_root():
    """Its roof ran back to the gear's web once, and the sleeve cut through that slope (still check take 1, frames 240 and 257)."""
    loop = G.gear_loop(G.TIP, 6.2, G.GEAR_TIP, 0.0)
    assert (6.2, 40.6) in loop and loop[loop.index((6.2, 40.6)) + 1] == (6.2, G.TIP)
    V = np.asarray(G.parts()["Gear"][0][0], float)
    r = np.hypot(V[:, 1], V[:, 2])
    lean = V[(r > 40.61) & (r < G.TIP + 0.1) & (V[:, 0] < 13.9)]
    assert len(lean) and lean[:, 0].min() >= G.DOG_TIP - 1e-6


def test_the_renderer_follows_a_subject_where_the_timeline_does():
    """Take 1 measured the roof teeth over the whole ring: the reach was the timeline's alone."""
    st = tl.frame_state(next(f for f, s in tl.still_frames() if s == "D2-roof"))
    low, high = sim.REACH["roof teeth"]
    W = np.array([[0.0, -0.1, (sim.G.AXIS + z) * sim.K] for z in (low - 1, low + 1, high - 1, high + 1)])
    assert len(sim.followed(st, "roof teeth", W)) == 2
    assert "sim.followed(st, name, sim.cut_away(" in (ROOT / "benchmarks/synchronizer/render_sync_film.py").read_text()


def test_a_tab_turns_through_an_open_slot_in_the_sawn_face():
    """The gear's sawn face was closed where its slots pass: the ring's tabs cut through it (still check take 2, frames 863 and 1248)."""
    cap, ring = (np.asarray(G.parts()[n][0][0], float) for n in ("Gear cut", "Mid ring"))
    tabs = ring[ring[:, 0] > 5.0]
    lo, hi = np.hypot(tabs[:, 1], tabs[:, 2]).min(), np.hypot(tabs[:, 1], tabs[:, 2]).max()
    floor = cap[np.abs(cap[:, 0] - 12.5) < 1e-6]
    assert len(floor) and tabs[:, 0].max() < 12.5 and np.hypot(floor[:, 1], floor[:, 2]).min() < lo and floor[:, 2].max() > hi


def test_the_cards_stand_clear_of_the_sawn_sleeve():
    """The shared card height lay on the opening's sleeve and ring (review stills take 1)."""
    from PIL import Image

    from benchmarks.elk_test import elk_overlay
    from benchmarks.synchronizer import sync_overlay

    def rows(text):
        im = np.asarray(sync_overlay.card(Image.new("RGB", (1080, 1920)), text, 1.0)).min(2)
        return np.flatnonzero((im > 235).any(1))

    def top(st, *names):
        """How high in the picture these parts reach, as the saw left them."""
        P = sim.pose(st)
        return min(say.project(st["cam"], sim.cut_away(st, n, G.verts(n) @ P[n][:3, :3].T + P[n][:3, 3]))[0][:, 1].min() for n in names)

    _, _, py, r, *_ = tl.DIALS["A1-hook"][0]
    at, name, gap = (rows(text) for text in ("0.27 SEC", "SHIFT SLEEVE", "0.050 IN"))
    assert py + r < at.min() and at.max() < top(tl.frame_state(0), "Sleeve cut")
    named = [st for st in shot_rows("D6-sleeve") if st["card"] == "SHIFT SLEEVE"]
    assert named and all(name.max() + 10 < top(st, "Sleeve", "Sleeve cut", "Ring", "Ring cut") for st in named), "the card that names the sleeve covers neither it nor the ring (review 1: 37.5 % of the ring)"
    for st in shot_rows("F3-gap")[::6]:
        assert not st["card"] or gap.max() < top(st, "Friction cut"), "nor the gap"
    assert elk_overlay.CARD_Y == 470, "the shared layer is left as it was"
