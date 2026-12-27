"""EP.76: the script's gates and numbers, the turbo's parts and seats, captions, the graphics card, the package's files. No Blender."""

import functools
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import hook_gate, part_contact  # noqa: E402
from benchmarks.turbocharger import turbo_assets as assets  # noqa: E402
from benchmarks.turbocharger import turbo_geom as G  # noqa: E402
from benchmarks.turbocharger import turbo_say_show as say  # noqa: E402
from benchmarks.turbocharger import turbo_sim as sim  # noqa: E402
from benchmarks.turbocharger import turbo_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/turbocharger"
FACTS = ROOT / "examples/episodes/ep76-facts/README.md"
PLAN = ROOT / "docs/episodes/ep76-plan.md"
REQUESTS = ("turbocharger-silent-review", "turbocharger-film-request", "turbocharger-review-reel", "turbocharger-review-stills")
GATES = ["pace", "opening_hook", "first_second", "part_closeup", "caption_clear", "scene_alignment", "visible_action", "loop_seam"]


def state(label, share=0.6):
    s = next(q for q in tl.segments() if q["label"] == label)
    return tl.frame_state(math.ceil((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS - 1e-9))


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


# ---------------------------------------------------------------- the script


def test_script():
    lines = say.LINES
    n = sum(len(line.split()) for line in lines)
    assert len(lines) == 7 and n == 247 and 60 <= tl.total_seconds() <= 90
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    assert hook_gate.length_rule(tl.total_seconds(), extended=True) == []
    assert "turbo" not in " ".join(lines[:6]).lower(), "the name comes last"
    assert gate("pace")["payoff_at"] >= 0.70 and gate("pace")["cuts_per_min"] >= 18
    for name in ("turbine", "compressor", "journal bearing", "wastegate", "intercooler", "turbocharger"):
        assert f"That's the {name}." in " ".join(lines), name


def test_the_name_gate_would_catch_an_early_name():
    lines = list(say.LINES)
    lines[1] = "This turbocharger packs in more air. " + lines[1]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]
    lines = [line.replace("That's the wastegate.", "") for line in say.LINES]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]


def test_the_numbers_are_the_sources():
    text, facts = " ".join(say.LINES), FACTS.read_text()
    said = set(re.findall(r"\d(?:[\d,]*\d)?", text))
    assert said == {"200,000", "25", "8,000", "1,050", "1962", "15", "180", "70", "80"}, "a new number needs a source"
    assert 200_000 / 8_000 == sim.RATIO == 25
    for quote in ("200,000 to 300,000 RPM", "8,000 or 9,000 RPM", "1050 °C", "14.5 psi", "6 psi", "180 degrees", "70 to 80-percent", "7 microns", "April 1962"):
        assert quote in facts, quote
    assert "up to 1,050 degrees" in text and "it can gain 180" in text, "the sources say 'at most' and 'could'"


def test_every_sentence_has_a_source():
    facts = FACTS.read_text()
    tags = set(re.findall(r"^\* \[(\w)\]", facts, re.M))
    table = re.findall(r"^\| (\d)([a-z]) · ([^|]+)\| ([^|]+)\|", facts, re.M)
    spoken = [(i, k.strip()) for i, line in enumerate(say.LINES, 1) for k in re.findall(r"[^.!?]+[.!?]+", line)]
    assert [(int(i), text.strip()) for i, _, text, _ in table] == spoken, "each sentence word for word"
    for i, k, _, basis in table:
        assert set(re.findall(r"\b([A-Z])\b", basis)) & tags, f"{i}{k} names no source"
    assert Counter(int(i) for i, *_ in table)[4] == 7 and "pages 1 to 19 read" in facts


# ---------------------------------------------------------------- the cut


@pytest.mark.parametrize("name", GATES)
def test_timeline_gate(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_the_cut_runs_on_the_recording():
    assert not tl.estimated() and tl.frame_count() == round(tl.total_seconds() * tl.FPS)


def test_cards():
    cards = tl.cards()
    assert [c["text"] for c in cards] == ["200,000 RPM", "1,050°C", "WASTEGATE", "1962", "INTERCOOLER", "TURBOCHARGER"]
    assert cards[0]["t0"] == 0.0 and cards[0]["t1"] >= 1.0 and tl.frame_state(0)["card"] == "200,000 RPM"
    assert cards[-1]["t0"] >= 0.70 * tl.total_seconds()
    shot = next(s for s in tl.segments() if s["label"] == "E8-1962")
    assert (cards[3]["t0"], cards[3]["t1"]) == (shot["t0"], shot["t1"]) and "E8-six" not in {s["label"] for s in tl.segments()}, "one shot for 1962, its card up all through"


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert {label for _, label in frames} == {s["label"] for s in tl.segments()}
    assert frames[0][0] == 0 and frames[-1][0] == tl.frame_count() - 1
    assert all(tl.frame_state(f)["segment"] == label for f, label in frames)


def test_the_still_check_asks_for_this_cut():
    request = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    if request["renderer"].endswith("render_turbo_film.py"):
        assert set(request["frames"]) == {f for f, _ in tl.still_frames()} | {0, 1}
        assert request["prepare"] == ["benchmarks.turbocharger.turbo_assets"] and request["fx"] is True
        assert not request.get("stills_only", False)


def test_the_review_stills_are_this_cuts():
    from benchmarks.turbocharger import review_request as rr

    path = ROOT / rr.STILLS_PATH
    if path.exists():
        request = json.loads(path.read_text())
        frames = rr.stills(request)
        assert set(frames) <= set(range(tl.frame_count())) and request["samples"] == 32 and request["res_scale"] == 0.5
        shown = {tl.frame_state(f)["segment"] for f in frames}
        assert {"A1-hook", "D2-hot", "D3-oil", "D6-bearing", "E4-flap", "F5-fins", "G5-reveal", "G6-loop"} <= shown


def test_say_show_prediction():
    from benchmarks.say_show import say_show

    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in say.rows()]
    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= 7, "events that never happen are caught"


def test_the_loop_meets_itself():
    n = tl.frame_count()
    turns = n * tl.wheel_step() / 360
    assert abs(turns - round(turns)) < 1e-9, "whole turns over the film"
    first, last = tl.frame_state(0), tl.frame_state(n - 1)
    assert np.allclose(first["cam"]["loc"], last["cam"]["loc"], atol=1e-4) and abs(first["cam"]["lens"] / last["cam"]["lens"] - 1) < 1e-3
    step = (first["spin"] - last["spin"]) % 360
    assert abs(step - tl.wheel_step()) < 1e-6, "frame 0 is the next step of the last frame"
    a, b = sim.arrows(first), sim.arrows(last)
    assert len(a) and abs(len(a) - len(b)) <= 3


def test_the_crank_turns_at_a_25th_of_the_wheel():
    s = next(q for q in tl.segments() if q["label"] == "A2-engine")
    f = math.ceil(s["t0"] * tl.FPS) + 3
    a, b = tl.frame_state(f), tl.frame_state(f + 1)
    assert abs((b["crank"] - a["crank"]) * sim.RATIO - (b["spin"] - a["spin"]) % 360) < 1e-6


