"""EP.84: the script's gates and numbers, the cut, each shot's own list of parts, the light's way through the glass, the twelve points of the street,
captions and sound, the graphics card, and the three locks before CI's processors. No Blender."""

import functools
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import MagicMock

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import hook_gate, part_contact  # noqa: E402
from benchmarks.detail import gpu_guard as GG  # noqa: E402
from benchmarks.rain_sensor import delivery  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_assets as assets  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_car as C  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_geom as G  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_marks as MK  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_say_show as say  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_sim as sim  # noqa: E402
from benchmarks.rain_sensor import rain_sensor_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/rain_sensor"
FACTS = ROOT / "examples/episodes/ep84-facts/README.md"
PLAN = ROOT / "docs/episodes/ep84-plan.md"
WORKFLOW = ROOT / ".github/workflows/ep84-rain-sensor-film.yml"
SET, RENDERER = (PACKAGE / "rain_sensor_set.py").read_text(), (PACKAGE / "render_rain_sensor_film.py").read_text()

every_frame = tl.every_frame


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


def shot_rows(label):
    return [r for r in every_frame() if r["segment"] == label]


# ---------------------------------------------------------------- the script

SCRIPT = [
    "On a rainy day, these wipers sweep by themselves. What's behind the mirror?",
    "It's not a camera. It fires infrared light into the glass at 45 degrees.",
    "Dry, the glass mirrors it straight back to a photodiode.",
    "Rain breaks it: water bends light like glass, pushing the trapping angle from 41 to 62 \u2014 45 no longer works.",
    "Less light returns: more drops, faster wipers.",
    "Sunlight? Nine in ten photons hitting the detector can be sunlight. So the LED pulses, and the chip listens only for its own pulse.",
    "Air is the last trap: a gel pad presses every bubble out.",
    "That's total internal reflection. That's the optical rain sensor.",
    "After a new windshield, a trapped bubble fakes rain \u2014 wipers sweep on a dry day, just like on a rainy day\u2026",
]


def planned():
    return [b["narration_en"] for b in json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]


def test_script():
    lines = say.LINES
    assert planned() == SCRIPT, "the nine lines, word for word"
    n = sum(1 for line in lines for w in line.split() if re.search(r"\w", w))
    assert n == 130 and 125 <= n <= 145
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    assert hook_gate.length_rule(tl.total_seconds()) == [], "the ordinary limit, not the extended one"
    for name in tl.PARTS:
        assert f"That's {name}." in lines[7] or f"That's the {name}." in lines[7], name
    assert lines[-1].endswith("on a rainy day\u2026") and lines[0].startswith("On a rainy day"), "the last words are the first ones"


def test_the_name_gate_would_catch_an_early_name():
    for k, early in ((1, "It's an optical rain sensor. "), (3, "That's total internal reflection. ")):
        lines = list(say.LINES)
        lines[k] = early + lines[k]
        assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"], early
    lines = [line.replace("That's the optical rain sensor.", "") for line in say.LINES]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]


def test_line_one_gives_nothing_away():
    assert set(tl.SPOILERS) == {"optical", "rain sensor", "total internal reflection", "photodiode", "infrared", "45", "prism", "gel", "bubble", "diode", "sensor"}
    assert not [w for w in tl.SPOILERS if w in say.LINES[0].lower()]


def test_neither_name_is_heard_or_read_before_the_eighth_line():
    """In the narration, the captions, the cards and their second lines; the scene itself carries no letter at all (test_no_letter_in_the_scene)."""
    starts = tl.line_starts()
    assert not [w for line in say.LINES[:7] for w in tl.HIDDEN if w in tl._low(line)]
    early = [c for c in tl.cards() if c["t0"] < starts[7] - 0.07]
    assert len(early) == 7 and not [c for c in early for w in tl.HIDDEN if w in tl._low(c["text"] + " " + c["sub"])]
    audio, text = burned()
    shown = " ".join(c["text"] for c in audio["cues"] if c["start"] < starts[7] - 1e-6).lower()
    assert shown and not [w for w in tl.HIDDEN if w in shown]
    assert gate("pace")["named_at"]["total internal reflection"] >= 0.75 and gate("pace")["named_at"]["optical rain sensor"] <= 0.95


def test_the_hedges_are_still_there():
    """What the sources carry and no more (docs: Left out)."""
    text = " ".join(say.LINES)
    assert "can be sunlight" in text, "one design's figure, not every sensor's"
    shown = " ".join([text, *(c["text"] + " " + c["sub"] for c in tl.cards())]).lower()
    assert not re.search(r"100 ?%|every car|all cars|nanomet|\bnm\b|wavelength|absorb|frit|1994|repair|recalibrat", shown)
    assert tl.SUBLINES["\u224890% SUNLIGHT"].endswith("ONE DESIGN") and "US6124691" in tl.SUBLINES["PULSED IR"] and "US6810729B2" in tl.SUBLINES["45\u00b0"]


# ---------------------------------------------------------------- the numbers


def test_the_numbers_are_the_sources():
    text, facts = " ".join(say.LINES), FACTS.read_text()
    assert set(re.findall(r"\d+(?:\.\d+)?", text)) == {"45", "41", "62"}, "a new number needs a source"
    dry, wet = math.degrees(math.asin(1 / 1.515)), math.degrees(math.asin(1.333 / 1.515))
    assert (round(dry, 2), round(wet, 1)) == (41.30, 61.6) and (G.N_GLASS, G.N_WATER) == (1.515, 1.333) and abs(G.DRY - dry) < 1e-9 and abs(G.WET - wet) < 1e-9
    assert (round(45 - dry, 1), round(wet - 45, 1)) == (3.7, 16.6), "over the dry limit by 3.7 degrees, under the wet one by 16.6"
    assert "41.3\u00b0 \u2192 61.6\u00b0" in tl.TEN and (round(dry), round(wet)) == (41, 62), "the card's figures, and the narration's round ones"
    assert round(G.IN_WATER, 1) == 53.5 == round(math.degrees(math.asin(1.515 * math.sin(math.radians(45)) / 1.333)), 1)
    assert 50e-6 * 1200 == pytest.approx(0.06) and round(1e6 / 1200) == 833, "on for 6 % of the time, one pulse in 833 microseconds"
    assert tl.SUBLINES["PULSED IR"].startswith("50 \u00b5s @ 1,200 Hz")
    nine = shot_rows("E1-sunlight")[-1]["beads"]
    assert nine == 10.0 and MK.verts("Counter beads").size and "Nine in ten" in text and "\u224890% SUNLIGHT" in tl.TEN, "nine of the sun's and one of the lamp's"
    for quote in ("approximately 45\u00b0", "41.30", "61.6", "as much as 90%", "50 \u00b5s", "1,200", "n = 1.515", "1.333"):
        assert quote in facts, quote


def test_every_sentence_has_a_source():
    facts = FACTS.read_text()
    tags = set(re.findall(r"^\* \[([A-Z]\w?)\]", facts, re.M))
    table = re.findall(r"^\| (\d)([a-z]) \u00b7 ([^|]+)\| ([^|]+)\|", facts, re.M)
    spoken = [(i, k.strip()) for i, line in enumerate(SCRIPT, 1) for k in re.findall(r"[^.!?\u2026]+[.!?\u2026]+", line)]
    assert [(int(i), text.strip()) for i, _, text, _ in table] == spoken, "each sentence word for word"
    rows = {f"{i}{k}": basis for i, k, _, basis in table}
    for k, basis in rows.items():
        assert set(re.findall(r"\b([A-Z]\d?)\b", basis)) & tags or any(q in rows for q in re.findall(r"\b\d[a-z]\b", basis)), f"{k} names no source"
    assert "Andrew" in facts and "Christopher" in facts and "separate round" in facts, "whose voice this is"
    assert "## Left out" in facts and "contradiction" in facts.lower()


# ---------------------------------------------------------------- the cut


@pytest.mark.parametrize("name", [fn.__name__ for fn in tl.GATES])
def test_timeline_gate(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_the_cut_is_the_briefs():
    """The dense template of 2027-01-01, on the recording's own words."""
    assert tl.measured() and not tl.estimated() and tl.frame_count() == round(tl.total_seconds() * tl.FPS)
    p, segs = gate("pace"), tl.segments()
    assert 42.0 <= tl.film_seconds() <= 48.0 and 1008 <= tl.frame_count() <= 1152
    assert 4.0 <= tl.line_starts()[1] <= 6.0 and p["new_information"] >= 0.75
    assert len(segs) == 26 and p["longest_shot"] <= 3.0 and p["closeup_share"] >= 0.85 and p["cuts_per_min"] >= 18 and 150 <= p["wpm"] <= 215
    assert gate("no_still_second")["still_frames"] == 0, "not one frame is the picture before it"
    inside = [s["label"] for s in segs if 4.0 <= s["t0"] <= 10.0]
    assert len(inside) >= 3, "the picture changes every two to three seconds while the first twist is told"
    assert gate("last_beat")["side_effect_s"] <= 3.6 and gate("last_beat")["dry_to_end_s"] <= 4.0


def test_the_film_opens_on_the_real_car_and_then_goes_into_the_sensor():
    a, b = tl.SHOTS[:2]
    assert (a["label"], a["subject"], a["close"]) == ("A1-hook", "car", False) and (b["label"], b["close"]) == ("A2-dive", True)
    first = every_frame()[0]
    assert first["set"] == "street" and first["wet_day"] and first["card"] == "45\u00b0" and first["card_sub"] == "BOSCH \u00b7 US6810729B2"
    assert set(first["parts"]) == set(C.parts()) and not set(first["parts"]) & set(MK.parts()), "nothing of the bench is in the street"
    x0, x1, y0, y1 = say.box01(first, "car")
    assert 0.0 < x0 < 0.15 and 0.85 < x1 < 1.0 and 0.25 < y0 < y1 < 0.75, "the whole car, nearly as wide as the picture"
    inside = [r for r in every_frame() if r["segment"] == "A2-dive" and r["set"] == "bench"]
    assert inside and {"Lenses", "Lamp", "Detector", "Board", "Pad", "Glass"} <= set(inside[-1]["parts"]) and inside[-1]["sweep"] == 1.0
    assert all(r["set"] == "street" for r in every_frame() if r["t"] < tl.segments()[1]["t0"]), "no bench at 0 seconds"


def test_the_dive_shows_the_black_sensor_and_ends_in_its_window():
    """From the cut into the second shot to the hidden one inside it: no other gate looks at a picture there. (2027-01-01: the grey sky lay on the windscreen
    like fog, and the pad behind the mirror could not be told from the seats.)"""
    rows = shot_rows("A2-dive")
    way_in, inside = [r for r in rows if r["set"] == "street"], [r for r in rows if r["set"] == "bench"]
    assert {(r["flag"], r["stops"]) for r in every_frame() if r["segment"] != "A2-dive"} == {(0.0, 0.0)}, "every other picture is as it was"
    flags = [r["flag"] for r in way_in]
    assert flags == sorted(flags) and flags[0] == 0.0 and flags[-1] == 1.0 and {r["flag"] for r in inside} == {0.0}
    boxes = {r["frame"]: say.box01(r, "sensor pad") for r in way_in}
    seen = [f for f, (x0, x1, y0, y1) in boxes.items() if x1 - x0 >= 0.25 and x0 >= 0.0 and x1 <= 1.02 and 0.24 < y0 < y1 < 0.78]
    assert len(seen) >= 10 and all(r["flag"] > 0.99 for r in way_in if r["frame"] in seen), "the whole pad, a quarter of the picture wide or more, for 0.4 seconds, and clear of the sky"
    assert min(1 - y1 for _, _, _, y1 in (boxes[f] for f in seen)) > 0.22, "under the card"
    across = [np.linalg.norm(np.subtract(r["cam"]["target"], r["cam"]["loc"])) for r in way_in]
    assert all(1.0 < a / b < 1.42 for a, b in zip(across, across[1:])), "always nearer, and never by leaps"
    # the last picture of the street lies in one of the two windows, the first ones of the bench on the housing's face: dark meets dark
    at, axes, _ = C.pad_frame()
    ox, wa, wb = C.WINDOWS
    assert np.allclose(tl.WINDOW, at - ox * axes[:, 0], atol=2e-4)
    rim = np.array([at + axes @ np.array([-ox + wa * math.cos(q), wb * math.sin(q), 0.0]) for q in np.linspace(0, 2 * math.pi, 24, endpoint=False)]) + np.array(C.AT)
    px, _ = say.project(way_in[-1]["cam"], rim)
    assert np.ptp(px[:, 0]) >= 1080 and np.ptp(px[:, 1]) >= 0.7 * 1920 and abs(px.mean(0) - (540, 960)).max() < 100
    for r in inside[:3]:
        k, loc = sim.unit_of("bench"), np.array(r["cam"]["loc"])
        d = np.array(r["cam"]["target"]) - loc
        d /= np.linalg.norm(d)
        right = np.cross(d, (0, 0, 1.0))
        right /= np.linalg.norm(right)
        up, half = np.cross(right, d), 18.0 / r["cam"]["lens"]
        for sx, sy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            ray = d + sx * half * right + sy * half * 16 / 9 * up
            x, _, z = (loc + ray * (-(G.DEEP + G.WALL) * k - loc[1]) / ray[1]) / k
            assert abs(x) < G.CASE_X and G.CASE_Z0 < z < G.CASE_Z1, (r["frame"], "nothing but the black housing")
    assert way_in[-1]["stops"] > 0.5 and inside[0]["stops"] < -1.0 and inside[-1]["stops"] == 0.0 and [r["stops"] for r in inside] == sorted(r["stops"] for r in inside)


def test_cards():
    cards = tl.cards()
    assert [c["text"] for c in cards] == ["45\u00b0", "DRY GLASS = MIRROR", "41.3\u00b0 \u2192 61.6\u00b0", "45\u00b0", "\u224890% SUNLIGHT", "PULSED IR", "GEL PAD", "TOTAL INTERNAL REFLECTION", "OPTICAL RAIN SENSOR", "BUBBLE = FAKE RAIN", "DRY-DAY WIPERS"]
    assert [c["sub"] for c in cards] == ["BOSCH \u00b7 US6810729B2", "THE BEAM BOUNCES BACK", "CRITICAL ANGLE \u00b7 GLASS\u2013AIR \u2192 GLASS\u2013WATER", "", "US7507982 \u00b7 ONE DESIGN", "50 \u00b5s @ 1,200 Hz \u00b7 US6124691", "NO AIR GAP", "", "HIDDEN BEHIND THE MIRROR", "LESS LIGHT COMES BACK", ""]
    assert cards[0]["t0"] == 0.0 and all(b["t0"] >= a["t1"] - 1e-9 for a, b in zip(cards, cards[1:])), "never two at once"
    assert min(c["t1"] - c["t0"] for c in cards) >= 1.1 and every_frame()[-1]["card"] is None
    assert not re.search(r"\u2248 ?1|same|never|equal", " ".join(c["text"] + " " + c["sub"] for c in cards).lower()), "a likeness is not sold as a measured equality"
    from benchmarks.rain_sensor import rain_sensor_overlay as ov

    r = ov.card_check()
    assert r["status"] == "PASS", r["problems"]
    assert all(v["cap"] >= 86 and 77 <= v["plate"][1] and v["plate"][3] <= 422 for v in r["cards"].values()), "in the top band, capitals of 8 % of the picture's width"


def test_events_happen_on_their_words():
    for line, word, label, name in ((1, "mirror", "A2-dive", "opened"), (2, "not", "B1-notcamera", "crossed"), (2, "fires", "B1-notcamera", "lit"), (2, "into", "B2-beam45", "landed"), (3, "mirrors", "B4-mirror", "mirrored"), (3, "photodiode", "B5-photodiode", "received"),
                                    (4, "rain", "C1-drop", "wet"), (4, "bends", "C2-bends", "bent"), (4, "trapping", "C3-angle", "widened"), (4, "62", "C4-41to62", "locked"), (4, "no", "C5-45fail", "lost"), (5, "less", "D1-less", "less"), (5, "returns", "D1-less", "least"), (5, "faster", "D2-faster", "fast"), (6, "pulses", "E3-pulse", "pulsing"),
                                    (6, "own", "E4-cancel", "own"), (7, "air", "F1-air", "gapped"), (7, "presses", "F2-pad", "pressed_on"), (7, "out", "F2-pad", "driven_out"), (9, "windshield", "H1-swap", "glazed"), (9, "fakes", "H2-bubble", "faked")):
        flips = [b["t"] for a, b in zip(every_frame(), every_frame()[1:]) if a["segment"] == b["segment"] == label and a["stage"] == b["stage"] and b["events"][name] and not a["events"][name]]
        assert len(flips) == 1 and tl.word_at(line, word) - 0.10 <= flips[0] <= tl.word_end(line, word) + 0.25, (label, name, flips)


def test_say_show_prediction():
    from benchmarks.say_show import say_show

    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in say.rows()]
    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= 15, "events that never happen are caught"


