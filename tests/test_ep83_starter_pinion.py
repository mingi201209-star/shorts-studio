"""EP.83: the script's gates and numbers, the starter's parts and each shot's list of them, captions, sound, the graphics card, the locked film.
No Blender."""

import ast
import base64
import functools
import hashlib
import itertools
import json
import math
import os
import re
import shutil
import subprocess
import sys
import textwrap
from collections import Counter
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import part_contact  # noqa: E402
from benchmarks.detail import gpu_guard as GG  # noqa: E402
from benchmarks.starter_pinion import starter_pinion_assets as assets  # noqa: E402
from benchmarks.starter_pinion import starter_pinion_body as B  # noqa: E402
from benchmarks.starter_pinion import starter_pinion_car as C  # noqa: E402
from benchmarks.starter_pinion import starter_pinion_geom as G  # noqa: E402
from benchmarks.starter_pinion import starter_pinion_say_show as say  # noqa: E402
from benchmarks.starter_pinion import starter_pinion_sim as sim  # noqa: E402
from benchmarks.starter_pinion import starter_pinion_timeline as tl  # noqa: E402
from benchmarks.starter_pinion import starter_pinion_yard as Y  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/starter_pinion"
FACTS = ROOT / "examples/episodes/ep83-facts/README.md"
PLAN = ROOT / "docs/episodes/ep83-plan.md"
WORKFLOW = ROOT / ".github/workflows/ep83-starter-pinion-film.yml"
EXPERIMENTS = ROOT / "examples/experiments"
FILM, VERDICT = "examples/experiments/starter-pinion-film-request.json", "docs/episodes/ep83-level-c.json"
GATES = [fn.__name__ for fn in tl.GATES]
source = functools.lru_cache(maxsize=None)(lambda name: (PACKAGE / f"{name}.py").read_text())
CAR_MODULES = ("cut", "car", "body", "cabin", "yard")  # what the opening's car and its yard are made in


@functools.lru_cache(maxsize=None)
def every_frame():
    return tuple(tl.frame_state(f) for f in range(tl.frame_count()))


def shot(label):
    return [r for r in every_frame() if r["segment"] == label]


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


# ---------------------------------------------------------------- the script and its numbers

SCRIPT = [
    "You turn the key, and a tiny electric motor spins a heavy engine to life. How?",
    "It doesn't out-muscle the engine. It out-gears it: ten teeth driving a hundred and thirty.",
    "Thirteen to one. Inside, a tiny planetary gear cuts it again \u2014 up to six to one.",
    "Before that, the teeth have to meet: with 0.4 millimeters of play, seven times in ten they hit head-on.",
    "So the solenoid keeps pushing, the motor turns, a tooth drops in \u2014 and the helix screws it home.",
    "Then the engine fires \u2014 a much faster motor \u2014 and would drag it past thirty thousand rpm.",
    "That's five hundred turns a second \u2014 thirty times idle. Switch it off? Power doesn't unbolt the steel.",
    "So stop fighting it: rollers lock one way, and roll free the other.",
    "When you let go, the solenoid cuts out, and a spring pulls it back.",
    "That's the pinion. That's the ring gear. That's the overrunning clutch. So how does a tiny motor spin a whole engine and live? It out-gears it \u2014 then lets it win\u2026",
]
CARDS = {
    "30,000+ RPM": "HIGH-SPEED STARTER · US9188097B2", "13 : 1": "ABOUT 130 : 10 · BOSCH", "3.3\u20136 : 1": "PLANETARY REDUCTION · BOSCH", "0.4 MM PLAY": "BOSCH YELLOW JACKETS", "70% HEAD-ON": "TOOTH-ON-TOOTH · BOSCH", "HELICAL SPLINE": "",
    "500 TURNS / SECOND": "30,000 ÷ 60", "\u2248 30\u00d7 IDLE": "IDLE 700\u20131,200 RPM · MAHLE", "PINION": "", "RING GEAR": "", "OVERRUNNING CLUTCH": "",
}


def test_the_script_is_the_approved_one():
    from benchmarks.starter_pinion.build_audio import spoken_text

    planned = [b["narration_en"] for b in json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]
    assert planned == SCRIPT and [spoken_text(line) for line in SCRIPT] == say.LINES
    assert not tl.estimated() and tl.measured() and gate("pace")["words"] == 174


@pytest.mark.parametrize("name", GATES)
def test_the_gates_pass_on_the_recording(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_the_first_twist_and_the_reveal_come_when_they_were_asked_for():
    """The owner's windows, on the recording's own words: the turn at 4.0-6.0 s, new information in 60 % of 4-10 s, the names at the end."""
    r = gate("pace")
    assert 4.0 <= tl.line_starts()[1] <= 6.0 and r["words_from"] == "the recording"
    assert tl.word_at(2, "out-gears") < 7.0 and tl.new_information() >= 0.60
    seconds = tl.total_seconds()
    assert 55 <= seconds <= 60 and 0.85 <= tl.word_at(10, "overrunning") / seconds <= 0.95
    assert all(tl.word_at(10, w) > tl.line_starts()[9] for w in ("pinion", "ring", "overrunning"))
    assert r["closeup_share"] >= 0.85 and r["wpm"] <= 215


def test_no_name_before_the_last_line_anywhere():
    """Narration, captions, cards: the three names come in the tenth line; the first gives nothing away; the older drive's name is nowhere."""
    for i, line in enumerate(SCRIPT[:-1], 1):
        assert not re.search(r"pinion|ring gear|overrunning|clutch", line, re.I), i
    assert not re.search(r"gear|teeth|solenoid|helix|roller|one[- ]way", SCRIPT[0], re.I)
    last = tl.line_starts()[-1] - 0.5
    assert all(c["t0"] >= last for c in tl.cards() if re.search(r"pinion|ring gear|clutch", c["text"] + c["sub"], re.I))
    word = "ben" + "dix"
    held = [p for p in (*PACKAGE.glob("*.py"), FACTS, PLAN, tl.AUDIO_DIR / "film.ass", tl.AUDIO_DIR / "plan.json", *(EXPERIMENTS.glob("starter-pinion-*.json"))) if word in p.read_text().lower()]
    assert held == [PACKAGE / "starter_pinion_timeline.py"], "only where the gate looks for it"
    assert all("NEVER" in line or "SPOILERS" in line for line in source("starter_pinion_timeline").splitlines() if word in line.lower())


def test_the_cards_are_the_ones_the_brief_gives():
    assert {c["text"]: c["sub"] for c in tl.cards()} == CARDS and len(CARDS) == 11
    assert Counter(c["text"] for c in tl.cards()) == {**dict.fromkeys(CARDS, 1), "30,000+ RPM": 2}, "one flash again, on line six"
    first, again = (c for c in tl.cards() if c["text"] == "30,000+ RPM")
    assert first["t0"] == 0.0 and tl.word_at(6, "thirty") - 0.1 <= again["t0"] <= tl.word_at(6, "thirty")


def test_the_numbers_said_are_the_numbers_drawn():
    assert (G.Z2, G.Z1) == (130, 10) and G.Z2 / G.Z1 == 13
    assert G.RATIO == 1 + G.ZA / G.ZS == 6 and G.ZS + 2 * G.ZP == G.ZA, "the planets fit between the sun and their ring"
    assert (G.ZS + G.ZA) % 3 == 0, "and three of them stand evenly"
    assert len(G.TRIALS) == 10 and sum(G.TRIALS) == 7
    assert round(700 * 13 * 3.3) == 30030 and 30000 / 60 == 500 and 30000 / 1000 == 30 and 700 < 1000 < 1200
    assert G.PLAY == 0.4
    s = shot("G1-500")
    assert abs((s[-1]["counted"] - s[0]["counted"]) / (s[-1]["t"] - s[0]["t"]) - 500) < 1
    end = shot("G2-idle")[-1]
    assert abs(end["idle"] / G.rev_share(1000.0) - 1) < 1e-6 and abs(end["rpm"] / G.rev_share(30000.0) - 1) < 0.10, "the idle needle stands at a thousand, the other at thirty thousand"


def test_every_sentence_has_a_source():
    text = FACTS.read_text()
    tags = set(re.findall(r"^\* \[(\w)\]", text, re.M))
    rows = re.findall(r"^\| (\d+) \| L(\d+) \*\*[\"“](.+?)[\"”]\*\* \| (.+?) \| (.*?) \|$", text, re.M)
    assert [int(k) for k, *_ in rows] == list(range(1, 26)) and {"A", "B", "C", "D", "E", "F", "G"} <= tags
    flat = lambda t: re.sub(r"[\s\u2014\u2026]+", " ", t).strip().rstrip("?.:, ").lower()  # noqa: E731
    for i, line in enumerate(SCRIPT, 1):
        said = [flat(t) for _, n, t, _, _ in rows if int(n) == i]
        whole, at = flat(line), 0
        for part in said:
            at = whole.index(part, at) + len(part)
        assert re.sub(r"[^a-z0-9]", "", "".join(said)) == re.sub(r"[^a-z0-9]", "", whole), f"line {i}: every word has its row"
    for k, _, _, basis, _ in rows:
        cited = set(re.findall(r"\[([A-Z])\]", basis))
        assert cited <= tags and (cited or re.search(r"rhetorical|callback|Arithmetic|30,000 ÷", basis)), f"row {k} names no source"
    assert "30,030" in text and "Andrew" in text and "Christopher" in text and "separate round" in text
    assert len(re.findall(r"https://", text)) >= 8


# ---------------------------------------------------------------- the picture says what the words say


def test_say_show_prediction():
    from benchmarks.say_show import say_show

    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    frames = [say.row(st, {}) for st in every_frame()]
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in frames]
    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= 20, "events that never happen are caught"


@pytest.mark.parametrize("line,word,label,name", [
    (1, "turn", "A1-hook", "cranked"), (1, "spins", "A2-dive", "xrayed"), (2, "thirty", "B3-teeth", "counted_all"), (3, "six", "C3-six", "six"), (4, "meet", "D1-meet", "met"), (4, "millimeters", "D2-play", "measured"),
    (5, "pushing", "E1-solenoid", "pushed"), (5, "motor", "E2-turns", "contact"), (5, "drops", "E3-drop", "dropped"), (5, "home", "E4-helix", "home"), (6, "fires", "F1-fire", "fired"), (6, "drag", "F2-drag", "reached"),
    (6, "rpm", "F3-30k", "past"), (8, "lock", "H2-lock", "jammed"), (8, "roll", "H3-free", "rolling"), (9, "go", "I1-letgo", "let_go"),
])
def test_events_happen_on_their_words(line, word, label, name):
    rows = shot(label)
    flips = [b["t"] for a, b in zip(rows, rows[1:]) if b["events"][name] and not a["events"][name]]
    assert len(flips) == 1 and tl.word_at(line, word) - 0.10 <= flips[0] <= tl.word_end(line, word) + 0.25, (label, flips, tl.word_at(line, word))


FAKES = {
    "a car that stands still": ("A1-hook", lambda r, u: dict(bob=0.0, nod=0.0, sway=0.0)),
    "headlamps that never dim": ("A1-hook", lambda r, u: dict(lamp=1.0)),
    "headlamps that stay dim": ("A1-hook", lambda r, u: dict(lamp=0.3 if u > 0.1 else 1.0)),
    "a car whose skin stays": ("A2-dive", lambda r, u: dict(xray=0.0)),
    "a housing that stays shut": ("A2-dive", lambda r, u: dict(sweep=0.0)),
    "gears that stand still under a cranked car": ("A2-dive", lambda r, u: dict(pin=0.0, ring=0.0)),
    "a push that is never big": ("B1-muscle", lambda r, u: dict(push={k: (v[0], 0.1) for k, v in r["push"].items()})),
    "a big wheel as fast as the little one": ("B2-gears", lambda r, u: dict(ring=-r["pin"])),
    "a hundred and thirty before ten": ("B3-teeth", lambda r, u: dict(n_ring=130 * u)),
    "a counter that never fills": ("B3-teeth", lambda r, u: dict(n_ring=0.5 * r["n_ring"])),
    "twelve marks for thirteen": ("C1-ratio", lambda r, u: dict(n_ratio=min(12, r["n_ratio"]))),
    "a carrier as fast as the sun": ("C2-planetary", lambda r, u: dict(shaft=r["arm"])),
    "a ratio that stops at three": ("C3-six", lambda r, u: dict(ratio=0.5 * r["ratio"])),
    "teeth that find a gap at once": ("D1-meet", lambda r, u: dict(pin=0.0)),
    "teeth that go into each other": ("D1-meet", lambda r, u: dict(tp=r["tp"] + 3.0 * u)),
    "no play": ("D2-play", lambda r, u: dict(pin=G.FLANK, ring=0.0)),
    "too much play": ("D2-play", lambda r, u: dict(pin=3.0 * r["pin"])),
    "five hits in ten": ("D3-headon", lambda r, u: dict(tc=min(r["tc"], r["tp"]) if r["trial"] < 2.9 else r["tc"])),
    "ten hits in ten": ("D3-headon", lambda r, u: dict(tp=min(r["tp"], G.TOUCH))),
    "a solenoid that pushes nothing": ("E1-solenoid", lambda r, u: dict(tc=r["tp"])),
    "a tooth that gives way before the motor turns": ("E1-solenoid", lambda r, u: dict(tp=r["tp"] + 2.0 * u)),
    "a contact that stays open": ("E2-turns", lambda r, u: dict(tc=tl.E1_END)),
    "a motor that turns before its contact": ("E2-turns", lambda r, u: dict(arm=6.0 * r["frame"])),
    "a tooth that drops in before a gap comes": ("E3-drop", lambda r, u: dict(tp=G.TOUCH + 3.0)),
    "a gear that never goes home": ("E4-helix", lambda r, u: dict(tp=min(r["tp"], G.FULL - 2.0))),
    "a helix that does not turn": ("E4-helix", lambda r, u: dict(shaft=r["pin"])),
    "an engine that never fires": ("F1-fire", lambda r, u: dict(haze=0.0)),
    "arrows that never turn round": ("F1-fire", lambda r, u: dict(back=(0.0, 0.0))),
    "an engine side that stays cold": ("F1-fire", lambda r, u: dict(glow=0.0)),
    "a drag that stops at the gears": ("F2-drag", lambda r, u: dict(back=(0.0, 0.4))),
    "a needle under the red": ("F3-30k", lambda r, u: dict(rpm=0.6 * r["rpm"])),
    "three hundred turns a second": ("G1-500", lambda r, u: dict(counted=0.6 * r["counted"])),
    "an idle of two thousand": ("G2-idle", lambda r, u: dict(idle=1.0)),
    "a switch that stays on": ("G3-switchoff", lambda r, u: dict(tc=G.FULL)),
    "teeth that part as it is switched off": ("G3-switchoff", lambda r, u: dict(tp=G.FULL * (1 - u))),
    "a race that slips before it is said": ("H1-clutch", lambda r, u: dict(pin=2.0 * r["pin"] + 3.0 * r["frame"])),
    "rollers that never jam": ("H2-lock", lambda r, u: dict(free=1.0)),
    "rollers that stay jammed": ("H3-free", lambda r, u: dict(free=0.0)),
    "a race that does not run ahead": ("H3-free", lambda r, u: dict(pin=r["shell"])),
    "a key that is not let go": ("I1-letgo", lambda r, u: dict(key_deg=0.0)),
    "a current that stays": ("I2-cutout", lambda r, u: dict(amps=1.0)),
    "a spring that does not pull": ("I3-spring", lambda r, u: dict(tp=G.FULL)),
    "a ring that stands still under a running engine": ("I2-cutout", lambda r, u: dict(pin=0.0, ring=G.FLANK / 13.0)),
    "a motor that is dragged as it is let go": ("I2-cutout", lambda r, u: dict(free=0.0)),
    "a ring that stops as the gear leaves it": ("I3-spring", lambda r, u: dict(ring=G.FLANK / 13.0)),
    "a little gear that spins on for good": ("I3-spring", lambda r, u: dict(pin=-13 * r["ring"] - G.FLANK)),
    "a car that is cranked to the end": (tl.WIDE, lambda r, u: dict(shake=1.0)),
    "a last picture that is not the first": (tl.LOOP, lambda r, u: dict(shake=0.0)),
    "a card at the loop's seam": (tl.LOOP, lambda r, u: dict(card="PINION")),
}