def test_events_happen_on_their_words():
    for line, word, label, key in ((5, "opens", "E4-flap", "flap"), (5, "sprayed", "E9-spray", "mist"), (4, "bake", "D7-coke", "baked")):
        t = tl.word_at(line, word)
        end = next(s["t1"] for s in tl.segments() if s["label"] == label)
        before, after = tl.frame_state(int((t - 0.3) * tl.FPS)), tl.frame_state(math.ceil(end * tl.FPS - 1e-9) - 1)
        assert after["segment"] == label and after[key] > 0.8 * (G.OPEN_DEG if key == "flap" else 1.0), label
        assert before["segment"] != label or before[key] < 0.05, label


# ---------------------------------------------------------------- what review 1 asked for: each gate measures the new picture, and the old one fails it


def shot_rows(label):
    s = next(q for q in tl.segments() if q["label"] == label)
    return [tl.frame_state(f) for f in tl._frames(s)]


ROWS = ("A1-hook", "C5-packs", "D4-outer", "D5-inner", "D8-coolant", "E1-boost", "E2-knock", "E3-pressure", "E4-flap", "E5-skips", "E6-stops", "E7-gate", "E8-1962", "F4-thin", "F6-good", "G6-loop")


@functools.lru_cache(maxsize=None)
def real_rows():
    return {label: shot_rows(label) for label in ROWS}


def shows(label, change=None):
    """Whether visible_action accepts this shot when its frames are drawn differently (change: row, share of the shot -> new values)."""
    rows = dict(real_rows())
    if change:
        a = rows[label]
        new = [{**r, **change(r, i / (len(a) - 1))} for i, r in enumerate(a)]
        rows[label] = [{**r, "events": {**r["events"], **tl.events(r)}} for r in new]
    return not any(p.startswith(label) for p in tl.visible_action([r for a in rows.values() for r in a])["problems"])


def without(r, path):
    return tuple(f for f in r["flows"] if f[0] != path)


FULL = dict(flows=tl.EXHAUST[:1])
FAKES = {
    "all of the exhaust round the wheel": ("E5-skips", lambda r, u: dict(flows=(tl.AROUND,))),
    "none of it round the wheel": ("E5-skips", lambda r, u: dict(flows=tl.EXHAUST)),
    "the wheel's stream not thinner": ("E5-skips", lambda r, u: dict(flows=(tl.AROUND, *tl.EXHAUST))),
    "E7 all round": ("E7-gate", lambda r, u: dict(flows=(tl.AROUND,))),
    "E8 all round": ("E8-1962", lambda r, u: dict(flows=(tl.AROUND,))),
    "only a brighter ember": ("E2-knock", lambda r, u: dict(hurt=0.0, melt=0.0, shock=-1.0, jolt=0.0)),
    "a knock without damage": ("E2-knock", lambda r, u: dict(hurt=0.0, melt=0.0)),
    "damage without a blow": ("E2-knock", lambda r, u: dict(shock=-1.0, jolt=0.0)),
    "a front that hangs in the air": ("E2-knock", lambda r, u: dict(shock=0.5 if r["knock"] > 0.5 else -1.0)),
    "56 still frames": ("E3-pressure", lambda r, u: dict(FULL, slack=0.0)),
    "a rod that moves before the pressure": ("E3-pressure", lambda r, u: dict(slack=min(1.0, 4 * u))),
    "the flap already open": ("E3-pressure", lambda r, u: dict(flap=5.0)),
    "C5's own air again": ("E1-boost", lambda r, u: dict(flows=tl.BREATH + tl._packed())),
    "a needle that stays out of the red": ("E1-boost", lambda r, u: dict(boost=0.8 + 0.4 * u)),
    "a boost that climbs on": ("E6-stops", lambda r, u: dict(boost=0.45 + 0.55 * u)),
    "a boost that never moved": ("E6-stops", lambda r, u: dict(boost=1.0)),
    "both films full": ("D4-outer", lambda r, u: dict(film_out=1.0, film_in=1.0)),
    "both films filling together": ("D4-outer", lambda r, u: dict(film_in=r["film_out"])),
    "the inner film full already": ("D5-inner", lambda r, u: dict(film_in=1.0)),
    "the outer film dry": ("D5-inner", lambda r, u: dict(film_out=0.0)),
    "a third of the air all along": ("F4-thin", lambda r, u: dict(air=0.30, knock=0.0, shock=-1.0, jolt=0.0)),
    "thin air and no knock": ("F4-thin", lambda r, u: dict(knock=0.0, shock=-1.0, jolt=0.0)),
    "all of the heat gone": ("F6-good", lambda r, u: dict(tank=u, flows=(tl._flow("out pipe", 20, 1.25, 1.6, tl.COOL),))),
    "an empty tank": ("F6-good", lambda r, u: dict(tank=0.0)),
    "arrows cooled right through": ("F6-good", lambda r, u: dict(flows=(tl._flow("out pipe", 20, 1.25, 1.6, tl.COOL), *without(r, "out pipe")))),
    "a wheel still glowing after shut-off": ("D8-coolant", lambda r, u: dict(glow=1.0)),
    # review 2
    "cool arrows over a hot tank": ("F6-good", lambda r, u: dict(flows=(tl._flow("out pipe", 26, 1.25, 1.6, tl.END), *without(r, "out pipe")))),
    "cooled tubes into a hot tank": ("F6-good", lambda r, u: dict(flows=(r["flows"][0], *(tl._flow(f"tube {i}", 21, 0.56, 1.5, tl.HOT, tl.END) for i in G.OPEN_TUBES)))),
    "the gauge out of the picture": ("E8-1962", lambda r, u: dict(cam=pushed(OLD_E8, u))),
    "the flap out of the picture": ("E8-1962", lambda r, u: dict(cam=pushed(tl.look("turbo", (-60, 0, 80), -8, 11, 180, 0.10), u))),
    "a gauge too small to read": ("E8-1962", lambda r, u: dict(cam=pushed(tl.look("turbo", (4, 0, 80), -8, 11, 300, 0.10), u))),
    "both under the captions": ("E8-1962", lambda r, u: dict(cam=pushed(tl.look("turbo", (4, 0, 150), -8, 11, 180, 0.10), u))),
    "a needle at one bar in 1962": ("E8-1962", lambda r, u: dict(boost=1.0)),
    "a needle that climbs past 6 psi": ("E8-1962", lambda r, u: dict(boost=0.41 + 0.2 * u)),
}
OLD_E8 = tl.look("turbo", (52, 0, 64), -8, 13, 92, 0.10)


def pushed(cam, u):
    return dict(cam, lens=cam["lens"] * (1 + 0.05 * u))


@pytest.mark.parametrize("name", list(FAKES))
def test_the_old_picture_fails_its_gate(name):
    label, change = FAKES[name]
    assert shows(label) and not shows(label, change), name


