"""EP.80: the script's gates and numbers, the two clocks and the loop, the circuit's drawing, captions, the graphics card, the package's files. No Blender."""

import functools
import hashlib
import json
import math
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
from benchmarks.hyperflash import hyperflash_assets as assets  # noqa: E402
from benchmarks.hyperflash import hyperflash_geom as G  # noqa: E402
from benchmarks.hyperflash import hyperflash_say_show as say  # noqa: E402
from benchmarks.hyperflash import hyperflash_sim as sim  # noqa: E402
from benchmarks.hyperflash import hyperflash_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/hyperflash"
FACTS = ROOT / "examples/episodes/ep80-facts/README.md"
PLAN = ROOT / "docs/episodes/ep80-plan.md"
REQUESTS = ("hyperflash-silent-review", "hyperflash-film-request", "hyperflash-review-reel", "hyperflash-review-stills")
GATES = ["pace", "opening_hook", "first_second", "first_turn", "part_closeup", "caption_clear", "card_clear", "scene_alignment", "visible_action", "voltage_display", "loose_ends", "pulse", "no_strobe", "loop_seam"]
NAMES = ("render_hyperflash_film", "hyperflash_set", "hyperflash_geom", "hyperflash_sim", "hyperflash_timeline", "hyperflash_overlay")


def source(*names):
    return "".join((PACKAGE / f"{n}.py").read_text() for n in names)


def state(label, share=0.6):
    s = next(q for q in tl.segments() if q["label"] == label)
    return tl.frame_state(math.ceil((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS - 1e-9))


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


@functools.lru_cache(maxsize=None)
def every_frame():
    return tuple(tl.frame_state(f) for f in range(tl.frame_count()))


def shot_rows(label):
    return [st for st in every_frame() if st["segment"] == label]


# ---------------------------------------------------------------- the script

SCRIPT = [
    "Your turn signal suddenly blinks more than twice as fast. Not a glitch \u2014 one bulb is out, and the car is telling you.",
    "But it never checks the bulb. Put in a brand new LED, and it can race just the same.",
    "It measures the current. Two 21-watt bulbs at twelve volts draw 3.5 amps. One dies \u2014 1.75. Perfect? Not quite. The other still shines.",
    "So the current runs through a 30-milliohm shunt. That's the shunt. Two bulbs put about a tenth of a volt across it \u2014 one bulb, half that.",
    "The comparator trips at 81 millivolts \u2014 2.7 amps, right in the middle. That's the comparator. The oscillator runs 2.2 times as fast, and the arrow races with it.",
    "So the fast blink isn't a failure. It's the alarm. Put in an LED that draws too little, and a good bulb reads as dead.",
    "A shunt. A comparator. An oscillator. That's the electronic flasher relay. All it takes to set it off is...",
]


def planned():
    return [b["narration_en"] for b in json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]


def test_script():
    lines = say.LINES
    assert planned() == SCRIPT, "the seven lines, word for word"
    assert sum(len(line.replace("\u2014", " ").split()) for line in SCRIPT) == sum(len(line.split()) for line in lines) == 163
    assert 55.0 <= tl.total_seconds() <= 60.0
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    assert (tl.PAYOFF, tl.PARTS) == (["electronic flasher relay"], ["shunt", "comparator", "electronic flasher relay"])
    assert hook_gate.length_rule(tl.total_seconds()) == [], "the ordinary limit, not the extended one"
    assert gate("pace")["payoff_at"] >= 0.70 and gate("pace")["cuts_per_min"] >= 18 and gate("pace")["closeup_share"] >= 0.65
    for name in tl.PARTS:
        assert f"That's the {name}." in " ".join(lines), name


def test_the_name_is_kept_until_the_last_line():
    """Neither word of it is said, written on a card or burned in as a caption before line 7."""
    assert not any(tl.KEPT.search(line) for line in say.LINES[:-1]) and tl.KEPT.search(say.LINES[-1])
    last = tl.line_starts()[-1]
    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    assert not any(tl.KEPT.search(c["text"]) for c in audio["cues"] if c["start"] < last) and not any(tl.KEPT.search(c["text"]) for c in tl.cards() if c["t0"] < last)
    first = {word: next(i for i, line in enumerate(say.LINES, 1) if word in line.lower()) for word in ("shunt", "comparator", "oscillator", "flasher", "relay")}
    assert first == {"shunt": 4, "comparator": 5, "oscillator": 5, "flasher": 7, "relay": 7}


def test_the_name_gate_would_catch_an_early_name():
    lines = list(say.LINES)
    lines[1] = "This electronic flasher relay clicks. " + lines[1]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]
    lines = [line.replace("That's the comparator.", "") for line in say.LINES]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]


def test_the_numbers_are_the_sources():
    text, facts = " ".join(say.LINES), FACTS.read_text()
    assert set(re.findall(r"\d(?:[\d,.]*\d)?", text)) == {"21", "3.5", "1.75", "30", "81", "2.7", "2.2"}, "a new number needs a source"
    for quote in ("2 \u00d7 21 W/(VS = 12 V): Ilamp = 3.5 A", "Ilamp = 1.75 A", "R3 = 81 mV/2.7 A = 30 m\u03a9", "f2 \u2248 2.2 \u00d7 f1", "in the middle of the current range", "40% (bright phase)", "Duty cycle in normal flashing mode: 50%", "could be misinterpreted by the vehicle as a lamp failure"):
        assert quote in facts, quote
    assert (sim.TWO_A, sim.ONE_A, sim.TRIP_A, sim.SHUNT_OHM, sim.FASTER) == (3.5, 1.75, 2.7, 0.030, 2.2)
    assert [round(sim.millivolts(a), 6) for a in (sim.TWO_A, sim.ONE_A, sim.TRIP_A)] == [G.TWO_MV, G.ONE_MV, G.REF_MV] == [105.0, 52.5, 81.0], "Ohm's law on the datasheet's own numbers"
    assert abs(2 * 21 / 12 - 3.5) < 1e-9 and abs(21 / 12 - 1.75) < 1e-9 and abs((3.5 + 1.75) / 2 - 2.7) < 0.08
    assert 2.15 <= sim.FASTER <= 2.3 and "more than twice as fast" in text, "the range of the datasheet's table"
    assert not re.search(r"\b(always|every car|hyperflash|hertz|Hz|per second)\b", text, re.I), "nothing the sources do not say"


def test_every_sentence_has_a_source():
    """The table of the package's own sources, sentence by sentence; what is not claimed stays written down."""
    facts = FACTS.read_text()
    tags = set(re.findall(r"^\* \[(\w)\]", facts, re.M))
    table = re.findall(r"^\| (\d+) \| L(\d) (.+?) \| (.+?) \|", facts, re.M)
    plain = lambda s: re.sub(r"[\"*\u201c\u201d]", "", s).strip()  # noqa: E731
    assert [int(n) for n, *_ in table] == list(range(1, 25))
    spoken = " ".join(SCRIPT)
    at = 0
    for n, line, text, basis in table:
        piece = plain(text).rstrip(",")
        assert piece in SCRIPT[int(line) - 1], (n, piece)
        assert spoken.index(piece, at) >= at, "in the order they are said"
        at = spoken.index(piece, at)
        named = set(re.findall(r"\[(\w)\]", basis))
        assert named & (tags - {"D"}) or "no claim" in basis or "rhetorical" in basis or "Derived" in basis, f"{n} rests on nothing"
    left = plain(spoken)
    for _, _, text, _ in table:
        left = left.replace(plain(text), " ", 1)
    assert set(re.findall(r"[A-Za-z0-9.]{3,}", left)) <= {"and", "the", "The", "one", "comparator", "trips", "The"}, left
    for hedge in ("2.15\u20132.3", "could be misinterpreted", "Not claimed", "body control module", "body-control-module"):
        assert hedge in facts, hedge
    assert "Andrew" in facts and "Christopher" in facts and "separate round" in facts, "whose voice this is"


# ---------------------------------------------------------------- the cut