@pytest.mark.parametrize("name", FAKES)
def test_a_wrong_picture_fails_its_gate(name):
    label, fake = FAKES[name]
    rows = [dict(r) for r in every_frame()]
    for r in rows:
        if r["segment"] == label:
            r.update(fake(r, r["u"]))
            r["events"] = tl.events(r)
    assert any(p.startswith(label) for p in tl.visible_action(rows)["problems"]), name


# ---------------------------------------------------------------- the loop and the slow motion


def test_the_loop_meets_itself():
    """Frame 0 is the frame after the last: the car's swing is a whole number of cycles, the camera the same, the headlamps up."""
    n = tl.frame_count()
    assert tl.BODY_CYCLES == 24 and tl.CRANK_CYCLES % 1 == 0
    after = tl.rock(n, 1.0)
    first, last = every_frame()[0], every_frame()[-1]
    assert all(abs(after[k] - first[k]) < 1e-9 for k in ("bob", "nod", "sway", "shake")), "one frame past the end is frame 0"
    assert first["cam"]["loc"] == last["cam"]["loc"] and first["cam"]["roll"] == last["cam"]["roll"] and abs(first["cam"]["lens"] / last["cam"]["lens"] - 1) < 2e-3
    assert first["parts"] == last["parts"] == tl.MANIFEST[tl.HOOK] and first["lamp"] == last["lamp"] == 1.0 and last["card"] is None
    assert tl.beside(n - 1, n)[0] == 0 and tl.beside(0, -1)[0] == n - 1, "the motion blur runs over the seam too"
    dim = [r["frame"] for r in shot(tl.HOOK) if r["lamp"] < 1.0]
    assert dim and min(dim) >= 6 and max(dim) <= 12, "one dip, on the starter's first bite"


def test_a_jump_at_the_seam_is_found(monkeypatch):
    real = tl.frame_state
    monkeypatch.setattr(tl, "frame_state", lambda f, *a, **k: dict(real(f, *a, **k), bob=0.05) if f == tl.frame_count() - 1 else real(f, *a, **k))
    assert tl.loop_seam()["status"] == "FAIL"


def test_the_slow_motion_is_the_one_declared():
    """An engine cranked at 150 rpm, 55 times slower: under a quarter of a tooth a frame, the little gear and the ring alike."""
    r = tl.slow_motion()
    assert r["slow"] == 55.0 and r["crank_rpm"] == 150.0 and abs(r["ring_teeth_a_frame"] - 150 / 55 * 130 / 60 / 24) < 1e-4 and abs(r["drawn"] - r["ring_teeth_a_frame"]) < 0.001 and r["drawn"] <= 0.25
    b2 = shot("B2-gears")
    assert abs((b2[1]["pin"] - b2[0]["pin"]) / G.PITCH1 - 0.246) < 1e-6 and abs(abs(b2[1]["ring"] - b2[0]["ring"]) / G.PITCH2 - 0.246) < 1e-6
    share = gate("no_strobe")["share"]
    assert set(share) == {"little gear", "ring", "armature", "sun", "planets", "rollers"} and max(share.values()) <= 0.25


@pytest.mark.parametrize("key,who,times", [("pin", "little gear", 2.0), ("ring", "ring", 2.0), ("arm", "armature", 1.5), ("arm", "sun", 1.5)])
def test_a_wheel_that_would_strobe_is_found(key, who, times):
    rows = [dict(r, **{key: times * r[key]}) for r in every_frame()]
    assert any(who in p for p in tl.no_strobe(rows)["problems"])


# ---------------------------------------------------------------- each shot's own list of parts (EP.81's third review: a part of another shot stuck out)

ONLY_IN = {  # what belongs to one set: seen anywhere else it is another shot's part
    "clutch": {n for n in G.parts() if "Slice" in n or "slice" in n or n == "Clutch stand"}, "switch": {n for n in G.parts() if n.startswith("Switch ") and n != "Switch cap"} | {"Wire current"},
    "engine": {"Engine stand", "Small torque", "Big load"}, "car": set(C.parts()) | {"Front half", "Gearbox"},
}
IN_ENGINE = {"Engine", "Engine plate"}  # on its stand, or in the car
MARK_OF = {  # a drawn sign is on a shot's list exactly when that shot's numbers draw it
    "Dimension": lambda a: a[-1]["segment"] == "D2-play" and a[-1]["dim"] > 0.9, "Ratio marks": lambda a: a[-1]["n_ratio"] > 0, "Teeth count": lambda a: a[-1]["n_ring"] > 0, "Tooth marks": lambda a: a[-1]["n_pin"] > 0,
    "Trial marks": lambda a: a[-1]["trial"] > 0, "RPM needle": lambda a: a[-1]["rpm"] > 0, "Small torque": lambda a: "Small torque" in a[-1]["push"], "Big load": lambda a: "Big load" in a[-1]["push"],
}


@pytest.mark.parametrize("label", [s["label"] for s in tl.SHOTS])
def test_a_shot_shows_its_own_parts_and_no_others(label):
    """The list is there, every frame poses exactly it, and nothing of another set is on it."""
    want, rows = tl.MANIFEST[label], shot(label)
    assert want and want <= set(G.parts()) | set(C.parts())
    for st in {id(r): r for r in (*rows[::6], rows[0], rows[-1])}.values():
        assert st["parts"] == want == set(sim.pose(st)) == set(sim.shown(st))
    here = rows[0]["set"]
    for set_, names in ONLY_IN.items():
        assert here == set_ or not want & names, f"{label} shows {sorted(want & names)[:3]} of the {set_}'s"
    assert here in ("engine", "car") or not want & IN_ENGINE
    assert here == tl.SET_OF.get(label, "unit")
    if here in ("clutch", "switch"):
        assert not want & (set(tl.STARTER) | set(tl.WHEEL)), "a part sawn out by itself stands alone"


@pytest.mark.parametrize("label", [s["label"] for s in tl.SHOTS])
def test_a_shots_list_agrees_with_its_camera_and_its_action(label):
    want, rows = tl.MANIFEST[label], shot(label)
    for name in say.SUBJECTS[label]:
        assert sim.group(rows[-1], name), f"{label} is about the {name} and lists none of it"
    assert not [n for n, on in MARK_OF.items() if (n in want) != bool(on(rows))], "the signs its numbers draw, and only they"
    props = {n for prop in rows[0]["props"] for n in sim.INSTRUMENTS[prop[0]] if n}
    assert want & sim.PROP_NAMES <= props and all(sim.INSTRUMENTS[p[0]][0] in want for p in rows[0]["props"]), "an instrument is listed exactly where one stands"
    # a wheel is there as teeth or as a blur, and both only while one becomes the other
    for teeth, blur in (("Pinion", "Pinion blur"), ("Ring gear", "Ring blur"), ("Armature", "Armature blur"), ("Planet 1", "Planet blur 1")):
        assert not {teeth, blur} <= want or (label == "F1-fire" and teeth in ("Pinion", "Ring gear")), f"{teeth} twice in {label}"
    assert not {"Front half"} & want or rows[-1]["sweep"] == 1.0
    assert ("Clutch open" in want) + ("Clutch shell" in want) <= 1 and ("Annulus" in want) + ("Annulus whole" in want) <= 1


def test_what_is_in_the_air_or_twice_is_found(monkeypatch):
    """The regression itself: an extra part of another shot, a missing one, a part without a list."""
    from benchmarks.starter_pinion import assemble_starter_pinion_film as film

    st = shot("J1-pinion")[4]
    good = [dict(frame=st["frame"], segment="J1-pinion", parts=[dict(shows=sorted(tl.MANIFEST["J1-pinion"]))])]
    assert film.parts_list(good)["status"] == "PASS"
    for shows in (sorted(tl.MANIFEST["J1-pinion"] | {"Dimension"}), sorted(tl.MANIFEST["J1-pinion"] - {"Pinion"}), None):
        r = film.parts_list([dict(good[0], parts=[dict(shows=shows)])])
        assert r["status"] == "FAIL" and str(st["frame"]) in r["problems"][0]
    assert '"parts_list": parts_list(frames)' in source("assemble_starter_pinion_film") and "parts_list" in source("silent_review")
    broken = {**tl.MANIFEST, "J1-pinion": tl.MANIFEST["J1-pinion"] - {"Pinion", "Pinion blur"}}
    monkeypatch.setattr(tl, "MANIFEST", broken)
    assert any("J1-pinion" in p for p in tl.manifest_check()["problems"])
    monkeypatch.setattr(tl, "MANIFEST", {k: v for k, v in broken.items() if k != "B1-muscle"})
    with pytest.raises(KeyError):
        tl.frame_state(shot("B1-muscle")[0]["frame"])


class Thing(dict):
    """An object of Blender's, as far as the renderer's switch reads it."""

    def __init__(self, name):
        super().__init__(part=None)
        self.name, self.hide_render, self.matrix_world = name, True, None


def test_the_renderer_switches_by_the_same_list(monkeypatch):
    """render_starter_pinion_film.pose_only on stand-ins for the objects, one frame of every shot and back: what is switched on is the shot's
    list, whatever was on before."""
    from benchmarks.starter_pinion import render_starter_pinion_film as R

    names = (*G.parts(), *C.parts())
    view = NS(view_layer=NS(update=lambda: None))
    monkeypatch.setattr(R, "bpy", NS(context=view))
    monkeypatch.setattr(R, "Matrix", lambda m: np.array(m), raising=False)
    monkeypatch.setattr(R, "c", NS(apply_cam=lambda *a, **k: None), raising=False)
    monkeypatch.setattr(R, "_aim", lambda cam: None)
    monkeypatch.setattr(R, "TS", NS(reshape=lambda objs, st: (), say=lambda objs, st: None, aim_warm_lamp=lambda o, st: None, seen_through=lambda st: set()), raising=False)
    ctx = dict(objs={n: Thing(n) for n in names}, garage=[Thing("wall")], glow=None, arrays={}, local={}, cam=NS(rotation_quaternion=None), sc=NS(view_settings=NS(exposure=0.0), render=NS(motion_blur_shutter=None)), realism=NS(key=NS(R=R.DAYLIGHT), rim=NS(R=R.DAYLIGHT)))
    for s in (*tl.SHOTS, *tl.SHOTS[::-1]):
        st = shot(s["label"])[3]
        R.pose_only(ctx, st)
        on = {n for n, o in ctx["objs"].items() if not o.hide_render}
        assert on == tl.MANIFEST[s["label"]] == {o.name for o in ctx["shown"]}
        assert ctx["garage"][0].hide_render == (st["set"] == "car"), "the workshop is not in the car's drive"
        assert ctx["realism"].rim.R.rim_w == R.EDGE.get(s["label"], R.EDGE["car"] if st["set"] == "car" else R.DAYLIGHT.rim_w), "the lamp behind the subject is this shot's, whatever it was before"
        assert ctx["sc"].render.motion_blur_shutter == (R.DAYLIGHT.shutter if st["set"] == "car" else R.SLOW_SHUTTER) and 0 < R.SLOW_SHUTTER < R.DAYLIGHT.shutter
    src = source("render_starter_pinion_film")
    assert src.count("hide_render = ") == 2, "no other line switches an object"
    assert 'info["shows"] = sorted(o.name for o in ctx["shown"])' in src, "and every record says what was on"


# ---------------------------------------------------------------- parts


@pytest.mark.parametrize("name", [*G.parts(), *C.parts()])
def test_meshes_are_usable(name):
    lib = G if name in G.parts() else C
    (V, F, fm), part, mats = lib.parts()[name]
    V = np.asarray(V, float)
    assert np.isfinite(V).all() and 0 <= min(map(min, F)) and max(map(max, F)) < len(V) and len(fm) == len(F)
    assert max(fm) < len(mats) and isinstance(part, str)
    assert not re.search(r"\b(hand|glove|person|people|driver|key|spark|smoke|flame|fire|liquid|oil|fluid)\b", name, re.I)