def test_the_gates_read_the_records_json():
    """The assembly hands the gates each frame's record after JSON: lists for tuples, nothing else changed."""
    rows = [json.loads(json.dumps(dict({k: r[k] for k in ("t", "segment", "cam", "spin", "shaft", "crank", "flap", "inlet", "outlet", "air", "events", *tl.ACTS)}, frame=r["frame"],
                                       flows=[[*f[:4], list(f[4]), list(f[5]), f[6]] for f in r["flows"]]))) for a in real_rows().values() for r in a]
    assert not [p for p in tl.visible_action(rows)["problems"] if p.split()[0] in ROWS]
    src = (PACKAGE / "render_turbo_film.py").read_text()
    assert '*tl.ACTS)}' in src and '[[*f[:4], list(f[4]), list(f[5]), f[6]] for f in st["flows"]]' in src


OLD_JACKET = {"jacket": [(16, 0.5, 17.5), (6, -0.8, 17.5), (-11, -0.8, 17.5)], "jacket low": [(-11, -0.8, -17), (0, -0.8, -17.5), (16, -0.8, -17.5)]}


def test_the_coolant_stays_in_its_jacket(monkeypatch):
    """Review 1: the arrows ran through the oil's passage and the iron for the whole shot."""
    for name in OLD_JACKET:
        P = np.array([sim.along(name, q)[0] for q in np.linspace(0, 1, 400)])
        assert sim.in_jacket(P, 0.8).all(), name
        assert not sim.in_jacket(sim._turbo(OLD_JACKET[name])[1]).all(), "the old path"
    for r in shot_rows("D8-coolant"):
        assert sim.in_jacket(sim.jacket_marks(r), 0.1).all(), "nose, tail and barbs of every arrow"
    for x, z, wet in ((8, 17, True), (-3, 17, False), (-10.8, 17, True), (2, -17, False), (14, -17, True), (8, 10, False), (8, 26, False)):
        assert sim.in_jacket([(x, -0.5, z)]).all() == wet
    for name, points in OLD_JACKET.items():
        monkeypatch.setitem(sim.PATHS, name, sim._turbo(points))
    sim._length.cache_clear()
    try:
        assert not shows("D8-coolant")
    finally:
        monkeypatch.undo()
        sim._length.cache_clear()


def test_no_coolant_arrow_is_a_sliver(monkeypatch):
    """Review 2: arrows that turned round behind the oil ways were drawn edge-on and cut off by the water's face: diamonds and slivers."""
    rows = real_rows()["D8-coolant"]
    for r in rows:
        marks = sim.jacket_arrows(r)
        assert marks and max(turn for _, turn, _ in marks) <= 35.0 and max(P[:, 1].max() for P, _, _ in marks) <= 0.3, r["frame"]
        assert sum(size >= 0.6 * 0.30 for _, _, size in marks) >= 4, f"{r['frame']}: whole arrows in the cut face"
    path = "jacket"
    sizes = [sim.whole(path, a, -0.5) for a in range(0, 91, 2)]
    assert sizes[0] == 1.0 and sizes == sorted(sizes, reverse=True) and sim.whole(path, 70, -0.5) == sim.whole(path, 50, -0.5) == 0.0
    assert sim.whole("scroll top", 60, 8) == 1.0 and sim.whole("scroll top", 80, 8) == 0.0, "an open path loses only what flies at the lens"
    eye = np.array([0.0, -1.0, 0.0])
    assert abs(sim.turned((1, 0, 0), eye)) < 1e-6 and abs(sim.turned((0, 1, 0), eye) - 90) < 1e-6 and abs(sim.turned((1, 1, 0), eye) - 45) < 1e-6
    monkeypatch.setattr(sim, "whole", lambda *a: 1.0)  # the old way: every arrow at its full size wherever it is
    assert max(turn for r in rows for _, turn, _ in sim.jacket_arrows(r)) > 70 and not shows("D8-coolant")


OLD_ROOM = lambda st: (-G.BORE_R, G.BORE_R, -1e9, G.HEAD_Z)  # noqa: E731  (review 2: no floor)


@pytest.mark.parametrize("label", ["E2-knock", "F4-thin"])
def test_the_knock_stays_over_the_piston(label, monkeypatch):
    """Review 2: the front's light ran down past the piston into the open crankcase (f1162, f1721, f1729)."""
    blows = [r for r in real_rows()[label] if r["shock"] >= 0]
    assert len(blows) >= 10 and shows(label)
    for r in blows:
        top = 32.0 + sim.crank_slider(math.radians(r["crank"] + r["jolt"]))[1]  # (the piston's own rim)
        P = sim.shock_lit(r)
        assert (P[:, 2] > top + 0.5).all() and (P[:, 2] < G.HEAD_Z).all() and (abs(P[:, 0]) < G.BORE_R).all(), r["frame"]
        assert len(P) or r["shock"] < 0.1 or r["shock"] > 0.85, f"{r['frame']}: nothing is left to see"
        assert sim.shock_colour(r)[0] == pytest.approx((sim.crown_at(r) + sim.SHOCK_CLEAR) * 0.0025), "the shader's floor is the gate's"
    monkeypatch.setattr(sim, "shock_room", OLD_ROOM)
    assert not shows(label), "the new front without its floor"
    monkeypatch.setattr(sim, "shock_flat", lambda st: 1.0)
    low = {r["frame"] for r in blows if len(P := sim.shock_lit(r)) and P[:, 2].min() < sim.crank_slider(math.radians(r["crank"]))[1] - 26.0}
    assert low & {1162, 1721, 1729} and not shows(label), "the old front shone under the skirt"


def test_no_ember_dips_into_the_piston(monkeypatch):
    k = G.MM * G.SCALE
    for label in ("B1-burn", "B2-need", "B4-empty", "C1-waste", "C7-more", "E2-knock", "F4-thin"):
        for r in shot_rows(label):
            C, R = sim.motes(r)
            assert (C[:, 2] / k - sim.EMBER_TALL * R / k)[R > 0].min(initial=1e9) >= sim.crown_at(r) + sim.RIM, (label, r["frame"])
    assert float(np.asarray(G.parts()["Piston"][0][0])[:, 2].max()) - 29.8 == pytest.approx(sim.RIM)
    motes = sim.motes
    monkeypatch.setattr(sim, "motes", lambda st: motes(dict(st, jolt=0.0)))  # (as before: the blow moved the piston and not its embers)
    assert not shows("F4-thin")


KNOCKS = ("E2-knock", "F4-thin")


def ring(rows, k, teeth, flat, first=6, last=76, reach=1.0):
    """A front as it was drawn up to review 3: a ragged ring whose band is a share of its radius."""
    def sheet(st, n=360):
        g = np.random.default_rng(77)
        q = np.linspace(0, 2 * math.pi, n, endpoint=False)
        waves = zip(teeth * g.normal(size=last - first), range(first, last), g.uniform(0, 2 * math.pi, last - first))
        edge = sum(a * f ** -0.8 * np.sin(f * q + p) for a, f, p in waves)
        r = reach * sim.shock_radius(st) * np.array(rows)[None] * (1 + edge - edge.max())[:, None]
        P = np.stack([sim.SHOCK_FROM[0] + r * np.cos(q)[:, None], np.full_like(r, sim.SHOCK_FROM[1]), sim.SHOCK_FROM[2] + flat(st) * r * np.sin(q)[:, None]], -1)
        return P, np.tile(np.array(k, float), (n, 1))
    return sheet