@pytest.mark.parametrize("name", GATES)
def test_timeline_gate(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_the_cut_runs_on_the_recording():
    assert tl.measured() and not tl.estimated() and tl.frame_count() == round(tl.total_seconds() * tl.FPS)
    assert gate("pace")["words_from"] == "the recording"


def test_the_first_second_and_the_length():
    segs = tl.segments()
    assert hook_gate.first_second(tl.cards(), tl.first_word_s())["status"] == "PASS" and tl.first_word_s() == pytest.approx(0.06, abs=0.001)
    assert hook_gate.opening_rule(segs, tl.line_starts()[1]) == [] and 2.0 <= segs[0]["t1"] <= 3.6
    x0, x1, *_ = say.box01(tl.frame_state(0), "whole unit")
    assert x1 - x0 >= 0.75 and 0 < x0 and x1 < 1, "the opened unit fills the first picture's width"


def test_cards():
    cards = tl.cards()
    assert [c["text"] for c in cards] == ["2.2\u00d7 FLASH RATE", "1 BULB OUT", "3.5 A \u2192 1.75 A", "30 m\u03a9 SHUNT", "81 mV = 2.7 A", "COMPARATOR", "FALSE ALARM", "ELECTRONIC FLASHER RELAY"]
    at = {s["label"]: s["t0"] for s in tl.segments()}
    assert cards[0]["t0"] == 0.0 and cards[0]["t1"] == pytest.approx(at["A2-snap"]) and tl.frame_state(0)["card"] == cards[0]["text"], "the first card goes with its shot"
    assert abs(cards[1]["t0"] - tl.word_at(1, "one")) < 0.05 and cards[1]["t1"] <= at["A3-tell"] + 1e-9 and cards[1]["t1"] - cards[1]["t0"] >= 1.0, "the turn has a card of its own, on its word"
    assert cards[2]["t1"] == pytest.approx(at["C4-stillshines"]), "the ammeter of C4 is read without a card over it"
    assert all(b["t0"] >= a["t1"] - 1e-9 for a, b in zip(cards, cards[1:])), "never two at once"
    assert cards[-1]["t0"] >= max(0.70 * tl.total_seconds(), tl.line_starts()[-1])
    assert tl.frame_state(tl.frame_count() - 1)["card"] is None and tl.film_seconds() - cards[-1]["t1"] > 0.3, "the name is gone before the last frame"


def test_the_first_card_lights_up_once_more_on_its_number():
    rows = [r for r in every_frame() if r["again"]]
    assert {r["segment"] for r in rows} == {"E4-oscillator"} and {r["again"]["text"] for r in rows} == {"2.2\u00d7 FLASH RATE"} and not any(r["card"] for r in rows), "a second look at the same card, no ninth one"
    assert 0.5 <= len(rows) / tl.FPS <= 0.75 and abs(rows[0]["t"] - tl.word_at(5, "2.2")) < 0.1


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert {label for _, label in frames} == {s["label"] for s in tl.segments()}
    assert frames[0][0] == 0 and frames[-1][0] == tl.frame_count() - 1
    assert all(tl.frame_state(f)["segment"] == label for f, label in frames)
    assert all(tl.frame_state(f)["lit"] for f, label in frames if label != tl.LOOP), "looked at while the lamps are on"


def of_this_cut(frames):
    """A request changes in a commit of its own, after the code it asks about: one that ends on another last frame was made for an earlier recording."""
    return max(frames) == tl.frame_count() - 1


def test_the_still_check_asks_for_this_cut():
    request = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    if request["renderer"].endswith("render_hyperflash_film.py") and of_this_cut(request["frames"]):
        assert set(request["frames"]) == {f for f, _ in tl.still_frames()} | {0, 1}
        assert request["prepare"] == ["benchmarks.hyperflash.hyperflash_assets"] and request["fx"] is True and request["trees"] is False
        assert (request["board_shards"], request["samples"], request["clip_every"], request["scan_shards"], request["scan_budget"]) == (4, 8, 24, 3, 360)
        assert not request.get("stills_only", False)


def test_the_review_stills_are_this_cuts():
    from benchmarks.hyperflash import review_request as rr

    path = ROOT / rr.STILLS_PATH
    request = json.loads(path.read_text()) if path.exists() else None
    if request and of_this_cut(request["stills"]):
        frames, spans = rr.stills(request), rr.shots()
        assert set(frames) <= set(range(tl.frame_count())) and request["samples"] == 32 and request["res_scale"] == 0.5
        assert {tl.frame_state(f)["segment"] for f in frames} == set(spans), "the whole film"
        assert set(range(24)) <= set(frames) and set(range(tl.frame_count() - 9, tl.frame_count())) <= set(frames), "the opening and the loop can be measured"


def test_nothing_of_the_later_rounds_is_asked_for():
    """The silent review is asked for; the film render, the approval and the upload are not, and the plan's first lines say so. An approval is a commit of its own
    on the reviewed one, and the film's request the next (delivery_request allows nothing else between them): neither can bring a change to this test or the plan,
    so an approval on record lets the request through. The silent review's request turned this test red, while it and the plan still stood at Stage 1."""
    head = PLAN.read_text().split("\n**First frame")[0]
    assert "silent review" in head and "No film render, no approval, no upload." in head
    assert (ROOT / "examples/experiments/hyperflash-silent-review.json").exists()
    approved = (ROOT / "docs/episodes/ep80-level-c.json").exists()
    for name in ("hyperflash-film-request", "hyperflash-review-reel"):
        assert approved or not (ROOT / f"examples/experiments/{name}.json").exists(), name


def test_say_show_prediction():
    from benchmarks.say_show import say_show

    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    assert len(say.CLAIMS) >= 56 and sum(c["kind"] == "exempt" for c in say.CLAIMS) == 0
    assert {"bulb_out", "snap", "trips", "osc_22", "false_trip", "snap_loop"} <= {c.get("key") for c in say.CLAIMS}
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in say.rows()]
    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= 15, "events that never happen are caught"


def test_events_happen_on_their_words():
    for line, word, label, name in ((1, "one", "A2-snap", "bulb_out"), (2, "checks", "B1-nocheck", "sensed"), (2, "put", "B2-newled", "led_in"), (2, "race", "B3-races", "false_trip"), (3, "current", "C1-measure", "through"), (3, "draw", "C2b-draw", "two_amps"), (3, "dies", "C3-onedies", "snap"), (3, "1.75", "C3-onedies", "halved"), (4, "runs", "D1-shunt", "through"), (4, "put", "D3-tenthvolt", "bar_full"),
                                    (4, "half", "D4-half", "bar_half"), (5, "trips", "E1-trip", "trips"), (5, "amps", "E2-middle", "crossed"), (5, "runs", "E4-oscillator", "osc_22"), (6, "put", "F2-toolittle", "false_trip"), (7, "off", tl.LOOP, "snap_loop")):
        rows = shot_rows(label)
        flips = [b["t"] for a, b in zip(rows, rows[1:]) if b["events"][name] and not a["events"][name]]
        assert len(flips) == 1 and tl.word_at(line, word) - 0.10 <= flips[0] <= tl.word_end(line, word) + 0.25, (label, name, flips)


def test_the_first_turn_is_early_lit_and_followed_by_news():
    """The owner, 2026-12-29: the first turn lands between the 4th and the 6th second, and the seconds after it say something new."""
    r = gate("first_turn")
    st = tl.frame_state(r["turn_frame"])
    assert 4.0 <= r["turn_s"] <= 6.0 and st["lit"] == 1.0 and st["card"] == "1 BULB OUT" and st["segment"] == "A2-snap"
    assert r["news"]["B1-nocheck"] == ["sensed"] and r["news"]["B2-newled"] == ["led_in"], "the leads that look at the shunt alone, then the LED: neither only sets the scene"
    x0, x1, *_ = say.box01(st, "filaments")
    assert x1 - x0 >= 0.40 and 0 < x0 and x1 < 1, "the dead filament and the live one, side by side"


# ---------------------------------------------------------------- the two clocks and the loop


def test_the_clocks_close_over_the_film():
    n = tl.frame_count()
    fast, norm = tl.period("fast"), tl.period("norm")
    assert tl.CYCLES == 183 and abs(tl.film_seconds() / fast - 183) < 1e-9 and tl.phase(n / tl.FPS, "fast") == 0.0 == tl.phase(0.0, "fast"), "frame N would be frame 0"
    assert norm / fast == pytest.approx(2.2) and (tl.FAST_ON, tl.NORM_ON) == (0.40, 0.50), "the datasheet's ratio and its two duty cycles"
    for clock, on in (("fast", 0.40), ("norm", 0.50)):
        lit = [tl.bright(t, clock) for t in np.linspace(0, 20 * tl.period(clock), 20001)[:-1]]
        assert np.mean(lit) == pytest.approx(on, abs=0.002), clock


def test_the_loop_meets_itself():
    n = tl.frame_count()
    first, second, last = (tl.frame_state(f) for f in (0, 1, n - 1))
    assert first["lit"] == 1.0 and last["lit"] == 0.0, "dark, then the first frame's flash"
    assert first["cam"]["loc"] == last["cam"]["loc"] and first["cam"]["target"] == last["cam"]["target"] and abs(first["cam"]["lens"] / last["cam"]["lens"] - 1) < 1e-3 and first["cam"]["roll"] == last["cam"]["roll"] == 6.0
    for k in ("flow", "scroll"):
        assert (first[k] - last[k]) % 1.0 == pytest.approx((second[k] - first[k]) % 1.0, abs=1e-6), k
    assert all(first[k] == last[k] for k in tl.ACTS if k not in ("lit", "glow_b", "arm", "flow", "scroll")) and first["whole"] is last["whole"] is False
    assert first["glow_a"] == last["glow_a"] == 0.0 and first["droop"] == last["droop"] == 0.0, "the left filament has just parted, and hangs as it does on frame 0"
    a, b = (next(s for s in tl.SHOTS if s["label"] == k) for k in ("A1-hook", tl.LOOP))
    assert a["cam"] == b["cam"] and tl.beside(0, -1)[0] == n - 1 and tl.beside(n - 1, n)[0] == 0


def test_never_more_than_three_flashes_in_a_second():
    """A film that blinks from end to end keeps the rule for viewers whom flashes can make ill (WCAG 2.3.1): no more than three in any one second, a flash
    being a light coming on and going off again. Four of them are eight switches; here they take 25 frames. The clock goes round 183 times however long
    the voice makes the film, so a shorter reading flashes faster: this is where that shows. 183 is the most this reading's length can carry."""
    n = tl.frame_count()
    lit = [r["lit"] for r in every_frame()]
    switches = [f for f in range(2 * n) if lit[f % n] != lit[(f - 1) % n]]  # (twice round: the seam is in it)
    assert len(switches) > 300
    assert min(b - a for a, b in zip(switches, switches[7:])) > tl.FPS

    def closest(cycles):
        on = [(f / n * cycles) % 1.0 < tl.FAST_ON - 1e-9 for f in range(n)]
        turns = [f for f in range(2 * n) if on[f % n] != on[(f - 1) % n]]
        return min(b - a for a, b in zip(turns, turns[7:]))

    assert closest(tl.CYCLES) > tl.FPS >= closest(tl.CYCLES + 1), "one turn more and four flashes fit into a second"