def test_no_face_of_a_gear_is_folded_to_nothing():
    """(Under a radial flank a strip of the little gear's face had no width: it was drawn as a crack in the steel, two to a tooth.)"""
    for name in ("Pinion", "Ring gear", "Sun shaft", "Planet 1", "Race slice"):
        (V, F, _), _, _ = G.parts()[name]
        V = np.asarray(V, float)
        toothed = [f for f in F if len(f) == 4 and np.hypot(*(V[list(f)][:, 1:].T)).min() > 1.0]
        area = [np.linalg.norm(np.cross(P[2] - P[0], P[3] - P[1])) / 2 for P in (V[list(f)] for f in toothed)]
        assert len(area) > 40 and min(area) > 1e-3, (name, min(area))


def test_the_switchs_bridge_turns_clear_of_its_contacts():
    """At every angle of its turn (its corners had gone a quarter of a millimetre into them), and it touches them where it stands at the start."""
    (V, F, fm), _, _ = G.parts()["Switch rotor"]
    copper = np.asarray(V, float)[sorted({v for f, m in zip(F, fm) if m == 1 for v in f})]
    face = min(abs(v[0]) for v in np.asarray(G.parts()["Switch contacts"][0][0], float))
    assert np.hypot(copper[:, 0], copper[:, 2]).max() < face < copper[:, 0].max() + 0.05


def test_the_near_grass_is_rooted_in_the_lawn():
    V, F = C.turf()
    x0, x1, y0, y1 = C.TURF
    foot = V.reshape(-1, 5, 3)[:, :2]
    assert foot[..., 2].max() < 0.075 and V[:, 2].max() < 0.16 and x0 - 0.01 < foot[..., 0].min() and foot[..., 0].max() < -3.05 and len(F) == 2 * C.BLADES


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    real = {p for lib in (G, C) for _, p, _ in lib.parts().values()} | {"ground"}
    every = [*sim.JOINTS, *C.JOINTS]
    assert {q for j in every for q in (j["a"], j["b"])} <= real and {q for p in sim.SEATS for q in p} <= real
    alone = real - {q for j in every for q in (j["a"], j["b"])} - {"graphic", "ground"}
    assert alone <= {"scenery", "front_half"}, f"without a seat: {alone}"
    joints = [part_contact.joint(**j) for j in every]
    assert [(j["a"], j["b"]) for j in joints if j["clearance"]] == [("car_frame", "car_wheels")], "one declared travel: the car's springs"
    for s in tl.SHOTS:
        here = {(j["a"], j["b"]) for j in sim.joints(shot(s["label"])[0])}
        assert here, f"nothing is asked to touch in {s['label']}"
    ask = [part_contact.joint(a="housing", b="stand")]
    assert part_contact.judge(["bench", "stand", "housing"], {("housing", "stand"): 0.0, ("bench", "stand"): 0.0}, [*ask, part_contact.joint(a="stand", b="bench")], sim.ANCHORS) == []
    assert part_contact.judge(["bench", "stand", "housing"], {("housing", "stand"): 0.0010, ("bench", "stand"): 0.0}, [*ask, part_contact.joint(a="stand", b="bench")], sim.ANCHORS), "a millimetre off its plate"


def inside(P, loop):
    """Which points lie inside a closed outline (even-odd)."""
    x, y = P[:, 0][:, None], P[:, 1][:, None]
    a, b = loop, np.roll(loop, -1, 0)
    cross = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        at = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    return (cross & (x < at)).sum(1) % 2 == 1


@functools.lru_cache(maxsize=None)
def outlines():
    """The two wheels' own outlines, [(angle, radius)]; of the ring the nine teeth nearest the little gear."""
    ring = np.asarray(G.ring_loop(), float)
    return np.asarray(G.pinion_loop(), float), ring[np.abs(ring[:, 0] - math.pi) < 4.5 * math.radians(G.PITCH2)]


def points(outline, turn, at=0.0):
    a, r = outline.T
    a = a + math.radians(turn)
    return np.column_stack([r * np.sin(a), at + r * np.cos(a)])


def along(P):
    """An outline's points and five more on each of its edges."""
    Q = np.roll(P, -1, 0)
    return np.concatenate([P + (Q - P) * k / 6 for k in range(6)])


def crossing(pin, ring):
    """How many points of one wheel's teeth lie inside the other's, the little gear at `pin` degrees and the ring at `ring`."""
    a, b = outlines()
    little, teeth = points(a, pin), points(b, ring + G.PITCH2 / 2, G.CENTRE)
    big = np.concatenate([teeth, [(teeth[-1, 0], 40.0), (teeth[0, 0], 40.0)]])  # (closed over the ring's own body)
    near = lambda P: P[(np.abs(P[:, 0]) < 13.0) & (P[:, 1] > 6.0) & (P[:, 1] < 18.0)]  # noqa: E731
    return int(inside(near(along(little)), big).sum() + inside(near(along(teeth)[: -1]), little).sum())


def test_the_teeth_mesh_without_touching_through_a_whole_tooth():
    """The film's own pair: at every angle of a tooth's turn, on either flank, no point of one wheel lies in the other; and the little gear
    can be turned by the 0.4 mm the card says until a flank meets."""
    for flank in (-1.0, 0.0, 1.0):
        for pin in np.linspace(0.0, G.PITCH1, 9):
            assert crossing(pin, -(pin - flank * G.FLANK) / 13.0) == 0, (flank, pin)
    assert crossing(G.FLANK * 1.35, 0.0) > 0 and crossing(-G.FLANK * 1.35, 0.0) > 0, "a third more than the play and they are in each other"
    assert abs(2 * math.radians(G.FLANK) * G.R1 - (0.4 - 2 * G.LIFT)) < 1e-9, "0.4 mm at the pitch circle, less the two hairs that keep the meshes apart"
    assert crossing(G.PITCH1 / 2, 0.0) > 0, "tooth on tooth is a crossing when both are in one plane: the check can see one"


def test_no_tooth_is_in_a_tooth_on_any_frame():
    """The whole film, frame by frame: wherever the little gear stands in the ring's plane its teeth are in the gaps. (Two stills apart, a try
    in D3 had begun to turn while it was still half in the ring.)"""
    seen, bad = {}, []
    for r in every_frame():
        if r["tp"] <= G.TOUCH + 1e-6 or not {"Pinion", "Ring gear"} <= r["parts"] or r["haze"] >= 0.5 and "Ring blur" in r["parts"]:
            continue
        # (a tooth of the ring further round looks the same: only the angles inside one tooth count)
        turns = round(r["pin"] / G.PITCH1)
        key = (round(r["pin"] - turns * G.PITCH1, 4), round((r["ring"] + turns * G.PITCH2 + G.PITCH2 / 2) % G.PITCH2 - G.PITCH2 / 2, 5))
        if key not in seen:
            seen[key] = crossing(*key)
        if seen[key]:
            bad.append((r["frame"], r["segment"], *key))
    assert len(seen) > 100 and not bad, bad[:8]


# ---------------------------------------------------------------- the first review of the stills (2026-12-31): seventeen things, each held by a test


def within(R, P):
    """Which of the places R (..., n, 2) lie inside the closed outlines P (..., m, 2)."""
    x, y, odd = R[..., 0], R[..., 1], np.zeros(R.shape[:-1], bool)
    for k in range(P.shape[-2]):
        a, b = P[..., k - 1, :][..., None, :], P[..., k, :][..., None, :]
        with np.errstate(divide="ignore", invalid="ignore"):
            odd ^= ((a[..., 1] > y) != (b[..., 1] > y)) & (x < a[..., 0] + (y - a[..., 1]) * (b[..., 0] - a[..., 0]) / (b[..., 1] - a[..., 1]))
    return odd


def twice(V, F, off, least):
    """[(area, where)]: faces of one mesh that lie in one plane, look the same way and cover each other, in the mesh's own unit: two skins in
    one place, drawn as a black patch, which no gate sees because both belong to one part. off: how near counts as one plane."""
    V, size = np.asarray(V, float), np.fromiter(map(len, F), int, len(F))
    at, first = np.fromiter((i for f in F for i in f), int, int(size.sum())), np.concatenate([[0], np.cumsum(size)[:-1]])
    nxt = np.arange(1, len(at) + 1)
    nxt[first + size - 1] = first
    mid = np.add.reduceat(V[at], first) / size[:, None]
    arm = V[at] - np.repeat(mid, size, 0)
    n = np.add.reduceat(np.cross(arm, arm[nxt]), first) / 2
    area = np.linalg.norm(n, axis=1)
    n = n / np.maximum(area, 1e-30)[:, None]
    lo, hi, d = np.minimum.reduceat(V[at], first), np.maximum.reduceat(V[at], first), (n * mid).sum(1)
    s = np.where(area > least)[0]
    s = s[np.argsort(d[s])]
    plane, i, k, pairs = d[s], np.arange(len(s)), 0, [np.empty((0, 2), int)]
    while len(i):
        k += 1
        i = i[i + k < len(s)]
        i = i[plane[i + k] - plane[i] < off]  # (sorted: whoever is too far from his k-th neighbour is too far from the next one)
        a, b = s[i], s[i + k]
        ok = (np.minimum(hi[a], hi[b]) - np.maximum(lo[a], lo[b]) > -off).all(1) & ((n[a] * n[b]).sum(1) > 0.99995)
        pairs.append(np.stack([a[ok], b[ok]], 1))
    pairs, out, rng = np.concatenate(pairs), [], np.random.default_rng(3)
    wide = int(size.max())
    for m in sorted({max(3, min(wide, x)) for x in (4, 12, wide)}):  # (small faces together, big ones after them)
        most = size[pairs].max(1) if len(pairs) else np.empty(0, int)
        now, pairs = pairs[most <= m], pairs[most > m]
        step = max(1, 1200000 // (m * 64))
        for c in range(0, len(now), step):
            a, b = now[c:c + step].T
            P, Q = (V[at[first[f][:, None] + np.minimum(np.arange(m), size[f][:, None] - 1)]] for f in (a, b))
            u = P[:, 1] - P[:, 0]
            u = u / np.linalg.norm(u, axis=1)[:, None]
            w = np.cross(n[a], u)
            flat = np.abs(np.einsum("ijk,ik->ij", Q - P[:, :1], n[a])).max(1) <= off
            p, q = (np.stack([np.einsum("ijk,ik->ij", X, u), np.einsum("ijk,ik->ij", X, w)], -1) for X in (P, Q))
            l, h = np.maximum(p.min(1), q.min(1)), np.minimum(p.max(1), q.max(1))
            box = np.prod(np.maximum(h - l, 0.0), axis=1)
            ok, both = np.where(flat & (box > least))[0], np.empty(0)
            for tries, floor in ((64, 0.0), (1024, least)):  # (a quick look, and a good one at what it found)
                if len(ok):
                    R = l[ok, None] + (h - l)[ok, None] * rng.random((len(ok), tries, 2))
                    both = (within(R, p[ok]) & within(R, q[ok])).mean(1) * box[ok]
                    ok, both = ok[both > floor], both[both > floor]
            out += [(float(v), tuple(np.round(mid[a[o]], 4).tolist())) for v, o in zip(both, ok)]
    return sorted(out, reverse=True)


def segments_through(A, B, V, T):
    """For every line from A[i] to B[i]: the shares of the way at which it goes through the triangles T of V (inf: past it)."""
    p, u, v = V[T[:, 0]], V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]
    out = np.full(len(A), np.inf)
    for i, (o, d) in enumerate(zip(A, B - A)):
        h = np.cross(d, v)
        det = (u * h).sum(1)
        det = np.where(np.abs(det) < 1e-15, 1e-15, det)
        s = o - p
        x, q = (s * h).sum(1) / det, np.cross(s, u)
        y, z = (q @ d) / det, (v * q).sum(1) / det
        hit = (x >= 0) & (y >= 0) & (x + y <= 1) & (z > 1e-6)
        out[i] = z[hit].min() if hit.any() else np.inf
    return out


def triangles(F, slots=None, want=None):
    return np.array([(f[0], f[i], f[i + 1]) for f, k in zip(F, slots if slots is not None else [0] * len(F)) if want is None or k in want for i in range(1, len(f) - 1)])


def beside(P, V, T):
    """The least distance from the points P to the triangles T of V."""
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    least = np.inf
    for p in P:
        for q0, q1 in ((a, b), (b, c), (c, a)):
            d = q1 - q0
            t = np.clip(((p - q0) * d).sum(1) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
            least = min(least, np.linalg.norm(q0 + t[:, None] * d - p, axis=1).min())
        n = np.cross(b - a, c - a)
        n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-18)[:, None]
        h = ((p - a) * n).sum(1)
        q = p - h[:, None] * n
        side = [(np.cross(q1 - q0, q - q0) * n).sum(1) >= 0 for q0, q1 in ((a, b), (b, c), (c, a))]
        over = side[0] & side[1] & side[2]
        if over.any():
            least = min(least, np.abs(h[over]).min())
    return least


def in_car(name, *slots):
    """(V, triangles) of a car part in the car's frame, of some of its materials."""
    (V, F, k), _, mats = C.parts()[name]
    return np.asarray(V, float), triangles(F, k, {mats.index(m) for m in slots} if slots else None)


def constant(name, module="starter_pinion_set"):
    """A constant of a module that only Blender can read."""
    return eval(re.search(rf"^{name} = (.+?)(?:  #.*)?$", source(module), re.M)[1], {"dict": dict})


def body(name, module="starter_pinion_set"):
    """A function's text."""
    return re.search(rf"^def {name}\(.*?(?=^(?:def|class|[A-Z_]+ =|# -----)|\Z)", source(module), re.M | re.S)[0]


