"""EP.78: the script's gates and numbers, the differential's parts and seats, captions, the graphics card, the package's files. No Blender."""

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
from benchmarks.torsen_lsd import torsen_assets as assets  # noqa: E402
from benchmarks.torsen_lsd import torsen_geom as G  # noqa: E402
from benchmarks.torsen_lsd import torsen_say_show as say  # noqa: E402
from benchmarks.torsen_lsd import torsen_sim as sim  # noqa: E402
from benchmarks.torsen_lsd import torsen_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/torsen_lsd"
FACTS = ROOT / "examples/episodes/ep78-facts/README.md"
PLAN = ROOT / "docs/episodes/ep78-plan.md"
REQUESTS = ("torsen-silent-review", "torsen-film-request", "torsen-review-reel", "torsen-review-stills")
GATES = ["pace", "opening_hook", "first_second", "part_closeup", "caption_clear", "scene_alignment", "visible_action", "no_strobe", "loop_seam"]


def state(label, share=0.6):
    s = next(q for q in tl.segments() if q["label"] == label)
    return tl.frame_state(math.ceil((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS - 1e-9))


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


# ---------------------------------------------------------------- the script

SCRIPT = [
    "One wheel on ice. This differential gives the gripping wheel up to four times the slipping wheel's torque.",
    "An open differential splits torque evenly. On ice, that caps the whole axle at twice the ice wheel's torque.",
    "Lock the axle solid, and both wheels turn together \u2014 so in a corner, one tire must scrub.",
    "So stack friction plates that let them slip. That's a clutch pack. But friction wears, and its preload fights the ABS.",
    "So swap the plates for gears. That's a worm gear. They wedge against the housing as torque tries to cross, resisting in proportion to the torque.",
    "Four to one \u2014 two and a half times an open axle's pull.",
    "It only multiplies. Lift one wheel, and four times zero is still zero.",
    "Touch the brake \u2014 drag on the lifted wheel gives it load, and the planted wheel gets four times that.",
    "Pass four to one, and it opens again. Beat that with a locker \u2014 infinite bias \u2014 and the scrub is back. That's the Torsen differential.",
]
CARDS = ["4:1 TORQUE", "4:1", "2\u00d7", "CLUTCH PACK", "WORM GEAR", "4:1", "2.5\u00d7 MORE", "0 \u00d7 4 = 0", "4\u00d7", "INFINITE BIAS", "TORSEN DIFFERENTIAL"]


def planned():
    return [b["narration_en"] for b in json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]


def test_script():
    lines = say.LINES
    assert planned() == SCRIPT, "the nine lines, word for word"
    assert sum(len(line.replace("\u2014", " ").split()) for line in SCRIPT) == sum(len(line.split()) for line in lines) == 169
    assert 55 <= tl.total_seconds() <= 65
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    assert hook_gate.length_rule(tl.total_seconds(), extended=tl.total_seconds() > 60) == []
    assert "torsen" not in " ".join(lines[:8]).lower() and not any("TORSEN" in c["text"] for c in tl.cards()[:-1]), "the name comes last"
    assert (tl.PAYOFF, tl.PARTS) == (["torsen"], ["clutch pack", "worm gear", "torsen differential"])
    assert gate("pace")["payoff_at"] >= 0.70 and gate("pace")["cuts_per_min"] >= 18 and gate("pace")["closeup_share"] >= 0.65


def test_the_name_gate_would_catch_an_early_name():
    lines = list(say.LINES)
    lines[1] = "This Torsen slips. " + lines[1]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]
    lines = [line.replace("That's a worm gear.", "") for line in say.LINES]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]


def test_the_numbers_are_the_sources():
    text, facts = " ".join(say.LINES), FACTS.read_text()
    assert re.findall(r"\d", text) == [], "every number is spoken as a word"
    numbers = r"\b(two|three|five|six|seven|eight|nine|ten|twice|four|half|zero|infinite|percent|hundred)\b"
    assert set(re.findall(numbers, text.lower())) == {"four", "twice", "two", "half", "zero", "infinite"}, "a new number needs a source"
    for quote in ("'4:1' bias ratio design", "T(high) = T(low) X TBR", "approximately twice the amount of torque", "approximately two and one-half times more torque", "zero X TBR is still = zero", "infinite:1 TBR",
                  "less than a \u00bc of the traction", "tend to wear", "may interfere with the operation of anti-lock braking systems", "proportional to the torque being conveyed", "Differential with worm gear", "brake load just like it would a traction load"):
        assert quote in facts, quote
    assert "up to four times" in text and "fights the ABS" in text and "breaks" not in text, "the sources say 'capable of' and 'may interfere'"
    assert sim.BIAS == 4 and (1 + sim.BIAS) / 2 == 2.5 and 0 * sim.BIAS == 0
    assert not re.search(r"\b(19|20)\d\d\b", text + " ".join(CARDS)), "no year is said or shown"


def test_every_sentence_has_a_source():
    facts = FACTS.read_text()
    tags = set(re.findall(r"^\* \[(\w)\]", facts, re.M))
    table = re.findall(r"^\| (\d)([a-z]) \u00b7 ([^|]+)\| (.+) \|$", facts, re.M)
    said = {}
    for i, _, text, _ in table:
        said.setdefault(int(i), []).append(text.strip())
    assert [" ".join(said[i]) for i in range(1, 10)] == SCRIPT, "each line word for word, in its pieces"
    rows = {f"{i}{k}": basis for i, k, _, basis in table}
    excerpt = set(re.findall(r"^\* \[(\w)\][^\n]*\n  \u2014 \*\*Excerpt only\*\*", facts, re.M))
    assert excerpt == {"C", "H", "J", "K", "L"}, "what was only seen as a snippet says so"

    def basis_of(k, seen=()):
        found = set(re.findall(r"\b([A-Z])\b", rows[k])) & tags
        return found | set().union(*(basis_of(q, (*seen, k)) for q in re.findall(r"\b\d[a-z]\b", rows[k]) if q in rows and q not in seen))

    for k in rows:
        assert basis_of(k) - excerpt, f"{k} rests on nothing that was read"
    assert "Andrew" in facts and "Christopher" in facts and "separate round" in facts, "whose voice this is"