def test_the_loop_gate_holds_a_flash_against_a_flash(tmp_path):
    """In the pictures the seam is the first frame of a flash: as large a step as the flashes beside it, which the shared rule calls a jump."""
    from PIL import Image

    from benchmarks.hyperflash import assemble_hyperflash_film as film

    n = tl.frame_count()
    around = [*range(n - 9, n), *range(9)]
    scene, other = np.random.default_rng(80).uniform(40, 120, (2, 240, 135))

    def judge(name, last=lambda im: im):
        rows = []
        for k, f in enumerate(around):  # (a camera that drifts a little, a light that adds eight grey levels)
            im = scene + 0.4 * k + 8.0 * tl.frame_state(f)["lit"]
            path = tmp_path / f"{name}_{f}.png"
            Image.fromarray(np.uint8(np.clip(last(im) if f == n - 1 else im, 0, 255))).save(path)
            rows.append({"frame": f, "_path": str(path)})
        return film.loop(rows, n)

    good = judge("good")
    assert good["status"] == "PASS" and good["seam_step"] > 2.5 * good["steps_median"], "the shared rule's limit: it would fail every flash"
    assert len(good["flash_steps"]) == 2, "one flash starts on either side of the seam"
    assert judge("darker", lambda im: im - 8.0)["status"] == "FAIL", "a flash twice as strong as its neighbours is a jump"
    assert judge("elsewhere", lambda im: other)["status"] == "FAIL", "another scene is a jump"


def test_the_loop_runs_calm_then_one_filament_parts():
    rows = shot_rows(tl.LOOP)
    k = next(i for i, r in enumerate(rows) if not r["whole"])
    assert all(r["lit"] == float(tl.bright(r["t"], "norm")) and r["glow_a"] == r["glow_b"] and r["trip"] == 0.0 for r in rows[:k]) and k / tl.FPS > tl.period("norm"), "both bulbs on the calm clock first, a whole turn of it and more"
    assert rows[k - 1]["lit"] == 1.0 and tl.word_at(7, "off") - 0.06 <= rows[k]["t"] <= tl.word_end(7, "off") + 0.05, "it breaks while it is lit, on its word"
    assert all(r["lit"] == float(tl.bright(r["t"], "fast")) and r["trip"] == 1.0 and r["osc"] == 2.2 and r["cur"] == sim.ONE_A for r in rows[k:])


def test_blinking_shots_open_on_a_flash():
    for s in tl.segments():
        if s["shot"]["beat"] not in ("hold", "start"):
            st = tl.frame_state(math.ceil(s["t0"] * tl.FPS - 1e-9))
            assert st["lit"] == 1.0 and tl.since(st["t"], "fast" if s["shot"]["beat"] == "fast" else "norm") <= 1 / tl.FPS + 1e-6, s["label"]


def test_every_number_is_a_function_of_the_film_time():
    """No dice, no memory: a frame asked for alone is the frame of the whole run."""
    src = source("hyperflash_timeline", "hyperflash_sim", "render_hyperflash_film")
    assert not re.search(r"\bimport random|np\.random\.(?!default_rng\(7\))|time\.time\(\) *%", src)
    for f in (0, 105, 251, 433, 700, 1190, tl.frame_count() - 1):
        a, b = tl.frame_state(f), every_frame()[f]
        assert all(a[k] == b[k] for k in tl.ACTS) and a["cam"] == b["cam"] and sim.pose(a).keys() == sim.pose(b).keys()


def test_nothing_that_repeats_steps_too_far():
    shares = gate("no_strobe")["share"]
    assert max(shares.values()) <= tl.STEP_SHARE == 0.4 and gate("pulse")["bright_frames"]["fast"] >= 2.0


# ---------------------------------------------------------------- the picture says what the words say: each gate measures it, and a wrong picture fails

calm = lambda r: dict(lit=float(tl.bright(r["t"], "norm")))  # noqa: E731
FAKES = {
    "an arrow on the calm clock at the start": ("A1-hook", lambda r, u: calm(r)),
    "a left bulb that still burns": ("A1-hook", lambda r, u: dict(whole=True, glow_a=r["glow_b"])),
    "a hook without its card": ("A1-hook", lambda r, u: dict(card=None)),
    "a loose end that never falls": ("A2-snap", lambda r, u: dict(droop=0.0)),
    "a calm arrow while the car is telling": ("A3-tell", lambda r, u: calm(r)),
    "a break in the dark": ("A2-snap", lambda r, u: dict(lit=0.0)),
    "a turn without the live bulb beside it": ("A2-snap", lambda r, u: dict(sets=("bulb a", "wires", "module"))),
    "leads that pick up nothing at the shunt": ("B1-nocheck", lambda r, u: dict(sense=0.0)),
    "no dead bulb beside the leads": ("B1-nocheck", lambda r, u: dict(sets=("module", "bulb b", "wires"))),
    "an LED bulb that stays outside": ("B2-newled", lambda r, u: dict(led=max(r["led"], 5.0))),
    "an LED bulb that never lights": ("B2-newled", lambda r, u: dict(led_on=0.0)),
    "a right bulb that burns while the LED goes in": ("B2-newled", lambda r, u: dict(lit=1.0, glow_b=1.0)),
    "a race before the LED is judged": ("B2-newled", lambda r, u: dict(trip=1.0)),
    "a wire cut off where the right lamp should be": ("B2-newled", lambda r, u: dict(sets=("module", "led", "clamp", "wires"))),
    "a comparator that takes the LED for a bulb": ("B3-races", lambda r, u: dict(trip=0.0)),
    "a race before the comparator has gone over": ("B3-races", lambda r, u: dict(lit=float(tl.bright(r["t"], "fast")))),
    "a current that never gets through": ("C1-measure", lambda r, u: dict(front=min(r["front"], 0.4))),
    "a bulb that is out before it is said": ("C2-twobulbs", lambda r, u: dict(whole=False)),
    "a needle that stops short": ("C2b-draw", lambda r, u: dict(amps=min(r["amps"], 3.0))),
    "a filament that holds": ("C3-onedies", lambda r, u: dict(whole=True)),
    "a needle that stays up": ("C3-onedies", lambda r, u: dict(amps=sim.TWO_A)),
    "a second bulb that dies with the first": ("C4-stillshines", lambda r, u: dict(glow_b=0.0)),
    "a needle still at two bulbs": ("C4-stillshines", lambda r, u: dict(amps=sim.TWO_A)),
    "a strip without a current": ("D1-shunt", lambda r, u: dict(front=0.2)),
    "leads that pick up nothing": ("D2-thatshunt", lambda r, u: dict(sense=0.0)),
    "a column that stops half way": ("D3-tenthvolt", lambda r, u: dict(mv=min(r["mv"], 60.0))),
    "a column that stays full": ("D4-half", lambda r, u: dict(mv=sim.millivolts(sim.TWO_A))),
    "a lamp that is on before the line is crossed": ("E1-trip", lambda r, u: dict(trip=1.0)),
    "a lamp that waits": ("E1-trip", lambda r, u: dict(trip=float(u > 0.9))),
    "a marker that stops before the line": ("E2-middle", lambda r, u: dict(marker=max(r["marker"], 2.8))),
    "a comparator that has not tripped": ("E3-thatscomp", lambda r, u: dict(trip=0.0)),
    "an oscillator that keeps its pace": ("E4-oscillator", lambda r, u: dict(osc=1.0)),
    "an oscillator only twice as fast": ("E4-oscillator", lambda r, u: dict(osc=min(r["osc"], 2.0))),
    "an arrow that does not race": ("E5-arrowraces", lambda r, u: calm(r)),
    "a lever that hangs still": ("E5-arrowraces", lambda r, u: dict(arm=0.0)),
    "a bench that falls quiet": ("F1-alarm", lambda r, u: dict(lit=1.0, arm=0.0)),
    "a current as wide as two bulbs'": ("F2-toolittle", lambda r, u: dict(cur=sim.TWO_A)),
    "a column that stops over its line": ("F2-toolittle", lambda r, u: dict(mv=max(r["mv"], 85.0))),
    "a comparator that lets the LED pass": ("F3-dead", lambda r, u: dict(trip=0.0)),
    "a good bulb that really is dark": ("F3-dead", lambda r, u: dict(led_on=0.0)),
    "blocks that are never pointed at": ("G1-recap", lambda r, u: dict(spot=1.0)),
    "a name over a still contact": (tl.REVEAL, lambda r, u: dict(lit=1.0, arm=0.0)),
    "a loop whose filament holds": (tl.LOOP, lambda r, u: dict(whole=True)),
    "a last picture that is not the first": (tl.LOOP, lambda r, u: dict(droop=12.0)),
}


@pytest.mark.parametrize("name", FAKES)
def test_a_wrong_picture_fails_its_gate(name):
    label, fake = FAKES[name]
    rows = [dict(r) for r in every_frame() if r["segment"] in (label, "A1-hook")]
    for r in rows:
        if r["segment"] == label:
            r.update(fake(r, r["u"]))
            r["events"] = tl.events(r)
    assert any(p.startswith(label) for p in tl.visible_action(rows)["problems"]), name
    assert not any(p.startswith(label) for p in tl.visible_action([r for r in every_frame() if r["segment"] in (label, "A1-hook")])["problems"]), "and the film's own passes"