THIN_FLAT = lambda st: 0.0130 * (G.HEAD_Z - sim.crown_at(st))  # noqa: E731
THIN = ring((1.0, 0.983, 0.962, 0.935, 0.905, 0.87), (0.0, 0.70, 1.0, 0.45, 0.12, 0.0), 0.030, THIN_FLAT)  # review 3's wire and lightning
WIDE = ring((1.0, 0.955, 0.90, 0.80, 0.66, 0.50), (0.0, 1.0, 0.80, 0.35, 0.10, 0.0), 0.0, lambda st: 1.0)  # review 2's pillar


def shining(label):
    """(row, the front's shape) of a shot's frames on which the front's edge can be seen."""
    out = [(r, sim.shock_shape(r)) for r in real_rows()[label] if r["shock"] >= 0]
    return [(r, m) for r, m in out if m and m["peak"] >= 0.02]


@pytest.mark.parametrize("label", KNOCKS)
def test_the_knock_is_a_soft_wide_front_that_dies_away(label):
    """Review 3: a line of 0.9 to 3.1 mm with teeth 1.7 times as big was a wire loop, then lightning. Review 2: at 3.2, half its radius wide, it was a pillar."""
    assert 0.6 <= sim.SHOCK_EMIT <= 0.9
    seen = shining(label)
    blows = [r for r in real_rows()[label] if r["shock"] >= 0]
    assert len(seen) >= 0.7 * len(blows) and {"E2-knock": {1158, 1160, 1166, 1176, 1185}, "F4-thin": {1717, 1719, 1725}}[label] <= {r["frame"] for r, _ in seen}
    for r, m in seen:
        assert m["wobble"] <= 0.5 * m["width"] and 5.0 <= m["width"] <= 9.0, (r["frame"], m)
        assert sim.shock_radius(r) < tl.FRONT_GROWN or m["width"] >= 6.0, (r["frame"], m)
    # the same width wherever the front stands, and an edge that is no perfect bow
    grown = [m for r, m in seen if sim.shock_radius(r) >= tl.FRONT_GROWN]
    assert np.ptp([m["width"] for m in grown]) < 1.5 and all(m["wobble"] > 0.5 for m in grown)
    assert sim.SHOCK_K[1] == max(sim.SHOCK_K) and sim.SHOCK_BACK[1] <= 2.0 and list(sim.SHOCK_K[1:]) == sorted(sim.SHOCK_K[1:], reverse=True) and sim.SHOCK_BACK[-1] >= 20.0, "crisp in front, a long glow behind"


def test_the_front_comes_up_and_dies_away():
    p = np.linspace(0, 1, 101)
    fade, intro, left = (np.array([f(x) for x in p]) for f in (sim.shock_fade, sim.shock_intro, sim.shock_left))
    assert fade[0] == 1.0 and fade[-1] == 0.0 and (np.diff(fade) < 0).all()
    assert intro[0] == 0.0 and (intro[25:] == 1.0).all() and (np.diff(intro[:26]) > 0).all() and np.diff(intro).max() < 0.07 and sim.shock_intro(0.05) < 0.15
    top = left.argmax()
    assert left[0] == left[-1] == 0.0 and p[top] <= 0.25 and (np.diff(left[top:]) < 0).all() and np.allclose(left, intro * fade)
    r = real_rows()["E2-knock"][-1]
    assert r["shock"] == pytest.approx(0.02, abs=0.01) and sim.shock_colour(r)[1] == sim.shock_left(r["shock"]) < 0.05, "a new front's first small ring is not seen"


@pytest.mark.parametrize("label", KNOCKS)
def test_the_old_fronts_fail_the_gate(label, monkeypatch):
    rows = real_rows()[label]
    assert tl.soft_front(rows) and shows(label)
    monkeypatch.setattr(sim, "shock_sheet", THIN)
    monkeypatch.setattr(sim, "shock_flat", THIN_FLAT)
    old = shining(label)
    assert len(old) >= 10 and all(m["width"] < 3.1 and m["wobble"] > 1.4 * m["width"] for _, m in old), "review 3's own numbers: a band of 0.9 to 3.1 mm, teeth 1.7 times as big"
    assert not tl.soft_front(rows) and not shows(label)
    # as wide as asked for, but with the old teeth; and the old line without its teeth
    monkeypatch.undo()
    even = sim.shock_edge
    monkeypatch.setattr(sim, "shock_edge", lambda q: 1.0 + 6.0 * (even(q) - 1.0))
    assert not tl.soft_front(rows), "torn"
    monkeypatch.undo()
    monkeypatch.setattr(sim, "shock_sheet", ring((1.0, 0.983, 0.962, 0.935, 0.905, 0.87), (0.0, 0.70, 1.0, 0.45, 0.12, 0.0), 0.0, sim.shock_flat))
    assert not tl.soft_front(rows), "a smooth wire"
    monkeypatch.setattr(sim, "shock_sheet", WIDE)
    monkeypatch.setattr(sim, "shock_flat", lambda st: 1.0)
    assert not tl.soft_front(rows), "a pillar"


def test_a_ring_that_pops_in_fails(monkeypatch):
    rows = real_rows()["E2-knock"]
    monkeypatch.setattr(sim, "shock_intro", lambda p: 1.0)
    assert not tl.soft_front(rows) and not shows("E2-knock"), "no fade-in"
    monkeypatch.undo()
    monkeypatch.setattr(sim, "SHOCK_CORE", 0.0)
    assert not tl.soft_front(rows), "an outline with a dark middle"


@pytest.mark.parametrize("label", KNOCKS)
def test_the_embers_flare_where_the_front_runs_through(label, monkeypatch):
    rows = [r for r, _ in shining(label) if sim.shock_radius(r) >= tl.FRONT_GROWN]
    for r in rows:
        P, up = sim._grains(r), sim.flare(r)
        d = sim.shock_behind(r, P[:, 0], P[:, 2])
        assert up.min() >= 0 and up.max() <= 1 and (up[(d < -3) | (d > 21)] == 0).all() and up[(d > 0) & (d < 7)] == pytest.approx(sim.shock_left(r["shock"]))
        near, far = tl.ember_light(r)
        assert near > 1.4 * far, r["frame"]
    st = dict(rows[0], shock=-1.0)
    assert not sim.flare(st).any() and np.array_equal(sim.motes(st)[1], sim.motes(rows[0])[1]), "none between blows, and the front takes no ember away"
    # up to review 3: a dark lane round the front, and no ember brighter than the rest
    motes = sim.motes

    def lane(st):
        C, R = motes(st)
        P = sim._grains(st)
        d = sim.shock_behind(st, P[:, 0], P[:, 2]) if st["shock"] >= 0 else np.full(len(R), 99.0)
        return C, R * np.clip(np.abs(d - 4.0) / 3.0 - 1.3, 0.0, 1.0)

    monkeypatch.setattr(sim, "motes", lane)
    assert not tl.soft_front(real_rows()[label])
    monkeypatch.undo()
    monkeypatch.setattr(sim, "flare", lambda st: np.zeros(sim.MOTES))
    assert not tl.soft_front(real_rows()[label])