# ---------------------------------------------------------------- the cut


@pytest.mark.parametrize("name", GATES)
def test_timeline_gate(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_the_cut_runs_on_the_recording():
    assert not tl.estimated() and tl.frame_count() == round(tl.total_seconds() * tl.FPS)


def test_the_shots_are_the_plans():
    want = "A1-hook A2-wheels A3-bars B1-open B2-ice B3-cap C1-lock C2-scrub D1-stack D2-stamp D3-wear D4-preload E1-swap E2-stamp E3-wedge E4-proportion E5-four F1-ratio F2-compare G1-multiplies G2-zero H1-brake H2-load H3-planted I1-opens I2-locker I3-infinite I4-scrub I5-payoff"
    segs = tl.segments()
    assert [s["label"] for s in segs] == want.split() and len(segs) == 29
    assert all(0.9 <= s["t1"] - s["t0"] <= 3.6 for s in segs)
    shots = {s["label"]: s["cam"] for s in tl.SHOTS}
    assert shots["C1-lock"] == shots["I2-locker"] and shots["C2-scrub"] == shots["I4-scrub"], "the second time is the first one's view"


def test_cards():
    cards = tl.cards()
    assert [c["text"] for c in cards] == CARDS and len(CARDS) == 11
    assert cards[0]["t0"] == 0.0 and cards[0]["t1"] >= 1.0 and tl.frame_state(0)["card"] == "4:1 TORQUE"
    assert cards[-1]["t0"] >= 0.70 * tl.total_seconds()
    assert tl.frame_state(tl.frame_count() - 1)["card"] is None and tl.film_seconds() - cards[-1]["t1"] > 0.3, "the name is gone before the last frame"
    assert not any(c in text for text in CARDS for c in "\u2014\u2013")


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert {tl.frame_state(f)["segment"] for f, _ in frames} == {s["label"] for s in tl.segments()}
    assert frames[0][0] == 0 and frames[-1][0] == tl.frame_count() - 1
    assert all(label == "last frame" or label.startswith(tl.frame_state(f)["segment"]) for f, label in frames)


def test_the_still_check_asks_for_this_cut():
    request = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    if request["renderer"].endswith("render_torsen_film.py"):
        assert set(request["frames"]) == {f for f, _ in tl.still_frames()} | {0, 1}
        assert request["prepare"] == ["benchmarks.torsen_lsd.torsen_assets"] and request["fx"] is True
        assert not request.get("stills_only", False)
        assert (request["board_shards"], request["trees"], request["samples"], request["clip_every"], request["scan_shards"], request["scan_budget"]) == (4, False, 8, 24, 3, 360)


def test_the_review_stills_are_this_cuts():
    from benchmarks.torsen_lsd import review_request as rr

    path = ROOT / rr.STILLS_PATH
    if path.exists():
        request = json.loads(path.read_text())
        frames = rr.stills(request)
        assert set(frames) <= set(range(tl.frame_count())) and request["samples"] == 32 and request["res_scale"] == 0.5
        assert {f for f, _ in tl.still_frames()} <= set(frames) and {tl.frame_state(f)["segment"] for f in frames} == {s["label"] for s in tl.segments()}
        assert set(range(24)) <= set(frames) and set(range(tl.frame_count() - 9, tl.frame_count())) <= set(frames), "the opening and the loop can be measured"


def test_nothing_of_a_later_round_is_here():
    """Before the approval: no film request, no reel, no verdict. (The silent review's own request may be here: the workflow wants it in a commit
    of its own, and that commit's tests have to pass.)"""
    for name in ("film-request", "review-reel"):
        assert not (ROOT / f"examples/experiments/torsen-{name}.json").exists()
    assert not (ROOT / "docs/episodes/ep78-level-c.json").exists()


def test_say_show_prediction():
    from benchmarks.say_show import say_show

    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in say.rows()]
    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= 20, "events that never happen are caught"


def test_the_loop_meets_itself():
    n = tl.frame_count()
    assert isinstance(tl.TURNS_ICE, int) and isinstance(tl.TURNS_DRY, int)
    side = (tl.step(tl.TURNS_ICE) - tl.step(tl.TURNS_DRY)) / 2
    assert abs(n * side / 360 * G.SIDE_Z - 216) < 1e-6, "a whole number of the side gear's teeth"
    first, last = tl.frame_state(0), tl.frame_state(n - 1)
    assert np.allclose(first["cam"]["loc"], last["cam"]["loc"], atol=1e-4) and abs(first["cam"]["lens"] / last["cam"]["lens"] - 1) < 1e-3
    a, b = sim.pose(last), sim.pose(first)
    assert set(a) == set(b)
    for name, degrees in (("Side gear right", side), ("Unit wheel left", -tl.step(tl.TURNS_ICE)), ("Element 1A", None)):
        turn = a[name][:3, :3].T @ b[name][:3, :3]
        angle = math.degrees(math.acos(np.clip((np.trace(turn) - 1) / 2, -1, 1)))
        assert abs(angle - abs(degrees if degrees is not None else 4 * side)) < 1e-3, f"{name}: frame 0 is the next step of the last frame"
    still = [n for n in a if not n.startswith(("Side gear", "Element", "Unit wheel"))]
    assert all(np.allclose(a[k], b[k]) for k in still)