def test_the_voltage_is_drawn_to_scale():
    """105 mV stands over the 81 mV line and 52.5 mV under it: one scale for the column, the line and the ticks."""
    foot = G.on_board(G.BAR["u"], G.BAR["w0"])[2]
    tops = {}
    for mv in (G.TWO_MV, G.ONE_MV):
        P = sim.pose(dict(tl.frame_state(700), mv=mv))
        V = G.verts("Volt fill") @ P["Volt fill"][:3, :3].T + P["Volt fill"][:3, 3]
        tops[mv] = V[:, 2].max() / sim.K - foot
    line = G.verts("Reference line")[:, 2]
    line = (line.min() + line.max()) / 2 / sim.K - foot
    assert tops[105.0] / tops[52.5] == pytest.approx(2.0, abs=0.01) and line / tops[105.0] == pytest.approx(81 / 105, abs=0.02) and tops[52.5] < line < tops[105.0]
    for r in every_frame():
        if "module" in r["sets"] and r["segment"] in ("E1-trip", "E2-middle", "F2-toolittle"):
            assert (r["trip"] > 0.5) == (r["mv"] < 81.0) == (r["marker"] < 2.7), r["frame"]


def test_the_column_is_the_current_times_the_shunt():
    """On every frame the board is seen: 30 milliohms times that frame's own current, and nothing at all on the bar before line 4 brings it in with D3."""
    rows = [r for r in every_frame() if "module" in r["sets"]]
    assert {r["segment"] for r in rows} >= {"C1-measure", "D1-shunt", "D2-thatshunt", "D3-tenthvolt", "E1-trip", "E4-oscillator", "F1-alarm", "F3-dead", "G1-recap", "G2-relay", tl.LOOP}
    start = next(s["t0"] for s in tl.segments() if s["label"] == "D3-tenthvolt")
    for r in rows:
        on = r["t"] >= start - 1e-9 or r["segment"][0] == "A"  # (the opening is the loop's own state: everything on)
        assert (set(sim.DISPLAY) <= set(sim.shown(r))) == on and (on or not set(sim.DISPLAY) & set(sim.shown(r))), (r["frame"], r["segment"])
        assert abs(r["mv"] - 1000 * 0.030 * r["cur"]) <= 0.5, (r["frame"], r["segment"], r["mv"], r["cur"])
    led = {round(r["mv"], 1) for r in every_frame() if r["segment"] == "F3-dead"}
    assert led == {round(sim.millivolts(sim.ONE_A + tl.LED_A), 1)} == {57.3}, "one bulb and the LED's hair"


@pytest.mark.parametrize("name,spoil,problem", [
    ("a column ahead of its current", lambda r: dict(mv=105.0, cur=1.75), "drawn over"),
    ("a column that never moves", lambda r: dict(mv=52.5, cur=3.5), "drawn over"),
    ("a bar that is on in line 3", lambda r: dict(volt=1.0) if r["segment"] == "C1-measure" else {}, "too soon"),
    ("a lamp against its line", lambda r: dict(trip=0.0) if r["segment"] == "F3-dead" else {}, "disagree"),
])
def test_a_wrong_voltage_fails_its_gate(name, spoil, problem):
    r = tl.voltage_display([dict(q, **spoil(q)) for q in every_frame()])
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), (name, r["problems"])


def test_no_wire_ends_in_the_air():
    """What a wire is plugged into is in the picture's own set on every frame. part_contact skips a joint whose other part is hidden, and that let the
    first still round's LED shots through with a cut wire carrying the whole current."""
    ends = {name: {n for end in e for n in end} for name, e in tl.WIRE_ENDS.items()}
    assert set(ends) == {n for n in G.parts() if n.endswith(("wire", "wires", "leads")) or n == "Loom"}, "every wire of the film is in the table"
    assert set().union(*ends.values()) <= set(G.parts())
    rows = [r for r in every_frame() if "wires" in r["sets"]]
    assert {r["segment"] for r in rows} >= {"B1-nocheck", "B2-newled", "B3-races", "F2-toolittle", "F3-dead"} and all("module" in r["sets"] and "bulb b" in r["sets"] and {"bulb a", "led"} & set(r["sets"]) for r in rows)
    for gone, wire in (("bulb b", "Lamp wires"), ("led", "Lamp wires"), ("module", "Lamp wires")):
        cut = [dict(r, sets=tuple(x for x in r["sets"] if x != gone)) if r["segment"] == "B2-newled" else r for r in every_frame()]
        r = tl.loose_ends(cut)
        assert r["status"] == "FAIL" and all(p.startswith("B2-newled") for p in r["problems"]) and any(wire in p for p in r["problems"]), (gone, r["problems"])


def test_the_scale_has_its_line_near_the_middle():
    a, line, b = (G.scale_x(v) for v in (1.75, 2.7, 3.5))
    assert a < line < b and (line - a) / (b - a) == pytest.approx(0.543, abs=0.01), "2.7 stands where it belongs, 54 % of the way"


def test_the_current_is_drawn_as_wide_as_it_is():
    src = source("hyperflash_set")
    assert '"cur"] / sim.TWO_A' in src and "sim.ONE_A" in src
    by = {k: shot_rows(k)[-1]["cur"] for k in ("C2b-draw", "C4-stillshines", "B2-newled", "F2-toolittle")}
    assert by["C2b-draw"] == sim.TWO_A and by["C4-stillshines"] == sim.ONE_A and sim.ONE_A < by["B2-newled"] == by["F2-toolittle"] < 1.15 * sim.ONE_A < sim.TRIP_A, "the LED's own share is a hair, and no number is said of it"


def test_the_filaments_gap_opens():
    assert sim.gap(0.0) == pytest.approx(G.HAIR) and sim.gap(sim.DROP) == pytest.approx(G.WIDE_GAP, abs=0.1)
    ends = [shot_rows("A2-snap")[i]["droop"] for i in (0, -1)]
    assert ends[0] == 0.0 and abs(ends[1] - sim.DROP) < 1.0 and shot_rows("C3-onedies")[-1]["droop"] > 0.9 * sim.DROP


def test_no_hand_no_liquid_no_spark():
    src = "".join(p.read_text() for p in PACKAGE.glob("*.py"))
    names = " ".join([*G.parts(), *(p for _, p, _ in G.parts().values())]).lower()
    assert not re.search(r"\b(hands?|gloves?|fingers?|person|driver|spark|smoke|liquid|water|oil)\b", names)
    assert not re.search(r"mantaflow|fluid_type|FLUID|bpy\.ops\.fluid|particle_system|FLIP", src), "no simulation of any liquid"


def test_only_the_films_own_lights_shine():
    """Filaments (and the LED's dies and the car's lamps), the arrow, the current, the reference lines, the comparator's lamp, the pulses; nothing else has emission, and the render says so again (hyperflash_set.emitters)."""
    src = source("hyperflash_set")
    glows = set(re.search(r"^GLOWS = \((.+)\)", src, re.M).group(1).replace('"', "").split(", "))
    assert glows == {"Filament glow", "Arrow glow", "Trace glow", "Line glow", "Lamp glow", "Pulse glow", "LED glow", "Car lamp glow"}
    makers = src[src.index("def filament():"):src.index("def amber_glass():")]
    assert src.count("TS.shine(") == makers.count("TS.shine(") == 5 and "ShaderNodeEmission" not in src, "five ways to shine, all of them made there"
    named = set(re.findall(r'(?:R\.pbr|lens)\("([^"]+ glow)"', src))
    assert named == glows
    body = src[src.index("def emitters()"):]
    assert "in GLOWS" in body and '"Emission Strength"' in body
    assert 'ctx["emitters"] = HS.emitters()' in source("render_hyperflash_film") and "visible_camera = False" in src, "the small lamps are never seen themselves"


def test_nothing_is_written_in_the_scene():
    """Dials, scale and cluster carry strokes, the board corner marks, the chip nothing: no font, no text object, no digits."""
    src = source("render_hyperflash_film", "hyperflash_set", "hyperflash_geom", "hyperflash_sim")
    assert not re.search(r"text_add|TextCurve|\"FONT\"|curves\.new|ImageFont|\.text\(", src) and "U643" not in "".join(p.read_text() for p in PACKAGE.glob("*.py"))
    from benchmarks.hyperflash import assemble_hyperflash_film as film

    r = film.text_on_screen()
    assert r["status"] == "PASS" and r["scene_text"] == {} and len(r["cards"]) == 8


def test_no_card_lies_over_what_is_read():
    """The first still round: one card over half of C4's ammeter, another over two fifths of the block above the one it named."""
    r = gate("card_clear")
    assert set(r["covered"]) >= {"C3-onedies: ammeter", "D1-shunt: shunt", "E1-trip: comparator", "E3-thatscomp: comparator", "E3-thatscomp: oscillator", "F3-dead: comparator"} and set(r["covered"].values()) == {0.0}
    assert all(not st["card"] for st in shot_rows("C4-stillshines"))
    assert tl.under_card(dict(shot_rows("C4-stillshines")[5], card="3.5 A \u2192 1.75 A"), "ammeter") > 0.3, "what C4 looked like"
    old = tl.look(G.on_board(40.75, 46.0, 4.0), 18, 9, 58.0, 0.05)
    assert tl.under_card(dict(shot_rows("E3-thatscomp")[5], cam=old), "oscillator") > 0.15, "and E3, from further off"