# ---------------------------------------------------------------- what a shot shows: its own list and nothing else (EP.81's third review: a part of another shot stuck into the picture)

LISTS = {  # every list of the film as it was agreed: (how many parts, a digest of their names). A change here is a change of what is shown, and is made on purpose
    "A1-hook": (23, "0ef3d4abaf3f"), "D2-faster": (23, "0ef3d4abaf3f"), "A2-dive": (23, "0ef3d4abaf3f"), "A2-dive/open": (20, "1a555a6383bb"), "B1-notcamera": (25, "a0bfd85216a3"), "B2-beam45": (20, "620353585f36"), "B3-at45": (20, "ad4ad9516d70"),
    "B4-mirror": (20, "30bc08d09eeb"), "B5-photodiode": (27, "6fe51b4cd005"), "C1-drop": (22, "7a41c77e2b50"), "C2-bends": (24, "ece1904bc60e"), "C3-angle": (25, "853f5745ea61"), "C4-41to62": (21, "f0e329984269"), "C5-45fail": (22, "7a41c77e2b50"),
    "D1-less": (30, "1ae15f4436a4"), "E1-sunlight": (31, "b202fafa2a72"), "E2-photons": (22, "d51bbd71aad5"), "E3-pulse": (29, "447c170f17e5"), "E4-cancel": (30, "b007b391aa80"), "F1-air": (21, "bcd1e519558c"), "F2-pad": (25, "cf140702ba73"),
    "G1-tir": (20, "30bc08d09eeb"), "G2-sensor": (25, "cedabf0740aa"), "H1-swap": (20, "1727155f65dc"), "H2-bubble": (29, "27fca6ee1b6a"), "H3-drywipers": (20, "ed406e2d7be1"), "H4-loop": (23, "0ef3d4abaf3f"),
}


def test_every_shot_declares_its_parts_and_the_lists_are_the_agreed_ones():
    assert {k.split("/")[0] for k in tl.MANIFEST} == {s["label"] for s in tl.SHOTS} and all(tl.MANIFEST.values())
    now = {k: (len(v), hashlib.sha256("\n".join(sorted(v)).encode()).hexdigest()[:12]) for k, v in tl.MANIFEST.items()}
    assert now == LISTS, {k for k in now if now[k] != LISTS.get(k)}
    known = set(MK.parts()) | set(C.parts())
    assert set().union(*tl.MANIFEST.values()) <= known, "no list names a part that does not exist"
    for key, parts in tl.MANIFEST.items():
        street = key in tl.IN_STREET
        assert set(parts) <= set(C.parts() if street else MK.parts()), f"{key} mixes the street and the bench"


def test_what_is_placed_is_the_shots_list_on_every_frame():
    """No part more, no part less, from the first frame after a cut to the last one before the next."""
    for st in every_frame():
        assert set(sim.pose(st)) == tl.MANIFEST[st["list"]] == set(st["parts"]), (st["frame"], st["segment"])
        assert st["list"] in tl.manifest_keys(st["segment"])


@functools.lru_cache(maxsize=None)
def frames_to_switch():
    """Both sides of every cut (and of the dive's hidden one), and one frame inside every shot."""
    rows, out = every_frame(), set()
    for a, b in zip(rows, rows[1:]):
        if a["list"] != b["list"] or a["segment"] != b["segment"]:
            out |= {a["frame"], b["frame"]}
    return sorted(out | {f for f, _ in tl.still_frames()} | {0, tl.frame_count() - 1})


def test_the_renderer_switches_on_that_list_and_nothing_else(monkeypatch):
    """render_rain_sensor_film.pose_only itself, run on objects that only remember whether they are hidden: after every cut exactly the shot's list is on."""
    from benchmarks.rain_sensor import render_rain_sensor_film as R

    class Thing(dict):
        def __init__(self, name):
            super().__init__()
            self.name, self.hide_render, self.matrix_world = name, False, None  # (on, as Blender makes it: whoever does not switch it off shows it)

    objs = {n: Thing(n) for n in (*MK.parts(), *C.parts())}
    fake = MagicMock()
    fake.reshape.return_value, fake.gone.return_value, fake.seen_through.return_value = (), set(), set()
    monkeypatch.setattr(R, "TS", fake, raising=False)
    for name in ("bpy", "c", "Vector", "Matrix", "world_to_camera_view"):
        monkeypatch.setattr(R, name, MagicMock(), raising=False)
    monkeypatch.setattr(R, "replace", lambda row, **k: row)
    ctx = dict(objs=objs, sc=MagicMock(), cam=MagicMock(), light=None, lamps=None, cabin=None, realism=MagicMock(), arrays={}, local={}, shown=[])
    for f in frames_to_switch():
        st = tl.frame_state(f)
        R.pose_only(ctx, st)
        on = {n for n, o in objs.items() if not o.hide_render}
        assert on == tl.MANIFEST[st["list"]] == {o.name for o in ctx["shown"]}, (f, st["segment"], sorted(on ^ tl.MANIFEST[st["list"]])[:4])
    body = RENDERER[RENDERER.index("def pose_only("):RENDERER.index("def _aim(")]
    assert "P = sim.pose(st)" in body and "on = name in P" in body and "hide_render = not on" in body, "one source of truth: the pose places the list, the renderer draws what is placed"
    assert 'info["shows"] = sorted(o.name for o in ctx["shown"])' in RENDERER, "and every record says what was really on"


def test_a_part_that_sticks_out_of_another_shot_is_found():
    """The assembly and the review stills hold every rendered frame against the list (film.parts_list)."""
    from benchmarks.rain_sensor import assemble_rain_sensor_film as film

    def record(f, **more):
        st = tl.frame_state(f)
        return dict(frame=f, segment=st["segment"], parts=[dict(shows=sorted(tl.MANIFEST[st["list"]]), list=st["list"], **more)])

    good = [record(f) for f in frames_to_switch()]
    assert film.parts_list(good)["status"] == "PASS"
    for spoil in (lambda p: p["shows"].append("Sign plate"), lambda p: p["shows"].append("Chart post"), lambda p: p["shows"].remove(p["shows"][0]), lambda p: p.pop("shows"), lambda p: p.update(list="G2-sensor")):
        rows = json.loads(json.dumps(good))
        spoil(next(r for r in rows if r["segment"] == "B2-beam45")["parts"][0])
        r = film.parts_list(rows)
        assert r["status"] == "FAIL" and "B2-beam45" in r["problems"][0], r