def test_events_happen_on_their_words():
    for line, word, k, label, key in ((1, "four", 1, "A2-wheels", "growing"), (2, "splits", 1, "B1-open", "split"), (3, "solid", 1, "C1-lock", "locked"), (3, "scrub", 1, "C2-scrub", "scrubbing"), (4, "wears", 1, "D3-wear", "worn"), (4, "preload", 1, "D4-preload", "pressed"),
                                      (4, "fights", 1, "D4-preload", "spoiled"), (5, "wedge", 1, "E3-wedge", "wedged"), (7, "lift", 1, "G2-zero", "lifted"), (8, "brake", 1, "H1-brake", "biting"), (9, "opens", 1, "I1-opens", "opened"), (9, "locker", 1, "I2-locker", "locked"), (9, "scrub", 1, "I4-scrub", "scrubbing")):
        rows = shot_rows(label)
        flips = [b["t"] for a, b in zip(rows, rows[1:]) if b["events"][key] and not a["events"][key]]
        assert len(flips) == 1 and -0.1 <= flips[0] - tl.word_at(line, word, k) <= 0.45, (label, key, flips, tl.word_at(line, word, k))


# ---------------------------------------------------------------- the picture says what the words say: each gate measures it, and a wrong picture fails


def shot_rows(label):
    return [st for st in (tl.frame_state(f) for f in range(tl.frame_count())) if st["segment"] == label]


@functools.lru_cache(maxsize=None)
def every_frame():
    return tuple(tl.frame_state(f) for f in range(tl.frame_count()))


FAKES = {
    "an ice wheel that stands": ("A1-hook", lambda r, u: dict(ice=0.0)),
    "a long bar that ends at three": ("A2-wheels", lambda r, u: dict(high=min(r["high"], 3.0))),
    "an axle that slides on its dry wheel": ("A2-wheels", lambda r, u: dict(creep=2 * r["creep"])),
    "five times": ("A3-bars", lambda r, u: dict(high=5 * r["low"])),
    "an unequal split": ("B1-open", lambda r, u: dict(high=1.4 * r["low"])),
    "a dry wheel that keeps its torque": ("B2-ice", lambda r, u: dict(high=2.2)),
    "a bracket that never comes": ("B3-cap", lambda r, u: dict(bracket=0.0)),
    "a lock that slips": ("C1-lock", lambda r, u: dict(side=5 * u)),
    "a collar that stays open": ("I2-locker", lambda r, u: dict(locked=0.46)),
    "a corner without a scrub": ("C2-scrub", lambda r, u: dict(scrub_from=1.0)),
    "a scrub that is not back": ("I4-scrub", lambda r, u: dict(scrub_from=1.0)),
    "plates that never slip": ("D1-stack", lambda r, u: dict(slip=0.0)),
    "friction that lasts": ("D3-wear", lambda r, u: dict(worn=0.0)),
    "a sensor that is left alone": ("D4-preload", lambda r, u: dict(broken_at=10 ** 6)),
    "gears that never come": ("E1-swap", lambda r, u: dict(seated=0.0)),
    "gears that do not press": ("E3-wedge", lambda r, u: dict(wedge=0.0)),
    "a resistance out of proportion": ("E4-proportion", lambda r, u: dict(resist=2.7)),
    "three to one": ("F1-ratio", lambda r, u: dict(high=3.0)),
    "twice an open axle": ("F2-compare", lambda r, u: dict(tower=0.75)),
    "a torque out of nothing": ("G2-zero", lambda r, u: dict(high=4.0)),
    "a wheel that stays down": ("G2-zero", lambda r, u: dict(lift=0.0)),
    "a brake that does not stop the wheel": ("H1-brake", lambda r, u: dict(ice=6.0 * r["frame"])),
    "drag without a load": ("H2-load", lambda r, u: dict(wedge=0.0)),
    "a planted wheel that gets half": ("H3-planted", lambda r, u: dict(high=2.0)),
    "a ratio that holds past four": ("I1-opens", lambda r, u: dict(high=4.0)),
    "a locker with a ratio": ("I3-infinite", lambda r, u: dict(low=1.0)),
}


@pytest.mark.parametrize("name", FAKES)
def test_a_wrong_picture_fails_its_gate(name):
    """(Only the shot in question is handed over: the gate then misses the others, which is not what is asked here.)"""
    label, fake = FAKES[name]
    mine = [dict(r) for r in every_frame() if r["segment"] == label]
    for r in mine:
        r.update(fake(r, r["u"]))
        r["events"] = tl.events(r)
    assert any(p.startswith(label) for p in tl.visible_action(mine)["problems"]), name


def test_visible_action_reads_the_renderers_records():
    """The renderer records how many load arrows it drew, not the loads themselves: the review's and the film's gate judge that number."""
    from benchmarks.torsen_lsd import assemble_torsen_film as film

    keys = ("t", "cam", "set", "segment", "u", "card", "events", "hide", "props", *tl.ACTS)
    frames = json.loads(json.dumps([dict(frame=r["frame"], segment=r["segment"], parts=[dict({k: r[k] for k in keys}, loads=len(sim.arrows(r)))]) for r in every_frame()]))
    assert film.visible_action(frames, tl.segments()) == {"status": "PASS", "problems": []}
    mine = [fr["parts"][0] for fr in frames if fr["segment"] == "G1-multiplies"]
    for at, wrong in ((-1, 4), (-1, 0), (0, 2)):
        right, mine[at]["loads"] = mine[at]["loads"], wrong
        got = film.visible_action(frames, tl.segments())
        assert got["status"] == "FAIL" and [p.split()[0] for p in got["problems"]] == ["G1-multiplies"], (at, wrong, got)
        mine[at]["loads"] = right