@pytest.mark.parametrize("label,az,el,width,comparator,bar", [("D1-shunt", -20, 13, 72.0, 0.35, 0.26), ("D2-thatshunt", 16, 11, 60.0, 0.28, 0.27)])
def test_the_shunts_own_card_hides_no_block_of_its_line(label, az, el, width, comparator, bar):
    """The second still review: the card that names the shunt lay over the comparator and the voltage bar. On no frame of the two shots now; and the framing it
    measured still gives its numbers here."""
    rows = shot_rows(label)
    assert all(r["card"] == "30 m\u03a9 SHUNT" for r in rows)
    assert {tl.under_card(r, n) for r in rows for n in ("shunt", "comparator", "volt bar")} == {0.0}
    old = [dict(r, cam=dict(tl.look(tl.U(27.0, G.SHUNT["w"]), az, el, width, 0.08), lens=36 * 2.6 * (1 + (0.10 if label == "D1-shunt" else 0.08) * r["u"]))) for r in rows]
    assert [max(tl.under_card(r, n) for r in old) for n in ("comparator", "volt bar")] == pytest.approx([comparator, bar], abs=0.01)


def test_the_led_is_in_the_picture_as_it_is_spoken_of():
    """"Put in an LED that draws too little": the LED bulb, the shunt it draws through and the voltage bar that sinks, all of each on every frame (the bulb was
    out of the picture, 0 to 3 % of it, up to the second still review)."""
    for r in shot_rows("F2-toolittle"):
        for name in ("led bulb", "shunt", "volt bar"):
            x0, x1, y0, y1 = say.box01(r, name)
            assert 0 < x0 < x1 < 1 and 0 < y0 < y1 < 1, (r["frame"], name)


def sizes(rows, name):
    """How big a part is on each frame: the larger side of its box, what of it is in the picture, as a share of the picture's."""
    return [max(min(1.0, x1) - max(0.0, x0), min(1.0, y1) - max(0.0, y0)) for x0, x1, y0, y1 in (say.box01(r, name) for r in rows)]