def test_the_paint_has_an_orange_peel():
    peel, paint = constant("PEEL"), body("_paint")
    assert 350 <= peel["scale"] <= 450 and 0.000015 <= peel["height"] <= 0.00003 and 0.05 <= peel["strength"] <= 0.10
    assert '"Coat Normal"' in body("_coat_normal") and "_coat_normal(" in paint and "_skin(" in paint
    assert re.search(r"^COAT_ROUGH, DUST = 0\.05, 0\.55$", source("starter_pinion_set"), re.M) and "COAT_ROUGH" in paint and "DUST" in paint


def test_a_shut_line_is_a_groove():
    """3.5-4 mm wide, 6 mm deep, dark in it, and the bonnet's a curve. (They had been black tape 0.6 mm over the paint.)"""
    wide, deep, _ = B.SHUT
    assert 0.0035 <= wide <= 0.004 and deep == 0.006
    V, T = in_car("Car body", "car seam")
    P = V[np.unique(T)]
    P = P[(P[:, 0] > 0.70) & (np.abs(P[:, 1]) < 0.60) & (P[:, 2] > 0.33) & (P[:, 2] < 0.70)]  # (the doors' upright lines on one side)
    skin, _ = B.caster("side").at(P[:, 1:])
    under = skin[:, 0] - P[:, 0]
    assert len(P) > 40 and 0.0050 < under.max() < 0.0075 and under.min() > 0.0003, "all of the dark lies under the skin, its floor 6 mm"
    line = np.asarray(B._bonnet(), float)
    d = np.diff(line, axis=0)
    turn = np.degrees(np.abs((np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0]))))))
    assert turn.max() < 8 and turn.sum() > 70, "no corner in it"


def test_the_lamps_are_lamps():
    """A lens and a strip that do not burn out, a bowl that mirrors, a clear cover in front."""
    assert constant("LAMP_LIGHT, STRIP_LIGHT") == (2.5, 1.5)
    V, lens = in_car("Car lamps", "car lens")
    _, bowl = in_car("Car lamps", "car reflector")
    W, cover = in_car("Car glass", "car cover")
    assert len(lens) > 100 and len(bowl) > 100 and {"car lamp house", "car satin", "car amber", "car chrome"} <= set(C.parts()["Car lamps"][2])
    for T in (lens, bowl):
        P = V[T].mean(1)
        P = P[P[:, 0] > 0][::7]
        assert (segments_through(P, P + np.array([0.35, -1.0, 0.0]) * 0.3, W, cover) < np.inf).mean() > 0.95, "the cover stands before all of it"


def test_the_nose_has_depth():
    """Mesh cells 30 mm deep and more behind both openings, a chrome strip, a fog lamp on each side, a plate in a frame with two bolts and no letter."""
    V, T = in_car("Car trim", "car mesh")
    deep = V[T][:, :, 1].max(1) - V[T][:, :, 1].min(1)
    assert np.median(deep[deep > 0.01]) >= 0.030
    for lo, hi in ((0.29, 0.45), (0.58, 0.70)):
        P = V[T].mean(1)
        assert ((P[:, 2] > lo) & (P[:, 2] < hi)).sum() > 400, "one net in the lower opening, one in the upper"
    V, T = in_car("Car trim", "car chrome")
    assert np.ptp(V[T][:, :, 0]) > 0.6
    V, T = in_car("Car trim", "car reflector")
    x = V[T].mean(1)[:, 0]
    assert (x > 0.4).sum() > 50 and (x < -0.4).sum() > 50, "a fog lamp on both sides"
    V, T = in_car("Car trim", "car plate")
    P = V[np.unique(T)]
    assert np.ptp(P[:, 0]) > 0.45 and np.ptp(P[:, 2]) > 0.09 and len(P) < 200, "an empty plate"
    V, T = in_car("Car trim", "car zinc")
    P = V[T].mean(1)
    P = P[(P[:, 1] < -1.94) & (np.abs(P[:, 2] - B.PLATE[2]) < 0.02)]
    assert (P[:, 0] > 0.15).any() and (P[:, 0] < -0.15).any(), "its two bolts"


def test_the_glass_is_glass():
    """Clear, 4.5 mm thick, sunk 3.5 mm into 11 mm of rubber, on every side; and light may go through all the panes in its way."""
    assert constant("GLASS") == dict(transmission_weight=1.0, ior=1.5) and "**GLASS" in body("_glass")
    assert 0.003 <= B.SUNK <= 0.004 and 0.004 <= B.PANE <= 0.005 and 0.010 <= np.ptp([p[0] for p in B.RUBBER]) <= 0.012
    assert re.search(r"transmission_bounces.*= 9, 6, 4, 3\b", source("render_starter_pinion_film"))
    assert set(B.PANES) == {"front door", "rear door", "quarter"} and '"car glass": _skin(_glass(' in source("starter_pinion_set")
    V, T = in_car("Car glass", "car glass")
    P = V[T].mean(1)
    assert all(on.sum() > 200 for on in ((P[:, 1] < -0.09) & (np.abs(P[:, 0]) < 0.6), P[:, 1] > 1.46, P[:, 0] > 0.60, P[:, 0] < -0.60)), "windscreen, rear window, both sides"