def test_cuts_on_one_part_change_the_angle():
    segs = tl.segments()
    for a, b in zip(segs, segs[1:]):
        if not (a["shot"]["part"] and b["shot"]["part"]) or a["shot"]["part"]["name"] != b["shot"]["part"]["name"]:
            continue
        ends = [tl.frame_state(math.ceil(a["t1"] * tl.FPS - 1e-9) - 1)["cam"], tl.frame_state(math.ceil(b["t0"] * tl.FPS - 1e-9))["cam"]]
        d = [np.subtract(c["loc"], c["target"]) for c in ends]
        turn = math.degrees(math.acos(np.clip(d[0] @ d[1] / np.linalg.norm(d[0]) / np.linalg.norm(d[1]), -1, 1)))
        assert turn >= 30, f"{a['label']} to {b['label']}: {turn:.1f} degrees"


def test_the_columns_are_the_ratios():
    """What the board shows at each step of the chain, off the pose's own matrices."""
    h = lambda label: tl.bar_heights(shot_rows(label)[-1])  # noqa: E731
    for label, low, high in (("A3-bars", None, None), ("B3-cap", 1, 1), ("E5-four", 1, 4), ("F1-ratio", 1, 4), ("G2-zero", 0, 0), ("H3-planted", 1, 4), ("I1-opens", 0.55, 2.2), ("I3-infinite", 0, 4)):
        a = h(label)
        assert abs(a["Bar high"] - (4 * a["Bar low"] if low is None else high)) < 0.01 and (low is None or abs(a["Bar low"] - low) < 0.01), (label, a)
    a = h("F2-compare")
    assert abs((a["Tower torsen low"] + a["Tower torsen high"]) / (a["Tower open low"] + a["Tower open high"]) - 2.5) < 0.01


def test_the_gears_stay_in_mesh():
    """A worm gear turns four times its side gear (24 teeth on 6), the two of a pair turn against each other, and the two side gears turn opposite ways."""
    assert (G.SIDE_Z, G.ELEMENT_Z) == (24, 6)
    st = dict(state("E2-stamp"), side=10.0)
    on = dict(st, side=11.0)
    for (deg, s), way in ((((60, -1)), 1), ((60, 1), -1), ((180, -1), 1), ((300, 1), -1)):
        assert abs(sim.element_turn(on["side"] + 90, s, 0) - sim.element_turn(st["side"] + 90, s, 0) + 4.0) < 1e-9
        a, b = (sim.element_place(q, deg, s)[1] for q in (st, on))
        local = a.T @ b
        assert abs(math.degrees(math.atan2(local[2, 1], local[1, 1])) - way * 4.0 * -1) < 1e-6 or abs(math.degrees(math.atan2(local[2, 1], local[1, 1])) - way * 4.0) < 1e-6
    a, b = sim.pose(st), sim.pose(on)
    left, right = (a[n][:3, :3].T @ b[n][:3, :3] for n in ("Side gear left", "Side gear right"))
    assert np.allclose(left, right.T), "opposite ways by the same angle"


def test_a_pressed_gear_reaches_its_face():
    """Wedged, the gear's end stands on the housing's face; loose, it has its room."""
    for w, gap in ((1.0, 2 * G.LIFT), (0.0, G.THRUST)):
        p = sim.element_place(dict(state("E3-wedge"), wedge=w, seated=1.0), 60, -1)[0]
        along = float(p @ G.across(60)[1])
        assert abs(G.FACE - (along + G.SPUR_OUT) - gap) < 1e-6 or abs(G.FACE - (-along + G.SPUR_OUT) - gap) < 1e-6


def test_the_open_pad_has_its_room():
    """The clip check lets a pad cross its caliper (the piston runs in its bore), so the room is measured here: the open pad's steel plate stands
    off the housing's face, the pressed one's lining on the disc, and the piston never leaves its bore."""
    where = lambda name, slot, st: (lambda m, P: np.concatenate([(np.asarray(m[0]) @ P[:3, :3].T + P[:3, 3] / sim.K)[list(f)] for f, k in zip(m[1], m[2]) if slot is None or k == slot])[:, 0])(G.parts()[name][0], sim.pose(st)[name])  # noqa: E731
    base = G.STATIONS["axle"][0]
    for side, s in (("left", -1), ("right", 1)):
        shut, wide = (dict(state("H1-brake"), brake=b) for b in (1.0, 0.0))
        lining = [s * (where(f"Pad {side}", 0, st) - base) for st in (shut, wide)]
        steel = [s * (where(f"Pad {side}", 1, st) - base) for st in (shut, wide)]
        assert 0.05 < G.DISC_X[0] - lining[0].max() < 0.2 and abs((lining[0] - lining[1]).max() - G.PAD_GAP) < 1e-9, "pressed on the disc, then three units off it"
        plate = G.DISC_X[0] - G.PAD_BACK - G.PAD_GAP
        assert plate - G.CAL_FACE > 0.25 and steel[0].min() < G.CAL_FACE - 1.0, "the open plate is clear of the housing, the pressed piston still in it"