def test_the_closeup_gate_is_handed_every_frame(monkeypatch):
    """hook_gate.part_closeup keeps the last half of what it is handed. The timeline handed it a sample of that half, so it judged the last quarter, where a
    push-in is at its closest, and read every shot larger than the silent review did. Now it is handed what the assembly hands it: all of the shot."""
    handed, judge = [], hook_gate.part_closeup
    monkeypatch.setattr(hook_gate, "part_closeup", lambda shots: handed.extend(shots) or judge(shots))
    report = tl.part_closeup()
    segs = [s for s in tl.segments() if s["shot"]["part"]]
    assert report["status"] == "PASS" and len(segs) == len(handed) == len(report["shots"]) == 22
    for s, given, row in zip(segs, handed, report["shots"]):
        rows, name = shot_rows(s["label"]), s["shot"]["part"]["name"]
        assert (given["label"], given["part"]) == (row["label"], row["part"]) == (s["label"], name)
        assert [r["frame"] for r in rows] == tl._frames(s) and given["boxes"] == [say.box01(r, name) for r in rows], s["label"]
        assert row["size_min"] == round(min(sizes(rows[len(rows) // 2:], name)), 3), s["label"]
    assert next(r["size_min"] for r in report["shots"] if r["label"] == "B2-newled") >= 0.37


def test_the_led_bulb_framed_too_wide_fails_before_the_silent_review(monkeypatch):
    """B2 as the first silent review failed it: 45 units wide, the LED bulb under 35 % of the picture on the first six frames of the shot's last half."""
    cam = tl.look((32.0, 6.0, 42.0), -10, 8, 45.0, 0.04)
    old = tuple(dict(s, shot=dict(s["shot"], cam=cam)) if s["label"] == "B2-newled" else s for s in tl.segments())
    rows = [tl.frame_state(r["frame"], old) for r in shot_rows("B2-newled")]
    last = rows[len(rows) // 2:]
    half = dict(zip([r["frame"] for r in last], sizes(last, "led bulb")))
    assert min(half, key=half.get) == 220 and half[220] == pytest.approx(0.34691, abs=2e-5), "the size it had in the rendered frame"
    assert [f for f, v in half.items() if v < hook_gate.PART_MIN_SIZE] == [220, 221, 222, 223, 224, 225]
    r = hook_gate.part_closeup([dict(label="B2-newled", part="led bulb", boxes=[say.box01(st, "led bulb") for st in rows])])
    assert r["status"] == "FAIL" and r["shots"][0]["size_min"] == 0.347
    monkeypatch.setattr(tl, "segments", lambda: old)
    assert tl.part_closeup()["problems"] == r["problems"], "and the timeline's own gate says so, of this shot alone"


def test_the_arrow_is_a_lamp_behind_a_lens():
    """Not a plate on the panel: it stands 1 to 1.5 units behind the cluster's face, at the foot of a well that opens toward the lens, under a clear cover;
    its light is strongest in its middle."""
    face = G.CLUSTER["y"]
    glyph, well, cover = (np.asarray(G.parts()[n][0][0]) for n in ("Arrow glyph", "Arrow well", "Arrow lens"))
    front = glyph[:, 1].min()
    assert 1.0 <= front - face <= 1.5 and well[:, 1].min() == pytest.approx(face, abs=0.02) and face < cover[:, 1].min() < cover[:, 1].max() < front, "face, cover, arrow, in this order from the lens"
    assert np.ptp(well[:, 0]) > np.ptp(glyph[:, 0]) + 1.5 and np.ptp(well[:, 2]) > np.ptp(glyph[:, 2]) + 1.5, "the well opens round it: its slopes catch the light"
    away = np.asarray(G._glyph()[2])
    assert away.min() < 0.05 and away.max() == pytest.approx(1.0) and {"Arrow well", "Arrow lens"} <= set(sim.SETS["cluster"])


def test_the_led_bulb_is_many_small_packages_on_dark_boards():
    """The first round's was nine tiles of 12 mm on a black core. A retrofit bulb carries packages of 2.8 x 3.5 mm: 1.12 x 1.40 units. Its boards are dark: on
    round R2's white ones the lit bulb could not be told from the dead one."""
    c, places = G.LED_CHIP, G.led_places()
    assert (c["wide"] * 2.5, c["high"] * 2.5) == (pytest.approx(2.8), pytest.approx(3.5))
    seen = [a for a in G.LED_SIDES if abs(a) < 90]
    assert len(places) * len(seen) >= 18 and len(places) * len(G.LED_SIDES) == 84, "42 of them on the three boards the lens sees"
    V, F = G.led_dies()
    assert len(V) % (len(places) * len(G.LED_SIDES)) == 0, "one window each"
    one = np.asarray(V)[:len(V) // 84]
    assert np.ptp(one, axis=0).max() <= c["high"] and np.ptp(one[:, 2]) >= 0.7 * c["high"]
    parts = G.parts()
    assert parts["LED board"][1] == parts["LED pads"][1] == parts["LED dies"][1] == "led_bulb" and "led board" in parts["LED board"][2] and "solder" in parts["LED pads"][2]
    board, tin = (numbers(re.search(rf'"{name}": pbr\("[^"]+", (\([^)]+\))', source("hyperflash_set")).group(1)) for name in ("led board", "solder"))
    assert max(board) <= 0.10 and min(tin) >= 0.6 and {"LED board", "LED pads", "LED dies"} <= set(sim.OWN["led bulb"]) | {m for m, _ in sim.GROUPS["led bulb"]}


# The film's view (AgX, medium high contrast, exposure 0.05) as a formula: a matrix, grey's own curve from 2**-9 to 2**3, a matrix. Fitted to 971 greys and warm colours
# sent through Blender 5.0.1's own without a render: on every one of them its luminance is within 0.021 of the real one, on average within 0.004.
VIEW_IN = ((0.564, 0.387, 0.0843), (0.1454, 0.7807, 0.1092), (0.0919, 0.1852, 0.7581))
VIEW_CURVE = (0.002, 0.009, 0.028, 0.070, 0.134, 0.229, 0.369, 0.546, 0.699, 0.814, 0.897, 0.957, 1.0)
VIEW_OUT = ((1.676, -0.368, -0.309), (-0.378, 1.268, 0.109), (-0.089, -0.391, 1.494))
LED_LINES = dict(head=1.8, beside=5.0, colour=0.40)  # the second still review's: the bulb's head lit over dark, a lit window over the board beside it, how saturated a lit window is


def numbers(text):
    return tuple(float(v) for v in re.findall(r"\d+\.?\d*", text))


def on_screen(light):
    """The screen's sRGB value (0 to 1) of light in the scene (red, green, blue)."""
    y = np.interp(np.log2(np.maximum(np.asarray(light, float) @ np.transpose(VIEW_IN), 1e-9)), np.arange(-9, 4), VIEW_CURVE)
    return np.clip(y ** 1.8 @ np.transpose(VIEW_OUT), 0, 1) ** (1 / 1.8)


def measured(code):
    """A screen value turned back into linear light, its luminance: how the review measured its stills."""
    return np.where(code <= 0.04045, code / 12.92, ((code + 0.055) / 1.055) ** 2.4) @ (0.2126, 0.7152, 0.0722)


def led_materials():
    """The LED bulb's own numbers, off the scene's code."""
    src, triple = source("hyperflash_set"), r"(\([^)]+\))"
    dead, edge, strength, rim, heart = re.search(rf'"led": lens\("LED glow", {triple}, {triple}, ([\d.]+), coat=[\d.]+, rim=([\d.]+), heart={triple}\)', src).groups()
    board, gloss = re.search(rf'"led board": pbr\("LED substrate", {triple}, [\d.]+(?:, Specular_IOR_Level=([\d.]+))?\)', src).groups()
    return dict(dead=numbers(dead), edge=numbers(edge), strength=float(strength), rim=float(rim), heart=numbers(heart), board=numbers(board), gloss=float(gloss or 0.5))


def led_on_screen(dead, edge, strength, rim, heart, board, gloss):
    """What the review measured on frames 231 (dark) and 227 (lit), the hardest of its three pairs, from the materials alone: head, beside, colour, as in LED_LINES.

    A surface in that shot gives back 0.86 of its own colour, and 0.033 more as a sheen (at the shader's own gloss, 0.5); the boards 0.13 of theirs on top while
    the bulb is lit: read off the white boards and the dark ones on the two frames. The head is windows (their share of a board, off the mesh), board (0.78 of
    it, the packages' bodies with it), and what is the same on both frames (0.0375: the silver pads, and the right bulb's light, which has only begun to fade
    on frame 231). Of seventeen sets of materials drawn and measured in round R3, and of R2's on its own stills, this gives the head within
    3 %."""
    c, b = G.LED_CHIP, G.LED_BOARD
    window = len(G.led_places()) * 0.80 * c["wide"] * 0.82 * c["high"] / (b["wide"] * (b["z1"] - b["z0"]))
    gives = lambda colour, shine=0.5, back=0.86: back * np.asarray(colour) + 0.033 * shine / 0.5  # noqa: E731
    away = (np.arange(40) + 0.5) / 40  # (the mesh's own: 0 in a window's middle, 1 at its edge; there is more window further out)
    near, share = (1 - away) ** 2 * (1 + 2 * away), away / away.sum()
    lit = on_screen(strength * (rim + (1 - rim) * near)[:, None] * (np.asarray(edge) + np.outer(near, np.subtract(heart, edge))) + gives(dead))
    chip, off = share @ measured(lit), measured(on_screen(gives(dead)))
    board_lit, board_dark = (measured(on_screen(gives(board, gloss, back))) for back in (0.86 + 0.13, 0.86))
    head = [window * v + 0.78 * u + 0.0375 for v, u in ((chip, board_lit), (off, board_dark))]
    return dict(head=head[0] / head[1], beside=chip / board_lit, colour=1 - (share @ lit).min() / (share @ lit).max())


def test_the_lit_led_can_be_told_from_the_dead_one():
    """The second still review's one required fix: "a good bulb reads as dead" was said over a lit LED that looked like a dead one, and every gate had passed it,
    because they ask only whether it is switched on. The three lines are the review's own (LED_LINES), and they are asked of the same thing: screen values
    turned back into linear light. Here they come from the materials; on renders: the plan's Review log, round R3."""
    got = led_on_screen(**led_materials())
    assert all(got[k] >= line for k, line in LED_LINES.items()), got


@pytest.mark.parametrize("name,was,head,beside", [
    ("round R2: white boards, bright dead windows", dict(board=(0.50, 0.49, 0.47), gloss=0.5, dead=(0.42, 0.19, 0.022), rim=0.22), 1.13, 1.22),
    ("the review's first proposal: its boards keep their sheen", dict(board=(0.05, 0.05, 0.05), gloss=0.5, dead=(0.20, 0.09, 0.012), rim=0.22), 1.53, 7.55),
    ("dark windows on black boards that shine", dict(board=(0.012, 0.012, 0.012), gloss=0.5, dead=(0.10, 0.045, 0.006), rim=0.22), 1.77, 16.2),
    ("nothing but more light", dict(board=(0.50, 0.49, 0.47), gloss=0.5, dead=(0.42, 0.19, 0.022), rim=0.22, strength=8.0), None, None),
])
def test_an_led_that_reads_as_dead_is_caught(name, was, head, beside):
    """What was tried and fell short, with the two numbers its render gave (the last one was never drawn): the test above would have failed each of them."""
    got = led_on_screen(**{**led_materials(), **was})
    assert got["head"] < LED_LINES["head"], (name, got)
    if head:
        assert got["head"] == pytest.approx(head, rel=0.05) and got["beside"] == pytest.approx(beside, rel=0.07), (name, got)
    else:
        assert got["beside"] < LED_LINES["beside"] and got["colour"] < LED_LINES["colour"], (name, got)


def test_the_current_is_one_soft_light_not_a_striped_tape():
    """The first round's band was orange with cream arrowheads. Now one amber: never more than twice as bright in one place as in another, soft over at
    least the last fifth of its width, and nothing pale in it."""
    src = source("hyperflash_set")
    body = src[src.index("def trace():"):src.index("def line():")]
    low, high = (float(v) for v in re.search(r"^SWELL = \(([\d.]+), ([\d.]+)\)", src, re.M).groups())
    assert high / low <= 2.0 and body.count("TS.shine(") == 1
    r, g, b = (float(v) for v in re.search(r"TS\.shine\(mt, \(([\d.]+), ([\d.]+), ([\d.]+)\)", body).groups())
    assert r == 1.0 and g <= 0.35 and b <= 0.06, "deep amber, no cream"
    outer, inner = (float(v) for v in re.search(r"WW\._ramp\(mt, out, ([\d.]+), ([\d.]+)\), come", body).groups())
    assert outer == 1.0 and inner <= 0.80, "gone at the edge, whole at four fifths of the way to it"
    for name, (V, F, marks) in G.traces().items():
        across = np.asarray(marks["across"])
        assert set(marks) == {"along", "across", "fade", "round"} and all(len(m) == len(V) for m in marks.values()), name
        assert np.abs(across).max() <= 1.0 + 1e-9 and np.ptp(np.asarray(marks["along"])) > 3.0, name


def test_cuts_on_one_part_change_the_angle():
    segs = tl.segments()
    for a, b in zip(segs, segs[1:]):
        if not (a["shot"]["part"] and b["shot"]["part"]) or a["shot"]["part"]["name"] != b["shot"]["part"]["name"]:
            continue
        ends = [tl.frame_state(math.ceil(a["t1"] * tl.FPS - 1e-9) - 1)["cam"], tl.frame_state(math.ceil(b["t0"] * tl.FPS - 1e-9))["cam"]]
        d = [np.subtract(c["loc"], c["target"]) for c in ends]
        turn = math.degrees(math.acos(np.clip(d[0] @ d[1] / np.linalg.norm(d[0]) / np.linalg.norm(d[1]), -1, 1)))
        assert turn >= 15, f"{a['label']} to {b['label']}: {turn:.1f} degrees"


# ---------------------------------------------------------------- the parts


@pytest.mark.parametrize("name", list(G.parts()))
def test_meshes_are_usable(name):
    (V, F, fm), part, mats = G.parts()[name]
    V = np.asarray(V, float)
    assert np.isfinite(V).all() and 0 <= min(map(min, F)) and max(map(max, F)) < len(V) and len(fm) == len(F)
    assert max(fm) < len(mats) and part


def test_every_shown_object_has_a_mesh_and_a_place():
    known = set(G.parts())
    for s in tl.segments():
        for st in (tl.frame_state(math.ceil(s["t0"] * tl.FPS - 1e-9)), state(s["label"], 0.99)):
            P = sim.pose(st)
            assert set(P) <= known and all(np.isfinite(m).all() and np.linalg.det(m[:3, :3]) > 0 for m in P.values()), s["label"]
            assert set(sim.shown(st)) <= set(P)


def test_the_open_armature_clears_the_comparators_lamp():
    """The still check measures every crossing; this one, found by its scan when the comparator moved down the board, shows without Blender too."""
    st = max(every_frame(), key=lambda r: r["arm"])
    assert st["arm"] == pytest.approx(G.ARM_OPEN)
    P = sim.pose(st)
    arm, *near = ((G.verts(n) @ P[n][:3, :3].T + P[n][:3, 3]) / sim.K for n in ("Armature", "Comparator", "Comparator lamp"))
    (x0, _, _), (x1, y1, top) = arm.min(0), arm.max(0)
    for V in near:
        beside = V[(V[:, 0] > x0 - 0.5) & (V[:, 0] < x1 + 0.5) & (V[:, 1] < y1 + 0.2)]
        assert not len(beside) or beside[:, 2].min() > top + 0.02, (beside.min(0), arm.max(0))


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    real = {p for _, p, _ in G.parts().values()}
    assert {q for j in (*sim.JOINTS, sim.HOME) for q in (j["a"], j["b"])} <= real | {"car"} and set(sim.ANCHORS) <= real
    assert sim.SEATS == set() and all(sim.free(r) == () for r in every_frame()[::50]), "no two parts cross, nothing is in the air"
    joints = [part_contact.joint(**j) for j in sim.joints(tl.frame_state(0))]
    parts = ["bench", "socket", "terminals", "housing", "board", "shunt"]
    seated = {("bench", "socket"): 1e-5, ("socket", "terminals"): 1e-5, ("housing", "terminals"): 1e-5, ("board", "housing"): 1e-5, ("board", "shunt"): 1e-5}
    judge = lambda near: part_contact.judge(parts, near, joints, sim.ANCHORS, free=())  # noqa: E731
    clean = part_contact.no_floating([{"frame": 0, "segment": "A1-hook", "parts": [{"gaps": judge(seated)}]}])
    broken = part_contact.no_floating([{"frame": 0, "segment": "A1-hook", "parts": [{"gaps": judge({**seated, ("board", "shunt"): 0.004})}]}])
    assert clean["status"] == "PASS" and broken["status"] == "FAIL", (clean, broken)


def test_the_led_bulb_is_asked_to_sit_only_once_it_is_home():
    rows = shot_rows("B2-newled")
    asked = [sim.HOME in sim.joints(r) for r in rows]
    assert not asked[0] and asked[-1] and all(a == (r["led"] < 1e-6) for a, r in zip(asked, rows)) and "clamp" in rows[0]["sets"], "a clamp carries it, no hand"


def test_only_a_subjects_own_parts_are_let_through_its_view():
    known = set(G.parts())
    for name, own in sim.OWN.items():
        assert name in sim.GROUPS and set(own) <= known, name
    for name, group in sim.GROUPS.items():
        assert {m for m, _ in group} <= known, name
    used = {n for names in say.SUBJECTS.values() for n in names}
    assert used <= set(sim.GROUPS)
    assert not set(sim.OWN["comparator"]) & {"Chip", "Volt bar", "Relay iron"} and not set(sim.OWN["arrow"]) - {"Cluster", "Arrow well"}


# ---------------------------------------------------------------- captions and sound


@functools.lru_cache(maxsize=None)
def burned():
    from benchmarks.hyperflash import assemble_hyperflash_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    return audio, film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text())


def test_captions_fit_and_carry_no_dash():
    from benchmarks.hyperflash import hyperflash_overlay as ov
    from benchmarks.identity import captions

    audio, text = burned()
    r = ov.caption_check(audio, text)
    assert r["status"] == "PASS" and r["widest_px"] <= captions.MAX_LINE_PX == 900, r
    assert not any(c in " ".join(say.LINES) + text for c in "\u2014\u2013")
    rows = ov.caption_lines(text)
    assert rows and all(1 <= len(c) <= 2 for c in rows)
    assert not any(row.strip() in ("-", ",", ".") or row.startswith(("-", ",")) or row.rstrip().endswith("-") for c in rows for row in c), "no mark stands alone, no row ends in a dash"
    text_of = [" ".join(c) for c in rows]
    assert any("flasher relay." in t for t in text_of) and any("30-milliohm shunt." in t for t in text_of) and any("2.2 times" in t for t in text_of) and any("3.5 amps." in t for t in text_of) and any("81 millivolts," in t for t in text_of), "a number keeps its unit, a name its words"
    assert all(1 <= len(c["text"].split()) <= 6 for c in audio["cues"])


@pytest.mark.parametrize("spoil,problem", [(lambda t, w: t.replace(w, w + "\u2014", 1), "dash"), (lambda t, w: t.replace(w, w + " and a great many more words than one row can hold", 1), "px wide"),
                                           (lambda t, w: t.replace(w, w + r"\N\N" + w, 1), "row")])
def test_a_broken_caption_fails(spoil, problem):
    from benchmarks.hyperflash import hyperflash_overlay as ov

    audio, text = burned()
    word = next(row for c in ov.caption_lines(text) for row in c).split()[0]
    head, _, events = text.partition("[Events]")
    r = ov.caption_check(audio, head + "[Events]" + spoil(events, word))
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_the_silent_gaps_have_the_low_caption_band():
    from benchmarks.hyperflash import assemble_hyperflash_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    assert {film.caption_band(f / tl.FPS, audio) for f in range(0, tl.frame_count(), 5)} == {(1160, 1480)}


def test_the_audio_is_the_frozen_take():
    from benchmarks.hyperflash.build_audio import spoken_text

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    capture = json.loads((tl.AUDIO_DIR / "capture/capture.json").read_text())
    assert [b["text"] for b in capture["beats"]] == SCRIPT and {b["rate"] for b in capture["beats"]} == {"-8%"} and {b["voice"] for b in capture["beats"]} == {"en-US-AndrewNeural"}
    assert all(hashlib.sha256((tl.AUDIO_DIR / f"capture/beat_{i:02d}.mp3").read_bytes()).hexdigest() == b["audio_sha256"] for i, b in enumerate(capture["beats"], 1))
    assert [spoken_text(line) for line in SCRIPT] == say.LINES == [b["narration_en"] for b in audio["beats"]]
    assert hashlib.sha256((tl.AUDIO_DIR / "narration.wav").read_bytes()).hexdigest() == audio["narration_sha256"] and audio["status"] == "PASS"
    assert all((tl.AUDIO_DIR / f"voice_{i:02d}.wav").exists() for i in range(1, 8))
    assert max(audio["silence_gaps"]) < 0.6 and audio["voice_onset_s"] <= hook_gate.FIRST_WORD_MAX_S, "no long silence, and the first word at once"


def test_sound_cues_sit_on_the_picture():
    from benchmarks.hyperflash import hyperflash_sfx as sfx

    labels, plan = {s["label"] for s in tl.segments()}, PLAN.read_text()
    assert set(sfx.CUES) == labels and all(f"| {k} | {v} |" in plan for k, v in sfx.CUES.items())
    segs, rows = sfx._states()
    clicks = sfx.switches(rows)
    assert {label for _, _, label in clicks} == set(sfx.TICK) == {s["label"] for s in segs if s["shot"]["beat"] != "hold"}, "a click only where something blinks"
    for at, on, label in clicks:
        r = rows[min(len(rows) - 1, math.ceil(at * tl.FPS - 1e-6))]
        assert abs(r["t"] - at) <= 1 / tl.FPS + 1e-6 and (r["lit"] == float(on) or r["segment"] != label), (at, label)
    events = sfx.render(int(tl.film_seconds() * sfx.SR))[1]
    for name, what, where in (("snap", "the coil parts", ("C3-onedies", tl.LOOP)), ("trips", "the comparator trips", ("B3-races", "E1-trip", "F2-toolittle")), ("led_in", "the LED bulb is home", ("B2-newled",)), ("two_amps", "the needle lands on 3.5", ("C2b-draw",))):
        heard = [e["film_s"] for e in events if e["sound"].startswith(what)]
        assert np.allclose(heard, [t - 0.01 for t, label in sfx._onsets(rows, name) if label in where], atol=0.002) and len(heard) == len(where), what
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL and sfx.SCENE_DUCK_DB <= -8 and sfx.HIT_DUCK_DB <= -16


@pytest.mark.parametrize("meter", [False, pytest.param(True, marks=pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)"))])
def test_every_word_stands_over_the_sound(tmp_path, monkeypatch, meter):
    """Word by word on this recording: at least 6 dB over the effects and the music. That needs no meter; the loudness does."""
    from benchmarks.hyperflash import hyperflash_sfx as sfx

    if not meter:
        monkeypatch.setattr(sfx, "lufs", lambda path: (-15.0, -2.5))
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["word_margins"]["under_6db_mean"] == [], r["word_margins"]
    assert r["speech_over_effects_db_min"] >= 8
    if meter:
        assert -16.5 <= r["mix_lufs"] <= -13.5 and r["mix_true_peak_dbfs"] <= -1.0


# ---------------------------------------------------------------- the renderer


def test_renderer_reads_without_blender():
    from benchmarks.hyperflash import render_hyperflash_film as R

    assert len(R.sources_sha()) == 64 and len(R.JOINTS) == len(sim.JOINTS) + 1 and R.tl is tl and R.NOT_PARTS and R.SEATS is sim.SEATS
    src = source("render_hyperflash_film")
    hashed = {Path(f).name for f in re.findall(r'"([./\w]+)"', src[src.index("files = ["):src.index("return hashlib")])}
    drawn = source("render_hyperflash_film", "hyperflash_set", "hyperflash_geom", "hyperflash_sim")
    used = set(re.findall(r"^\s*from benchmarks(?:\.\w+)? import (\w+)", drawn, re.M)) | set(re.findall(r"^\s*from benchmarks\.\w+\.(\w+) import", drawn, re.M))
    assert {"door_real", "wheel_world", "wheel_set", "common", "look", "sync_set", "cv_boot_car", "cv_boot_set"} <= used <= hashed, used - hashed
    assert not hashed & {"hyperflash_overlay", "assemble_hyperflash_film", "hyperflash_sfx"}, "what is laid over a frame later is not in it"
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))


def test_a_frame_is_measured_once():
    after = source("render_hyperflash_film")
    after = after[after.index("def main("):].split("info, real = render_one(")[1]
    assert "pose_only(ctx, st)" in after and not re.search(r"(?<!\w)place\(", after) and after.index("pose_only(ctx, st)") < after.index("clip_check(ctx, st)") < after.index("contact_check(ctx, st)")


def test_look_is_the_quality_tier():
    from benchmarks.hyperflash.render_hyperflash_film import DAYLIGHT, NO_BEVEL, SHARP
    from benchmarks.realism.params import quality_report

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    src = source("render_hyperflash_film")
    assert 'world="keep"' in src and "R=DAYLIGHT" in src and set(NO_BEVEL) <= set(G.parts()) and set(SHARP) <= set(G.parts())
    assert abs(DAYLIGHT.bevel_mm - 0.6 * G.SCALE) < 1e-9, "0.6 mm of the part's own size"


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
    from benchmarks.hyperflash import render_hyperflash_film as R

    cards, prefs, sc = scene(*kinds)
    assert R.force_gpu(sc, prefs) == [f"{want} device"]
    assert sc.cycles.device == "GPU" and cards.compute_device_type == want and [d.type for d in cards if d.use] == [want]


def test_without_a_card_the_cpu_keeps_the_work():
    from benchmarks.hyperflash import render_hyperflash_film as R

    cards, prefs, sc = scene("CPU")
    assert R.force_gpu(sc, prefs) == [] and sc.cycles.device == "CPU" and cards.compute_device_type == "NONE"


def test_the_card_is_forced_again_after_build_whatever_the_profile():
    """EP.74: build() starts from Blender's factory settings, which forget the card, and the film was traced on the CPU."""
    src = source("render_hyperflash_film")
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
    from benchmarks.hyperflash import render_hyperflash_film as R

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
    from benchmarks.hyperflash import render_hyperflash_film as R

    assert R.require_gpu(["RTX device"]) == ["RTX device"]
    for none in ([], None):
        with pytest.raises(SystemExit, match="no graphics card found"):
            R.require_gpu(none)
    flag = subprocess.run([sys.executable, "-c", "from benchmarks.hyperflash import render_hyperflash_film as R; R.require_gpu([])"], cwd=ROOT, capture_output=True, text=True)
    assert flag.returncode == 1 and "no graphics card found" in flag.stderr
    main = source("render_hyperflash_film")
    main = main[main.index("def main("):]
    assert main.index("film_light(ctx)") < main.index("require_gpu(ctx[") < main.index("for f in frames:"), "after the last time the cards are looked for, before the first frame"


def test_every_record_names_its_device():
    from benchmarks.hyperflash import assemble_hyperflash_film as film
    from benchmarks.hyperflash import render_hyperflash_film as R

    _, prefs, sc = scene("CPU", "OPTIX")
    ctx = dict(sc=sc, cards=R.force_gpu(sc, prefs))
    assert R.device_record(ctx)["device"] == "GPU" and R.device_record(ctx)["cards"] == ["OPTIX device"]
    src = source("render_hyperflash_film")
    assert "**device_record(ctx)" in src[src.index("def render_one("):src.index("def still_camera_picture(")]

    def frames(*rows):
        return [dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(rows)]

    assert film.devices(frames(("GPU", ["x"]), ("GPU", ["x"])))["status"] == "PASS" and film.devices(frames(("CPU", [])))["status"] == "PASS"
    for bad in ([("CPU", ["x"])], [("GPU", ["x"]), ("CPU", [])], [(None, [])]):
        assert film.devices(frames(*bad))["status"] == "FAIL", bad
    assert film.devices(frames(("GPU", ["x"]), ("GPU", ["x"])), "GPU")["status"] == "PASS" and film.devices(frames(("CPU", []), ("CPU", [])), "CPU")["status"] == "PASS"


@pytest.mark.parametrize("rows,planned,problem", [
    ([("GPU", ["x"]), (None, None)], None, "1 frames without a device, from 1"),
    ([("GPU", [])], None, "name no graphics card"),
    ([("CPU", ["x"]), ("CPU", ["x"])], "CPU", "had a graphics card (x)"),
    ([("GPU", ["x"]), ("CPU", [])], None, "mixed devices"),
    ([("GPU", ["x"]), ("GPU", ["y"])], "GPU", "mixed devices"),
    ([("CPU", []), ("CPU", [])], "GPU", "2 frames were rendered on the CPU, the plan was the GPU, from 0"),
    ([("GPU", ["x"])], "CPU", "the plan was the CPU"),
    ([], "GPU", "no frames"),
])
def test_a_film_off_the_wrong_device_fails(rows, planned, problem):
    from benchmarks.hyperflash import assemble_hyperflash_film as film

    r = film.devices([dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(rows)], planned)
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_the_plan_is_the_card_but_in_ci(monkeypatch):
    """GitHub's runners have none: a film rendered there on the CPU still passes, and one that fell back to the CPU anywhere else does not."""
    from benchmarks.hyperflash import assemble_hyperflash_film as film

    cpu = [dict(frame=i, parts=[dict(realism=dict(device="CPU", cards=[]))]) for i in range(3)]
    for ci, want, status in (("true", "CPU", "PASS"), ("", "GPU", "FAIL")):
        monkeypatch.setenv("GITHUB_ACTIONS", ci)
        assert film.planned_device() == want and film.devices(cpu, film.planned_device())["status"] == status
    src = source("assemble_hyperflash_film")
    assert "default=planned_device()" in src and '"devices": devices(frames, a.device)' in src


# ---------------------------------------------------------------- files, reviews, workflow


def test_assets_are_pinned_listed_and_used():
    plan, used = PLAN.read_text(), source("hyperflash_set") + (ROOT / "benchmarks/turbocharger/turbo_set.py").read_text() + (ROOT / "benchmarks/synchronizer/sync_set.py").read_text()
    from benchmarks.synchronizer import sync_assets

    assert assets.PINS == sync_assets.PINS, "EP.79's files, and no new download"
    assert "CC0" in assets.LICENSE and f"{assets.SKY}_4k.exr" in assets.PINS
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and assets.url(name).startswith("https://dl.polyhaven.org/")
        assert sha in plan and Path(name).name in plan, name
        if name.endswith(".jpg"):
            scan, kind = re.fullmatch(r"(.+?)_(diff|nor_gl|rough)_2k", Path(name).stem).groups()
            assert f'"{scan}", "{kind}"' in used, f"{name} is fetched but never used"


def test_edit_layer_runs_on_every_shot():
    from PIL import Image, ImageChops

    from benchmarks.hyperflash import hyperflash_overlay as ov

    im = Image.new("RGB", (270, 480), (90, 86, 80))
    for s in tl.segments():
        assert ov.frame(im, [], state(s["label"], 0.96), {}, im).size == im.size
    st = next(r for r in every_frame() if r["again"] and r["again"]["age"] > 0.2)
    assert ImageChops.difference(ov.frame(im, [], st, {}, im), ov.frame(im, [], dict(st, again=None), {}, im)).getbbox(), "the first card's second showing is drawn"


def test_the_silent_review_writes_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.hyperflash import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    for f in (0, next(r["frame"] for r in every_frame() if r["again"])):
        review.picture(Image.new("RGB", review.SIZE, (80, 80, 80)), tl.frame_state(f), {})


def test_review_request_plans_whole_shots():
    from benchmarks.hyperflash import review_request as rr

    assert set(rr.shots()) == {s["label"] for s in tl.segments()} and set(rr.boundary()) <= set(range(tl.frame_count()))
    jobs = rr.plan(rr.STILLS_PATH, dict(stills=[f for f, _ in tl.still_frames()], res_scale=0.5, samples=32))
    assert jobs["film"] is False and jobs["samples"] == 32 and jobs["res_scale"] == 0.5
    with pytest.raises(ValueError):
        rr.plan("examples/experiments/hyperflash-film-request.json", {})


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.hyperflash.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == "docs/episodes/ep80-level-c.json"
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep80-hyperflash", head_sha="a" * 40, path=".github/workflows/ep80-hyperflash-film.yml", id=42)
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, "examples/experiments/hyperflash-film-request.json", run, [dict(name="ep80-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
    assert delivery_request(request, *args)["film"] is True
    for bad in (dict(film=False), dict(samples=32), dict(res_scale=0.5), dict(approved_review_run=7)):
        with pytest.raises(ValueError):
            delivery_request({**request, **bad}, *args)
    with pytest.raises(ValueError):
        delivery_request(request, *args[:2], dict(run, head_branch="ep79-synchronizer"), *args[3:])
    monkeypatch.setattr(tl, "estimated", lambda: True)
    with pytest.raises(ValueError, match="recorded narration"):
        delivery_request(request, *args)


def test_workflow_and_docs():
    w = (ROOT / ".github/workflows/ep80-hyperflash-film.yml").read_text()
    assert w.startswith("name: EP80 turn-signal hyperflash (silent review or approved film)\n")
    assert "branches: [ep80-hyperflash]" in w and "render_hyperflash_film.py" in w and "benchmarks/hyperflash/assemble_hyperflash_film.py" in w and "ep80-review-stills" in w
    assert not re.search(r"synchroniz|\bsync[-_]|ep7\d", w, re.I)
    for name in REQUESTS:
        assert f"examples/experiments/{name}.json" in w
    for name in ("still-check", "andrew-narration"):
        assert "'ep80-hyperflash'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = PLAN.read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and all(f"## {h}" in plan for h in ("Decisions", "Assets", "Sound", "Review log"))
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()


def test_an_approved_film_does_not_flood_the_runners():
    """A film request would start 118 render jobs on CI's processors. It does not, unless the repository's own variable says so; stills and reviews go on."""
    text = (ROOT / ".github/workflows/ep80-hyperflash-film.yml").read_text()
    jobs = dict(re.findall(r"^  ([\w-]+):\n((?:    .*\n|\n)+)", text[text.index("\njobs:\n") + 7:], re.M))
    assert set(jobs) >= {"plan", "frames", "review-reel", "review-stills", "silent-review", "final"}
    assert jobs["frames"].startswith("    needs: plan\n    if: needs.plan.outputs.film != 'true' || vars.EP80_CI_CPU_FILM == 'allow'\n")
    assert "film: ${{ steps.p.outputs.film }}" in jobs["plan"] and "needs.frames.result == 'success'" in jobs["final"], "without frames there is no final job either"
    assert text.count("EP80_CI_CPU_FILM") == 1


def test_the_cards_stand_clear_of_the_opening():
    """The first card lies over the flasher's lid and the arrow's panel, not on them."""
    from PIL import Image

    from benchmarks.elk_test import elk_overlay
    from benchmarks.hyperflash import hyperflash_overlay as ov

    im = np.asarray(ov.card(Image.new("RGB", (1080, 1920)), "2.2\u00d7 FLASH RATE", 1.0)).min(2)
    rows = np.flatnonzero((im > 235).any(1))
    for label in ("A1-hook", "F1-alarm"):
        *_, top = say.box01(shot_rows(label)[-1], "whole unit")
        assert len(rows) and rows.max() + 10 < (1 - top) * 1920, label
    assert rows.min() > 150 and elk_overlay.CARD_Y == 470, "clear of the player's own bar, and the shared layer is left as it was"