def test_the_embers_colour_follows_the_knock():
    """Review 3: it changed in one frame (f1157 to f1158)."""
    rows = real_rows()["E2-knock"]
    c = np.array([sim.ember_colour(r) for r in rows])
    step = np.abs(np.diff(c[:, 0]))
    assert tuple(c[0]) == pytest.approx(sim.HOT) and tuple(c[-1]) == pytest.approx(sim.EMBER_KNOCK)
    assert (step > 0.005).sum() >= 3 and step.max() < 0.75 * (sim.HOT[0] - sim.EMBER_KNOCK[0]) and (np.diff(c[:, 0]) <= 0).all()
    assert all(sim.ember_colour(r) == sim.HOT for s in tl.segments() if s["label"] not in KNOCKS for r in (tl.frame_state(f) for f in tl._frames(s)))


def test_the_renderer_draws_what_the_gate_measures():
    src, film = (PACKAGE / "turbo_set.py").read_text(), (PACKAGE / "render_turbo_film.py").read_text()
    front = src[src.index("def front("):src.index("def sawn_rubber(")]
    assert "mul(mt, k, sim.SHOCK_EMIT)" in front and "floor, left = WW._sep(mt, info_colour(mt))[:2]" in front
    assert "mul(mt, WW._ramp(mt, k, 0.0, sim.SHOCK_COVER[0], 0.0, sim.SHOCK_COVER[1]), left, room)" in front and "0.0, sim.SHOCK_SOFT * K)" in front
    sheet = src[src.index("class Sheet"):src.index("def build_marks(")]
    assert "P, k = sim.shock_sheet(st)" in sheet and "(*sim.shock_colour(st), 1)" in sheet and 'ctx["marks"]["shock"].set(st)' in film
    assert 'mote("Ember fx", sim.HEAT["ember"], (sim.EMBER_FLARE, sim.HEAT["flare"]))' in src and 'carry("flare", sim.flare(st))' in film and "(*sim.ember_colour(st), 1)" in film
    assert "SHOCK_RING" not in src + film + (PACKAGE / "turbo_sim.py").read_text()


def test_the_bite_is_torn_metal_not_flesh():
    src = (PACKAGE / "turbo_set.py").read_text()
    burnt = src[src.index("def burnt_aluminium("):src.index("HEAT = {")]
    r, g, b = map(float, re.search(r"return shine\(mt, \(([\d.]+), ([\d.]+), ([\d.]+)\)", burnt).groups())
    assert 'HEAT["bite"]))' in burnt and 0 < float(re.search(r'"bite": ([\d.]+)', src)[1]) <= 0.2 and r <= 0.6, "0.75 of a bright red was pink"
    grey = tuple(map(float, re.search(r"\(([\d.]+), ([\d.]+), ([\d.]+)\)\)\)\n    fine", burnt).groups()))
    assert saturation(grey) < 0.15 and grey[0] > 0.15


def saturation(c):
    return (max(c) - min(c)) / max(c)


def test_the_tank_holds_a_mist():
    """Review 2: 1,100 grains of 0.55 + 0.45 mm in full orange and blue were beads."""
    assert sim.TANK >= 2500 and sum(sim.TANK_R) <= 0.17 + 0.26 and max(saturation(c) for c in (sim.TANK_COOL, sim.TANK_HOT)) <= 0.45 < saturation(sim.COOL)
    k = G.MM * G.SCALE
    for label in ("F6-good", "F7-cooler"):
        st = tl.frame_state(tl._frames(next(s for s in tl.segments() if s["label"] == label))[-1])
        C, cool, hot = (v / k for v in sim.tank(st))
        assert max(cool.max(), hot.max()) <= 0.43 and ((cool > 0) ^ (hot > 0)).all() and 0.70 <= (cool > 0).mean() <= 0.80
        assert C[cool > 0, 2].max() <= C[hot > 0, 2].min() + 6.0, "(each grain drifts 2.9 mm either way) the cooled air stands under what is still hot"
    src = (PACKAGE / "render_turbo_film.py").read_text() + (PACKAGE / "turbo_set.py").read_text()
    assert "(*sim.TANK_COOL, 1), (*sim.TANK_HOT, 1)" in src and len(re.findall(r'Cloud\("Tank (?:cool|hot) fx", sim\.TANK, Mt\["air mote"\], fine=1\)', src)) == 2


def test_the_leaving_air_cools_with_the_tank():
    rows = real_rows()["F6-good"]
    for r in rows:
        out = next(f for f in r["flows"] if f[0] == "out pipe")
        for c, h, k in zip(out[4], tl.HOT, tl.COOL):
            assert (c - h) / (k - h) == pytest.approx(r["tank"], abs=0.001)
    assert np.allclose(next(f for f in rows[-1]["flows"] if f[0] == "out pipe")[5], tl.END, atol=1e-3)
    assert {f[4] for f in state("F7-cooler")["flows"] if f[0] == "out pipe"} == {tl.END}


def test_1962_shows_six_psi_on_the_gauge():
    assert abs(tl.SIX_PSI / 0.0689476 - 6) < 0.1
    for r in real_rows()["E8-1962"]:
        g, w = say.box01(r, "gauge"), say.box01(r, "wastegate")
        assert min(g[0], 1 - w[1]) > 0.02 and min(g[2], w[2]) > 1 - 1160 / 1920 and max(g[3], w[3]) < 1 - 616 / 1920, "between the card and the captions"
        assert r["boost"] == 0.41
    needle = sim.pose(state("E8-1962"))["Gauge needle"][:3, :3] @ (0, 0, 1)
    assert math.degrees(math.acos(needle[2])) == pytest.approx(135 - 270 * 0.41 / 2, abs=0.01) and needle[0] < 0, "left of straight up: under one bar"
    assert say.box01(dict(state("E8-1962"), cam=OLD_E8), "gauge")[1] < 0, "the old camera left it out"


def test_the_sun_is_held_back_where_it_clipped():
    from benchmarks.turbocharger import render_turbo_film as R

    assert set(R.EXPOSE) == {"E1-boost", "C3-turbine", "D2-hot", "F1-heats", "F2-gain"} and all(-0.5 <= v <= -0.3 for v in R.EXPOSE.values()) and R.DAYLIGHT.exposure == 0.08


def test_only_f2s_hot_arrows_lose_their_mirror_image():
    """Review 3: a red smudge on the sawn face beside each hot arrow (f1575, f1607, f1620)."""
    from benchmarks.turbocharger import render_turbo_film as R

    assert R.UNMIRRORED == {"F2-gain"} and 'o.visible_glossy = not (st["segment"] in UNMIRRORED and marks[i][1][0] > 2 * marks[i][1][2])' in (PACKAGE / "render_turbo_film.py").read_text()
    hot = [c[0] > 2 * c[2] for _, c in sim.arrows(state("F2-gain"))]
    assert any(hot) and not all(hot), "the cool air going in keeps its own"