def test_a_pressed_gear_lies_on_the_iron():
    """The gears' ends are pressed on flat faces: past the pin the iron lies in the face's own plane, and a pressed end stands a hair off it.
    (The contact check is content with the pin, which sits in the iron.)"""
    V = np.asarray(G.rib(1)[0])
    for pair, up in ((60.0, 1), (180.0, -1)):  # (the front pair and the back one; up: which way along its axis the upper iron stands)
        n, t = G.across(pair)
        h = (V @ n)[abs(up * V @ t - G.FACE) < 1e-9]
        assert (up * V @ t).min() > G.FACE - 1e-9 and h.min() < G.CENTRE - 1.25 * G.EL_X and h.max() > G.CENTRE + G.NECK + 1.0, pair
    rows = {name: (np.asarray(G.parts()[name][0][0]), G.across(deg)[1]) for name, deg in (("Element 1A", 60.0), ("Element 2A", 180.0), ("Element 2B", 180.0))}
    for name, (M, t) in rows.items():
        P = sim.pose(dict(state("E3-wedge"), wedge=1.0))[name]
        spur = ((M @ P[:3, :3].T + P[:3, 3] / sim.K - np.asarray(G.STATIONS["unit"])) @ t)[abs(M[:, 0]) < G.SPUR_OUT + 0.1]
        gaps = (G.FACE - spur.max(), G.FACE + spur.min())
        assert 0.0 < (gaps[0] if name == "Element 1A" else min(gaps)) < 0.1, (name, gaps)


def test_the_sensor_wave_is_one_line():
    """From end to end without a gap, each step's height on it, and a stretch keeps its object while the strip moves on."""
    half = G.TRACE_N * G.TRACE_W / 2
    before = None
    for r in shot_rows("D4-preload"):
        lines, bends = sim.trace_way(r)
        way = sorted(lines.values())
        assert abs(way[0][0] + half) < 0.03 and abs(way[-1][2] - half) < 0.03 and all(np.allclose(a[2:], b[:2]) for a, b in zip(way, way[1:]))
        for x, z in bends.values():
            i = round(x / G.TRACE_W + G.TRACE_N / 2 + r["wave"] - 0.5)
            assert abs(z - (2 * sim.trace_height(i, r["broken_at"]) - 1) * G.TRACE_H) < 1e-9
        P = sim.pose(r)
        assert {n for n in P if n.startswith("Trace ") and n != "Trace board"} == {f"Trace {k:02d}" for k in lines} | {f"Trace bend {k:02d}" for k in bends} <= set(sim.TRACES)
        if before:
            assert max(abs(bends[k][0] - before[k][0] + 0.5 * G.TRACE_W) for k in set(bends) & set(before) if bends[k][0] < before[k][0] + 1) < 1e-9
        before = bends


def test_the_ice_is_one_thin_sheet():
    """Under the opened unit and under the axle: as thick on both, the first on its own concrete."""
    top = lambda n: np.ptp(np.asarray(G.verts(n))[:, 2]) / sim.K  # noqa: E731
    assert abs(top("Unit ice") - top("Axle ice")) < 1e-9 and 3.9 < top("Unit ice") < 4.0
    P = sim.pose(state("A1-hook"))
    z = {n: (np.asarray(G.verts(n))[:, 2] + P[n][2, 3]) / sim.K for n in ("Unit ice", "Unit base", "Unit dry")}
    assert abs(z["Unit ice"].max() - (G.AXIS - G.WHEEL_R)) < 0.05 and abs(z["Unit ice"].max() - z["Unit dry"].max()) < 0.05, "the wheels stand as high as before"
    assert 0 < z["Unit ice"].min() - z["Unit base"].max() < 0.1, "nothing floats"


def test_the_lifted_wheel_stands_clear():
    P = sim.pose(state("G2-zero", 0.97))
    low = (np.asarray(G.verts("Wheel left")) @ P["Wheel left"][:3, :3].T + P["Wheel left"][:3, 3])[:, 2].min()
    top = (np.asarray(G.verts("Axle ice")) + P["Axle ice"][:3, 3])[:, 2].max()
    assert 0.14 < low - top < 0.16, "fifteen centimetres on the set"


def test_no_liquid_no_hands_and_nothing_written():
    src = "".join(p.read_text() for p in PACKAGE.glob("*.py"))
    assert not re.search(r"mantaflow|fluid_type|FLUID|bpy\.ops\.fluid|\bFLIP\b", src), "no fluid simulation"
    assert not re.search(r"\b(hand|glove|finger|person|people|driver)s?\b", " ".join(G.parts())), "nobody in the picture"
    made = "".join((PACKAGE / f"{n}.py").read_text() for n in ("torsen_geom", "torsen_set", "torsen_sim"))
    assert not re.search(r"text_add|TextCurve|\"FONT\"\s*,|curves\.new", made), "no number on a board, a gear or a bar"
    materials = {m for *_, mats in G.parts().values() for m in mats}
    assert not any(re.search(r"oil|water|fluid|liquid", m) for m in materials)


def test_nothing_shines_by_itself():
    src = (PACKAGE / "torsen_set.py").read_text()
    assert not re.search(r"shine\(|ShaderNodeEmission|Emission (Color|Strength)\"\]", src)
    assert "emitters = TQ.emitters" in src and 'ctx["emitters"] = TS.emitters()' in (PACKAGE / "render_torsen_film.py").read_text(), "the built scene is asked, and the record carries the answer"