def test_every_shot_is_about_something_on_its_list_and_shows_it():
    """The list, the camera and what happens belong together: the subject is listed, stands in the picture, and is large there."""
    for s in tl.segments():
        mine = shot_rows(s["label"])
        for st in (mine[len(mine) // 2], mine[-1]):
            name = st["subject"][0]
            assert sim.group(st, name), (s["label"], name)
            x0, x1, y0, y1 = say.box01(st, name)
            wide, high = min(1, x1) - max(0, x0), min(1, y1) - max(0, y0)
            assert wide > 0.05 and high > 0.03, (s["label"], name, wide, high)


# ---------------------------------------------------------------- the picture says what the words say: each gate measures it, and a wrong picture fails

FAKES = {
    "wipers that stand": ("A1-hook", lambda r, u: dict(wipe=0.25)),
    "an opening on the bench": ("A1-hook", lambda r, u: dict(set="bench")),
    "a housing that stays shut": ("A2-dive", lambda r, u: dict(sweep=0.0)),
    "a camera that is not struck out": ("B1-notcamera", lambda r, u: dict(slash=0.0)),
    "a lamp that never comes on": ("B1-notcamera", lambda r, u: dict(rise=0.0)),
    "light that stays in the sensor": ("B2-beam45", lambda r, u: dict(reach=0.20)),
    "an angle nobody draws": ("B3-at45", lambda r, u: dict(angle=0.0)),
    "a dry face that lets the light out": ("B4-mirror", lambda r, u: dict(reach=tl.TO_FACE)),
    "a mirror with a drop on it": ("B4-mirror", lambda r, u: dict(drop1=1.0)),
    "a detector that gets nothing": ("B5-photodiode", lambda r, u: dict(level=0.0)),
    "a drop that never comes": ("C1-drop", lambda r, u: dict(drop1=0.0)),
    "light that does not bend out": ("C2-bends", lambda r, u: dict(leak_reach=0.2)),
    "an angle that stays at 41.3": ("C3-angle", lambda r, u: dict(arc=G.DRY)),
    "a ray that is still held at 62": ("C4-41to62", lambda r, u: dict(ray45=1.0)),
    "an angle that stops at 50": ("C4-41to62", lambda r, u: dict(arc=50.0)),
    "a way back as bright as before": ("C5-45fail", lambda r, u: dict(back=0.92)),
    "a way back that comes up again": ("C5-45fail", lambda r, u: dict(back=r["back"] + 0.1 * (u > 0.95))),
    "a line that does not fall": ("D1-less", lambda r, u: dict(level=0.92)),
    "light that is brighter again after the cut": ("D1-less", lambda r, u: {k: 0.66 - 0.56 * u for k in ("back", "home", "level")}),
    "a line that rises again": ("D1-less", lambda r, u: dict(level=0.9 - 0.7 * u if u < 0.9 else 0.5)),
    "wipers that keep their speed": ("D2-faster", lambda r, u: dict(rate=tl.WIPES / tl.film_seconds())),
    "a night without sun": ("E1-sunlight", lambda r, u: dict(sun_reach=0.0)),
    "eight in ten": ("E1-sunlight", lambda r, u: dict(beads=min(r["beads"], 8.0))),
    "a lamp as bright as the sun": ("E2-photons", lambda r, u: dict(home=1.0)),
    "a lamp that burns on": ("E3-pulse", lambda r, u: dict(packets=(-1.0,) * MK.PACKETS, windows=())),
    "a sun that stays on the chart": ("E4-cancel", lambda r, u: dict(wash_lit=1.0)),
    "a sensor that stays on the glass": ("F1-air", lambda r, u: dict(shift=G.PAD_T)),
    "a gap that lets the light through": ("F1-air", lambda r, u: dict(inside=1.0)),
    "a last tenth of the light still in the glass": ("F1-air", lambda r, u: dict(inside=0.10, back=0.08, home=0.08)),
    "light in the glass until the gap is open": ("F1-air", lambda r, u: dict(back=float(u < 0.1))),
    "a spark on the glass where no light comes": ("F1-air", lambda r, u: dict(spot=0.4)),
    "a gap in which nothing happens": ("F1-air", lambda r, u: dict(stray=0.0, fault=0.0)),
    "a pad that is left out": ("F2-pad", lambda r, u: dict(pad_y=-9.5)),
    "bubbles that stay": ("F2-pad", lambda r, u: dict(pressed=0.3)),
    "light that is back before the air is out": ("F2-pad", lambda r, u: {k: tl.ramp(r["t"], tl.word_at(7, "presses") + 0.26, tl.word_at(7, "presses") + 0.60) for k in ("inside", "back", "home")}),
    "a name over a broken way": ("G1-tir", lambda r, u: dict(back=0.2)),
    "a name over an empty housing": ("G2-sensor", lambda r, u: dict(parts=frozenset(r["parts"]) - {"Board"})),
    "new glass without a bubble": ("H1-swap", lambda r, u: dict(bubble=0.0)),
    "the old glass": ("H1-swap", lambda r, u: dict(glass_y=0.0)),
    "a pane that runs past its place and comes back": ("H1-swap", lambda r, u: dict(glass_y=26.0 * (1 - u) * math.cos(9 * u))),
    "a sensor that does not wait for the glass": ("H1-swap", lambda r, u: dict(shift=-5.0 * (1 - tl.ramp(u, 0.0, 0.7)))),
    "a bubble before the gel is on the glass": ("H1-swap", lambda r, u: dict(bubble=0.55)),
    "a bubble that does no harm": ("H2-bubble", lambda r, u: dict(back=1.0)),
    "rain on the dry day": ("H3-drywipers", lambda r, u: dict(wet_day=True)),
    "a last picture with a card": ("H4-loop", lambda r, u: dict(card="45\u00b0")),
    "a last picture in the sun": ("H4-loop", lambda r, u: dict(wet_day=False)),
}


@pytest.mark.parametrize("name", FAKES)
def test_a_wrong_picture_fails_its_gate(name):
    label, fake = FAKES[name]
    rows = [dict(r) if r["segment"] == label else r for r in every_frame()]
    for r in rows:
        if r["segment"] == label:
            r.update(fake(r, r["u"]))
            r["events"] = tl.events(r)
    assert any(p.startswith(label) for p in tl.visible_action(rows)["problems"]), name


# ---------------------------------------------------------------- the light's way


def test_the_light_keeps_to_snells_law_at_every_face():
    """Worked out, not drawn by eye: through lens block, gel and glass to the outer face, where it stands at 45 degrees."""
    way = G.way()
    runs = np.diff(way, axis=0)
    angle = [math.degrees(math.atan2(abs(d[0]), d[1])) for d in runs]
    n = [G.N_LENS, G.N_LENS, G.N_GEL, G.N_GLASS]
    assert angle[-1] == pytest.approx(45.0, abs=0.01)
    for a, b, p, q in zip(angle[1:], angle[2:], n[1:], n[2:]):
        assert p * math.sin(math.radians(a)) == pytest.approx(q * math.sin(math.radians(b)), rel=2e-3), "n sin(angle) is kept"
    assert way[-1].tolist() == [0.0, 0.0] and way[-2][1] == -G.GLASS_T, "it lands in the middle of the outer face"
    assert G.DRY < 45.0 < G.WET, "held in by air, let out by water"


def test_light_is_shared_out_not_made():
    """What a drop lets out is gone from the way back; the detector never gets more than there was."""
    for label in ("C1-drop", "C2-bends", "C5-45fail", "D1-less"):
        rows = shot_rows(label)
        assert all(r["back"] <= 1.0 and r["home"] == r["back"] for r in rows), label
        for a, b in zip(rows, rows[1:]):
            assert b["back"] <= a["back"] + 1e-9 and (b["leak"] >= a["leak"] - 1e-9), (label, b["frame"])
    rows = shot_rows("D1-less")
    steps = [r["level"] for r in rows]
    assert steps == [r["back"] for r in rows], "the chart shows the light that comes back"
    between = [r["level"] for r in rows if tl.second_drop() + 0.16 <= r["t"] <= tl.third_drop()]
    assert steps[0] == pytest.approx(0.40) and between and between == pytest.approx([0.25] * len(between)) and steps[-1] == pytest.approx(0.10), "a step down for every drop"


def test_the_light_that_comes_back_runs_on_over_the_cut():
    """C5 ends with two fifths of it and D1 begins with them (the first review: 0.18, then 0.66, 3.7 times as bright in one frame)."""
    end, begin = shot_rows("C5-45fail")[-1], shot_rows("D1-less")[0]
    assert (end["frame"], begin["frame"]) == (510, 511)
    assert begin["level"] == pytest.approx(end["back"], abs=1e-6)
    for k in ("back", "home", "leak", "leak_reach", "spot", "drop1"):
        assert begin[k] == pytest.approx(end[k], abs=1e-6), k
    fall = [r["back"] for label in ("C1-drop", "C2-bends", "C5-45fail", "D1-less") for r in shot_rows(label)]
    assert fall[0] == 1.0 and fall[-1] == pytest.approx(0.10) and np.diff(fall).max() <= 1e-6, "from the first drop to the third it only falls, over every cut"
    assert min(r["back"] for r in every_frame() if r["events"]["lost"]) < 0.5 and not any(r["events"]["lost"] for r in shot_rows("C2-bends"))


def test_the_drawn_angle_is_the_numbers():
    a = [r["arc"] for r in every_frame() if r["segment"] in ("C3-angle", "C4-41to62")]
    assert a[0] == pytest.approx(G.DRY) and a[-1] == pytest.approx(G.WET) and np.diff(a).min() >= 0
    assert max(np.diff(a)) < 0.8, "it swings, it does not jump"
    past = next(r for r in every_frame() if r["segment"] == "C3-angle" and r["arc"] > 45.0)
    after = [r["ray45"] for r in every_frame() if r["segment"] == "C3-angle" and r["frame"] > past["frame"] + 9]
    assert after and max(after) < 0.05, "once the angle is past 45 degrees the ray gets out"


def test_where_the_angle_was_stays_marked():
    """On "41 to 62" both can be seen: the old limit stays as a thin broken line in the same mark (no part more), and the edge goes on from it."""
    plain, marked = MK.fan(0.0, 4.35, 60.0), MK.fan(0.0, 4.35, 60.0, was=G.DRY)
    extra = np.asarray(marked[0])[len(plain[0]):]
    at = np.degrees(np.arctan2(-extra[:, 0], -extra[:, 2]))
    mid = extra.reshape(-1, 4, 3).mean(1)
    assert len(mid) == 7 and np.degrees(np.arctan2(-mid[:, 0], -mid[:, 2])) == pytest.approx([G.DRY] * 7, abs=0.05) and np.hypot(extra[:, 0], extra[:, 2]).max() < 4.36 and np.abs(at - G.DRY).max() < 9
    assert marked[2][len(plain[1]):] == [1] * 7, "drawn as its edge is"
    assert len({len(MK.fan(0.0, 4.35, q, was=G.DRY)[0]) for q in (G.DRY, 45.0, 54.6, G.WET)}) == 1, "one net for every angle"
    for f in (383, 400, 420, 458):
        st = tl.frame_state(f)
        assert len(sim.points_of(st, "Sector wet")) == len(plain[0]) + 28 and len(sim.points_of(st, "Sector dry" if f < 415 else "Sector wet")) >= len(plain[0]), f


def test_air_lets_nothing_out_of_the_block():
    """At a gap the 45 degree light turns back inside the lens block: 44.4 degrees there, and its clear plastic (1.53) against air holds from 40.8 on."""
    held = math.degrees(math.asin(1 / G.N_LENS))
    assert held < G.IN_LENS and round(held, 1) == 40.8, "so F1's light is drawn lost at the gap"
    rows = shot_rows("F1-air")
    assert [r["frame"] for r in rows] == list(range(788, 821))
    for r in rows:
        assert (r["inside"], r["back"], r["home"], r["spot"]) == (0.0, 0.0, 0.0, 0.0), (r["frame"], "no light in the glass, none that comes back, none that lands: from the first frame on")
        assert not r["pad"] and r["rise"] == 1.0 and r["stray"] > 0.8 and r["fault"] > 0.75 and {"Gap light", "Gap rays"} <= r["parts"], (r["frame"], "it strikes the block's top face and is thrown about there")
        assert all(sim.colour(r, n)[1] == 0.0 for n in ("Beam glass", "Beam back", "Beam home", "Landing")), "and nothing else of it is drawn"


@pytest.mark.parametrize("pad", [True, False])
def test_the_way_in_and_the_way_back_meet_wherever_the_sensor_stands(pad):
    """One point of the glass's outer face, for a sensor in its seat, below it or coming off it (the first review: 5.55 mm of nothing between the two arms, and a spark in it)."""
    middle = lambda pair: (pair[0] + pair[1]) / 2  # noqa: E731
    for shift in (-5.0, -3.2, -1.45, -0.9, -0.3, 0.0, 0.4, 0.92, 2.37):
        inn, out, home = (MK._piece(n, shift, pad) for n in ("Beam glass", "Beam back", "Beam home"))
        assert middle(inn[-1]) == pytest.approx(middle(out[0]), abs=1e-9) and middle(inn[-1])[1] == 0.0, (shift, "on the outer face")
        assert middle(out[-1]) == pytest.approx(middle(home[0]), abs=1e-9), (shift, "and on at the block's top")
        for a, b in zip(inn[-1], out[0]):
            assert a == pytest.approx(b, abs=1e-9), (shift, "both of the band's edges")
        down, up = np.diff([middle(q) for q in out], axis=0)[0], np.diff([middle(q) for q in inn], axis=0)[-1]
        assert abs(down[0]) == pytest.approx(abs(up[0])) and down[1] < 0 < up[1] and down[0] > 0, (shift, "turned back as in a mirror")
        st = {**tl.REST, "shift": shift, "pad": pad}
        assert sim.bench_moves(st)["Landing"][0][0] == pytest.approx(middle(inn[-1])[0]), "where the light lands is where the glow is"
    assert MK.lands() == 0.0 and MK._piece("Beam back", 0.0, True)[0][0].tolist() == [-MK.FOOT, 0.0], "in its seat nothing has moved"


def test_the_light_is_back_when_the_last_bubble_is_gone():
    """F2: none of it while there is air in the gel (f850, f859), all of it at the end (the first review: 97 percent at f850)."""
    rows = shot_rows("F2-pad")
    by = {r["frame"]: r for r in rows}
    for r in rows:
        assert r["inside"] == r["back"] == r["home"] and r["spot"] == pytest.approx(0.75 * r["back"])
    assert all(by[f][k] == 0.0 for f in (850, 859) for k in ("inside", "back", "home", "spot")) and by[850]["pressed"] < 0.5
    rises = [b["t"] for a, b in zip(rows, rows[1:]) if b["back"] > a["back"] + 1e-6]
    assert tl.word_at(7, "out") - 0.10 <= rises[0] and rises[-1] <= tl.word_at(7, "out") + 0.16 + 1 / tl.FPS, "it comes up on the word 'out'"
    assert by[862]["back"] == 0.0 and by[868]["back"] > 0.9 and np.diff([r["back"] for r in rows]).min() >= 0 and rows[-1]["back"] == 1.0
    wide = lambda r: np.ptp(sim.points_of(r, "Bubbles").reshape(len(MK.BUBBLES), -1, 3)[:, :, 0], axis=1) / G.K  # (mm, each bubble)  # noqa: E731
    assert wide(by[850]).min() > 1.0 and (wide(by[859]) > 1.0).sum() == 5 and wide(by[868]).max() < 0.1, "seven bubbles at f850, five at f859, none any more once the light is back"
    assert all(r["back"] < 0.02 for r in rows if (wide(r) > 1.0).sum() > 1) and all(r["back"] < 0.5 for r in rows if wide(r).max() > 1.0), "it waits for all but the last, and is whole when that one has gone too"


def test_the_leak_is_a_short_strip_without_a_fold():
    """A drop is a lens: the rays it lets out run together and cross. The strip's edges are their envelope, each ray with its own small spread, and it ends where they have met."""
    assert MK.LEAK_AIR == 5.5 and 0 < MK.LEAK_SPREAD < 8
    skin, end = MK.WET_ROWS - 1, MK.WET_ROWS + MK.AIR_ROWS - 1
    turn = lambda u, v: u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]  # noqa: E731

    def cells(P):
        a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
        return np.concatenate([turn(b - a, c - a).ravel(), turn(c - a, d - a).ravel()])

    shown = {tuple(round(v, 4) for v in sim.leak_of(st)) for st in every_frame() if st["leak_reach"] > 0}
    assert (2.4, 1.9) in shown
    for a, h in shown:
        P, rays = MK.leak_strip(0.0, a, h), MK.leak_rays(0.0, a, h)
        assert cells(P).min() > 0, (a, h, "no cell of the strip is turned over")
        assert cells(rays).min() < 0, "(as they would be from ray to ray)"
        assert np.array_equal(P[:, : skin + 1], rays[:, : skin + 1]), "in the water nothing is changed"
        mid = P[MK.COLS // 2]
        assert np.linalg.norm(mid[end] - mid[skin]) == pytest.approx(5.5, abs=0.05) and np.linalg.norm(rays[:, end] - rays[:, skin], axis=1) == pytest.approx([5.5] * MK.COLS)
        o, d = rays[MK.COLS // 2, skin], (rays[MK.COLS // 2, end] - rays[MK.COLS // 2, skin]) / 5.5
        n = np.array([d[1], -d[0]])
        for j in (MK.WET_ROWS + 4, end):  # the edges: the outermost rays at that distance
            for i, side in ((0, -1), (-1, 1)):
                s = (P[i, j] - o) @ d
                at = []
                for r in rays:
                    out, go = s - (r[skin] - o) @ d, r[end] - r[skin]
                    at.append(side * ((r[skin] - o) @ n + (go @ n) / (go @ d) * out) + math.tan(math.radians(MK.LEAK_SPREAD)) * out)
                assert side * ((P[i, j] - o) @ n) == pytest.approx(max(at), abs=1e-6), (a, h, i, j)
        wide = np.linalg.norm(P[-1, skin:] - P[0, skin:], axis=1)
        assert wide.min() > 0.55 * wide[0] and wide.max() < 1.02 * wide[0], "it narrows a little and comes to no point"
    V = np.asarray(MK.verts("Leak"))
    assert np.ptp(V[:, 0]) < 9.0 and V[:, 2].max() < 5.0, "shorter than it was (9 mm in the air)"


def test_the_leak_has_a_light_of_its_own():
    """Round and soft where it ends; the lamp's own band keeps its sharp head."""
    made = lambda key: re.search(rf'"{key}": _beam\(([^)]*)\)', SET)[1]  # noqa: E731
    own = made("glow leak")
    assert own.startswith('"Mark: leaking light"') and "soft_end=0.55" in own and "lead=0.15" in own and 0 < float(re.search(r"blunt=([\d.]+)", own)[1]) <= 0.15 and made("glow beam") == '"Mark: lamp light"'
    body = SET[SET.index("def _beam("):SET.index("def _blob(")]
    assert "soft_end=0.0, lead=0.025, blunt=0.0):" in body and "0.0, -lead)" in body and body.count("0.025") == 1 and "if blunt:" in body, "nothing of this touches the lamp's band"
    of = {n: row[2] for n, row in MK.parts().items()}
    assert of["Leak"] == ("glow leak",) and [n for n, m in of.items() if "glow leak" in m] == ["Leak"] and all(of[n] == ("glow beam",) for n in MK.PIECES)
    said = MK.leak_said()
    share, across = said["share"].reshape(-1, MK.COLS), said["across"].reshape(-1, MK.COLS)
    assert share[-1, MK.COLS // 2] == 1.0 and np.all(np.diff(share, axis=0) > 0) and np.all(share[-1] >= 1.0), "all of its end has faded out"
    assert np.all(share[5:, 0] > share[5:, MK.COLS // 2] * 1.05) and across[0, 0] == -1.0, "its edges end before its middle: round"
    assert tl.STUB == shot_rows("C1-drop")[-1]["leak_reach"] == shot_rows("C2-bends")[0]["leak_reach"] and shot_rows("C2-bends")[-1]["leak_reach"] == 1.0


# ---------------------------------------------------------------- new glass: the pane comes in along its jaws and stands still, then the sensor goes up to it


def placed(st, name):
    """A part's points in the bench's own millimetres, as they stand in this frame."""
    M = sim.pose(st)[name]
    return (sim.points_of(st, name) @ M[:3, :3].T + M[:3, 3]) / G.K


def lining():
    """The rubber of the jaws: its points."""
    V, F, S = G.glass_stand()
    return np.asarray(V)[sorted({i for f, k in zip(F, S) if k == 1 for i in f})]


def test_the_new_pane_is_held_by_the_jaws_on_every_frame():
    """(a) No frame with a pane in the air: both its ends are in the grooves, a hair from the lips that carry and hold it."""
    rubber = lining()
    lo, hi = rubber[:, 1].min(), rubber[:, 1].max()
    low, high = rubber[rubber[:, 2] < -2.5][:, 2].max(), rubber[rubber[:, 2] > -2.5][:, 2].min()
    assert (lo, hi) == pytest.approx((12.4, 33.6)) and low == pytest.approx(-G.GLASS_T - G.LIFT) and high == pytest.approx(G.LIFT)
    for st in shot_rows("H1-swap"):
        V = placed(st, "Glass")
        assert V[:, 2].min() == pytest.approx(-G.GLASS_T, abs=1e-6) and V[:, 2].max() == pytest.approx(0.0, abs=1e-6), (st["frame"], "it neither falls nor tips")
        assert min(V[:, 1].max(), hi) - max(V[:, 1].min(), lo) >= 7.0, (st["frame"], "mm of both ends in the jaws")
        assert np.abs(V[:, 0]).max() == pytest.approx(G.GLASS_X, abs=1e-6)
        here = {(j["a"], j["b"]) for j in sim.joints(st)}
        assert {("glass", "stand"), ("feet", "glass"), ("springs", "feet"), ("post", "sleeve"), ("case", "post"), ("pad", "lenses")} <= here and sim.free(st) == (), "and the contact gate asks for it"


def test_the_new_pane_stands_still_on_its_word_and_the_sensor_goes_up_after_it():
    """(b) The pane is in its place at 'windshield' and stays there; (c) only then the sensor moves, and it is seated 0.41 s later, inside the word; the springs and the bubble follow."""
    rows, word = shot_rows("H1-swap"), tl.word_at(9, "windshield")
    seated = word + tl.SEATING
    assert [r["frame"] for r in rows] == list(range(975, 1008)) and word == pytest.approx(41.291, abs=1e-3) and seated == pytest.approx(41.70, abs=0.002) and seated < tl.word_end(9, "windshield")
    y, up = np.array([r["glass_y"] for r in rows]), np.array([r["shift"] for r in rows])
    came = [r for r in rows if r["t"] < word]
    assert all(r["glass_y"] > 0.05 and r["shift"] == -tl.LOWERED for r in came) and len(came) == 16, "while the glass comes the sensor waits"
    assert np.all(np.diff(y[:17]) < 0) and np.all(y[16:] == 0.0) and rows[16]["frame"] == 991, "one even way, and no step further"
    assert np.all(np.diff(up) >= 0) and np.abs(np.diff(y)).max() < 2.5 and np.diff(up).max() < 1.0, "nothing jumps"
    for r in rows:
        done = r["t"] >= seated - 1e-9
        assert (r["shift"] == 0.0) == done == r["events"]["seated"], r["frame"]
        if not done:
            assert r["spring"] == 24.0 and r["bubble"] == 0.0, (r["frame"], "first the seat, then the springs and the bubble")
    assert next(r["frame"] for r in rows if r["events"]["seated"]) == 1001
    assert rows[-1]["spring"] == 0.0 and rows[-1]["bubble"] == 0.55 == shot_rows("H2-bubble")[0]["bubble"]


def test_nothing_crosses_while_the_glass_is_changed():
    """(d) The pane and what is glued to it move along y only and the sensor along z only: as long as every pair of them keeps clear across (x) or in height (z), nothing can cross,
    wherever the two are on their ways. (The renderer measures the same on the meshes, frame by frame.)"""
    moving = ("Glass", "Feet", "Spring screws", "Spring left", "Spring right")
    still = ("Case", "Lenses", "Pad", "Lamp", "Detector", "Cradles", "Board", "Chip", "Board screws", "Sensor post")
    assert set(moving) == set(sim.PANE) and set(moving) | set(still) | {"Bench", "Backdrop", "Glass stand", "Post sleeve", "Bubble"} == tl.MANIFEST["H1-swap"], "every part of the shot is looked at"
    jaws = [np.asarray(q, float) * (s, 1) for s in (1, -1) for q in ([(57.4, 1.0), (57.4, G.LIFT), (60.0 + G.LIFT, G.LIFT), (60.0 + G.LIFT, -5.0 - G.LIFT), (57.4, -5.0 - G.LIFT), (57.4, -6.0), (60.88, -6.0), (60.88, 1.0)],)]
    assert {tuple(np.round(q, 6)) for q in np.abs(lining()[:, [0, 2]])} >= {tuple(np.round(np.abs(q), 6)) for q in jaws[0]}, "(the jaws' own section)"
    for st in shot_rows("H1-swap"):
        fixed = {n: placed(st, n) for n in still}
        for n in moving:
            V = placed(st, n)
            for half in ([V[V[:, 0] < 0], V[V[:, 0] > 0]] if n != "Glass" else [V]):
                if not len(half):
                    continue
                for m, W in fixed.items():
                    across = max(half[:, 0].min() - W[:, 0].max(), W[:, 0].min() - half[:, 0].max())
                    over = max(half[:, 2].min() - W[:, 2].max(), W[:, 2].min() - half[:, 2].max())
                    if n.startswith("Spring ") and n != "Spring screws" and m == "Case" and st["spring"] < 24.0:  # (the springs swing in under the housing's shoulders: F2's own movement)
                        line = G._case_line() + (0, st["shift"])
                        from benchmarks.rain_sensor import rain_sensor_cut as cut
                        assert not cut.inside(half[:, [0, 2]], cut.shifted(line if cut.area(line) > 0 else line[::-1], 0.02)).any(), (st["frame"], n, m)
                        continue
                    assert max(across, over) > 0, (st["frame"], n, m, across, over)
            if n == "Glass":
                edge = np.array([(x, z) for x in np.linspace(-G.GLASS_X, G.GLASS_X, 601) for z in (0.0, -G.GLASS_T)] + [(s * G.GLASS_X, z) for s in (1, -1) for z in np.linspace(-G.GLASS_T, 0.0, 41)])
                from benchmarks.rain_sensor import rain_sensor_cut as cut
                assert not any(cut.inside(edge, q if cut.area(q) > 0 else q[::-1]).any() for q in jaws), "the pane's section stands in the groove, not in the rubber"
            else:
                assert np.abs(V[:, 0]).max() < 54.0, (n, "clear of the stand")


def test_the_pane_really_moves_and_ends_where_it_is_in_every_other_shot():
    """(e) And the camera shows it: the way it comes, the jaw it comes in, and a sensor that is all in the picture."""
    rows = shot_rows("H1-swap")
    first, rest, last = rows[0], rows[16], rows[-1]
    at = lambda st, n: sim.pose(st)[n]  # noqa: E731
    assert at(first, "Glass")[1, 3] / G.K > 20.0 and not np.allclose(at(first, "Glass"), at(last, "Glass"))
    seat = tl.frame_state(950)
    assert seat["segment"] == "G2-sensor"
    for n in sim.PANE:
        assert np.array_equal(at(last, n), at(seat, n)) and np.array_equal(at(rest, n), at(last, n)), (n, "where it always is")
    assert all(r["glass_y"] == 0.0 for r in every_frame() if r["segment"] != "H1-swap"), "no other shot moves it"
    px = lambda st, V: say.project(st["cam"], V * G.K)[0]  # noqa: E731
    foot = [px(st, placed(st, "Feet")[placed(st, "Feet")[:, 0] < 0]).mean(0) for st in (first, rest)]
    assert np.linalg.norm(foot[1] - foot[0]) > 200, "the left foot goes more than a sixth of the picture's width"
    for st in rows:
        jaw = px(st, lining()[lining()[:, 0] < 0])
        assert ((jaw > 0) & (jaw < (1080, 1920))).all(1).mean() > 0.5, (st["frame"], "the jaw that holds the pane is in the picture")
        for n, V in (("Pad", placed(st, "Pad")), ("the housing's sawn front", placed(st, "Case")[placed(st, "Case")[:, 1] < 0.5])):
            q = px(st, V)
            assert q.min() > 0 and q[:, 0].max() < 1080, (st["frame"], n)


# ---------------------------------------------------------------- the lens


def test_the_lens_does_not_jump(monkeypatch):
    """From one frame of a shot to the next the lens opens or closes by no more than the dive needs (the first review: f/2.25, f/9.6, f/22 in C1's first five frames, on a drop that had only begun to be there)."""
    from benchmarks.rain_sensor import assemble_rain_sensor_film as film
    from benchmarks.rain_sensor import render_rain_sensor_film as R

    rows = every_frame()
    stops = [R.aperture(st)["fstop"] for st in rows]
    steps = {b["frame"]: max(p, q) / min(p, q) for a, b, p, q in zip(rows, rows[1:], stops, stops[1:]) if a["list"] == b["list"] and a["segment"] == b["segment"]}
    assert max(steps.values()) <= film.LENS_STEP == 1.5 and max(steps, key=steps.get) in range(62, 73), "the greatest is the dive's"
    assert max(v for f, v in steps.items() if rows[f]["segment"] != "A2-dive") < 1.06, "and nowhere else does the picture behind the subject breathe"
    assert stops[321:349] == [22.0] * 28, "C1, from its first frame"
    assert [stops[f] for f in (0, 69, 1067, 1148)] == pytest.approx([3.56, 15.01, 3.73, 3.56], abs=0.01), "the accepted pictures' own"
    assert all(R.aperture(st)["focus_m"] > 0.1 for st in rows[::40]) and "focus_box(ctx[\"points\"][st[\"subject\"][0]], st[\"cam\"][\"loc\"])" in RENDERER, "and the renderer's lens reads the same box"
    monkeypatch.setattr(R, "LEAST", 0.0)
    bare = [R.aperture(rows[f])["fstop"] for f in range(321, 327)]
    assert bare[0] < 3 and max(b / a for a, b in zip(bare, bare[1:])) > 2, "without a least size the jump is back, and is seen"


def test_the_assembly_finds_a_lens_that_jumps():
    from benchmarks.rain_sensor import assemble_rain_sensor_film as film

    record = lambda f, n, seg="C1-drop": dict(frame=f, segment=seg, parts=[dict(list=seg, realism=dict(dof=dict(fstop=n)))])  # noqa: E731
    assert film.quality([record(f, 22.0) for f in range(321, 330)])["status"] == "PASS"
    jump = film.quality([record(321, 2.25), record(322, 2.25), record(323, 2.25), record(324, 9.6), record(325, 22.0)])
    assert jump["status"] == "FAIL" and len(jump["problems"]) == 2 and "f/2.25 to f/9.6" in jump["problems"][0]
    assert film.quality([record(320, 7.0, "B5-photodiode"), record(321, 22.0)])["status"] == "PASS", "a cut may change it"
    assert film.quality([record(321, 2.25), record(325, 22.0)])["status"] == "PASS", "stills that are not neighbours say nothing"
    assert film.quality([dict(record(321, 22.0), parts=[dict(list="C1-drop")])])["status"] == "FAIL", "and every frame still has to have gone through the pass"


def test_the_assembly_reads_visible_action_from_the_renders_own_records():
    """The half-size review hands film.visible_action the renderer's frame records: each part's telemetry, with no list of parts (the timeline's state is
    not in them). The gate lays the record over the state the timeline gives that frame, so the cut's own gates read it (EP.82, EP.83 and the first review: KeyError 'parts')."""
    from benchmarks.rain_sensor import assemble_rain_sensor_film as film

    written = ("t", "cam", "set", "segment", "list", "u", "card", "events", "props", "wipe", "rain", "wet_day", *tl.ACTS)
    measured = dict(shows=sorted(tl.MANIFEST), points={}, subject_box=[0.0, 0.0, 1.0, 1.0], show=None, part=None, part_box=[0.0, 0.0, 1.0, 1.0],
                    part_visible=1.0, clips=[], gaps=[], realism={}, sha256="0" * 64)
    frames = [dict(frame=r["frame"], segment=r["segment"], parts=[dict({k: r[k] for k in written}, **measured)]) for r in every_frame()]
    assert "parts" not in frames[0]["parts"][0] and "events" in frames[0]["parts"][0]
    assert film.visible_action(frames, tl.segments()) == {"status": "PASS", "problems": []}


# ---------------------------------------------------------------- loop and strobe


def test_the_loop_meets_itself():
    n = tl.frame_count()
    first, last = every_frame()[0], every_frame()[-1]
    assert (tl.WIPES, tl.BEATS) == (43, 86) and isinstance(tl.WIPES, int), "whole cycles of the wipers and of the rain over the film"
    assert round(tl.film_seconds() / tl.WIPES, 2) == 1.11, "a cycle about every 1.1 seconds"
    assert (last["wipe"] + tl.WIPES / n) % 1.0 == pytest.approx(first["wipe"]) and (last["rain"] + tl.BEATS / n) % tl.BEATS == pytest.approx(first["rain"] % tl.BEATS, abs=1e-9), "the last frame is the step before frame 0"
    assert first["cam"]["loc"] == last["cam"]["loc"] and first["cam"]["target"] == last["cam"]["target"] and first["cam"]["lens"] == pytest.approx(last["cam"]["lens"], rel=1e-3)
    assert first["parts"] == last["parts"] and first["wet_day"] and last["wet_day"] and last["card"] is None and first["card"] == "45\u00b0"
    assert tl.beside(n - 1, n)[0] == 0 and tl.beside(0, -1)[0] == n - 1, "and the blur across the seam reads the neighbour there"


def test_nothing_strobes():
    r = gate("no_strobe")
    assert max(r["share"].values()) <= sim.STEP_SHARE == 0.25 and r["swing_deg"] <= 0.8
    assert tl.FPS / tl.PULSE_FRAMES <= 3.0, "the lamp flashes three times a second at most"


# ---------------------------------------------------------------- stills and requests


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert {label for _, label in frames} == {s["label"] for s in tl.segments()}
    assert frames[0][0] == 0 and frames[1][0] == 1 and frames[-1][0] == tl.frame_count() - 1
    assert all(tl.frame_state(f)["segment"] == label for f, label in frames)


def test_the_still_check_asks_for_this_cut():
    request = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    if request["renderer"].endswith("render_rain_sensor_film.py"):
        assert set(request["frames"]) == {f for f, _ in tl.still_frames()} | {0, 1}
        assert request["prepare"] == ["benchmarks.rain_sensor.rain_sensor_assets"] and request["fx"] is True and request["trees"] is False
        assert (request["samples"], request["clip_every"], request["board_shards"], request["scan_shards"], request["scan_budget"]) == (8, 24, 4, 3, 360)
        assert not request.get("stills_only", False)


def test_the_review_stills_are_this_cuts():
    from benchmarks.rain_sensor import review_request as rr

    assert set(range(24)) <= set(rr.boundary()) and set(range(tl.frame_count() - 9, tl.frame_count())) <= set(rr.boundary())
    rows = every_frame()
    hidden = next(b["frame"] for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] and a["set"] != b["set"])
    assert {hidden - 2, hidden - 1, hidden, hidden + 1} <= set(rr.dive()) <= set(rr.boundary()) and len(rr.dive()) >= 15, "the dive's own hidden cut too, and the way there"
    path = ROOT / rr.STILLS_PATH
    if path.exists():
        request = json.loads(path.read_text())
        frames = rr.stills(request)
        assert request["samples"] == 32 and request["res_scale"] == 0.5
        if {tl.frame_state(f)["segment"] for f in frames} == set(rr.shots()):  # (the whole film)
            assert set(range(24)) <= set(frames) and set(range(tl.frame_count() - 9, tl.frame_count())) <= set(frames), "the opening and the loop can be measured"


# ---------------------------------------------------------------- the twelve points of the street (P0, shot_plan 3d)


def outdoors(key):
    return re.search(rf'"{key}": (.+?)(?:, "[a-z ]+": |\n)', SET[SET.index("def street_materials"):])[1]


def test_p0_01_the_paint_is_a_lacquer_over_metal():
    body = SET[SET.index("def _paint("):SET.index("GLASS = dict(")]
    assert "metallic" in body.lower() and "coat_weight" in body and "PEEL" in body and "SWELL" in body, "a clear coat of its own with the skin of a sprayed one"
    peel, swell = (dict(re.findall(r"(\w+)=([\d.]+)", re.search(rf"^{n} = dict\((.+?)\)", SET, re.M)[1])) for n in ("PEEL", "SWELL"))
    assert 5e-6 <= float(peel["height"]) * 2 <= 1e-4 and float(peel["strength"]) <= 0.10 and float(swell["height"]) <= 1e-4, "thousandths of a millimetre, no dents"
    V = C.verts("Car body")
    assert len(V) > 20000, "a smooth skin: the front's wave of EP.83 came from too few points"
    assert "car seam" in C.parts()["Car body"][2], "dark gaps between the panels"


def test_p0_02_wet_and_dry_are_one_cars_two_states():
    body = SET[SET.index("def _paint("):SET.index("GLASS = dict(")]
    assert '_w(mt, "Wet")' in body and "_cells(" in body, "drops sit on the paint when it rains"
    assert "DUST" in body, "dust when it does not"
    soaked = set(re.findall(r'\("([a-z ]+)", \([\d., ]+\)\)', SET[SET.index('for k, how in (("tyre"'):SET.index("return {**m, **yard}")]))
    assert {"tyre", "car panel", "alloy", "blade rubber"} <= soaked


def test_p0_03_the_windscreen_is_glass():
    assert re.search(r"GLASS = dict\(transmission_weight=1\.0, ior=1\.5\)", SET) and "def _glass(" in SET and "rained=True" in outdoors("car glass")
    assert "ShaderNodeBsdfRefraction" in SET.split("def _flag_over(")[1].split("\ndef ")[0] and 0.9 <= float(re.search(r"^FLAGGED = ([\d.]+)", SET, re.M)[1]) < 1.0, "the flag takes the mirror off the pane itself"
    pane = SET.split("def _glass(")[1].split("\ndef ")[0]
    assert "Specular IOR Level" not in pane and "_flag_over(mt, b.outputs[0], skin_of, tint) if rained" in pane, "the Principled shader's clear part does not listen to its specular level"
    from benchmarks.rain_sensor import rain_sensor_body as B

    assert B.PANE == 0.0045, "a pane is a slab of its own"
    (V, F, _), *_ = C.parts()["Car glass"]
    middle = np.abs(np.asarray(V, float)[:, 0]) < 1e-6
    assert middle.any() and not [f for f in F if middle[list(f)].all()], "one sheet from side to side: two halves, each closed on its own, showed a dark line down the windscreen, like a pointer from the sensor"
    sides = [tuple(sorted((f[i - 1], f[i]))) for f in F for i in range(len(f)) if middle[f[i - 1]] and middle[f[i]]]
    assert sides and all(sides.count(e) == 2 for e in set(sides)), "and no slit there either"


def test_p0_04_the_cabin_and_the_sensor_behind_the_mirror():
    mats = C.parts()["Car cabin"][2]
    assert {"cabin dark", "seat cloth", "car mirror"} <= set(mats)
    pad, glass = C.verts("Sensor pad"), C.verts("Car glass")
    screen = glass[(glass[:, 1] < 0.02) & (glass[:, 2] > 0.85)]
    assert abs(pad[:, 0]).max() < 0.03 and pad[:, 2].min() > screen[:, 2].min() + 0.6 * np.ptp(screen[:, 2]), "a small black thing high up in the middle of the windscreen"
    w = {True: 1.6, False: 3.0}
    assert re.search(r"CABIN_W = \{True: ([\d.]+), False: ([\d.]+)\}", SET).groups() == (str(w[True]), str(w[False])), "the cabin gets a tenth of the light outside"


def test_p0_05_the_blades_lie_on_the_glass_and_leave_it_clear():
    st = every_frame()[0]
    for name in C.WIPERS:
        assert "blade rubber" in C.parts()[name][2] and {"wipe", } <= set(st)
    assert "def _since(" in SET and "_since(" in SET[SET.index("def _glass("):], "how long ago a blade went over a place decides how wet it is there"
    turns = [C.turn_of("Wiper left", r["wipe"]) for r in shot_rows("A1-hook")]
    assert np.abs(np.diff(turns)).max() < 84.0 * 0.25, "no jump between two frames"
    leans = [C.lean_of(p) for p in (0.1, 0.25, 0.75)]
    assert leans[0] * leans[2] < 0 and abs(leans[1]) > 0.001, "the lip drags behind the blade and turns over with it"
    src = (PACKAGE / "rain_sensor_set.py").read_text()
    assert "name not in sim.SHAPES and name not in C.SHAPES" in src, "the blades and the rain are made anew for every frame (they stood still once)"


def test_p0_06_rain_falls_in_three_depths():
    assert list(C.LAYERS) == ["Rain near", "Rain mid", "Rain far"]
    for name, ((lo, hi), count, (short, long), (thin, wide), _, strength) in C.LAYERS.items():
        assert 0.15 <= short < long <= 0.65 and wide <= 0.012 and 0.10 <= strength <= 0.35 and count >= 200, name
    a, b = (C.rain("Rain mid", v)[0] for v in (0.0, 0.05))
    assert a.shape == b.shape and np.abs(a - b).max() > 0.01, "and it falls"
    assert not set(C.RAIN) & tl.MANIFEST["H3-drywipers"], "none on the dry day"


def test_no_falling_drop_draws_a_line_down_the_picture():
    """The rain is spread before the opening's lens, and the dive and the bonnet shot go in among it. (Review stills, take 2: on frame 69 a drop right before
    the lens stood as a bright line from the sensor down to the picture's foot, like a pointer.) Near the lens it fades out; the opening stays as it was."""
    lo, hi = C.LENS_CLEAR
    assert 'outputs["View Distance"], *C.LENS_CLEAR)' in SET and "ends, clear_of_lens, _w(" in SET
    wet, before, after = [r for r in every_frame() if set(C.RAIN) <= r["parts"]], 0.0, 0.0
    assert {r["segment"] for r in wet} == {"A1-hook", "A2-dive", "D2-faster", "H4-loop"}
    for r in wet:
        for layer in C.RAIN:
            V = C.rain(layer, r["rain"])[0].reshape(-1, 4, 3) + np.array(C.AT)
            foot, top = V[:, :2].mean(1), V[:, 2:].mean(1)
            (a, za), (b, zb) = say.project(r["cam"], foot), say.project(r["cam"], top)
            ends = np.clip(np.stack([a[:, 1], b[:, 1]]), 0, 1920)
            on = (za > 0.05) & (zb > 0.05) & (np.minimum(abs(a[:, 0] - 540), abs(b[:, 0] - 540)) < 540) & (np.ptp(ends, axis=0) > 1)
            off, long = np.linalg.norm((foot + top) / 2 - r["cam"]["loc"], axis=1)[on], np.ptp(ends, axis=0)[on] / 1920
            if r["segment"] in ("A1-hook", "H4-loop"):
                assert off.min(initial=99.0) > hi and long.max(initial=0.0) < 0.16, "the first and the last picture do not change"
            x = np.clip((off - lo) / (hi - lo), 0, 1)
            before, after = max(before, long.max(initial=0.0)), max(after, long[x * x * (3 - 2 * x) > 0.25].max(initial=0.0))
    assert before > 0.9 and after < 0.34, f"the longest streak {before:.2f} of the picture's height without the fade, {after:.2f} with it"


def test_p0_07_the_road_has_pools_when_it_rains():
    assert SET.count("POOLS") >= 2 and "def _road(" in SET and "def _hazed(" in SET, "pools, and haze between the houses"
    assert {"Road", "Pavement", "House near", "House far", "Trees", "Hedge", "Beyond"} <= tl.MANIFEST["A1-hook"]
    assert len(assets.PINS) == 7 and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in assets.PINS.values()), "the sky and the surfaces are pinned"


def test_p0_08_the_car_stands_on_the_road():
    wheels, road = C.verts("Car wheels"), C.verts("Road")
    low = wheels[:, 2].min()
    assert abs(low) < 0.012, f"the tyres end at the road: {low:.4f} m"
    assert road[:, 2].min() > -0.2 and ("car_wheels", "ground") in {(j["a"], j["b"]) for j in C.JOINTS}
    assert "headlamp" not in " ".join(tl.ACTS), "its lamps are off"


def test_p0_09_frame_0_is_the_hook():
    from benchmarks.rain_sensor import rain_sensor_overlay as ov

    st = every_frame()[0]
    assert 0.15 < C.stroke(st["wipe"]) < 0.85, "the blades are on their way"
    r = tl.opening_hook()
    assert r["status"] == "PASS", r
    plate = ov.card_box("45\u00b0")
    car = say.box01(st, "car")
    assert plate[3] < (1 - car[3]) * 1920, "the card stands over the car, not on it"


def test_p0_10_the_last_frame_runs_into_the_first():
    assert gate("loop_seam")["status"] == "PASS" and gate("loop_seam")["wiper_cycles"] == 43


def test_p0_11_the_dry_day_is_the_same_picture():
    dry, wet = shot_rows("H3-drywipers"), every_frame()[0]
    assert all(r["cam"]["loc"] == wet["cam"]["loc"] and r["cam"]["target"] == wet["cam"]["target"] for r in dry), "the same place to stand"
    assert all(1.0 <= r["cam"]["lens"] / wet["cam"]["lens"] <= 1.031 for r in dry), "only the slow push of 3 percent"
    assert set(wet["parts"]) - set(dry[0]["parts"]) == set(C.RAIN) and not set(dry[0]["parts"]) - set(wet["parts"]) and not any(r["wet_day"] for r in dry)
    assert {r["card"] for r in dry} == {"DRY-DAY WIPERS"}


def test_p0_12_no_hand_no_liquid_no_spark():
    """No person, no simulation, no splash; water is a dome that was modelled, rain is cards."""
    names = " ".join([*MK.parts(), *C.parts(), *(p for _, p, _ in MK.parts().values()), *(m for _, _, ms in (*MK.parts().values(), *C.parts().values()) for m in ms)]).lower()
    assert not re.search(r"hand|glove|finger|person|driver|people|foot\b|spark|smoke|flame|splash|foam|badge|logo", names.replace("chart foot", "").replace("counter foot", "").replace("sign foot", ""))
    src = "".join(p.read_text() for p in PACKAGE.glob("*.py"))
    assert not re.search(r"mantaflow|fluid_type|bpy\.ops\.fluid|particle_system|particle_settings|modifiers\.new\([^)]*FLUID", src), "no fluid and no particles"
    V, F, _ = G.drop(0.0, 2.4, 1.9)
    assert np.allclose(V, G.drop(0.0, 2.4, 1.9)[0]) and "drop" in names, "a drop is a still dome"
    for r in every_frame():
        if r["set"] == "bench":
            assert 0.0 <= r["drop1"] <= 1.0
    settle = [b["t"] - a["t"] for a, b in zip(shot_rows("C1-drop"), shot_rows("C1-drop")[1:]) if a["drop1"] != b["drop1"]]
    assert sum(settle) <= 0.25, "it only settles, within a fifth of a second"


def test_all_twelve_points_are_in_the_plan_with_their_test():
    """The plan's own table: twelve rows, each says how it was built and which test holds it, and the test is here."""
    rows = re.findall(r"^\| P0-(\d+) \| ([^|]+) \| ([^|]+) \| `(test_p0_\d\d_\w+)` \|", PLAN.read_text(), re.M)
    assert [int(n) for n, *_ in rows] == list(range(1, 13))
    assert all(name in globals() and name.startswith(f"test_p0_{int(n):02d}_") for n, _, _, name in rows)


# ---------------------------------------------------------------- light and letters


def test_only_what_may_shine_does():
    """The lamp's amber light and its angles, the sun's orange photons, a fault's red, the chip's windows: no panel, no strip, no glowing trim."""
    allowed = re.findall(r'"(Mark: [^"]+)"', SET[SET.index("ALLOWED_LIGHT = "):])
    made = set(re.findall(r'"(Mark: [^"]+)"', SET[: SET.index("ALLOWED_LIGHT = ")]))
    assert made == set(allowed) and len(allowed) == len(set(allowed))
    assert "ShaderNodeEmission" not in (ROOT / "benchmarks/detail/look.py").read_text(), "nothing of the detail package shines"
    amber, edge, orange, red, pane = re.search(r"AMBER, EDGE, ORANGE, RED, PANE = (.+?)  #", SET)[1].replace("(", "").split("), ")
    tone = lambda s: [float(v) for v in s.strip(" )").split(",")]  # noqa: E731
    assert tone(amber)[1] > tone(orange)[1] > tone(red)[1] and tone(pane)[2] == 1.0, "told apart: amber, orange, red, and a cool pane"


def test_no_letter_in_the_scene():
    from benchmarks.rain_sensor import assemble_rain_sensor_film as film

    r = film.text_on_screen()
    assert r["status"] == "PASS" and r["scene_text"] == {}, r["problems"]
    src = "".join(p.read_text() for p in PACKAGE.glob("rain_sensor_*.py") if p.stem != "rain_sensor_overlay")
    assert not re.search(r"text_add|TextCurve|\"FONT\"|curves\.new", src), "no number is printed on a part, the chart, the counter or the sign"


def test_the_street_has_nothing_laid_over_it():
    """Nothing in the air over the real car: no box, no pointer, no line from a card; every mark belongs to the bench."""
    for key in tl.IN_STREET:
        assert all(C.parts()[n][1] not in ("graphic", "chart", "counter", "sign") for n in tl.MANIFEST[key]), key
    assert all(r["props"] == () for r in every_frame() if r["set"] == "street") and all(r["fx"]["draw"] == [] for r in every_frame())
    from benchmarks.rain_sensor import rain_sensor_overlay as ov

    assert [n for n in ("circle", "arrow", "pointer", "points") if re.search(rf"def {n}|draw\.{n}", Path(ov.__file__).read_text())] == []


# ---------------------------------------------------------------- the parts


@pytest.mark.parametrize("name", [*MK.parts(), *(n for n in C.parts() if n not in C.RAIN)])
def test_meshes_are_usable(name):
    (V, F, slots), part, mats = (MK.parts() | C.parts())[name]
    assert np.isfinite(np.asarray(V, float)).all() and 0 <= min(map(min, F)) and max(map(max, F)) < len(V) and len(slots) == len(F)
    assert max(slots) < len(mats) and part


def test_everything_made_of_something_is_made():
    made = set(re.findall(r'"([a-z][a-z ]+)": ', SET[SET.index("def street_materials"):SET.index("# ---------------------------------------------------------------- objects")] + SET[SET.index("def bench_materials"):SET.index("def _pulse(")]))
    used = {m for _, _, ms in (*MK.parts().values(), *C.parts().values()) for m in ms}
    assert used <= made, used - made


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    real = {p for _, p, _ in MK.parts().values()} | {p for _, p, _ in C.parts().values()}
    every = [*sim.JOINTS, *C.JOINTS]
    assert {q for j in every for q in (j["a"], j["b"])} <= real and {q for p in sim.SEATS for q in p} <= real
    assert real - {q for j in every for q in (j["a"], j["b"])} <= {"graphic", "scenery", "fx"}, "every part has its seat"
    assert all(part_contact.joint(**j)["clearance"] == 0.0 for j in every) and all(sim.free(r) == () for r in every_frame()), "nothing is declared free"
    ask = [part_contact.joint(**j) for j in sim.joints(shot_rows("B2-beam45")[0])]
    parts = ["bench", "stand", "glass"]
    near = {("bench", "stand"): 0.0002, ("glass", "stand"): 0.0002}
    only = [j for j in ask if {j["a"], j["b"]} <= set(parts)]
    assert part_contact.judge(parts, near, only, sim.ANCHORS) == []
    assert part_contact.judge(parts, {**near, ("glass", "stand"): 0.0011}, only, sim.ANCHORS), "a millimetre off its jaws"


def test_bubbles_end_with_the_gel():
    """Pressed out, a bubble is gone at the pad's end: for ten frames it hung in the air beside it (the still check's first take)."""
    for out in np.linspace(0.0, 1.0, 101):
        V = MK.bubbles(out)[0]
        assert np.abs(V[:, 0]).max() <= G.PAD_X - 0.29 and -G.PAD_T - 7.5 < V[:, 2].min() and V[:, 2].max() < -G.GLASS_T, out
    assert np.ptp(MK.bubbles(1.0)[0].reshape(len(MK.BUBBLES), -1, 3)[:, :, 0], axis=1).max() < 0.01, "and nothing is left of it"


def test_the_housings_two_halves_meet():
    """While its near half still stands before the cut it touches the far one: 0.05 mm of air is a gap to part_contact (frames 88 to 92, which no check had seen)."""
    near, far = (MK.verts(n)[:, 1] for n in ("Near case", "Case"))
    assert near.max() == pytest.approx(-G.LIFT, abs=1e-9) and far.min() == pytest.approx(0.0, abs=1e-9)


def test_seated_faces_stand_a_hair_apart():
    """Close enough to touch (half a millimetre of the set), never through each other."""
    assert 0 < G.LIFT * G.K <= part_contact.CONTACT_TOL
    stands = {n: MK.verts(n)[:, 2].min() for n in ("Glass stand", "Post sleeve")}
    assert all(v == pytest.approx(G.FLOOR + G.LIFT, abs=1e-6) for v in stands.values()), stands
    pad, glass = MK.verts("Pad"), MK.verts("Glass")
    assert 0 < glass[:, 2].min() - pad[:, 2].max() <= 0.05 and 0 < pad[:, 2].min() - MK.verts("Lenses")[:, 2].max() <= 0.05, "the gel fills the gap"
    from benchmarks.rain_sensor import rain_sensor_cut as cut

    P = G.spring_line(0.0)
    top = P + 0.25 * cut.aside(P, False)
    under = top[(top[:, 0] > -23.9) & (top[:, 0] < -22.3)]
    assert 0 < G.LEDGE[2] - under[:, 1].max() <= 0.05, "a spring presses on the housing's shoulder from below"


# ---------------------------------------------------------------- the detail package


def test_the_detail_package_is_in_the_film():
    """benchmarks/detail's materials and parts are what the sensor, its stand and the car's metal and rubber are made of."""
    used = set(re.findall(r"\bDL\.(\w+)\(", SET))
    assert {"plated_steel", "turned_steel", "sawn_steel", "aged_brass", "tempered_steel", "old_rubber"} <= used
    from benchmarks.detail import geom as DG
    from benchmarks.detail import params as DP

    parts = set(re.findall(r"\bDG\.(\w+)\(", "".join((PACKAGE / f"rain_sensor_{n}.py").read_text() for n in ("geom", "marks", "car", "body", "cabin", "yard"))))
    assert {"socket_cap_screw", "washer"} <= parts <= set(DG.PARTS) | set(dir(DG))
    assert G.LIFT == DP.LIFT and G.K == 4 * DP.UNIT
    assert "from benchmarks.detail import look as DL" in RENDERER and "from benchmarks.detail import gpu_guard as GG" in RENDERER
    assert subprocess.run(["git", "diff", "--name-only", "b3800b4", "--", "benchmarks/detail"], cwd=ROOT, capture_output=True, text=True).stdout.strip() == "", "the shared package is used as it is"


def test_every_material_is_steadied():
    """look.steady() on all of them, as the last thing that touches a material: after the realism layer, before the card is taken."""
    body = RENDERER[RENDERER.index("def build("):RENDERER.index("def film_light(")]
    assert 'ctx["steadied"] = [mt.name for mt in bpy.data.materials if DL.steady(mt)]' in body, "asked of every material, not of a list"
    assert body.index("RL.upgrade(") < body.index("DL.steady(") < body.index("GG.guard_after_reset(")
    assert '"steadied": ctx["steadied"]' in RENDERER, "and the log says which ones it changed"


# ---------------------------------------------------------------- captions and sound


@functools.lru_cache(maxsize=None)
def burned():
    from benchmarks.rain_sensor import assemble_rain_sensor_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    return audio, film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text())


def test_captions_fit_and_carry_no_dash():
    from benchmarks.identity import captions
    from benchmarks.rain_sensor import rain_sensor_overlay as ov

    audio, text = burned()
    r = ov.caption_check(audio, text)
    assert r["status"] == "PASS" and r["widest_px"] <= captions.MAX_LINE_PX == 900, r
    assert not any(c in " ".join(say.LINES) + text for c in "\u2014\u2013")
    rows = ov.caption_lines(text)
    assert rows and all(1 <= len(c) <= 2 for c in rows)
    assert not any(row.strip() in ("-", ",", ".") or row.startswith(("-", ",")) for c in rows for row in c), "no mark stands alone"
    said = [" ".join(c) for c in rows]
    assert all(any(name in t for t in said) for name in ("total internal", "rain sensor.", "infrared light", "trapping angle", "a gel pad", "at 45 degrees.", "from 41 to 62,")), "the script's own captions: words that belong together stay together"
    assert sum(c["text"].split()[0].rstrip(",") == "Dry" for c in audio["cues"]) == 1, "one line starts with a word and its comma: 'Dry, the glass'"


@pytest.mark.parametrize("spoil,problem", [(lambda t, w: t.replace(w, w + "\u2014", 1), "dash"), (lambda t, w: t.replace(w, w + " and a great many more words than one row can hold", 1), "px wide"),
                                           (lambda t, w: t.replace(w, w + r"\N\N" + w, 1), "row"), (lambda t, w: t.replace(w, "optical " + w, 1), "before the names' line")])
def test_a_broken_caption_fails(spoil, problem):
    from benchmarks.rain_sensor import rain_sensor_overlay as ov

    audio, text = burned()
    word = next(row for c in ov.caption_lines(text) for row in c).split()[0]
    head, _, events = text.partition("[Events]")
    r = ov.caption_check(audio, head + "[Events]" + spoil(events, word))
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_the_silent_gaps_have_the_low_caption_band():
    from benchmarks.rain_sensor import assemble_rain_sensor_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    assert {film.caption_band(f / tl.FPS, audio) for f in range(0, tl.frame_count(), 5)} == {(1160, 1480)}


def test_the_audio_is_the_frozen_take():
    from benchmarks.rain_sensor.build_audio import spoken_text

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    capture = json.loads((tl.AUDIO_DIR / "capture/capture.json").read_text())
    assert [b["text"] for b in capture["beats"]] == SCRIPT and {b["rate"] for b in capture["beats"]} == {"-8%"} and {b["voice"] for b in capture["beats"]} == {"en-US-AndrewNeural"}
    assert all(hashlib.sha256((tl.AUDIO_DIR / f"capture/beat_{i:02d}.mp3").read_bytes()).hexdigest() == b["audio_sha256"] for i, b in enumerate(capture["beats"], 1))
    assert [spoken_text(line) for line in SCRIPT] == say.LINES == [b["narration_en"] for b in audio["beats"]]
    assert hashlib.sha256((tl.AUDIO_DIR / "narration.wav").read_bytes()).hexdigest() == audio["narration_sha256"]
    assert all((tl.AUDIO_DIR / f"voice_{i:02d}.wav").exists() for i in range(1, 10))


@functools.lru_cache(maxsize=None)
def heard():
    from benchmarks.rain_sensor import rain_sensor_sfx as sfx

    return sfx.render(int(tl.film_seconds() * sfx.SR))[1]


def test_sound_cues_sit_on_the_picture():
    from benchmarks.rain_sensor import rain_sensor_sfx as sfx

    labels = {s["label"] for s in tl.segments()}
    plan = PLAN.read_text()
    assert set(sfx.CUES) == labels and all(f"| {k} | {v} |" in plan for k, v in sfx.CUES.items())
    rows = every_frame()
    for name, label, what in (("mirrored", "B4-mirror", "the light is turned back"), ("lost", "C5-45fail", "the light is lost through the drop"), ("locked", "C4-41to62", "the angle stays at 61.6 degrees"), ("fast", "D2-faster", "a relay"), ("driven_out", "F2-pad", "the light is back")):
        flips = [t for t, shot in sfx._onsets(rows, name) if shot == label]
        assert len(flips) == 1 and [e["film_s"] for e in heard() if e["sound"].startswith(what)] == pytest.approx([flips[0] - 0.02], abs=0.002), what
    assert sum("bead" in e["sound"] for e in heard()) == 10 and sum(e["sound"].startswith("the lamp's pulse") for e in heard()) >= 6
    sting = [e for e in heard() if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == "G2-sensor" and sting[0]["film_s"] == pytest.approx(tl.word_at(8, "optical"), abs=1e-3)
    assert sfx.SCENE_DUCK_DB <= -8 and sfx.HIT_DUCK_DB <= -16


@pytest.mark.parametrize("meter", [False, pytest.param(True, marks=pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)"))])
def test_every_word_stands_over_the_sound(tmp_path, monkeypatch, meter):
    """Word by word on this recording: at least 6 dB over the effects and the music. That needs no meter; the loudness does."""
    from benchmarks.rain_sensor import rain_sensor_sfx as sfx

    if not meter:
        monkeypatch.setattr(sfx, "lufs", lambda path: (-15.0, -2.5))
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["word_margins"]["under_6db_mean"] == [], r["word_margins"]
    assert r["speech_over_effects_db_min"] >= 8
    if meter:
        assert -16.5 <= r["mix_lufs"] <= -13.5 and r["mix_true_peak_dbfs"] <= -1.0


# ---------------------------------------------------------------- the renderer and the graphics card


def test_renderer_reads_without_blender():
    from benchmarks.rain_sensor import render_rain_sensor_film as R

    assert len(R.sources_sha()) == 64 and len(R.JOINTS) == len(sim.JOINTS) and R.tl is tl
    hashed = set(re.findall(r'"([\w./]+)"', RENDERER[RENDERER.index("files = ["):RENDERER.index("return hashlib")]))
    drawn = "".join((PACKAGE / f"{n}.py").read_text() for n in ("render_rain_sensor_film", *(f"rain_sensor_{k}" for k in ("set", "geom", "marks", "cut", "car", "body", "cabin", "yard", "sim"))))
    used = set(re.findall(r"^\s*from benchmarks\.(\w+) import (\w+)", drawn, re.M)) | set(re.findall(r"^\s*from benchmarks\.(\w+)\.(\w+) import", drawn, re.M))
    mine = {b for a, b in used if a == "rain_sensor"}
    assert mine <= {f"rain_sensor_{n}" for n in hashed} | {"render_rain_sensor_film"}, mine
    others = {(a, b) for a, b in used if a != "rain_sensor"}
    assert {("detail", "look"), ("detail", "gpu_guard"), ("realism", "look")} <= others
    assert all(b in {Path(h).name for h in hashed} for _, b in others), {b for _, b in others} - {Path(h).name for h in hashed}
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))


def test_a_frame_is_measured_once():
    after = RENDERER[RENDERER.index("def main("):].split("info, real = render_one(")[1]
    assert "pose_only(ctx, st)" in after and not re.search(r"(?<!\w)place\(", after) and after.index("pose_only(ctx, st)") < after.index("clip_check(ctx, st)") < after.index("contact_check(ctx, st)")


def test_look_is_the_quality_tier():
    from benchmarks.rain_sensor.render_rain_sensor_film import DAYLIGHT
    from benchmarks.realism.params import quality_report

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    assert 'world="keep"' in RENDERER and "R=DAYLIGHT" in RENDERER


def test_the_renderer_keeps_the_cards_rule():
    """EP.74: build() starts from Blender's factory settings, which forget the card, and the film was traced on the CPU."""
    assert GG.check_renderer_gpu_order(Path(PACKAGE / "render_rain_sensor_film.py").read_text()) == []
    for a, b in (("    ctx[\"cards\"] = GG.guard_after_reset(sc)\n", ""), ('    ctx["cards"] = GG.force_gpu(ctx["sc"])  # (again, whatever the profile: see build)\n', ""), ('"--require-gpu"', '"--card"')):
        assert a in RENDERER and GG.check_renderer_gpu_order(RENDERER.replace(a, b, 1)), f"without {a.strip()[:40]} the rule is broken"


class Cards(list):
    """Blender's Cycles preferences on a machine with these devices."""

    compute_device_type = "NONE"
    devices = property(lambda self: self)

    def __init__(self, *kinds):
        super().__init__(NS(name=f"{k} device", type=k, use=False) for k in kinds)

    def get_devices_for_type(self, kind):
        return [d for d in self if d.type in (kind, "CPU")]

    def forget(self):
        self.compute_device_type = "NONE"
        for d in self:
            d.use = False


def machine(*kinds):
    cards = Cards(*kinds)
    return cards, NS(addons={"cycles": NS(preferences=cards)}), NS(cycles=NS(device="CPU", denoiser="OPENIMAGEDENOISE", adaptive_threshold=0.005, adaptive_min_samples=0))


@pytest.mark.parametrize("kinds,want", [(("CPU", "CUDA", "OPTIX"), "OPTIX"), (("CPU", "CUDA"), "CUDA")])
def test_a_graphics_card_is_taken_and_taken_again_after_a_reset(kinds, want):
    from benchmarks.rain_sensor import render_rain_sensor_film as R

    cards, prefs, sc = machine(*kinds)
    assert R.GG.force_gpu(sc, prefs) == [f"{want} device"] and sc.cycles.device == "GPU" and [d.type for d in cards if d.use] == [want]
    cards.forget()
    sc.cycles.device = "CPU"
    assert R.GG.guard_after_reset(sc, prefs) == [f"{want} device"] and sc.cycles.device == "GPU", "what the factory settings forgot"
    assert R.GG.device_record({"sc": sc, "cards": [f"{want} device"]})["device"] == "GPU"


def test_without_a_card_the_cpu_keeps_the_work_unless_one_was_asked_for():
    from benchmarks.rain_sensor import render_rain_sensor_film as R

    cards, prefs, sc = machine("CPU")
    assert R.GG.force_gpu(sc, prefs) == [] == R.GG.guard_after_reset(sc, prefs) and sc.cycles.device == "CPU"
    with pytest.raises(SystemExit, match="no graphics card"):
        R.GG.require_gpu([])
    asked = subprocess.run([sys.executable, "-c", "from benchmarks.rain_sensor import render_rain_sensor_film as R; R.GG.require_gpu([])"], cwd=ROOT, capture_output=True, text=True)
    assert asked.returncode == 1 and "no graphics card found" in asked.stderr


class Reached(Exception):
    """main() came to the first frame."""


@pytest.mark.parametrize("light", [False, True])
@pytest.mark.parametrize("cards", [[], ["RTX device"]])
@pytest.mark.parametrize("asked", [False, True])
def test_a_rented_card_that_is_not_there_ends_the_run(asked, cards, light, monkeypatch, tmp_path):
    """--require-gpu on a machine without one: no frame, no record, exit code 1. Without the option the CPU keeps the work."""
    from benchmarks.rain_sensor import render_rain_sensor_film as R

    def force(sc, preferences=None):
        sc.cycles.device = "GPU" if cards else "CPU"
        return list(cards)

    def first_frame(*args):
        raise Reached

    sc = NS(cycles=NS(device="CPU", samples=0), render=NS())
    monkeypatch.setattr(R, "build", lambda *a, **k: dict(sc=sc, cards=[], realism=NS(R=None), steadied=[], emitters=[]))
    monkeypatch.setattr(R.GG, "force_gpu", force)
    monkeypatch.setattr(R, "render_one", first_frame)
    monkeypatch.setattr("sys.argv", ["blender", "-b", "--", "--out", str(tmp_path / "out"), *["--require-gpu"] * asked, *["--film-light"] * light])
    with pytest.raises(SystemExit if asked and not cards else Reached) as end:
        R.main()
    if end.type is SystemExit:
        assert "--require-gpu" in str(end.value.code), "a text: Python prints it and ends with 1"
    assert not list((tmp_path / "out").iterdir()), "no frame, no record"


@pytest.mark.parametrize("rows,planned,problem", [
    ([("GPU", ["x"]), (None, None)], None, "1 frames without a device, from 1"), ([("GPU", [])], None, "name no graphics card"), ([("GPU", ["x"]), ("CPU", [])], None, "mixed devices"),
    ([("CPU", []), ("CPU", [])], "GPU", "2 frames were rendered on the CPU, the plan was the GPU, from 0"), ([], "GPU", "no frames"),
])
def test_a_film_off_the_wrong_device_fails(rows, planned, problem):
    from benchmarks.rain_sensor import assemble_rain_sensor_film as film

    r = film.devices([dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(rows)], planned)
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


# ---------------------------------------------------------------- the workflow: reviews at half size, and three locks before the full-size film


def read_yaml(text):
    """The part of YAML the workflow is written in: maps and lists by their indentation, lists in brackets, quoted and plain words, text after | and >-.
    (The test run on GitHub has no YAML reader.)"""
    rows = text.split("\n")

    def word(s):
        s = s.strip()
        if s[:1] in ("'", '"'):
            return s[1 : s.index(s[0], 1)]
        s = re.split(r"\s+#", s)[0].strip()
        if s.startswith("["):
            return [word(x) for x in re.findall(r"'[^']*'|\"[^\"]*\"|[^,\[\]]+", s[1:-1]) if x.strip()]
        return s == "true" if s in ("true", "false") else int(s) if re.fullmatch(r"-?\d+", s) else s

    def skip(i):
        while i < len(rows) and (not rows[i].strip() or rows[i].lstrip().startswith("#")):
            i += 1
        return i

    def depth(i):
        return len(rows[i]) - len(rows[i].lstrip(" ")) if i < len(rows) else -1

    def node(i):
        i, out = skip(i), None
        d = depth(i)
        while (i := skip(i)) < len(rows) and depth(i) == d:
            row = rows[i][d:]
            if row.startswith("- "):
                out = out or []
                rows[i] = " " * (d + 2) + row[2:]
                v, i = node(i) if re.match(r"[\w-]+:( |$)", row[2:]) else (word(row[2:]), i + 1)
                out.append(v)
                continue
            if isinstance(out, list):
                break  # (the map goes on after a list that stands as far left as its key)
            out = out or {}
            key, rest = re.match(r"'?([\w-]+)'?:\s*(.*)$", row).groups()
            i += 1
            if rest in ("|", ">-"):
                start = i
                while i < len(rows) and (not rows[i].strip() or depth(i) > d):
                    i += 1
                body = textwrap.dedent("\n".join(rows[start:i])).strip("\n")
                out[key] = body + "\n" if rest == "|" else " ".join(body.split("\n"))
            elif rest and not rest.startswith("#"):
                out[key] = word(rest)
            else:
                j = skip(i)
                out[key], i = node(i) if depth(j) > d or (depth(j) == d and rows[j][d:].startswith("- ")) else (None, i)
        return out, i

    return node(0)[0]


def workflow():
    return read_yaml(WORKFLOW.read_text())


def test_the_workflow_is_read_as_github_reads_it():
    yaml = pytest.importorskip("yaml")
    theirs = yaml.safe_load(WORKFLOW.read_text())
    theirs["on"] = theirs.pop(True)  # (to YAML the word "on" means true)
    assert workflow() == theirs


FULL_SIZE = ("film-frames", "final")


def test_lock_one_only_a_hand_can_ask_for_the_film():
    w = workflow()
    assert w["name"] == "EP84 rain sensor (silent review or approved film)"
    on = w["on"]
    assert set(on) == {"push", "workflow_dispatch"} and on["push"]["branches"] == ["ep84-rain-sensor"]
    assert set(on["push"]["paths"]) == {f"examples/experiments/rain-sensor-{k}.json" for k in ("silent-review", "review-stills", "review-reel")}
    assert delivery.REQUEST_PATH not in on["push"]["paths"] and delivery.VERDICT_PATH not in on["push"]["paths"]
    asked = on["workflow_dispatch"]["inputs"]["film_request"]
    assert asked["type"] == "boolean" and asked["default"] is False


def test_lock_two_the_switch_stands_at_deny():
    w = workflow()
    assert w["env"]["EP84_CI_CPU_FILM"] == "deny" and delivery.CPU_FILM == "EP84_CI_CPU_FILM"
    assert "EP84_CI_CPU_FILM: 'deny'" in WORKFLOW.read_text()
    assert w["jobs"]["plan"]["outputs"]["cpu_film"] == "${{ env.EP84_CI_CPU_FILM }}", "a job's own `if` cannot read env"
    for job in FULL_SIZE:
        words = w["jobs"][job]["if"]
        for lock in ("github.event_name == 'workflow_dispatch'", "inputs.film_request == true", "needs.plan.outputs.cpu_film == 'allow'", "needs.plan.outputs.film == 'true'"):
            assert lock in words, (job, lock)
        assert "||" not in words and "always()" not in words and "cancelled()" not in words, "nothing goes round them"


def test_lock_three_the_first_step_shuts_the_door():
    jobs = workflow()["jobs"]
    for job in FULL_SIZE:
        first, second, third = jobs[job]["steps"][:3]
        assert first["run"].startswith("set -euo pipefail") and first["env"] == {"EVENT": "${{ github.event_name }}", "FILM_REQUEST": "${{ inputs.film_request }}"}
        for env, code in (({"EVENT": "push", "FILM_REQUEST": "true", "EP84_CI_CPU_FILM": "allow"}, 1), ({"EVENT": "workflow_dispatch", "FILM_REQUEST": "false", "EP84_CI_CPU_FILM": "allow"}, 1), ({"EVENT": "workflow_dispatch", "FILM_REQUEST": "true", "EP84_CI_CPU_FILM": "deny"}, 1),
                          ({"EVENT": "workflow_dispatch", "FILM_REQUEST": "true", "EP84_CI_CPU_FILM": "allow"}, 0)):
            assert subprocess.run(["bash", "-c", first["run"]], env={"PATH": os.environ["PATH"], **env}, capture_output=True).returncode == code, env
        assert second["uses"].startswith("actions/checkout@") and second["with"]["fetch-depth"] == 3
        assert third["run"] == "python3 -m benchmarks.rain_sensor.delivery" and "continue-on-error" not in third and "if" not in third
    # and nowhere else is a frame drawn that is not half size
    drawing = {k for k, j in jobs.items() if any("render_rain_sensor_film.py" in s.get("run", "") or "${{ matrix.script }}" in s.get("run", "") for s in j["steps"])}
    assert drawing == {"plan", "frames", "film-frames"}, "(the plan only names the script)"
    assert jobs["frames"]["if"] == "needs.plan.outputs.film == 'false' && needs.plan.outputs.res_scale == '0.5'"


@pytest.mark.parametrize("event,asked,switch,shut", [("push", "true", "allow", "push"), ("schedule", "true", "allow", "schedule"), ("", "true", "allow", "nameless"), ("workflow_dispatch", "", "allow", "film_request"), ("workflow_dispatch", "false", "allow", "film_request"), ("workflow_dispatch", "true", "deny", "deny"), ("workflow_dispatch", "true", None, "None")])
def test_the_gate_stays_shut(event, asked, switch, shut):
    with pytest.raises(ValueError, match=shut):
        delivery.film_lock(event, asked, switch)
    with pytest.raises(ValueError):
        delivery.gate({"EVENT": event, "FILM_REQUEST": asked, delivery.CPU_FILM: switch}, read=lambda *a: pytest.fail("no commit is looked at before"))


GOOD = {("diff", "--name-only", "HEAD^", "HEAD"): delivery.REQUEST_PATH, ("show", f"HEAD:{delivery.REQUEST_PATH}"): json.dumps({"film": True, "res_scale": 1.0}),
        ("diff", "--name-only", "HEAD^^", "HEAD^"): delivery.VERDICT_PATH, ("show", f"HEAD:{delivery.VERDICT_PATH}"): json.dumps({"verdict": "approve"})}


@pytest.mark.parametrize("change", [
    None, {0: delivery.REQUEST_PATH + "\nREADME.md"}, {0: "README.md"}, {1: json.dumps({"film": False, "res_scale": 1.0})}, {1: json.dumps({"film": True, "res_scale": 0.5})}, {1: "{}"},
    {2: delivery.VERDICT_PATH + "\nbenchmarks/x.py"}, {2: ""}, {3: json.dumps({"verdict": "reject"})}, {3: "{}"},
])
def test_the_gate_wants_one_request_after_one_approval(change):
    said = dict(GOOD)
    for k, v in (change or {}).items():
        said[list(GOOD)[k]] = v
    env = {"EVENT": "workflow_dispatch", "FILM_REQUEST": "true", delivery.CPU_FILM: "allow"}
    if change is None:
        assert delivery.gate(env, read=lambda *a: said[a]) == {"film": True, "res_scale": 1.0}
    else:
        with pytest.raises(ValueError):
            delivery.gate(env, read=lambda *a: said[a])


class Plan:
    """The workflow's own plan step, run on a small repository of requests (as tests/test_partial_review_workflows.py does for EP.72)."""

    def __init__(self, tmp):
        self.dir = tmp / "repo"
        for d in ("examples/experiments", "docs/episodes"):
            (self.dir / d).mkdir(parents=True)
        (tmp / "bin").mkdir()
        self.api = tmp / "api.json"
        gh = tmp / "bin/gh"
        gh.write_text(f"#!{sys.executable}\nimport json, sys\nprint(json.dumps(json.load(open({str(self.api)!r}))[sys.argv[2]]))\n")
        gh.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{tmp / 'bin'}:{os.environ['PATH']}", "GITHUB_REPOSITORY": "o/r", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        self.git("init", "-q")
        (self.dir / ".git/info/exclude").write_text("benchmarks\n")
        (self.dir / "benchmarks").symlink_to(ROOT / "benchmarks")
        self.commit(**{"examples/experiments/still-check-request.json": {"renderer": "benchmarks/rain_sensor/render_rain_sensor_film.py", "frames": [f for f, _ in tl.still_frames()]}})

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.dir, env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, **files):
        for name, content in files.items():
            (self.dir / name).write_text(json.dumps(content, ensure_ascii=False))
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        return self.git("rev-parse", "HEAD")

    def run(self, before="", event="push", asked="", switch="deny", answers=None):
        self.api.write_text(json.dumps(answers or {}))
        job = re.search(r"^  plan:\n(.*?)(?=^  \S|\Z)", WORKFLOW.read_text(), re.S | re.M)[1]
        script = textwrap.dedent(re.search(r"python3 - <<'PY' >> \"\$GITHUB_OUTPUT\"\n(.*?)\n +PY\n", job, re.S)[1])
        r = subprocess.run([sys.executable, "-"], input=script, cwd=self.dir, text=True, capture_output=True, env={**self.env, "BEFORE": before, "EVENT": event, "FILM_REQUEST": asked, delivery.CPU_FILM: switch})
        return (dict(line.split("=", 1) for line in r.stdout.splitlines()) if r.returncode == 0 else None), r.stderr


REVIEW, FILM = "examples/experiments/rain-sensor-silent-review.json", delivery.REQUEST_PATH


def test_the_plan_step_lets_reviews_through_and_no_push_to_the_film(tmp_path):
    from benchmarks.rain_sensor import review_request as rr

    plan = Plan(tmp_path)
    before = plan.git("rev-parse", "HEAD")
    # single stills: half size, no film
    plan.commit(**{rr.STILLS_PATH: {"stills": [0, 1, 2, 500], "res_scale": 0.5, "samples": 32}})
    out, err = plan.run(before)
    assert out and (out["stills"], out["film"], out["review"], out["res_scale"], out["samples"]) == ("true", "false", "false", "0.5", "32"), err
    # a push with the film request, alone or beside another request, or with the approval: stopped
    before = plan.commit(**{"docs/episodes/note.json": {}})
    plan.commit(**{FILM: {"film": True, "res_scale": 1.0}})
    out, err = plan.run(before)
    assert out is None and "a push never starts the full-size film" in err
    out, err = plan.run(before, event="push", asked="true", switch="allow")
    assert out is None and "a push never starts the full-size film" in err, "not even with everything else open"
    before = plan.git("rev-parse", "HEAD")
    plan.commit(**{delivery.VERDICT_PATH: {"verdict": "approve"}})
    assert plan.run(before)[0] is None
    # asked for by hand with the switch as it stands: stopped
    out, err = plan.run(event="workflow_dispatch", asked="true")
    assert out is None and "'deny'" in err
    assert plan.run(event="workflow_dispatch", asked="", switch="allow")[0] is None and plan.run(event="schedule")[0] is None


def test_the_half_size_review_is_still_possible(tmp_path):
    """A later round's silent review: every frame at 0.5, on the still check that passed just before it."""
    plan = Plan(tmp_path)
    before = plan.git("rev-parse", "HEAD")
    plan.commit(**{REVIEW: {"still_run": 7, "res_scale": 0.5}})
    api = "repos/o/r/actions/runs/7"
    answers = {api: {"conclusion": "success", "path": ".github/workflows/still-check.yml", "head_branch": "ep84-rain-sensor", "head_sha": before}, api + "/artifacts?name=still-check": {"artifacts": [{"name": "still-check", "expired": False}]}}
    out, err = plan.run(before, answers=answers)
    assert out and (out["review"], out["film"], out["res_scale"]) == ("true", "false", "0.5"), err
    spans = [(j["start"], j["end"]) for j in json.loads(out["matrix"])["include"]]
    assert spans[0][0] == 0 and spans[-1][1] == tl.frame_count() - 1 and all(a[1] + 1 == b[0] for a, b in zip(spans, spans[1:])), "every frame once"
    full = dict(answers)
    plan.commit(**{REVIEW: {"still_run": 7, "res_scale": 1.0}})
    assert plan.run(before, answers=full)[0] is None, "a review at full size is no review"
    assert workflow()["jobs"]["silent-review"]["if"].endswith("needs.plan.outputs.res_scale == '0.5'")


def test_an_approved_film_opens_all_three_locks(tmp_path):
    """The way a later round would go, if somebody set the switch: the approval alone, then the request alone, then a hand."""
    plan = Plan(tmp_path)
    reviewed = plan.git("rev-parse", "HEAD")
    text = "# \ucd5c\uc885 \ud310\uc815: \uc2b9\uc778\n\n## \ubcf8 \ub80c\ub354 \uc5ec\ubd80\n\ubcf8 \ub80c\ub354\ub97c \ud5c8\ub77d\ud569\ub2c8\ub2e4.\n"
    verdict = {"verdict": "approve", "review_sha": reviewed, "review_run": 9, "review_text": text, "review_sha256": hashlib.sha256(text.encode()).hexdigest()}
    plan.commit(**{delivery.VERDICT_PATH: verdict})
    plan.commit(**{FILM: {"film": True, "approved_review_run": 9, "approved_review_sha": reviewed, "res_scale": 1, "samples": 64, "shard": 12}})
    api = "repos/o/r/actions/runs/9"
    answers = {api: {"id": 9, "conclusion": "success", "path": ".github/workflows/ep84-rain-sensor-film.yml", "head_branch": "ep84-rain-sensor", "head_sha": reviewed}, api + "/artifacts?name=ep84-silent-review": {"artifacts": [{"name": "ep84-silent-review", "expired": False}]}}
    out, err = plan.run(event="workflow_dispatch", asked="true", switch="allow", answers=answers)
    assert out and (out["film"], out["review"], out["res_scale"], out["samples"]) == ("true", "false", "1.0", "64"), err
    assert plan.run(event="workflow_dispatch", asked="true", switch="deny", answers=answers)[0] is None
    assert plan.run(event="push", before=reviewed, asked="true", switch="allow", answers=answers)[0] is None


def test_artifacts_carry_the_episodes_name():
    names = {s["with"]["name"] for j in workflow()["jobs"].values() for s in j["steps"] if s.get("uses", "").startswith("actions/upload-artifact@")}
    assert {"ep84-review-stills", "ep84-silent-review", "ep84-review-reel", "ep84-film-final"} <= names
    assert "ep79" not in WORKFLOW.read_text().lower() and "synchron" not in WORKFLOW.read_text()


def test_the_two_shared_workflows_know_the_branch():
    for name in ("still-check", "andrew-narration"):
        assert "ep84-rain-sensor" in (ROOT / f".github/workflows/{name}.yml").read_text(), name