def spacing(st, path):
    """The least distance on the picture between two arrows of a path, in lengths of the longer one."""
    ends = []
    for m, _ in sim.arrows(dict(st, flows=[f for f in st["flows"] if f[0] == path])):
        ends.append(say.project(st["cam"], (np.array([(8.0, 0, 0), (-8.0, 0, 0)]) @ m[:3, :3].T + m[:3, 3]))[0])
    out = [np.linalg.norm(a.mean(0) - b.mean(0)) / max(np.linalg.norm(a[0] - a[1]), np.linalg.norm(b[0] - b[1])) for i, a in enumerate(ends) for b in ends[i + 1:]]
    return min(out, default=9.0)


def test_arrows_stand_apart():
    """Review 1: they overlapped like a saw's teeth, and came out of the wastegate's side."""
    for name, y in (("scroll top", 8), ("scroll low", 8), ("bypass", 8), ("packed top", 12), ("packed low", 12)):
        P = sim.PATHS[name][1]
        assert (P[-1] if "packed" in name else P[0])[1] == y and P[:, 1].max() <= y + 1.0, name
    for label in ("C5-packs", "C6-compressor", "E1-boost", "E6-stops", "F1-heats", "F2-gain", "C2-spins", "C3-turbine", "D2-hot", "G1-spins", "E5-skips", "E8-1962"):
        for st in shot_rows(label)[::6]:
            for f in st["flows"]:
                assert f[1] >= 13 and spacing(st, f[0]) >= 0.8, (label, st["frame"], f[0])


def test_the_drawn_split_is_most_not_all():
    share = sim.bypass_share(state("E5-skips")["flows"])
    left = sim.drawn_rate(tl.THROUGH[0]) / sim.drawn_rate(tl.EXHAUST[0])
    assert 0.55 <= share <= 0.75 and 0.3 <= left <= 0.6, (share, left)


def test_the_wheels_read_as_turning_forward():
    step = tl.wheel_step()
    for blades in (11, 12):
        assert step < 0.5 * 360 / blades, "past half a gap the eye takes the shorter way back"
    assert 11 < step < 13 and not 24.0 < 0.5 * 360 / 11


def test_only_the_blades_tips_glow():
    up, along = G.wheel_marks("Turbine wheel")
    glow, V = G.wheel_glow(), np.asarray(G.parts()["Turbine wheel"][0][0])
    assert glow[along < 0].max() == 0.0 and glow.max() > 0.9 and (glow > 0.1).mean() < 0.15
    assert np.hypot(V[:, 1], V[:, 2])[glow > 0.2].min() > 17.0, "the gas's side only"
    hub = np.hypot(V[:, 1], V[:, 2])[(along >= 0) & (up == 0)]
    assert hub.max() < 23.0 and len(up) == len(V) == len(glow)
    src = (PACKAGE / "turbo_set.py").read_text()
    assert 0.5 <= float(re.search(r'HEAT = \{"wheel": ([\d.]+)', src)[1]) <= 0.6
    assert 0.32 <= float(re.search(r'machined\("Wheel aluminium", \([^)]*\), ([\d.]+)', src)[1]) <= 0.38
    assert re.search(r'cast\("Black steel", \([^)]*\), 0\.50, 0\.6,', src), "0.3 read as paint, and its scratches were drawn bright"


def test_the_opening_is_about_one_wheel_beside_a_coin():
    a, b = tl.frame_state(0), tl.frame_state(tl.frame_count() - 1)
    assert a["subject"] == b["subject"] == ("turbine wheel",) and a["coin"] and b["coin"]
    assert {c["subjects"] for c in say.CLAIMS if (c["line"], c["word"]) in ((1, "spin"), (7, "part"))} == {("turbine wheel",)}
    w, c = say.box01(a, "turbine wheel"), say.box01(a, "coin")
    assert w[1] - w[0] >= 0.30 and min(c[0], c[2]) >= 0 and c[1] <= 1, "both whole in the first picture"
    assert max(0.0, min(w[1], c[1]) - max(w[0], c[0])) * max(0.0, min(w[3], c[3]) - max(w[2], c[2])) < 0.05 * (w[1] - w[0]) * (w[3] - w[2]), "the coin hides none of it"
    assert abs(2 * G.COIN_R - 24.26) < 0.01, "a common coin's size"
    end = tl.frame_state(tl._frames(tl.segments()[0])[-1])
    e = say.box01(end, "turbine wheel")
    assert say.box01(end, "coin")[1] <= 0.93 and e[0] >= 0.05, "neither runs into the frame's edge"
    assert (e[1] - e[0]) / (w[1] - w[0]) > 1.15, "the picture moves in on it"


def angle(a, b):
    u, v = (np.subtract(s["cam"]["loc"], s["cam"]["target"]) for s in (state(a, 0.0), state(b, 0.0)))
    return math.degrees(math.acos(u @ v / np.linalg.norm(u) / np.linalg.norm(v)))


@pytest.mark.parametrize("a,b", [("C2-spins", "C3-turbine"), ("C5-packs", "C6-compressor"), ("D1-beside", "D2-hot"), ("D4-outer", "D5-inner"), ("E4-flap", "E5-skips"), ("E7-gate", "E8-1962"), ("G5-reveal", "G6-loop"), ("C4-shaft", "C5-packs"), ("F1-heats", "F2-gain")])
def test_a_cut_on_the_same_part_changes_the_angle(a, b):
    assert angle(a, b) >= 30.0, f"{angle(a, b):.0f} degrees reads as a jump"


def test_specks_not_beads():
    assert sum(sim.MOTE_R) <= 0.5 * (0.40 + 0.55) and sum(sim.MIST_R) <= 0.5 * (0.30 + 0.45) and sim.MOTES > 2 * 520 and sim.MIST > 2 * 360
    st = state("E2-knock")
    r = sim.motes(st)[1] / (G.MM * G.SCALE)
    assert 0 < r.max() <= sum(sim.MOTE_R) + 1e-9 and (r > 0).sum() > 1000


def test_the_damaged_piston_only_lost_metal():
    good, bad = (np.asarray(G.parts()[n][0][0]) for n in ("Piston", "Piston damaged"))
    assert np.hypot(bad[:, 0], bad[:, 1]).max() <= np.hypot(good[:, 0], good[:, 1]).max() + 1e-9 and bad[:, 2].max() <= good[:, 2].max() + 1e-9
    rim = (np.abs(np.arctan2(bad[:, 1], bad[:, 0]) - G.BITE) < 0.2) & (bad[:, 2] > 25.9) & (np.hypot(bad[:, 0], bad[:, 1]) > 35.0)
    assert bad[rim, 2].max() < 30.0 < good[:, 2].max() and G.piston_burn().max() == 1.0
    before, after = sim.pose(state("E2-knock", 0.1)), sim.pose(state("E2-knock", 0.95))
    assert "Piston" in before and "Piston damaged" not in before and "Piston damaged" in after and "Piston" not in after