def test_no_column_is_bright_paint():
    """The columns and the arrows: worn metal and dull paint, no toy colours."""
    import colorsys

    tone = {k: tuple(float(v) for v in t.split(",")) for k, t in re.findall(r'"(bar \w+)": column\("[^"]+", \(([^)]+)\)', (PACKAGE / "torsen_set.py").read_text())}
    assert set(tone) == {"bar low", "bar high", "bar resist"}
    assert all(max(t) <= 0.5 for t in tone.values()) and colorsys.rgb_to_hsv(*tone["bar low"])[1] <= 0.7 and colorsys.rgb_to_hsv(*tone["bar high"])[1] <= 0.8
    assert all(max(c) <= 0.35 for c in (sim.STEEL_BLUE, sim.AMBER, sim.RED))


# ---------------------------------------------------------------- the parts


@pytest.mark.parametrize("name", list(G.parts()))
def test_meshes_are_usable(name):
    (V, F, fm), station, part, mats = G.parts()[name]
    assert np.isfinite(V).all() and 0 <= min(map(min, F)) and max(map(max, F)) < len(V) and len(fm) == len(F)
    assert max(fm) < len(mats) and station in (*G.STATIONS, "prop", "world")


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    real = {p for _, _, p, _ in G.parts().values()}
    assert {q for j in sim.JOINTS for q in (j["a"], j["b"])} <= real
    assert {q for p in sim.SEATS for q in p} <= real | {"skid_mark"}
    loose = real - {q for j in sim.JOINTS for q in (j["a"], j["b"])}
    assert loose <= {"skid_mark", "crumb", "crumbs", "line", "lines", "road_line", None, "graphic", "scenery", "fx"}, loose
    joints = [part_contact.joint(**j) for j in sim.JOINTS]
    assert all(j["clearance"] == 0.0 for j in joints), "nothing on the bench is declared free"
    shown, near = ["bench", "unit_stands", "housing"], {("bench", "unit_stands"): 0.0, ("housing", "unit_stands"): 0.0}
    ask = [j for j in (part_contact.joint(**j) for j in sim.joints(state("A1-hook"))) if {j["a"], j["b"]} <= set(shown)]
    assert part_contact.judge(shown, near, ask, sim.ANCHORS) == []
    assert part_contact.judge(shown, {**near, ("housing", "unit_stands"): 0.00075}, ask, sim.ANCHORS), "three quarters of a millimetre off its stand"


def test_only_the_arriving_gears_are_let_fly():
    flying = {(r["segment"], *sim.in_flight(r)) for r in every_frame() if sim.in_flight(r)}
    assert flying == {("E1-swap", "element_gears")}


def test_a_lifted_wheel_has_no_seat_on_the_ice():
    pairs = lambda st: {(j["a"], j["b"]) for j in sim.joints(st)}  # noqa: E731
    assert ("wheel_left", "ice") in pairs(state("B2-ice")) and ("wheel_left", "ice") not in pairs(state("G2-zero", 0.97))


# ---------------------------------------------------------------- captions and sound


@functools.lru_cache(maxsize=None)
def burned():
    from benchmarks.torsen_lsd import assemble_torsen_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    return audio, film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text())


def test_captions_fit_and_carry_no_dash():
    from benchmarks.identity import captions
    from benchmarks.torsen_lsd import torsen_overlay as ov

    audio, text = burned()
    r = ov.caption_check(audio, text)
    assert r["status"] == "PASS" and r["widest_px"] <= captions.MAX_LINE_PX == 900, r
    assert not any(c in " ".join(say.LINES) + text for c in "\u2014\u2013")
    rows = ov.caption_lines(text)
    assert rows and all(1 <= len(c) <= 2 for c in rows)
    assert not any(row.strip() in ("-", ",", ".") or row.startswith(("-", ",")) for c in rows for row in c), "no mark stands alone"
    text_of = [" ".join(c) for c in rows]
    assert "Torsen differential." in text_of and any("clutch pack" in t for t in text_of) and any("worm gear" in t for t in text_of), "a name is never parted"


@pytest.mark.parametrize("spoil,problem", [(lambda t, w: t.replace(w, w + "\u2014", 1), "dash"), (lambda t, w: t.replace(w, w + " and a great many more words than one row can hold", 1), "px wide"),
                                           (lambda t, w: t.replace(w, w + r"\N\N" + w, 1), "row")])
def test_a_broken_caption_fails(spoil, problem):
    from benchmarks.torsen_lsd import torsen_overlay as ov

    audio, text = burned()
    word = next(row for c in ov.caption_lines(text) for row in c).split()[0]
    head, _, events = text.partition("[Events]")
    r = ov.caption_check(audio, head + "[Events]" + spoil(events, word))
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_the_silent_gaps_have_the_low_caption_band():
    from benchmarks.torsen_lsd import assemble_torsen_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    assert {film.caption_band(f / tl.FPS, audio) for f in range(0, tl.frame_count(), 5)} == {(1160, 1480)}


def test_the_audio_is_the_frozen_take():
    from benchmarks.torsen_lsd.build_audio import spoken_text

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    capture = json.loads((tl.AUDIO_DIR / "capture/capture.json").read_text())
    assert [b["text"] for b in capture["beats"]] == SCRIPT and {b["rate"] for b in capture["beats"]} == {"-8%"} and {b["voice"] for b in capture["beats"]} == {"en-US-AndrewNeural"}
    assert all(hashlib.sha256((tl.AUDIO_DIR / f"capture/beat_{i:02d}.mp3").read_bytes()).hexdigest() == b["audio_sha256"] for i, b in enumerate(capture["beats"], 1))
    assert [spoken_text(line) for line in SCRIPT] == say.LINES == [b["narration_en"] for b in audio["beats"]]
    assert hashlib.sha256((tl.AUDIO_DIR / "narration.wav").read_bytes()).hexdigest() == audio["narration_sha256"]
    assert all((tl.AUDIO_DIR / f"voice_{i:02d}.wav").exists() for i in range(1, 10))