def test_the_cabin_is_seen_through_the_windscreen():
    """From the opening's lens through the glass: seats, dashboard, wheel and mirror stand where the black sheet was. They are on every list that has the car."""
    for label, want in tl.MANIFEST.items():
        assert not "Car body" in want or {"Car glass", "Car cabin", "Car frame"} <= want, label
    assert {"Car glass", "Car cabin"} <= set(C.BODY) and re.search(r"^CLEARS = .*C\.BODY.*Car frame", source("starter_pinion_set"), re.M), "they clear away with the skin"
    eye = np.asarray(every_frame()[0]["cam"]["loc"]) - C.AT
    V, T = in_car("Car glass", "car glass")
    P = V[T].mean(1)
    P = P[(P[:, 1] < -0.09) & (np.abs(P[:, 0]) < 0.55)]
    P = P[::len(P) // 40]
    E, far = np.tile(eye, (len(P), 1)), eye + 1.55 * (P - eye)
    solid = {n: segments_through(E, far, *in_car(n)) for n in ("Car cabin", "Car body")}
    through = solid["Car cabin"] < np.minimum(solid["Car body"], np.inf)
    assert len(P) > 30 and through.mean() > 0.6, f"{through.mean():.0%} of the windscreen shows the cabin"
    (V, F, k), _, mats = C.parts()["Car cabin"]
    assert {mats[i] for i in set(k)} == {"cabin dark", "cabin cloth", "car black", "seat cloth", "car zinc"}


def test_the_wall_has_seen_weather():
    text = body("_render")
    assert "WW._mix(mt, 0.30, pic," in text and all(w in text for w in ("_drips()", "crack", "splash"))
    assert "C.Y.WINDOWS" in body("_drips"), "water runs from the sills that are there"
    y = Y.WALL_Y
    V, glass = in_car("House", "house glass")
    _, cloth = in_car("House", "curtain")
    for a, b, c, d in Y.WINDOWS:
        here = lambda T: V[T].mean(1)[((V[T].mean(1) - (a, 0, c) > 0) & (V[T].mean(1) - (b, 99, d) < 0)).all(1)]  # noqa: E731
        assert len(here(glass)) and here(glass)[:, 1].min() > y + 0.06, "the pane stands in the wall's depth"
        assert len(here(cloth)) > 200 and here(cloth)[:, 1].min() > here(glass)[:, 1].max(), "a curtain behind it"


def test_nothing_is_burnt_out_or_mirrors_the_sky():
    """(The review stills, take 4: the lamp behind the subject left the car's roof and the plate behind the planets white, an old oil stain mirrored
    the sky at the lens as it came in low, and the wall's mended patch had been drawn with a ruler.)"""
    from benchmarks.starter_pinion import render_starter_pinion_film as R

    assert set(R.EDGE) <= {s["label"] for s in tl.SHOTS} | {tl.frame_state(f)["set"] for f in (0, 139)}
    assert R.EDGE["car"] <= 0.2 * R.DAYLIGHT.rim_w and R.EDGE["C2-planetary"] == R.EDGE["C3-six"] <= 0.6 * R.DAYLIGHT.rim_w
    dull = dict(re.findall(r"\((track|damp|old|joint), (0\.\d+)\)", body("_drive")))
    assert len(dull) == 4 and min(map(float, dull.values())) >= 0.6, dull
    assert "_line(" not in body("_render"), "no straight edge on the render"


@pytest.mark.parametrize("name", [*G.parts(), *C.parts()])
def test_nothing_stands_twice_in_one_place(name):
    """(A garage frame 5 mm over its opening, posts through their rails, a housing's two skins: black bars and squares on the picture.)"""
    lib = G if name in G.parts() else C
    V, F, _ = lib.parts()[name][0]
    found = twice(V, F, *((0.004, 0.05) if lib is G else (2e-5, 4e-6)))
    assert not found, f"{len(found)} patches, the largest {found[0][0]:.3g} at {found[0][1]}"


def test_two_skins_in_one_place_are_found():
    from benchmarks.muffler_drain.muffler_geom import box, join

    post, rail = box((0.0, 0.0, 0.0), (0.10, 0.03, 2.0)), box((0.0, 0.0, 1.9), (1.0, 0.03, 2.0))
    assert len(twice(*join(post, rail), 2e-5, 4e-6)) >= 2, "a post that runs through its rail"
    assert not twice(*join(post, box((0.101, 0.0, 1.9), (1.0, 0.03, 2.0))), 2e-5, 4e-6), "one that stops beside it"


def test_what_the_lens_sees_close_is_finished():
    trim, mirrors, wheels, house = (C.parts()[n] for n in ("Car trim", "Car mirrors", "Car wheels", "House"))
    has = lambda part, *names: all(m in {part[2][k] for k in part[0][2]} for m in names)  # noqa: E731
    assert has(mirrors, "car mirror", "car amber") and has(wheels, "car zinc", "caliper", "disc steel") and has(trim, "car rubber")
    assert has(house, "door dark", "bright metal", "lamp glass", "ironware")
    V, T = in_car("Car body", "car paint")
    for y, z in B.HANDLES:  # the hollow behind each handle
        skin = B.caster("side").at([(y, z)])[0][0]
        near = V[np.unique(T)]
        near = near[(near[:, 0] > 0) & (np.abs(near[:, 1] - y) < 0.045) & (np.abs(near[:, 2] - z) < 0.016)]
        assert len(near) and (skin[0] - near[:, 0]).max() > 0.010, "a hand's hollow behind the bar"
    V, T = in_car("Hedge", "hedge")
    leaf = V[T].reshape(-1, 3, 3)
    P = V[np.unique(T)]
    P = P[P[:, 1] > -8.0]
    long = np.linalg.norm(leaf - np.roll(leaf, 1, 1), axis=2).max(1)[(leaf[:, :, 1] > -8.0).all(1)]
    assert 0.025 < np.median(long) < 0.055, "leaves of 3 to 5 cm"
    tops = [P[(np.abs(P[:, 1] - y) < 0.15)][:, 2].max() for y in np.arange(P[:, 1].min() + 0.3, P[:, 1].max() - 0.3, 0.4)]
    assert np.ptp(tops) > 0.05, "and no ruled top"
    V, T = in_car("House", "roof")
    assert "0.5 * (r % 2)" in source("starter_pinion_yard") and len(T) > 5000, "tile by tile, every other row half a tile over"
    drive = body("_drive")
    assert "cloud=0.55" in drive and all(w in drive for w in ("RUTS", "OIL", "joint"))


def test_the_cranked_car_shakes_and_its_lamps_go_down_on_the_picture(tmp_path):
    """The body's swing in pixels with the lens held still, 2-3 times the first cut's; the lamp's dip read off a picture, not off the number."""
    from PIL import Image

    from benchmarks.starter_pinion import silent_review as review

    P = np.array([(-0.60, -1.93, 0.66, 1.0), (0.60, -1.93, 0.66, 1.0)])
    y = np.array([say.project(every_frame()[0]["cam"], (C.body_matrix(r) @ P.T).T[:, :3])[0][:, 1] / 2 for r in shot(tl.HOOK)])
    assert 5.0 <= np.ptp(y, axis=0).min() / 2 and np.ptp(y, axis=0).max() / 2 <= 9.0, "half its swing, pixels of the 540 px wide picture"
    still = np.array([say.project(every_frame()[0]["cam"], (C.body_matrix(tl.rock(f, 1.0)) @ P.T).T[:, :3])[0][0] / 2 for f in (-0.25, 0.25)])
    assert np.linalg.norm(still[1] - still[0]) < 0.3, "and at rest at frame 0: the first picture is sharp"
    assert min(r["lamp"] for r in shot(tl.HOOK)) < 0.10

    def frames(first, low):
        out = []
        for f, v in ((0, first), (9, low)):
            im = Image.new("RGB", review.SIZE, (30, 30, 34))
            x0, y0 = review.lens_px(f).min(0)
            x1, y1 = review.lens_px(f).max(0)
            im.paste((v, v, v), (int(x0) - 1, int(y0) - 1, int(x1) + 2, int(y1) + 2))
            im.save(tmp_path / f"{f}_{low}.png")
            out.append(dict(frame=f, _path=str(tmp_path / f"{f}_{low}.png")))
        return out

    assert review.lamp_dip(frames(220, 110))["status"] == "PASS" and review.lamp_dip(frames(255, 242))["status"] == "FAIL", "the first cut's own 5 percent"
    assert review.lamp_dip(frames(220, 110)[:1])["status"] == "NOT_EVALUATED"
    x, y = review.lens_px(0).T
    assert 355 < x.min() < x.max() < 380 and 515 < y.min() < y.max() < 540, "where the rendered lamp stands"
    assert '"lamp_dip": lamp_dip(frames)' in source("silent_review")


def test_a_blur_lies_inside_its_wheel():
    """(Where the haze met the turning steel in one plane, the end of the little gear was a black hole.)"""
    assert G.INSIDE == 0.05 and G.BACK == 0.02
    for blur, real in (("Pinion blur", "Pinion"), ("Ring blur", "Ring gear")):
        (V, F, k), _, mats = G.parts()[blur]
        W = np.asarray(G.parts()[real][0][0], float)
        V = np.asarray(V, float)
        assert V[:, 0].min() >= W[:, 0].min() - 1e-6 and V[:, 0].max() <= W[:, 0].max() + 1e-6, blur
        assert not twice(np.concatenate([V, W]), [*map(tuple, F), *(tuple(i + len(V) for i in f) for f in G.parts()[real][0][1])], 0.004, 0.05), f"{blur} in the skin of its wheel"


@pytest.mark.parametrize("label,springs,shell,roller", [("H2-lock", "Slice springs", "Shell slice", "Slice roller"), ("H3-free", "Slice springs", "Shell slice", "Slice roller"), ("J6-win", "Slice springs", "Shell slice", "Slice roller"), ("J3-clutch", "Roller springs", "Clutch open", "Roller")])
def test_every_small_spring_touches_its_pocket_and_its_roller(label, springs, shell, roller):
    """Spring by spring. (The gate asks one part for one touch, and eleven of twelve could hang in the air.)"""
    for st in (shot(label)[0], shot(label)[-1]):
        M = sim.pose(st)
        there = lambda n: (sim.points_of(st, n) @ M[n][:3, :3].T + M[n][:3, 3]) / sim.K  # noqa: E731, B023
        solids = [[(there(n), triangles(G.parts()[n][0][1])) for n in names] for names in ([shell], [f"{roller} {k + 1}" for k in range(G.N_ROLL)])]
        for k, P in enumerate(np.split(there(springs), 2 * G.N_ROLL)):
            lo, hi = P.min(0) - 0.6, P.max(0) + 0.6
            for what in solids:
                gap = min((beside(P[::2], X, near) for X, T in what for near in [T[((X[T].max(1) > lo) & (X[T].min(1) < hi)).all(1)]] if len(near)), default=9.0)
                assert gap < 0.2, f"{label}, frame {st['frame']}: spring {k} hangs {gap:.2f} mm off"


def test_both_rev_counters_have_one_scale():
    """30,000 beside 1,000 on the same face: the needles stand thirty times apart. (Each had its own scale, and they pointed the same way.)"""
    assert np.array_equal(G.parts()["RPM face"][0][0], G.parts()["Idle face"][0][0])
    s = shot("G2-idle")[-1]
    assert 25 <= s["rpm"] / s["idle"] <= 43 and abs(s["idle"] - 0.0317) < 0.001 and s["rpm"] >= 0.93 and s["events"]["thirtyfold"]
    fake = dict(s, idle=0.8)
    assert not tl.events(fake)["thirtyfold"], "a needle at two o'clock is no idle"


def test_a_card_leaves_with_its_subject():
    """13 : 1 goes before the small planetary gear comes, OVERRUNNING CLUTCH before the car does."""
    at = {c["text"]: c for c in tl.cards()}
    assert abs(at["13 : 1"]["t1"] - tl.word_at(3, "inside")) < 0.06 and abs(at["OVERRUNNING CLUTCH"]["t1"] - tl.word_at(10, "so")) < 0.06
    seen = {text: {r["segment"] for r in every_frame() if r["card"] == text} for text in ("13 : 1", "OVERRUNNING CLUTCH")}
    assert seen == {"13 : 1": {"C1-ratio"}, "OVERRUNNING CLUTCH": {"J3-clutch"}}
    for line, word in ((3, "inside"), (3, "planetary"), (3, "cuts"), (10, "tiny"), (10, "spin")):
        assert all("card" not in c or not c["card"] for c in say.CLAIMS if (c["line"], c["word"]) == (line, word)), "and no claim leans on it"


def test_the_car_that_is_looked_into_keeps_its_bones():
    """Under the skin: a cradle, an arm to each front wheel, a carrier for the radiator, a bumper beam; and none of it between the lens and the starter."""
    V, T = in_car("Car frame")
    P = V[T].mean(1)
    there = lambda x, y, z: ((P > np.array([x[0], y[0], z[0]])) & (P < np.array([x[1], y[1], z[1]]))).all(1).sum() > 6  # noqa: E731
    assert there((-0.45, 0.45), (-1.42, -1.33), (0.15, 0.21)) and there((-0.45, 0.45), (-1.02, -0.90), (0.15, 0.22)), "the cradle, front and back"
    assert all(there(sorted((s * 0.50, s * 0.69)), (-1.32, -1.08), (0.17, 0.23)) for s in (1, -1)), "the lower arms"
    assert there((-0.48, 0.48), (-1.79, -1.72), (0.70, 0.77)) and there((-0.45, 0.45), (-1.79, -1.72), (0.19, 0.26)), "the radiator's carrier"
    assert there((-0.30, 0.30), (-1.92, -1.84), (0.33, 0.44)), "the bumper's beam"
    for f in (81, 87, 93, 104, 116):
        st = every_frame()[f]
        M = np.linalg.inv(C.body_matrix(st))
        eye = (M @ np.append(st["cam"]["loc"], 1.0))[:3]
        Q = sim.group_points(st, "starter")
        Q = (M @ np.column_stack([Q, np.ones(len(Q))]).T).T[::max(1, len(Q) // 70), :3]
        hid = segments_through(np.tile(eye, (len(Q), 1)), Q, V, T) < 0.999
        assert st["segment"] == "A2-dive" and hid.mean() < 0.12, f"frame {f}: {hid.mean():.0%} of the starter behind the car's bones"


def test_the_big_push_is_a_thing_and_leaves_the_engine_to_be_seen():
    (V, F, _), _, mats = G.parts()["Big load"]
    V = np.asarray(V, float)
    assert np.ptp(V, axis=0).min() >= 20 and mats == ("paint grey",), "a solid, not a sheet"
    r = shot("B1-muscle")[-1]
    M = sim.pose(r)
    P = {n: say.project(r["cam"], sim.points_of(r, n) @ M[n][:3, :3].T + M[n][:3, 3])[0] for n in ("Big load", "Ring gear", "Engine")}
    hidden = lambda n: np.any([within(P[n], P["Big load"][list(f)]) for f in F], axis=0).mean()  # noqa: E731
    assert hidden("Ring gear") < 0.10 and hidden("Engine") < 0.10, "beside what it pushes against, not over it"


ARCS = [("Turn arc", "B2-gears", 3.0), ("Ring arc", "B2-gears", 5.4), ("Slice torque", "H2-lock", 2.8), ("Slice back", "H3-free", 1.8)]


def test_every_mark_keeps_its_points():
    """A mark that changes its shape has the same points in every frame: the renderer moves them, it cannot add one."""
    for f in range(0, tl.frame_count(), 7):
        st = tl.frame_state(f)
        assert all(len(sim.points_of(st, n)) == len(G.verts(n)) for n in sim.shown(st) if n in sim.SHAPES), f


@pytest.mark.parametrize("name, label, wide", ARCS)
def test_a_bent_arrow_grows_out_of_a_point(name, label, wide):
    """No scrap of an arrow head at the start of its shot: at nothing it has no size, and a short one is a small one."""
    first = next(s for s in tl.segments() if s["label"] == label)
    st = dict(tl.frame_state(int(math.ceil(first["t0"] * tl.FPS))))
    size = lambda v: float(np.ptp(sim._shape(name, sim.SHAPES[name][0](dict(st, arc=v)))[:, 1:], axis=0).max()) * 1000 / (sim.K * 1000)  # noqa: E731
    assert st["arc"] < 0.05 and size(0.0) < 0.01 and size(0.03) < 0.35 * size(0.3) < size(1.0) and size(1.0) > 4 * wide


def test_no_arrow_of_current_without_a_current():
    """The blue arrows are gone within four frames of the contact's opening, all along the cable, and none runs before it shuts."""
    for label in ("E2-turns", "G3-switchoff", "I2-cutout"):
        rows = [tl.frame_state(f) for f in range(tl.frame_count()) if tl.frame_state(f)["segment"] == label]
        shut = [sim.contact(r["tc"]) for r in rows]
        for i, r in enumerate(rows):
            if not any(shut[max(0, i - 4):i + 1]):
                assert max(r["amps"], r["amps_in"]) < 0.02, (label, r["frame"])
        assert any(r["amps"] > 0.9 and r["amps_in"] > 0.9 for r in rows), label


def test_the_current_crosses_the_disc_where_the_lens_sees_it():
    """Where the motor starts, the arrows between the two bolts are drawn over the contact's disc, not beside it."""
    for f in (570, 575, 582):
        st = tl.frame_state(f)
        M = sim.pose(st)
        at = lambda name, V: say.project(st["cam"], np.asarray(V) @ M[name][:3, :3].T + M[name][:3, 3])[0]  # noqa: E731,B023
        V = sim.points_of(st, "Contact rod")
        disc = at("Contact rod", V[np.hypot(V[:, 1], V[:, 2]) > 8.0 * sim.K])
        way = at("Current over", np.array(G.CURRENT_FACE) * sim.K)
        lo, hi = disc.min(0), disc.max(0)
        assert (way[:, 0] > lo[0] + 0.2 * (hi - lo)[0]).all() and (way[:, 0] < hi[0]).all(), (f, way.tolist(), lo.tolist(), hi.tolist())


def test_the_play_is_measured_on_the_teeth_themselves():
    """Each of the dimension's two lines lies on a tooth's own edge as the lens sees it (it stood 24 px of 1080 beside it), and the gap
    between them is the play: what more there is of it is the depth between the two edges."""
    st = tl.frame_state(next(f for f in range(tl.frame_count()) if tl.frame_state(f)["segment"] == "D2-play" and tl.frame_state(f)["dim"] > 0.999))
    M = sim.pose(st)
    to = lambda name, V: say.project(st["cam"], np.asarray(V) @ M[name][:3, :3].T + M[name][:3, 3])[0]  # noqa: E731

    def edge(name, x, foot, heights):
        """Where on the picture the outline of a wheel's teeth at x crosses these heights, nearest the middle of the mesh."""
        W = sim.points_of(st, name) / sim.K
        W = W[(np.abs(W[:, 0] - x) < 0.02) & (np.hypot(W[:, 1], W[:, 2]) > foot - 0.05)]
        W = W[np.argsort(np.arctan2(W[:, 1], W[:, 2]))]
        P = to(name, W * sim.K)
        out = []
        for y in heights:
            a, b = P[:-1], P[1:]
            hit = (a[:, 1] - y) * (b[:, 1] - y) < 0
            out.append(a[hit, 0] + (y - a[hit, 1]) / (b[hit, 1] - a[hit, 1]) * (b[hit, 0] - a[hit, 0]))
        return out

    V, n = sim.points_of(st, "Dimension") / sim.K, 9
    mine, other = to("Dimension", V[:n] * sim.K)[1:-1], to("Dimension", V[len(V) // 2:len(V) // 2 + n] * sim.K)[1:-1]
    front, full = (edge("Pinion", x, G.ROOT1, mine[:, 1]) for x in (G.FACE[1], G.FACE[1] - G.TAPER))
    for p, a, b in zip(mine, front, full):
        seen = max(a[np.argmin(abs(a - p[0]))], b[np.argmin(abs(b - p[0]))])
        assert abs(p[0] - seen) < 3.0, (p.tolist(), a.tolist(), b.tolist())
    for p, a in zip(other, edge("Ring gear", G.RING_X[1], G.ROOT2, other[:, 1])):
        assert np.abs(a - p[0]).min() < 3.0, (p.tolist(), a.tolist())
    y = to("Dimension", [(0.0, 0.0, G.R1 * sim.K)])[0, 1]
    across = lambda line: float(np.interp(y, *line[np.argsort(line[:, 1])].T[::-1]))  # noqa: E731
    mm = np.linalg.norm(np.diff(to("Dimension", np.array([(12.0, 1.0, G.R1), (12.0, 2.0, G.R1)]) * sim.K), axis=0))
    assert 1.0 <= (across(other) - across(mine)) / (0.4 * mm) <= 1.5


def test_the_first_tries_can_be_seen():
    """Three tries that take their time (a tooth, a tooth, a gap), then seven quick ones: ten in all, seven of them stopped."""
    rows = [tl.frame_state(f) for f in range(tl.frame_count()) if tl.frame_state(f)["segment"] == "D3-headon"]
    met = [r["events"]["met"] for r in rows]
    runs = [len(list(g)) for k, g in itertools.groupby(met) if k]
    assert len(runs) == 10 and min(runs[:3]) >= 3 and min(runs) >= 1 and sum(runs[:3]) > sum(runs[3:6]), runs


def test_nothing_swells_faster_than_three_times_a_second():
    t0, t1 = next((s["t0"], s["t1"]) for s in tl.segments() if s["label"] == "F1-fire")
    glow = np.array([tl.frame_state(f)["glow"] for f in range(int(t0 * tl.FPS) + 1, int(t1 * tl.FPS))])
    tops = np.sum((glow[1:-1] > glow[:-2]) & (glow[1:-1] >= glow[2:]))
    assert tl.BEAT < 3.0 and tops <= 3.0 * (t1 - t0) + 1


def test_the_words_the_review_missed_have_their_picture():
    assert {(1, "heavy"), (2, "muscle"), (10, "live")} <= {(c["line"], c["word"]) for c in say.CLAIMS}


def shot_states(label):
    return [st for f in range(tl.frame_count()) if (st := tl.frame_state(f))["segment"] == label]


def test_the_meeting_is_seen_from_the_side_the_gear_goes_in():
    """The ring's face with its teeth and gaps is turned to the lens where the little gear meets it, tries ten times and drops in: from the other side the rim hid all three."""
    for label in ("D1-meet", "D3-headon", "E3-drop"):
        st = shot_states(label)[-3]
        M = sim.pose(st)["Ring gear"]
        near = np.array([0.0, 0.0, -G.R2]) * sim.K + M[:3, 3]
        view = np.subtract(st["cam"]["loc"], near)
        assert (M[:3, :3] @ np.array([-1.0, 0.0, 0.0])) @ view / np.linalg.norm(view) > 0.4, label


def test_the_ring_stays_in_the_picture_while_the_gear_goes_back():
    rows = shot_states("I3-spring")
    for st in (rows[0], rows[-1]):
        M = sim.pose(st)["Ring gear"]
        V = sim.points_of(st, "Ring gear")
        V = V[(np.abs(V[:, 1]) < 30.0 * sim.K) & (V[:, 2] < 0)]
        px = say.project(st["cam"], V @ M[:3, :3].T + M[:3, 3])[0]
        px = px[px[:, 1] > 0]
        assert len(px) > 200 and px[:, 0].max() < 1080 and px[:, 0].min() > 540, (px[:, 0].min(), px[:, 0].max())


def test_the_lamps_go_with_the_skin():
    """No light hangs in the air where the car has cleared."""
    for st in shot_states("A2-dive"):
        assert st["lamp"] <= 1.0 - 0.95 * st["xray"] + 1e-6, st["frame"]


def test_the_sky_is_filtered_for_the_lens_alone():
    """What lights the film is the pinned sky as it is; the clear blue is only what the lens sees of it."""
    assert "Is Camera Ray" in body("sky") and "Strength" not in body("sky") and constant("SEEN")["saturation"] < 1.3


# ---------------------------------------------------------------- captions, the recording, the sound


@functools.lru_cache(maxsize=None)
def burned():
    from benchmarks.starter_pinion import assemble_starter_pinion_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    return audio, film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text())


def test_captions_fit_and_carry_no_dash():
    from benchmarks.identity import captions
    from benchmarks.starter_pinion import starter_pinion_overlay as ov

    audio, text = burned()
    r = ov.caption_check(audio, text)
    assert r["status"] == "PASS" and r["widest_px"] <= captions.MAX_LINE_PX == 900, r
    assert not any(c in " ".join(say.LINES) + text for c in "\u2014\u2013\u2012\u2015")
    rows = ov.caption_lines(text)
    assert rows and all(1 <= len(c) <= 2 for c in rows)
    assert not any(row.strip() in ("-", ",", ".") or row.startswith(("-", ",")) for c in rows for row in c), "no mark stands alone"
    head = text[:text.lower().index("pinion")]
    assert "back" in head.lower() and not re.search("clutch|ring gear|overrunning", head, re.I), "the names are written when they are said"


def test_no_instrument_stands_in_the_captions():
    """One row of captions takes the picture's rows 1368 to 1470 (read off the burnt-in words), a second one 95 more above it. (Take 4's stills with the
    words laid on: D3's board of tries stood 25 px deep in them.)"""
    assert all(py + 1.1 * r < 1270 for label, dials in tl.DIALS.items() if label != "D3-headon" for _, _, py, r, *_ in dials), "clear of two rows"

    def rows(st, name, x0=-1e9, x1=1e9):
        m = sim.pose(st)[name]
        p = say.project(st["cam"], G.verts(name) @ m[:3, :3].T + m[:3, 3])[0]
        p = p[(p[:, 0] > x0) & (p[:, 0] < x1)]
        return p.min(0), p.max(0)

    for st in shot("D3-headon")[::3]:
        lo, hi = rows(st, "Trial board")
        assert hi[1] < 1368 - 15, "over the words"
        assert lo[1] > rows(st, "Pinion", lo[0] - 8, hi[0] + 8)[1][1] + 15, "and under the gear"


@pytest.mark.parametrize("spoil,problem", [(lambda t, w: t.replace(w, w + "\u2014", 1), "dash"), (lambda t, w: t.replace(w, w + " and a great many more words than one row can hold", 1), "px wide"), (lambda t, w: t.replace(w, w + r"\N\N" + w, 1), "row"),
                                           (lambda t, w: t.replace(w, "Clutch", 1), "clutch")])
def test_a_broken_caption_fails(spoil, problem):
    from benchmarks.starter_pinion import starter_pinion_overlay as ov

    audio, text = burned()
    word = next(row for c in ov.caption_lines(text) for row in c).split()[0]
    head, _, events = text.partition("[Events]")
    r = ov.caption_check(audio, head + "[Events]" + spoil(events, word))
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_the_audio_is_the_frozen_take():
    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    capture = json.loads((tl.AUDIO_DIR / "capture/capture.json").read_text())
    assert [b["text"] for b in capture["beats"]] == SCRIPT and {b["rate"] for b in capture["beats"]} == {"-8%"} and {b["voice"] for b in capture["beats"]} == {"en-US-AndrewNeural"}
    assert all(hashlib.sha256((tl.AUDIO_DIR / f"capture/beat_{i:02d}.mp3").read_bytes()).hexdigest() == b["audio_sha256"] for i, b in enumerate(capture["beats"], 1))
    assert say.LINES == [b["narration_en"] for b in audio["beats"]] and audio["voice_onset_s"] <= 0.12
    assert hashlib.sha256((tl.AUDIO_DIR / "narration.wav").read_bytes()).hexdigest() == audio["narration_sha256"]
    assert all((tl.AUDIO_DIR / f"voice_{i:02d}.wav").exists() for i in range(1, 11))


def test_sound_cues_sit_on_the_picture():
    from benchmarks.starter_pinion import starter_pinion_sfx as sfx

    labels = {s["label"] for s in tl.segments()}
    plan = PLAN.read_text()
    assert set(sfx.CUES) == labels and all(f"| {k} | {v} |" in plan for k, v in sfx.CUES.items())
    rows = list(every_frame())
    for name, where in (("met", {"D1-meet": 1, "D3-headon": 10}), ("contact", {"E2-turns": 1}), ("home", {"E4-helix": 1}), ("fired", {"F1-fire": 1}), ("jammed", {"H2-lock": 1}), ("rolling", {"H3-free": 1, "J6-win": 1}), ("past", {"F3-30k": 1})):
        assert Counter(label for _, label in sfx._onsets(rows, name)) == where, name
    assert [label for _, label in sfx._onsets(rows, "contact", to=False)] == ["G3-switchoff", "I2-cutout"]
    assert sfx.REVEAL_WORD == (10, "overrunning") and sfx.SCENE_DUCK_DB <= -8 and sfx.HIT_DUCK_DB <= -16


MOVED = {"the drive slides along its shaft": ("D1-meet", "tp", 0), "the spring is pressed together": ("E1-solenoid", "tc", 0), "the motor spins up": ("E2-turns", "arm", 0), "the drive screws home along the helix": ("E4-helix", "tp", 0),
         "the revs rise": ("F1-fire", "haze", 0), "the plunger comes back": ("I2-cutout", "tc", 1), "the return spring": ("I3-spring", "tc", 0), "the drive slides back": ("I3-spring", "tc", 0), "the little gear runs down": ("I3-spring", "tc", 0)}


def test_a_movement_is_heard_when_it_is_seen():
    """A slide, a spring or a run-up starts with the movement it belongs to (the plunger's clack: with its end), within two frames.
    (The return spring had been heard half a second before it pulled.)"""
    from benchmarks.starter_pinion import starter_pinion_sfx as sfx

    events = sfx.render(int(tl.film_seconds() * sfx.SR))[1]
    for what, (label, key, end) in MOVED.items():
        heard = [e["film_s"] for e in events if e["sound"].startswith(what) and e["segment"] == label]
        assert len(heard) == 1 and abs(heard[0] - sfx._moves(every_frame(), key, label)[end]) <= 2.0 / tl.FPS + 1e-3, (what, heard, sfx._moves(every_frame(), key, label))


def test_every_word_stands_over_the_sound(tmp_path, monkeypatch):
    """Word by word on this recording: at least 6 dB over the effects and the music. That needs no meter; the loudness is ffmpeg's to read
    (where there is none the final job measures it)."""
    from benchmarks.starter_pinion import starter_pinion_sfx as sfx

    meter = shutil.which("ffmpeg") is not None
    if not meter:
        monkeypatch.setattr(sfx, "lufs", lambda path: (-15.0, -2.5))
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["word_margins"]["under_6db_mean"] == [], r["word_margins"]
    assert r["speech_over_effects_db_min"] >= 8
    if meter:
        assert -16.5 <= r["mix_lufs"] <= -13.5 and r["mix_true_peak_dbfs"] <= -1.0


# ---------------------------------------------------------------- the renderer and the shared detail package


def test_renderer_reads_without_blender():
    from benchmarks.starter_pinion import render_starter_pinion_film as R

    assert len(R.sources_sha()) == 64 and len(R.JOINTS) == len(sim.JOINTS) and R.tl is tl
    src = source("render_starter_pinion_film")
    hashed = src[src.index("files = ["):src.index("return hashlib")]
    for name in ("set", "geom", *CAR_MODULES, "sim", "timeline", "say_show", "assets"):
        assert f'"{name}"' in hashed, name
    for name in ("params", "geom", "look", "props", "gpu_guard"):
        assert f'"{name}"' in hashed[hashed.index("../detail"):], f"detail/{name}"
    drawn = "".join(source(n) for n in ("render_starter_pinion_film", "starter_pinion_set", "starter_pinion_geom", *(f"starter_pinion_{n}" for n in CAR_MODULES), "starter_pinion_sim"))
    used = set(re.findall(r"^\s*from benchmarks(?:\.\w+)? import (\w+)", drawn, re.M)) | set(re.findall(r"^\s*from benchmarks\.\w+\.(\w+) import", drawn, re.M))
    assert not [n for n in used if not re.search(rf"\b{n.removeprefix('starter_pinion_')}\b", hashed)], used
    assert not re.search(r"overlay|sfx|assemble", hashed), "what is laid over a frame later is not in it"
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))


def test_a_frame_is_measured_once():
    """After the render only the pose is put back, then its clip and contact checks."""
    src = source("render_starter_pinion_film")
    after = src[src.index("def main("):].split("info, real = render_one(")[1]
    assert not re.search(r"(?<!\w)place\(", after) and after.index("pose_only(ctx, st)") < after.index("clip_check(ctx, st)") < after.index("contact_check(ctx, st)")


def test_look_is_the_quality_tier():
    from benchmarks.realism.params import quality_report
    from benchmarks.starter_pinion.render_starter_pinion_film import DAYLIGHT

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    src = source("render_starter_pinion_film")
    assert 'world="keep"' in src and "R=DAYLIGHT" in src


def test_no_liquid_no_hands_no_letters_and_only_the_signs_shine():
    everything = "".join(p.read_text() for p in PACKAGE.glob("*.py"))
    assert not re.search(r"mantaflow|fluid_type|FLUID|bpy\.ops\.fluid|particle_system", everything), "no simulation of a liquid, no sparks"
    drawn = "".join(source(n) for n in ("render_starter_pinion_film", "starter_pinion_set", "starter_pinion_geom", *(f"starter_pinion_{n}" for n in CAR_MODULES), "starter_pinion_sim"))
    assert not re.search(r"""text_add|["']FONT["']|TextCurve|ImageDraw|ImageFont""", drawn), "nothing in the scene is written"
    assert not re.search(r"glove|finger|person\b", "".join([*G.parts(), *C.parts()]), re.I)
    set_ = source("starter_pinion_set")
    allowed = ast.literal_eval(re.search(r"^ALLOWED_LIGHT = (\(.*\))$", set_, re.M)[1])
    assert set(allowed) == {"Mark: torque", "Mark: current", "Mark: back-drive", "Mark: dimension", "Mark: needle", "Car headlamp", "Car light strip"}, "force, current, back-drive, 0.4 mm, the needles; and the car's own lamps"
    glows = set(re.findall(r'_glow\("([^"]+)"', set_)) | set(re.findall(r'_lamp\("([^"]+)"', set_))
    assert glows == set(allowed), glows
    shine = [line for line in drawn.splitlines() if re.search(r"ShaderNodeEmission|Emission (Color|Strength)\"\]", line)]
    assert len(shine) <= 6, "and no other line makes light"


def test_the_shared_detail_package_is_used_as_it_is():
    """docs/detail-assets.md: its materials, its machine parts, its workshop and its guard, not a line of it changed."""
    set_, geom = source("starter_pinion_set"), source("starter_pinion_geom")
    materials = set(re.findall(r"\bDL\.(\w+)\b", set_)) - {"obj", "steady"}
    assert materials == {"cast_iron", "turned_steel", "plated_steel", "tempered_steel", "aged_brass", "aged_bronze", "sawn_steel", "old_rubber", "braided_hose_material"}, materials
    parts = set(re.findall(r"\bDG\.(\w+)\(", geom))
    assert {"hex_bolt", "coil_spring", "snap_ring", "ball_bearing", "roller_bearing", "hose_clamp", "washer", "socket_cap_screw"} <= parts, parts
    assert "DD.build(" in set_ and "GG.guard_after_reset(sc)" in source("render_starter_pinion_film")
    from benchmarks.detail import geom, props

    assert all(callable(getattr(geom, n)) for n in parts) and callable(props.build)
    known = {n.name for n in ast.parse((ROOT / "benchmarks/detail/look.py").read_text()).body if isinstance(n, ast.FunctionDef)}
    assert materials <= known, materials - known


def test_every_metal_is_steadied_after_the_wear(monkeypatch):
    """docs/detail-assets.md, look.steady: after realism.upgrade(), every material once, and the guard last of all. build() itself, on stand-ins."""
    from benchmarks.starter_pinion import render_starter_pinion_film as R

    calls = []
    materials = [NS(name=n) for n in ("Steel", "Alloy", "Paint")]
    bpy = mock.MagicMock()
    bpy.data.materials = materials
    bpy.ops.wm.read_factory_settings.side_effect = lambda **k: calls.append("reset")
    objs = {n: n for n in (*G.parts(), *C.parts())}
    TS = mock.MagicMock()
    TS.build_parts.return_value = objs
    TS.bench_materials.return_value = TS.car_materials.return_value = {}
    TS.emitters.return_value = []
    monkeypatch.setattr(R, "bpy", bpy)
    monkeypatch.setattr(R, "TS", TS, raising=False)
    monkeypatch.setattr(R, "WS", mock.MagicMock(render_setup=lambda sc, n: calls.append("setup")), raising=False)
    monkeypatch.setattr(R, "RL", mock.MagicMock(upgrade=lambda *a, **k: calls.append("upgrade")), raising=False)
    monkeypatch.setattr(R, "DL", NS(steady=lambda mt: calls.append(mt.name) or int(mt.name == "Alloy")), raising=False)
    monkeypatch.setattr(R.GG, "guard_after_reset", lambda sc, *a, **k: calls.append("guard") or ["card"])
    ctx = R.build(samples=8)
    assert calls == ["reset", "setup", "upgrade", "Steel", "Alloy", "Paint", "guard"]
    assert ctx["steadied"] == ["Alloy"] and ctx["cards"] == ["card"], "the record names those it took hold of"


# ---------------------------------------------------------------- the graphics card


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


def test_the_renderer_keeps_the_cards_rule():
    """EP.74: build() starts from Blender's factory settings, which forget the card, and the film was traced on the CPU."""
    src = source("render_starter_pinion_film")
    assert GG.check_renderer_gpu_order(src) == []
    build = src[src.index("def build("):src.index("def film_light(")]
    order = ["read_factory_settings", "WS.render_setup(", "RL.upgrade(", "DL.steady(mt)", 'ctx["cards"] = GG.guard_after_reset(sc)']
    assert [build.index(k) for k in order] == sorted(build.index(k) for k in order)
    assert build.rstrip().endswith("return ctx") and build.rstrip().splitlines()[-2].strip() == order[-1], "the last thing it does"
    main = src[src.index("def main("):]
    assert main.index("ctx = build(") < main.index('ctx["cards"] = GG.force_gpu(ctx["sc"])') < main.index("GG.require_gpu(") < main.index("for f in frames:")


@pytest.mark.parametrize("lost,why", [('    ctx["cards"] = GG.guard_after_reset(sc)\n', "nothing takes the card again"), ('    ctx["cards"] = GG.force_gpu(ctx["sc"])', "main() does not take the card again"), ('"--require-gpu"', "there is no --require-gpu")])
def test_a_renderer_that_would_lose_the_card_is_found(lost, why):
    src = source("render_starter_pinion_film")
    assert lost in src
    broken = src.replace(lost, '"--card"' if lost.startswith('"') else "    pass\n" if lost.endswith("\n") else "    pass", 1)
    assert any(why in p for p in GG.check_renderer_gpu_order(broken))


@pytest.mark.parametrize("kinds,want", [(("CPU", "CUDA", "OPTIX"), "OPTIX"), (("CPU", "CUDA"), "CUDA")])
def test_a_graphics_card_is_taken_and_taken_again(kinds, want):
    cards, prefs, sc = machine(*kinds)
    assert GG.force_gpu(sc, prefs) == [f"{want} device"] and sc.cycles.device == "GPU"
    cards.compute_device_type, sc.cycles.device = "NONE", "CPU"  # (what a reset does)
    for d in cards:
        d.use = False
    assert GG.guard_after_reset(sc, prefs) == [f"{want} device"]
    assert sc.cycles.device == "GPU" and cards.compute_device_type == want and [d.type for d in cards if d.use] == [want]
    assert GG.require_gpu([f"{want} device"]) == [f"{want} device"]


def test_without_a_card_the_cpu_keeps_the_work():
    cards, prefs, sc = machine("CPU")
    assert GG.force_gpu(sc, prefs) == [] == GG.guard_after_reset(sc, prefs) and sc.cycles.device == "CPU" and cards.compute_device_type == "NONE"
    for none in ([], None):
        with pytest.raises(SystemExit, match="no graphics card found"):
            GG.require_gpu(none)
    flag = subprocess.run([sys.executable, "-c", "from benchmarks.detail import gpu_guard as GG; GG.require_gpu([])"], cwd=ROOT, capture_output=True, text=True)
    assert flag.returncode == 1 and "no graphics card found" in flag.stderr


class Reached(Exception):
    """main() came to the first frame."""


@pytest.mark.parametrize("light", [False, True])
@pytest.mark.parametrize("cards", [[], ["RTX device"]])
@pytest.mark.parametrize("asked", [False, True])
def test_a_rented_card_that_is_not_there_ends_the_run(asked, cards, light, monkeypatch, tmp_path):
    """--require-gpu: no card, no frame, and an exit code that a script sees. Without the option nothing changes: the CPU keeps the work."""
    from benchmarks.starter_pinion import render_starter_pinion_film as R

    def force(sc, preferences=None):
        sc.cycles.device = "GPU" if cards else "CPU"
        return list(cards)

    def first_frame(*args):
        raise Reached

    sc = NS(cycles=NS(device="CPU", samples=0), render=NS())
    monkeypatch.setattr(R, "build", lambda *a, **k: dict(sc=sc, cards=[], steadied=[], emitters=[], realism=NS(R=None)))
    monkeypatch.setattr(R.GG, "force_gpu", force)
    monkeypatch.setattr(R, "render_one", first_frame)
    monkeypatch.setattr("sys.argv", ["blender", "-b", "--", "--out", str(tmp_path / "out"), *["--require-gpu"] * asked, *["--film-light"] * light])
    with pytest.raises(SystemExit if asked and not cards else Reached) as end:
        R.main()
    if end.type is SystemExit:
        assert isinstance(end.value.code, str) and "no graphics card found" in end.value.code, "a text: Python prints it and ends with 1"
    assert not list((tmp_path / "out").iterdir()), "no frame, no record"


def test_every_record_names_its_device():
    from benchmarks.starter_pinion import assemble_starter_pinion_film as film

    _, prefs, sc = machine("CPU", "OPTIX")
    ctx = dict(sc=sc, cards=GG.force_gpu(sc, prefs))
    assert GG.device_record(ctx)["device"] == "GPU" and GG.device_record(ctx)["cards"] == ["OPTIX device"]
    src = source("render_starter_pinion_film")
    assert "**GG.device_record(ctx)" in src[src.index("def render_one("):src.index("def still_camera_picture(")]

    def frames(*rows):
        return [dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(rows)]

    assert film.devices(frames(("GPU", ["x"]), ("GPU", ["x"])), "GPU")["status"] == "PASS" and film.devices(frames(("CPU", []), ("CPU", [])), "CPU")["status"] == "PASS"
    for bad, planned in (([("CPU", ["x"])], None), ([("GPU", ["x"]), ("CPU", [])], None), ([(None, [])], None), ([("GPU", [])], None), ([("CPU", []), ("CPU", [])], "GPU"), ([("GPU", ["x"])], "CPU"), ([], "GPU")):
        assert film.devices(frames(*bad), planned)["status"] == "FAIL", bad


# ---------------------------------------------------------------- files, reviews


def test_assets_are_pinned_listed_and_used():
    plan, used = PLAN.read_text(), "".join(source(n) for n in ("starter_pinion_set", *(f"starter_pinion_{n}" for n in CAR_MODULES))) + (ROOT / "benchmarks/turbocharger/turbo_set.py").read_text()
    assert "CC0" in assets.LICENSE and "CC0" in plan and assets.AGENT == "asset-fetch/1.0", "a request says nothing about whose it is"
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and assets.url(name).startswith("https://dl.polyhaven.org/")
        assert sha in plan and Path(name).name in plan, name
        if name.endswith(".jpg"):
            scan = re.fullmatch(r"(.+?)_(?:diff|nor_gl|rough|arm|disp)_\dk", Path(name).stem)[1]
            assert f'"{scan}"' in used, f"{name} is fetched but never used"


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.starter_pinion import assemble_starter_pinion_film as film
    from benchmarks.starter_pinion import starter_pinion_overlay as ov

    assert film.text_on_screen()["status"] == "PASS"
    im = Image.new("RGB", (270, 480), (90, 86, 80))
    for s in tl.segments():
        assert ov.frame(im, [], shot(s["label"])[-2], {}, im).size == im.size
    for text in CARDS:
        x0, y0, x1, y1 = ov.card_box(text)
        assert 60 <= x0 < x1 <= 1020 and y1 < 480, f"{text} runs out of its place"


def test_the_silent_review_writes_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.starter_pinion import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    review.picture(Image.new("RGB", review.SIZE, (80, 80, 80)), tl.frame_state(0), {})


def test_the_silent_review_reads_the_rendered_records():
    """The assembled frames carry the renderer's record (the shot's own numbers and a say-show row under "show"), not a timeline
    state: visible_action has to read those too (the first silent review's assembly stopped there on the keys the record does not carry)."""
    from benchmarks.starter_pinion import assemble_starter_pinion_film as film

    keys = ("t", "cam", "set", "segment", "u", "card", "events", "props", *tl.ACTS)
    frames = [dict(frame=f, segment=st["segment"], parts=[dict({k: st[k] for k in keys}, show={"said": []}, shows=(), points={})])
              for f, st in enumerate(every_frame())]
    assert film.visible_action(frames, tl.segments())["status"] == "PASS"


def test_the_still_check_asks_for_this_cut():
    request = json.loads((EXPERIMENTS / "still-check-request.json").read_text())
    if request["renderer"].endswith("render_starter_pinion_film.py"):
        assert {f for f, _ in tl.still_frames()} <= set(request["frames"]) <= set(range(tl.frame_count()))
        assert {label for _, label in tl.still_frames()} == {s["label"] for s in tl.SHOTS}, "one look at every shot"
        assert request["prepare"] == ["benchmarks.starter_pinion.starter_pinion_assets"] and request["fx"] is True and request["trees"] is False and not request.get("stills_only", False)
        assert (request["samples"], request["board_shards"]) == (8, 4) and request["clip_every"] <= 24 and request["scan_shards"] >= 3 and request["scan_budget"] >= 360


def test_the_review_stills_are_this_cuts():
    """Frames of this cut, in order, under the run's ceiling, the first and the last among them; a shot that is looked at for more than its
    border frames is looked at at its own moment too (still_frames)."""
    from benchmarks.starter_pinion import review_request as rr

    path = ROOT / rr.STILLS_PATH
    if path.exists():
        request = json.loads(path.read_text())
        asked = request["stills"]
        assert set(request) == {"stills", "res_scale", "samples"} and asked == sorted(set(asked)) and len(asked) <= 480 and {0, tl.frame_count() - 1} <= set(asked) <= set(range(tl.frame_count()))
        seen = Counter(tl.frame_state(f)["segment"] for f in asked)
        assert {f for f, label in tl.still_frames() if seen[label] > 2} <= set(asked)


def test_review_request_plans_whole_shots():
    from benchmarks.starter_pinion import review_request as rr

    assert set(rr.shots()) == {s["label"] for s in tl.segments()} and set(rr.boundary()) <= set(range(tl.frame_count()))
    path = ROOT / rr.STILLS_PATH
    request = json.loads(path.read_text()) if path.exists() else dict(stills=[f for f, _ in tl.still_frames()], res_scale=0.5, samples=32)
    assert set(rr.stills(request)) <= set(range(tl.frame_count())) and request["samples"] == 32 and request["res_scale"] == 0.5
    jobs = rr.plan(rr.STILLS_PATH, request)
    assert jobs["film"] is False and jobs["samples"] == 32 and jobs["res_scale"] == 0.5
    with pytest.raises(ValueError):
        rr.plan(FILM, {})


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.starter_pinion.delivery import REQUEST_PATH, VERDICT_PATH, delivery_request

    assert (VERDICT_PATH, REQUEST_PATH) == (VERDICT, FILM)
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep83-starter-pinion", head_sha="a" * 40, path=".github/workflows/ep83-starter-pinion-film.yml", id=42)
    verdict = dict(verdict="approve", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, REQUEST_PATH, run, [dict(name="ep83-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
    assert delivery_request(request, *args)["film"] is True
    for bad in (dict(film=False), dict(samples=32), dict(res_scale=0.5), dict(approved_review_run=7)):
        with pytest.raises(ValueError):
            delivery_request({**request, **bad}, *args)
    for k, v in (("verdict", "reject"), ("review_run", 41)):
        with pytest.raises(ValueError):
            delivery_request(request, *args[:5], {**verdict, k: v}, VERDICT_PATH)
    with pytest.raises(ValueError):
        delivery_request(request, *args[:2], dict(run, head_branch="ep79-synchronizer"), *args[3:])
    monkeypatch.setattr(tl, "estimated", lambda: True)
    with pytest.raises(ValueError, match="recorded narration"):
        delivery_request(request, *args)


# ---------------------------------------------------------------- the workflow: a push can never render the whole film on GitHub's machines (three locks)


def jobs():
    """{job: its text} of the workflow, as written."""
    text = WORKFLOW.read_text()
    body = text[text.index("\njobs:\n") + 7:]
    names = [(m.start(), m[1]) for m in re.finditer(r"^  ([\w-]+):\n", body, re.M)]
    return {name: body[a:b] for (a, name), b in zip(names, [*(p for p, _ in names[1:]), len(body)])}


def heredoc(job, opening):
    """The Python a step runs, from the line that opens it."""
    part = jobs()[job]
    lines = part[part.index(opening):].splitlines()[1:]
    return textwrap.dedent("\n".join(lines[:next(i for i, line in enumerate(lines) if line.strip() == "PY")]))


def test_lock_1_a_push_has_no_way_to_the_film():
    text = WORKFLOW.read_text()
    assert text.startswith("name: EP83 starter pinion (silent review or approved film)\n")
    on = text[text.index("\non:\n"):text.index("\npermissions:" if "\npermissions:" in text[:text.index("\njobs:")] else "\nenv:")]
    assert "branches: [ep83-starter-pinion]" in on
    paths = re.findall(r"^      - '?([\w./-]+)'?\s*(?:#.*)?$", on[on.index("paths:"):on.index("workflow_dispatch:")], re.M)
    assert sorted(paths) == [f"examples/experiments/starter-pinion-{n}.json" for n in ("review-reel", "review-stills", "silent-review")], "nothing about the film or its verdict"
    asked = on[on.index("workflow_dispatch:"):]
    assert re.search(r"film_request:\n(?:\s+.*\n)*?\s+type: boolean\n", asked) and re.search(r"^\s+default: false$", asked, re.M) and "default: true" not in asked


def test_lock_2_the_film_needs_a_word_that_is_not_there():
    text, all_ = WORKFLOW.read_text(), jobs()
    assert re.search(r"^  EP83_CI_CPU_FILM: 'deny'$", text[:text.index("\njobs:")], re.M)
    assert len(re.findall(r"^\s*EP83_CI_CPU_FILM:", text, re.M)) == 1, "set once"
    assert "cpu_film: ${{ env.EP83_CI_CPU_FILM }}" in all_["plan"], "(a job's if has no env)"
    for name in ("film-frames", "final"):
        condition = re.search(r"^    if: (.+)$", all_[name], re.M)[1]
        for k in ("github.event_name == 'workflow_dispatch'", "inputs.film_request == true", "needs.plan.outputs.cpu_film == 'allow'", "needs.plan.outputs.film == 'true'", "needs.plan.outputs.review == 'false'"):
            assert k in condition, f"{name} runs without {k}"
        assert "||" not in condition
    draws = {name for name, part in all_.items() if re.search(r"-P benchmarks/", part)}
    assert draws == {"frames", "film-frames"}, "the two jobs that start Blender"
    assert re.search(r"^    if: needs\.plan\.outputs\.film == 'false'$", all_["frames"], re.M)


def test_lock_3_is_the_first_thing_the_films_jobs_do():
    for name in ("film-frames", "final"):
        part = jobs()[name]
        steps = part[part.index("    steps:\n") + 11:]
        assert steps.lstrip().startswith('- name: "Gate: the film stays closed unless everything says so"'), name
        first = steps[:steps.index("\n      - uses:")]
        assert "continue-on-error" not in first and "if:" not in re.sub(r"^\s+if .*$", "", first, flags=re.M).split("run:")[0]
    assert heredoc("film-frames", "python3 - <<'PY'") == heredoc("final", "python3 - <<'PY'")


GH = """#!{python}
import json, sys
answers = json.load(open({answers!r}))
path = sys.argv[-1]
if path not in answers:
    sys.exit("gh: Not Found (HTTP 404) " + path)
print(json.dumps(answers[path]))
"""


def fake_gh(folder, answers):
    (folder / "bin").mkdir(exist_ok=True)
    (folder / "answers.json").write_text(json.dumps(answers))
    gh = folder / "bin/gh"
    gh.write_text(GH.format(python=sys.executable, answers=str(folder / "answers.json")))
    gh.chmod(0o755)
    return str(folder / "bin") + os.pathsep + os.environ["PATH"]


def world(request=None, verdict=None, changed=(FILM,), decided=(VERDICT,), parents=1):
    """What GitHub's API says of the two last commits and their files."""
    put = lambda d: {"content": base64.b64encode(json.dumps(d).encode()).decode()}  # noqa: E731
    out = {"repos/o/r/commits/head": {"parents": [{"sha": f"p{i}"} for i in range(parents)], "files": [{"filename": f} for f in changed]}, "repos/o/r/commits/p0": {"files": [{"filename": f} for f in decided]}}
    if request is not None:
        out[f"repos/o/r/contents/{FILM}?ref=head"] = put(request)
    if verdict is not None:
        out[f"repos/o/r/contents/{VERDICT}?ref=head"] = put(verdict)
    return out


OPEN = dict(EVENT="workflow_dispatch", FILM_REQUEST="true", EP83_CI_CPU_FILM="allow")
ASKED, SAID = dict(film=True, res_scale=1.0), dict(verdict="approve")


@pytest.mark.parametrize("env,answers,why", [
    ({"EVENT": "push"}, world(ASKED, SAID), "only a run by hand"), ({"FILM_REQUEST": "false"}, world(ASKED, SAID), "not ticked"), ({"FILM_REQUEST": ""}, world(ASKED, SAID), "not ticked"),
    ({"EP83_CI_CPU_FILM": "deny"}, world(ASKED, SAID), "not 'allow'"), ({"EP83_CI_CPU_FILM": None}, world(ASKED, SAID), "not 'allow'"),
    ({}, world(None, SAID), "Error"), ({}, world(ASKED, None), "Error"), ({}, {}, "Error"),
    ({}, world(dict(film=False, res_scale=1.0), SAID), "full size"), ({}, world(dict(film=True, res_scale=0.5), SAID), "full size"), ({}, world(dict(film=True), SAID), "full size"), ({}, world(dict(film="true", res_scale=1.0), SAID), "full size"),
    ({}, world(ASKED, dict(verdict="reject")), "not 'approve'"), ({}, world(ASKED, {}), "not 'approve'"),
    ({}, world(ASKED, SAID, changed=(FILM, "benchmarks/x.py")), "alone"), ({}, world(ASKED, SAID, changed=(VERDICT,)), "alone"), ({}, world(ASKED, SAID, decided=(VERDICT, "a")), "alone"), ({}, world(ASKED, SAID, parents=2), "Error"),
    ({}, world(ASKED, SAID), None),
])
def test_lock_3_stays_shut_unless_everything_says_so(env, answers, why, tmp_path):
    """The step's own code, run as the job runs it, against a stand-in for GitHub's API."""
    said = {**OPEN, **env}
    e = {k: v for k, v in {**os.environ, **said, "GITHUB_REPOSITORY": "o/r", "GITHUB_SHA": "head", "PATH": fake_gh(tmp_path, answers)}.items() if v is not None}
    r = subprocess.run([sys.executable, "-"], input=heredoc("film-frames", "python3 - <<'PY'"), env=e, cwd=tmp_path, capture_output=True, text=True)
    if why is None:
        assert r.returncode == 0 and "FILM GATE OPEN" in r.stdout
    else:
        assert r.returncode == 1 and "FILM GATE CLOSED" in r.stdout and why in r.stdout, r.stdout + r.stderr


def pushed(tmp_path, monkeypatch, name, request, **env):
    """The plan job's own code on a small repository whose last commit adds a request; the outputs it writes, or how it stopped."""
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=tmp_path, check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731
    git("init", "-q")
    (tmp_path / "examples/experiments").mkdir(parents=True)
    (tmp_path / "examples/experiments/still-check-request.json").write_text((EXPERIMENTS / "still-check-request.json").read_text() if json.loads((EXPERIMENTS / "still-check-request.json").read_text())["renderer"].endswith("render_starter_pinion_film.py")
                                                                            else json.dumps(dict(renderer="benchmarks/starter_pinion/render_starter_pinion_film.py", frames=[f for f, _ in tl.still_frames()])))
    (tmp_path / "benchmarks").symlink_to(ROOT / "benchmarks")
    git("add", "examples")
    git("commit", "-qm", "code")
    before = git("rev-parse", "HEAD")
    (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / name).write_text(json.dumps(request))
    git("add", name)
    git("commit", "-qm", "request")
    run = dict(conclusion="success", path=".github/workflows/still-check.yml", head_branch="ep83-starter-pinion", head_sha=before)
    gh = fake_gh(tmp_path, {"repos/o/r/actions/runs/7": run, "repos/o/r/actions/runs/7/artifacts?name=still-check": dict(artifacts=[dict(name="still-check", expired=False)])})
    e = {**os.environ, "EVENT": "push", "FILM_REQUEST": "", "BEFORE": before, "GITHUB_REPOSITORY": "o/r", "GITHUB_SHA": git("rev-parse", "HEAD"), "PATH": gh, **env}
    r = subprocess.run([sys.executable, "-"], input=heredoc("plan", "python3 - <<'PY'"), env=e, cwd=tmp_path, capture_output=True, text=True)
    return r, dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line)


def test_a_pushed_film_request_stops_the_plan(tmp_path, monkeypatch):
    r, _ = pushed(tmp_path, monkeypatch, FILM, ASKED)
    assert r.returncode != 0 and "a push never starts the film" in r.stderr


def test_a_run_by_hand_without_the_tick_does_nothing(tmp_path, monkeypatch):
    r, _ = pushed(tmp_path, monkeypatch, FILM, ASKED, EVENT="workflow_dispatch", FILM_REQUEST="false")
    assert r.returncode != 0 and "film_request was not ticked" in r.stderr


def test_the_half_size_silent_review_stays_open(tmp_path, monkeypatch):
    """The next stage's own way: a pushed review request after a passed still check renders at half size, and only that."""
    from benchmarks.starter_pinion import review_request as rr

    path = "examples/experiments/starter-pinion-silent-review.json"
    r, out = pushed(tmp_path, monkeypatch, path, dict(still_run=7, res_scale=0.5))
    assert r.returncode == 0, r.stderr
    assert (out["review"], out["film"], out["res_scale"], out["samples"]) == ("true", "false", "0.5", "32")
    assert sum(1 for _ in json.loads(out["matrix"])["include"]) == int(out["shards"]) if out.get("shards", "").isdigit() else out["matrix"]
    assert rr.REEL_PATH != path


def test_the_review_stills_run_at_half_size(tmp_path, monkeypatch):
    from benchmarks.starter_pinion import review_request as rr

    r, out = pushed(tmp_path, monkeypatch, rr.STILLS_PATH, dict(stills=[f for f, _ in tl.still_frames()], res_scale=0.5, samples=32))
    assert r.returncode == 0, r.stderr
    assert (out["stills"], out["film"], out["review"], out["res_scale"]) == ("true", "false", "false", "0.5")


def test_no_film_without_a_verdict():
    """A request for the film can only stand behind an approval, in this repository too."""
    assert not (ROOT / FILM).exists() or (ROOT / VERDICT).exists() and json.loads((ROOT / VERDICT).read_text())["verdict"] == "approve"


def test_workflow_and_docs():
    w = WORKFLOW.read_text()
    assert "render_starter_pinion_film.py" in w and "benchmarks/starter_pinion/assemble_starter_pinion_film.py" in w
    assert {"ep83-review-stills", "ep83-silent-review", "ep83-review-reel", "ep83-film-final"} <= set(re.findall(r"name: (ep83-[\w-]+)", w))
    assert not re.search(r"synchroni|ep7[0-9]|ep8[0-2]", w, re.I), "nothing of the film it was made from"
    for name in ("still-check", "andrew-narration"):
        assert "ep83-starter-pinion" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = PLAN.read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and all(f"## {h}" in plan for h in ("Decisions", "Assets", "Sound", "Review log"))
    assert all(f"| {s['label']}" in plan or s["label"] in plan for s in tl.SHOTS), "every shot has its row"
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()


def test_the_thumbnail_says_its_two_words(tmp_path):
    from PIL import Image, ImageChops

    from benchmarks.starter_pinion import thumb_text

    assert '"30,000 RPM"' in source("thumb_text") and '"HOW?"' in source("thumb_text")
    Image.new("RGB", (270, 480), (90, 86, 80)).save(tmp_path / "frame.png")
    photo, words = (Image.open(p) for p in thumb_text.compose(tmp_path / "frame.png", tmp_path / "out"))
    assert photo.size == words.size == (1080, 1920)
    x0, y0, x1, y1 = ImageChops.difference(photo, words).getbbox()
    assert 40 <= x0 and x1 <= 1040 and 100 <= y0 and y1 < 560, "over the car, inside the picture"


# ---------------------------------------------------------------- the second review of the stills (2027-01-01): the open panel lines end on a neighbour


def test_the_open_panel_lines_end_on_a_neighbour():
    """Every end of the doors', the wing's and the door gap's open shut lines stops within 12 mm of the lamp, a wheel arch, a window or
    another line. (Three ends hung 30 mm out in the paint: 5.2, 4.6 and 2.5 px short at f0.)"""
    lamp, _ = B.caster("lamp").at(B.outline("lamp"))
    lamp = np.asarray(lamp, float)[:, 1:3]  # (the side's picture: y, z)
    windows = [np.asarray(B.outline(n), float) for n in ("field", *B.PANES)]
    lines = {"doors": np.asarray(B.DOORS, float), "wing": np.asarray(B.WING, float), "gap": np.asarray(B.BETWEEN, float)}
    reach = 0.012

    def to_loop(p, loop):
        a, b = loop, np.roll(loop, -1, 0)
        d = b - a
        t = np.clip(((p - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-18), 0.0, 1.0)
        return float(np.hypot(*(p - (a + t[:, None] * d)).T).min())

    def to_line(p, path):
        a, b = path[:-1], path[1:]
        d = b - a
        t = np.clip(((p - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-18), 0.0, 1.0)
        return float(np.hypot(*(p - (a + t[:, None] * d)).T).min())

    far = []
    for name, path in lines.items():
        for end in (path[0], path[-1]):
            near = [to_loop(end, w) for w in windows] + [to_loop(end, lamp)]
            near += [abs(float(np.hypot(end[0] - a, end[1] - B.WHEEL_R)) - B.ARCH) for a in B.AXLES]
            near += [to_line(end, q) for other, q in lines.items() if other != name]
            if min(near) > reach:
                far.append((name, tuple(np.round(end, 3).tolist()), round(min(near) * 1000, 1)))
    assert not far, f"open panel lines ending in the paint (mm): {far}"


# ---------------------------------------------------------------- the third review of the film (2027-01-01): the clutch's cut face does not jump in a frame


def test_the_clutch_cut_face_does_not_jump_in_a_frame():
    """Across J3-clutch the steel left at the sawn faces changes by less than 1 mm a frame. (At f1190->f1191 the lower face
    fell from 12.7 to 3.8 mm in one frame: its bright section vanished and 0.66 % of the picture dropped from luma 170 to 46.)"""
    faces = (G.OPEN[1], 360.0 + G.OPEN[0])
    last, steps = None, []
    for r in shot("J3-clutch"):
        ph = r["shell"] % (360.0 / G.N_ROLL)
        thick = [float(G.SHELL_R - G.bore_r(a, ph)) for a in faces]
        if last is not None:
            steps.append(max(abs(x - y) for x, y in zip(thick, last)))
        last = thick
    assert steps and max(steps) < 1.0, f"the clutch's cut face jumps {max(steps):.1f} mm in one frame"