def test_the_rod_takes_up_its_slack_before_the_flap_moves():
    rows = real_rows()["E3-pressure"]
    z = [sim.pose(r)["Actuator rod"][2, 3] / (G.MM * G.SCALE) for r in rows]
    assert 3.0 < z[0] - z[-1] < 4.0 and all(r["flap"] == 0 for r in rows)
    start = next(i for i, r in enumerate(rows) if r["slack"] > 0.02)
    assert abs(rows[start]["t"] - tl.word_at(5, "one")) < 0.15
    for label in ("E3-pressure", "E4-flap", "G3-limits"):
        for r in shot_rows(label):
            m, f = sim.pose(r)["Actuator rod"], math.radians(r["flap"])
            pin = np.array([G.PIVOT[0] - G.LEVER * math.cos(f), 0, G.AXIS + G.PIVOT[1] - G.LEVER * math.sin(f)]) * G.MM * G.SCALE
            q = m[:3, :3].T @ (pin - m[:3, 3]) / (G.MM * G.SCALE)
            assert abs(q[0]) < 0.02 and -0.02 < q[2] < G.SLACK + 0.02, f"{label}: the pin leaves its slot ({q.round(2)})"


def test_the_exhaust_pipe_sits_flush_on_the_head():
    for part, sign in ((G.tube_half(G.RUNNER, 16.0, 12.5, flat=True), -1), (G.exhaust_stub(), 1)):
        first = np.asarray(part[0])[:56]
        assert np.allclose(first[:, 0], sign * 62.02), "the end lies on the head's face: no gap above, no teeth below"


def test_the_silent_gaps_have_the_low_caption_band():
    from benchmarks.turbocharger import assemble_turbo_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    assert {film.caption_band(f / tl.FPS, audio) for f in range(0, tl.frame_count(), 5)} == {(1160, 1480)}


# ---------------------------------------------------------------- the parts


@pytest.mark.parametrize("name", list(G.parts()))
def test_meshes_are_usable(name):
    (V, F, fm), station, part, mats = G.parts()[name]
    assert np.isfinite(V).all() and 0 <= min(map(min, F)) and max(map(max, F)) < len(V) and len(fm) == len(F)
    assert max(fm) < len(mats) and (station in G.STATIONS or station == "world")


def test_the_covers_clear_their_wheels():
    """The compressor's cover used to cut into the wheel's blades."""
    for H, wheel in ((G.TURBINE, G.turbine_wheel()), (G.COMPRESSOR, G.compressor_wheel())):
        V = np.asarray(wheel[0]) * ((1 if H is G.TURBINE else -1), 1, 1)
        loop = [p for p in G.housing_loop(H, 0.0)]
        k = next(i for i, p in enumerate(loop) if p == (H["xm"] + H["h"], H["tip"] + 3.0))
        x, r = np.array(loop[k + 1:k + 20]).T
        assert (np.diff(x) > 0).all()
        near = (V[:, 0] > x[0]) & (V[:, 0] < x[-1])
        gap = np.interp(V[near, 0], x, r) - np.hypot(V[near, 1], V[near, 2])
        assert 0.3 < gap.min() < 1.2, f"{gap.min():.2f} mm"


def test_the_bearing_has_two_films():
    assert G.SHAFT_R < G.FILM_IN < G.BEARING_OUT < G.BORE
    for inner, (a, b) in ((True, (G.SHAFT_R, G.FILM_IN)), (False, (G.BEARING_OUT, G.BORE))):
        V = np.asarray(G.slice_film(inner)[0])
        r = np.hypot(V[:, 0], V[:, 2]) / G.SL
        assert a < r.min() < r.max() < b, "a film touches both walls and crosses neither"


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    real = {p for _, _, p, _ in G.parts().values()}
    assert {q for j in sim.JOINTS for q in (j["a"], j["b"])} <= real and {q for p in sim.SEATS for q in p} <= real
    assert real - {q for j in sim.JOINTS for q in (j["a"], j["b"])} == set(), "every part has its seat"
    joints = [part_contact.joint(**j) for j in sim.JOINTS]
    assert all(j["clearance"] == 0.0 for j in joints), "nothing on the bench is declared free"
    near = {("bench", "crankcase"): 0.0, ("barrel", "crankcase"): 0.0, ("barrel", "piston"): 0.0}
    shown = ["bench", "crankcase", "barrel", "piston"]
    assert part_contact.judge(shown, near, joints, sim.ANCHORS) == []
    assert part_contact.judge(shown, {**near, ("barrel", "piston"): 0.00075}, joints, sim.ANCHORS), "the 0.7 mm the first scan found"


# ---------------------------------------------------------------- captions and sound


@functools.lru_cache(maxsize=None)
def burned():
    from benchmarks.turbocharger import assemble_turbo_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    return audio, film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text())


def test_captions_fit_and_carry_no_dash():
    from benchmarks.identity import captions
    from benchmarks.turbocharger import turbo_overlay as ov

    audio, text = burned()
    r = ov.caption_check(audio, text)
    assert r["status"] == "PASS" and r["widest_px"] <= captions.MAX_LINE_PX == 900, r
    assert not any(c in " ".join(say.LINES) + text for c in "\u2014\u2013")
    rows = ov.caption_lines(text)
    assert rows and all(1 <= len(c) <= 2 for c in rows)


@pytest.mark.parametrize("spoil,problem", [(lambda t, w: t.replace(w, w + "\u2014", 1), "dash"), (lambda t, w: t.replace(w, w + " and a great many more words than one row can hold", 1), "px wide"),
                                           (lambda t, w: t.replace(w, w + r"\N\N" + w, 1), "row")])
def test_a_broken_caption_fails(spoil, problem):
    from benchmarks.turbocharger import turbo_overlay as ov

    audio, text = burned()
    word = next(row for c in ov.caption_lines(text) for row in c).split()[0]
    head, _, events = text.partition("[Events]")
    r = ov.caption_check(audio, head + "[Events]" + spoil(events, word))
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_the_audio_is_the_frozen_take():
    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    beats = json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]
    assert [b["narration_en"] for b in beats] == say.LINES == [b["narration_en"] for b in audio["beats"]]
    assert (tl.AUDIO_DIR / "narration.wav").stat().st_size > 1_000_000 and all((tl.AUDIO_DIR / f"voice_{i:02d}.wav").exists() for i in range(1, 8))


def test_sound_cues_sit_on_the_picture():
    from benchmarks.turbocharger import turbo_sfx as sfx

    labels = {s["label"] for s in tl.segments()}
    plan = PLAN.read_text()
    assert set(sfx.CUES) <= labels and all(f"| {k} | {v} |" in plan for k, v in sfx.CUES.items())
    segs, rows = sfx._states()
    at = {name: sfx._onsets(rows, name) for name in ("open", "knocking", "burning", "inlet_open")}
    assert {label for _, label in at["open"]} >= {"E4-flap", "G3-limits"} and [label for _, label in at["knocking"]] == ["E2-knock", "F4-thin"]
    assert abs(at["knocking"][0][0] - tl.word_at(5, "knock")) < 0.25 and abs(at["knocking"][1][0] - tl.word_at(6, "knocks")) < 0.25
    assert sfx.SCENE_DUCK_DB <= -8 and sfx.HIT_DUCK_DB <= -16