def test_sound_cues_sit_on_the_picture():
    from benchmarks.torsen_lsd import torsen_sfx as sfx

    labels = {s["label"] for s in tl.segments()}
    plan = PLAN.read_text()
    assert set(sfx.CUES) <= labels and all(f"| {k} | {v} |" in plan for k, v in sfx.CUES.items())
    _, rows = sfx._states()
    home = sfx._onsets(rows, "locked")
    assert [label for _, label in home] == ["C1-lock", "I2-locker"]
    assert abs(home[0][0] - tl.word_at(3, "solid")) < 0.25 and abs(home[1][0] - tl.word_at(9, "locker")) < 0.25
    assert [label for _, label in sfx._onsets(rows, "scrubbing")] == ["C2-scrub", "I4-scrub"]
    assert sfx.SCENE_DUCK_DB <= -8 and sfx.HIT_DUCK_DB <= -16 and sfx.REVEAL_WORD == (9, "torsen")


@pytest.mark.parametrize("meter", [False, pytest.param(True, marks=pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)"))])
def test_every_word_stands_over_the_sound(tmp_path, monkeypatch, meter):
    """Word by word on this recording: at least 6 dB over the effects and the music. That needs no meter; the loudness does."""
    from benchmarks.torsen_lsd import torsen_sfx as sfx

    if not meter:
        monkeypatch.setattr(sfx, "lufs", lambda path: (-15.0, -2.5))
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["word_margins"]["under_6db_mean"] == [], r["word_margins"]
    assert r["speech_over_effects_db_min"] >= 8
    if meter:
        assert -16.5 <= r["mix_lufs"] <= -13.5 and r["mix_true_peak_dbfs"] <= -1.0


# ---------------------------------------------------------------- the renderer


def test_renderer_reads_without_blender():
    from benchmarks.torsen_lsd import render_torsen_film as R

    assert len(R.sources_sha()) == 64 and len(R.JOINTS) == len(sim.JOINTS) and R.tl is tl
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))


def test_look_is_the_quality_tier():
    from benchmarks.realism.params import quality_report
    from benchmarks.torsen_lsd.render_torsen_film import DAYLIGHT

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    src = (PACKAGE / "render_torsen_film.py").read_text()
    assert 'world="keep"' in src and "R=DAYLIGHT" in src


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
    from benchmarks.torsen_lsd import render_torsen_film as R

    cards, prefs, sc = scene(*kinds)
    assert R.force_gpu(sc, prefs) == [f"{want} device"]
    assert sc.cycles.device == "GPU" and cards.compute_device_type == want and [d.type for d in cards if d.use] == [want]


def test_without_a_card_the_cpu_keeps_the_work():
    from benchmarks.torsen_lsd import render_torsen_film as R

    cards, prefs, sc = scene("CPU")
    assert R.force_gpu(sc, prefs) == [] and sc.cycles.device == "CPU" and cards.compute_device_type == "NONE"
    assert not hasattr(sc.cycles, "denoising_use_gpu"), "the denoiser is left alone too"
    assert R.need_card(dict(sc=sc, cards=[]))["cards"] == [] == R.need_card(dict(sc=sc, cards=[], require_gpu=False))["cards"]


def test_a_run_that_needs_a_card_stops_without_one(capsys, monkeypatch):
    """--require-gpu: no card, no frame. The run ends at once, says why, and hands back an exit code; with a card it goes on."""
    from benchmarks.torsen_lsd import render_torsen_film as R

    _, prefs, sc = scene("CPU")
    with pytest.raises(SystemExit) as stop:
        R.need_card(dict(sc=sc, cards=R.force_gpu(sc, prefs), require_gpu=True))
    assert stop.value.code == R.NO_CARD == 3 and "TORSEN_REQUIRE_GPU: no graphics card found" in capsys.readouterr().out
    _, prefs, sc = scene("CPU", "OPTIX")
    ctx = dict(sc=sc, cards=R.force_gpu(sc, prefs), require_gpu=True)
    assert R.need_card(ctx) is ctx and sc.cycles.denoising_use_gpu is True and R.device_record(ctx)["require_gpu"] is True
    monkeypatch.setattr(sys, "argv", ["blender", "--", "--out", "x", "--require-gpu"])
    assert R.arguments().require_gpu is True
    monkeypatch.setattr(sys, "argv", ["blender", "--", "--out", "x"])
    assert R.arguments().require_gpu is False, "the CPU's own jobs never ask"
    src = (PACKAGE / "render_torsen_film.py").read_text()
    for name, after in (("build", "film_light"), ("film_light", "px"), ("main", None)):
        body = src[src.index(f"def {name}("):src.index(f"def {after}(") if after else None]
        assert body.index("force_gpu(") < body.index("need_card(ctx)"), f"{name} asks again"
    main = src[src.index("def main("):]
    assert main.index("need_card(ctx)") < main.index("for f in frames:"), "before the first frame"


def test_the_card_is_forced_again_after_build_whatever_the_profile():
    """EP.74: build() starts from Blender's factory settings, which forget the card, and the film was traced on the CPU."""
    src = (PACKAGE / "render_torsen_film.py").read_text()
    build = src[src.index("def build("):src.index("def film_light(")]
    assert build.index("read_factory_settings") < build.index("RL.upgrade(") < build.index('ctx["cards"] = force_gpu(sc)'), "last, after everything that sets the CPU"
    main = src[src.index("def main("):]
    line = '\n    ctx["cards"] = force_gpu(ctx["sc"])'
    assert main.index("ctx = build(") < main.index(line) < main.index("if a.film_light:"), "outside the light film's branch"