# ---------------------------------------------------------------- the renderer


def test_renderer_reads_without_blender():
    from benchmarks.turbocharger import render_turbo_film as R

    assert len(R.sources_sha()) == 64 and len(R.JOINTS) == len(sim.JOINTS) and R.tl is tl
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))


def test_look_is_the_quality_tier():
    from benchmarks.realism.params import quality_report
    from benchmarks.turbocharger.render_turbo_film import DAYLIGHT

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    src = (PACKAGE / "render_turbo_film.py").read_text()
    assert 'world="keep"' in src and "R=DAYLIGHT" in src
    assert not re.search(r"mantaflow|fluid_type|FLUID|bpy\.ops\.fluid", "".join(p.read_text() for p in PACKAGE.glob("*.py"))), "no fluid simulation"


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
    from benchmarks.turbocharger import render_turbo_film as R

    cards, prefs, sc = scene(*kinds)
    assert R.force_gpu(sc, prefs) == [f"{want} device"]
    assert sc.cycles.device == "GPU" and cards.compute_device_type == want and [d.type for d in cards if d.use] == [want]


def test_without_a_card_the_cpu_keeps_the_work():
    from benchmarks.turbocharger import render_turbo_film as R

    cards, prefs, sc = scene("CPU")
    assert R.force_gpu(sc, prefs) == [] and sc.cycles.device == "CPU" and cards.compute_device_type == "NONE"


def test_the_card_is_forced_again_after_build_whatever_the_profile():
    """EP.74: build() starts from Blender's factory settings, which forget the card, and the film was traced on the CPU."""
    src = (PACKAGE / "render_turbo_film.py").read_text()
    build = src[src.index("def build("):src.index("def film_light(")]
    assert build.index("read_factory_settings") < build.index("RL.upgrade(") < build.index('ctx["cards"] = force_gpu(sc)'), "last, after everything that sets the CPU"
    main = src[src.index("def main("):]
    line = '\n    ctx["cards"] = force_gpu(ctx["sc"])'
    assert main.index("ctx = build(") < main.index(line) < main.index("if a.film_light:"), "outside the light film's branch"


def test_every_record_names_its_device():
    from benchmarks.turbocharger import assemble_turbo_film as film
    from benchmarks.turbocharger import render_turbo_film as R

    _, prefs, sc = scene("CPU", "OPTIX")
    ctx = dict(sc=sc, cards=R.force_gpu(sc, prefs))
    assert R.device_record(ctx)["device"] == "GPU" and R.device_record(ctx)["cards"] == ["OPTIX device"]
    src = (PACKAGE / "render_turbo_film.py").read_text()
    assert "**device_record(ctx)" in src[src.index("def render_one("):src.index("def still_camera_picture(")]

    def frames(*rows):
        return [dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(rows)]

    assert film.devices(frames(("GPU", ["x"]), ("GPU", ["x"])))["status"] == "PASS" and film.devices(frames(("CPU", [])))["status"] == "PASS"
    for bad in ([("CPU", ["x"])], [("GPU", ["x"]), ("CPU", [])], [(None, [])]):
        assert film.devices(frames(*bad))["status"] == "FAIL", bad


# ---------------------------------------------------------------- files, reviews, workflow


def test_assets_are_pinned_listed_and_used():
    plan, used = PLAN.read_text(), (PACKAGE / "turbo_set.py").read_text()
    assert "CC0" in assets.LICENSE and f"{assets.SKY}_4k.exr" in assets.PINS
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and assets.url(name).startswith("https://dl.polyhaven.org/")
        assert sha in plan and Path(name).name in plan, name
        if name.endswith(".jpg"):
            scan, kind = re.fullmatch(r"(.+?)_(diff|nor_gl|rough)_2k", Path(name).stem).groups()
            assert f'"{scan}", "{kind}"' in used, f"{name} is fetched but never used"


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.turbocharger import assemble_turbo_film as film
    from benchmarks.turbocharger import turbo_overlay

    assert film.text_on_screen()["status"] == "PASS"
    im = Image.new("RGB", (270, 480), (90, 86, 80))
    for s in tl.segments():
        assert turbo_overlay.frame(im, [], state(s["label"], 0.96), {}, im).size == im.size


def test_the_silent_review_writes_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.turbocharger import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    review.picture(Image.new("RGB", review.SIZE, (80, 80, 80)), tl.frame_state(0), {})


def test_review_request_plans_whole_shots():
    from benchmarks.turbocharger import review_request as rr

    assert set(rr.shots()) == {s["label"] for s in tl.segments()} and set(rr.boundary()) <= set(range(tl.frame_count()))
    jobs = rr.plan(rr.STILLS_PATH, dict(stills=[f for f, _ in tl.still_frames()], res_scale=0.5, samples=32))
    assert jobs["film"] is False and jobs["samples"] == 32 and jobs["res_scale"] == 0.5
    with pytest.raises(ValueError):
        rr.plan("examples/experiments/turbocharger-film-request.json", {})


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.turbocharger.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == "docs/episodes/ep76-level-c.json" and not (ROOT / VERDICT_PATH).exists() or not tl.estimated()
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep76-turbocharger", head_sha="a" * 40, path=".github/workflows/ep76-turbocharger-film.yml", id=42)
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, "examples/experiments/turbocharger-film-request.json", run, [dict(name="ep76-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
    assert delivery_request(request, *args)["film"] is True
    for bad in (dict(film=False), dict(samples=32), dict(res_scale=0.5), dict(approved_review_run=7)):
        with pytest.raises(ValueError):
            delivery_request({**request, **bad}, *args)
    with pytest.raises(ValueError):
        delivery_request(request, *args[:2], dict(run, head_branch="ep74-tanker-baffles"), *args[3:])
    monkeypatch.setattr(tl, "estimated", lambda: True)
    with pytest.raises(ValueError, match="recorded narration"):
        delivery_request(request, *args)


def test_workflow_and_docs():
    w = (ROOT / ".github/workflows/ep76-turbocharger-film.yml").read_text()
    assert "branches: [ep76-turbocharger]" in w and "render_turbo_film.py" in w and "benchmarks/turbocharger/assemble_turbo_film.py" in w and "ep76-review-stills" in w
    assert not re.search(r"tanker|baffle|ep7[2-5]", w, re.I)
    for name in REQUESTS:
        assert f"examples/experiments/{name}.json" in w
    for name in ("still-check", "andrew-narration"):
        assert "'ep76-turbocharger'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = PLAN.read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and all(f"## {h}" in plan for h in ("Decisions", "Assets", "Sound", "Review log"))
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()