def test_every_record_names_its_device():
    from benchmarks.torsen_lsd import assemble_torsen_film as film
    from benchmarks.torsen_lsd import render_torsen_film as R

    _, prefs, sc = scene("CPU", "OPTIX")
    ctx = dict(sc=sc, cards=R.force_gpu(sc, prefs))
    assert R.device_record(ctx)["device"] == "GPU" and R.device_record(ctx)["cards"] == ["OPTIX device"]
    src = (PACKAGE / "render_torsen_film.py").read_text()
    assert "**device_record(ctx)" in src[src.index("def render_one("):src.index("def still_camera_picture(")]

    def frames(*rows):
        return [dict(frame=i, parts=[dict(realism=dict(device=d, cards=c, **({"require_gpu": need[0]} if need else {})))]) for i, (d, c, *need) in enumerate(rows)]

    assert film.devices(frames(("GPU", ["x"]), ("GPU", ["x"])))["status"] == "PASS" and film.devices(frames(("CPU", [])))["status"] == "PASS"
    for bad in ([("CPU", ["x"])], [("GPU", ["x"]), ("CPU", [])], [(None, [])]):
        assert film.devices(frames(*bad))["status"] == "FAIL", bad
    assert R.device_record(ctx)["require_gpu"] is False
    for good in ([("CPU", [], False)] * 2, [("GPU", ["x"], True)] * 2):
        assert film.devices(frames(*good))["status"] == "PASS", good
    for bad, says in (([("CPU", [], True)] * 2, "2 frames asked for a graphics card and were rendered without one, from 0"), ([("GPU", [], True)], "without one"), ([("GPU", ["x"], True), ("GPU", ["x"], False)], "only 1 of 2 frames asked"), ([("GPU", ["x"], True), ("GPU", ["x"])], "only 1 of 2 frames asked")):
        r = film.devices(frames(*bad))
        assert r["status"] == "FAIL" and any(says in p for p in r["problems"]), (bad, r)


# ---------------------------------------------------------------- files, reviews, workflow


def test_assets_are_pinned_listed_and_used():
    plan, used = PLAN.read_text(), (PACKAGE / "torsen_set.py").read_text() + "".join((ROOT / f"benchmarks/{p}.py").read_text() for p in ("turbocharger/turbo_set", "torque_converter/torque_set"))
    assert "CC0" in assets.LICENSE and f"{assets.SKY}_4k.exr" in assets.PINS
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and assets.url(name).startswith("https://dl.polyhaven.org/")
        assert sha in plan and Path(name).name in plan, name
        if name.endswith(".jpg"):
            scan, kind = re.fullmatch(r"(.+?)_(diff|nor_gl|rough)_2k", Path(name).stem).groups()
            assert f'"{scan}", "{kind}"' in used, f"{name} is fetched but never used"


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.torsen_lsd import assemble_torsen_film as film
    from benchmarks.torsen_lsd import torsen_overlay

    assert film.text_on_screen()["status"] == "PASS"
    im = Image.new("RGB", (270, 480), (90, 86, 80))
    for s in tl.segments():
        assert torsen_overlay.frame(im, [], state(s["label"], 0.96), {}, im).size == im.size


def test_the_silent_review_writes_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.torsen_lsd import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    review.picture(Image.new("RGB", review.SIZE, (80, 80, 80)), tl.frame_state(0), {})


def test_review_request_plans_whole_shots():
    from benchmarks.torsen_lsd import review_request as rr

    assert set(rr.shots()) == {s["label"] for s in tl.segments()} and set(rr.boundary()) <= set(range(tl.frame_count()))
    jobs = rr.plan(rr.STILLS_PATH, dict(stills=[f for f, _ in tl.still_frames()], res_scale=0.5, samples=32))
    assert jobs["film"] is False and jobs["samples"] == 32 and jobs["res_scale"] == 0.5
    with pytest.raises(ValueError):
        rr.plan("examples/experiments/torsen-film-request.json", {})


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.torsen_lsd.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == "docs/episodes/ep78-level-c.json" and not (ROOT / VERDICT_PATH).exists() or not tl.estimated()
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep78-torsen-lsd", head_sha="a" * 40, path=".github/workflows/ep78-torsen-lsd-film.yml", id=42)
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, "examples/experiments/torsen-film-request.json", run, [dict(name="ep78-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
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
    w = (ROOT / ".github/workflows/ep78-torsen-lsd-film.yml").read_text()
    assert "branches: [ep78-torsen-lsd]" in w and "render_torsen_film.py" in w and "benchmarks/torsen_lsd/assemble_torsen_film.py" in w and "ep78-review-stills" in w
    assert not re.search(r"tanker|baffle|torque|ep7[2-7]", w, re.I)
    for name in REQUESTS:
        assert f"examples/experiments/{name}.json" in w
    for name in ("still-check", "andrew-narration"):
        assert "'ep78-torsen-lsd'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = PLAN.read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and all(f"## {h}" in plan for h in ("Decisions", "Assets", "Sound", "Review log"))
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()


def test_the_lifted_wheel_is_in_the_air_beside_the_gears_too():
    """H2 is said of the lifted wheel: the ice is away from under it, and the brake has all but stopped it."""
    rows = shot_rows("H2-load")
    assert all("Unit ice" not in sim.pose(r) and not any("ice" in (j["a"], j["b"]) for j in sim.joints(r)) for r in rows)
    assert rows[-1]["ice"] - rows[-2]["ice"] < 0.2 * tl.step(tl.TURNS_ICE) and "Unit ice" in sim.pose(state("E5-four"))
