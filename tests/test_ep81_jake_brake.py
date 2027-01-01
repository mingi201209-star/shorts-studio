"""EP.81: the script's gates and the first twist's window on the recording, the crank's loop, the parts and their clearances, the shared detail
package and the graphics card's guard, captions, sound, and a film workflow that no push can start. No Blender."""

import ast
import functools
import hashlib
import json
import math
import re
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import hook_gate, part_contact  # noqa: E402
from benchmarks.detail import geom as DG  # noqa: E402
from benchmarks.detail import gpu_guard as GG  # noqa: E402
from benchmarks.detail import params as DP  # noqa: E402
from benchmarks.jake_brake import build_audio  # noqa: E402
from benchmarks.jake_brake import jake_brake_assets as assets  # noqa: E402
from benchmarks.jake_brake import jake_brake_geom as G  # noqa: E402
from benchmarks.jake_brake import jake_brake_mesh as M  # noqa: E402
from benchmarks.jake_brake import jake_brake_motion as W  # noqa: E402
from benchmarks.jake_brake import jake_brake_say_show as say  # noqa: E402
from benchmarks.jake_brake import jake_brake_sim as sim  # noqa: E402
from benchmarks.jake_brake import jake_brake_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/jake_brake"
FACTS = ROOT / "examples/episodes/ep81-facts/README.md"
PLAN = ROOT / "docs/episodes/ep81-plan.md"
FLOW = ROOT / ".github/workflows/ep81-jake-brake-film.yml"
EXPERIMENTS = ROOT / "examples/experiments"
STAGE_2 = ("jake-brake-silent-review", "jake-brake-film-request", "jake-brake-review-reel")  # asked for later, by the producer
GATES = ["pace", "first_twist", "kept_secret", "opening_hook", "first_second", "part_closeup", "caption_clear", "scene_alignment", "visible_action", "no_strobe", "loop_seam"]


@functools.lru_cache(maxsize=None)
def gate(name):
    return getattr(tl, name)()


@functools.lru_cache(maxsize=None)
def every_frame():
    return tuple(tl.frame_state(f) for f in range(tl.frame_count()))


def state(label, share=0.6):
    rows = [r for r in every_frame() if r["segment"] == label]
    return rows[min(len(rows) - 1, int(share * len(rows)))]


def source(name):
    return (PACKAGE / f"{name}.py").read_text()


# ---------------------------------------------------------------- the script

SCRIPT = [
    "A 40-ton truck rolls down a mountain, barely touching its brakes.",
    "Brakes? Lean on them and they overheat and fade.",
    "They turn speed into heat. So the engine is slowing it \u2014 up to 600 horsepower.",
    "Downhill, the wheels drive the engine. Each piston squeezes the air in its cylinder \u2014 squeezing air takes work.",
    "Perfect? Not quite. Compressed air is a spring. On the way back, it pushes the piston and returns almost all that work.",
    "Unless the exhaust valve opens at the top of compression. That's the exhaust valve. The air escapes \u2014 almost none of that work comes back.",
    "But it normally opens after the power stroke \u2014 not at the top. The camshaft gets an extra lobe. That's the dedicated cam lobe.",
    "That lobe opens the valve twice: pre-charge on intake, release at the top \u2014 only when the brake is on.",
    "Exhaust valve. Extra lobe. Air out. That's a compression-release engine brake. It's a Jake Brake. And it starts as the piston reaches...",
]


def test_script():
    planned = [b["narration_en"] for b in json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]]
    assert planned == SCRIPT, "the nine lines, word for word"
    assert sum(len(line.replace("\u2014", " ").split()) for line in SCRIPT) == sum(len(line.split()) for line in say.LINES) == 163
    assert 55.0 <= tl.total_seconds() <= 60.0 and hook_gate.length_rule(tl.total_seconds()) == [], "the ordinary limit, not the extended one"
    assert tl.PAYOFF == ["compression-release engine brake", "jake brake"] and tl.PARTS == ["exhaust valve", "dedicated cam lobe", "compression-release engine brake", "jake brake"]
    assert hook_gate.script_rule(say.LINES, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"] == []
    for stamp in ("That's the exhaust valve.", "That's the dedicated cam lobe.", "That's a compression-release engine brake.", "It's a Jake Brake."):
        assert stamp in " ".join(say.LINES)
    p = gate("pace")
    assert p["shots"] == 29 and p["cuts_per_min"] >= 18 and p["closeup_share"] >= 0.65 and min(p["payoff_at"]) >= 0.70


def test_first_twist_on_the_recording():
    """Line 2 starts 4.0 to 6.0 s in, measured on the frozen take and not on the plan's estimate."""
    r = gate("first_twist")
    assert r["status"] == "PASS" and tl.measured() and not tl.estimated(), r
    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    said = tl.words(2)[0]
    assert said["text"].startswith("Brakes") and 4.0 <= audio["beats"][1]["start"] == tl.line_starts()[1] <= said["start"] <= 6.0, "the window is read off the words that are heard"
    assert abs(tl.line_starts()[1] - 4.067) < 0.002 and r["window"] == [4.0, 6.0]
    assert 4.0 < tl.segments()[2]["t0"] < tl.line_starts()[1] and tl.segments()[2]["label"] == "B1-heat", "the picture turns with it"
    assert abs(r["overheat"] - 5.70) < 0.01 and abs(r["fade"] - 6.39) < 0.01


@pytest.mark.parametrize("start,word", [(3.93, "before"), (6.2, "after")])
def test_a_twist_outside_its_window_fails(start, word, monkeypatch):
    assert tl.twist_problems(start)
    monkeypatch.setattr(tl, "line_starts", lambda: [0.06, start, *[9.0] * 7])
    assert tl.first_twist()["status"] == "FAIL", word


def test_an_estimate_does_not_pass_for_a_measurement(monkeypatch):
    monkeypatch.setattr(tl, "estimated", lambda: True)
    assert tl.first_twist()["status"] == "FAIL"


@pytest.mark.parametrize("word", ["jake", "compression-release", "engine brake"])
def test_the_name_is_held_back(word, monkeypatch):
    early = [line.lower() for line in say.LINES[:-1]]
    assert not any(word in line for line in early) and word in say.LINES[-1].lower()
    assert all(c["t0"] >= tl.line_starts()[-1] for c in tl.cards() if word in c["text"].lower())
    spoiled = list(say.LINES)
    spoiled[3] += f" A {word}."
    monkeypatch.setattr(tl, "lines", lambda: spoiled)
    assert tl.kept_secret()["status"] == "FAIL"


def test_the_script_gate_would_catch_a_lost_stamp():
    lines = [line.replace("That's the dedicated cam lobe.", "") for line in say.LINES]
    assert hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())["problems"]


# ---------------------------------------------------------------- the facts


def test_the_numbers_are_the_sources():
    text, facts = " ".join(say.LINES), FACTS.read_text()
    assert set(re.findall(r"\d+", text)) == {"40", "600"}, "a new number needs a source"
    for quote in ("up to 600 HP of braking at 2100 rpm", "maximum gross vehicle weight shall be 80,000 pounds", "two events per cycle", "given almost entirely back", "little energy is returned to the piston",
                  "Dedicated Cam Lobe design", "Three-stage engine brake operation", "brakes can fade or fail from excessive heat", "vehicle-slowing device, not a vehicle-stopping device"):
        assert quote in facts, quote
    assert 80_000 / 2_000 == 40 and "short tons" in facts
    assert "up to 600" in text, "never a flat 600"
    assert not re.search(r"exhaust brake|decibel|dBA|compression ratio|without brakes|no brakes", text, re.I)
    hook = [c for c in tl.cards() if "600" in c["text"]]
    assert len(hook) == 2 and all(c["sub"] == "CUMMINS X15 \u00b7 2,100 RPM" for c in hook), "the number never stands without its engine and its speed"


def test_every_sentence_has_a_source():
    facts = FACTS.read_text()
    tags = set(re.findall(r"^\* \[(\w)\]", facts, re.M))
    assert tags == set("ABCDEFGHIJKLM")
    rows = re.findall(r"^\| (\d+) \| L(\d) (.+?) \| (.+?) \| (.+?) \|$", facts, re.M)
    assert [int(n) for n, *_ in rows] == list(range(1, 27)), "the package's own table, whole"
    said = lambda t: re.sub(r"[^a-z0-9 ]", "", re.sub(r"[\u2014\u2013-]", " ", t.lower())).split()  # noqa: E731
    for i, line in enumerate(say.LINES, 1):
        table = {w for n, k, words, *_ in rows if int(k) == i for w in said(words)}
        assert set(said(line)) - table <= set(), f"line {i}: {set(said(line)) - table} stands in no row"
    for n, _, words, basis, _ in rows:
        assert set(re.findall(r"\[([A-M])\]", basis)) & tags or "rhetorical" in basis or "Stamp" in basis or "[12]" in basis, f"row {n} names no source"
    for words in ("Andrew", "Christopher", "separate round", "## Left out, and not claimed", "## What is drawn and not claimed"):
        assert words in facts, words
    assert "@DRAWN@" not in facts


# ---------------------------------------------------------------- the cut


@pytest.mark.parametrize("name", GATES)
def test_timeline_gate(name):
    assert gate(name)["status"] == "PASS", gate(name)["problems"]


def test_the_opening_rules():
    segs = tl.segments()
    assert hook_gate.opening_rule(segs, tl.line_starts()[1]) == []
    assert 2.0 <= segs[0]["t1"] <= 3.6 and tl.first_word_s() <= hook_gate.FIRST_WORD_MAX_S
    first = tl.frame_state(0)
    assert first["card"] == "600 BRAKING HP" and first["theta"] == 0.0 and tl.near_lift(dict(first, set="cyl")) > 0.8, "frame 0 is the peak: the top of compression, the valve cracked"


def test_cards():
    cards = tl.cards()
    assert [c["text"] for c in cards] == ["600 BRAKING HP", "BRAKE FADE", "600 BRAKING HP", "SPRING BACK", "EXHAUST VALVE", "NET LOSS", "DEDICATED CAM LOBE", "PRE-CHARGE", "3 BRAKING STAGES", "COMPRESSION-RELEASE ENGINE BRAKE", "JAKE BRAKE"]
    assert cards[0]["t0"] == 0.0 and abs(cards[0]["t1"] - tl.segments()[2]["t0"]) < 1e-6, "the hook's card stays until the twist"
    assert all(b["t0"] >= a["t1"] - 1e-9 for a, b in zip(cards, cards[1:])), "never two at once"
    assert all(c["t0"] >= 0.80 * tl.total_seconds() for c in cards[-2:])
    assert every_frame()[-1]["card"] is None, "the name is gone before the last frame"


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert {label for _, label in frames} == {s["label"] for s in tl.segments()} and all(tl.frame_state(f)["segment"] == label for f, label in frames)
    assert {0, 1, tl.frame_count() - 1} <= {f for f, _ in frames}
    source_ = (ROOT / "benchmarks/still_check.py").read_text()  # (the module itself needs Blender: its own function is read from its source)
    room = {}
    exec(compile(ast.Module([n for n in ast.parse(source_).body if isinstance(n, ast.FunctionDef) and n.name == "key_frames"], []), "still_check", "exec"), room)  # noqa: S102
    keys, asked = room["key_frames"](tl, [1])
    assert asked and set(keys) == {f for f, _ in frames}, "the shared check reads the same ones"


def test_the_loop_is_whole_cycles():
    """24 four-stroke cycles over the film; the last frame stands one slow step before frame 0."""
    n = tl.frame_count()
    assert n == round(tl.total_seconds() * tl.FPS) == 1342
    steps = [(tl.crank(f + 1) - tl.crank(f)) % 720.0 for f in range(n)]
    assert tl.CYCLES == 24 and abs(sum(steps) - 24 * 720.0) < 1e-6 and max(steps) - min(steps) < 1e-6 and tl.crank(0) == 0.0 and min(tl.crank(n), 720.0 - tl.crank(n)) < 1e-6
    a, b, c = tl.frame_state(n - 1), tl.frame_state(0), tl.frame_state(1)
    step = c["theta"] - b["theta"]
    assert abs(step - 2.093) < 0.001 and abs(a["theta"] + step - 720.0) < 1e-6, "and frame 0 is the next one"
    assert gate("loop_seam")["cycles"] == 24 and all(v <= tl.STEP_SHARE for v in gate("no_strobe")["share"].values())


def test_say_show_prediction():
    from benchmarks.say_show import say_show

    r = say.predict()
    assert r["status"] == "PASS" and len(say.CLAIMS) == 64, r["problems"]
    events = sum(c["kind"] == "event" for c in say.CLAIMS)
    frozen = [dict(row, state={k: False for k in row["state"]}) for row in say.rows()]
    assert len(say_show(say.CLAIMS, frozen, tl, say.LINES, tl.cards(), tl.FPS)["problems"]) >= events, "events that never happen are caught"


def test_events_happen_on_their_words():
    rows = every_frame()
    for line, word, label, name in ((2, "lean", "B1-heat", "pressed"), (2, "fade", "B2-fade", "fade"), (3, "600", "C2-hp", "at_600"), (4, "work", "D3-work", "full"), (5, "pushes", "E3-return", "pushing"), (6, "opens", "F1-valve", "crack"),
                                    (8, "twice", "H1-twice", "two_bumps"), (8, "release", "H3-release", "release")):
        flips = [b["t"] for a, b in zip(rows, rows[1:]) if a["segment"] == b["segment"] == label and b["events"][name] and not a["events"][name]]
        assert len(flips) == 1 and tl.word_at(line, word) - 0.35 <= flips[0] <= tl.word_end(line, word) + 0.35, (label, name, flips)


FAKES = {
    "a drum that is hot already": ("A2-brake", lambda r: dict(temp=0.8)),
    "a brake that never fades": ("B2-fade", lambda r: dict(force=0.92)),
    "a needle that stays away from its mark": ("C2-hp", lambda r: dict(power=0.5)),
    "arrows that never reach the engine": ("D1-drive", lambda r: dict(front=0.4)),
    "a piston squeezing with its valve open": ("D2-piston", lambda r: dict(theta=500.0 + 20 * r["u"])),
    "a bar that never fills": ("D3-work", lambda r: dict(work=0.3)),
    "air that does not spring": ("E2-spring", lambda r: dict(theta=720.0)),
    "work that is not given back": ("E4-allback", lambda r: dict(work=0.9)),
    "a valve that stays shut": ("F1-valve", lambda r: dict(fitted=0.0, gone=None)),
    "air that pushes back all the same": ("F4-noreturn", lambda r: dict(work=0.4)),
    "a lobe that was there all along": ("G2-cam", lambda r: dict(fitted=1.0)),
    "one bump, not two": ("H1-twice", lambda r: dict(bumps=(r["bumps"][0], 0.0))),
    "a pre-charge on the compression stroke": ("H2-precharge", lambda r: dict(theta=600.0 + 60 * r["u"])),
    "a switch that stays off": ("H4-switch", lambda r: dict(switch=0.0, oil=0.0)),
    "an engine that stands still": ("I3-jake", lambda r: dict(theta=100.0)),
}


@pytest.mark.parametrize("name", FAKES)
def test_a_wrong_picture_fails_its_gate(name):
    label, fake = FAKES[name]
    rows = [dict(r) for r in every_frame()]
    for r in rows:
        if r["segment"] == label:
            r.update(fake(r))
            r["events"] = tl.events(r)
    assert any(p.startswith(label) for p in tl.visible_action(rows)["problems"]), name


# ---------------------------------------------------------------- the engine's motion and its clearances


def test_the_four_strokes():
    assert W.crown_z(0.0) == pytest.approx(-W.GAP) and W.squeezed(0.0) == pytest.approx(1.0) and W.squeezed(180.0) == pytest.approx(0.0)
    assert all(W.lift_exhaust(t) < 1e-9 for t in range(560, 720, 10)), "the normal lobe keeps it shut through compression"
    assert W.lift_exhaust(270.0) > 10 and W.lift_exhaust(720.0) < 1e-9, "after the power stroke, not at the top"
    assert W.lift_release(720.0) > 1.0 and W.lift_precharge(484.0) > 4.0 and W.lift_precharge(600.0) < 1e-9, "the brake's two openings: intake, and the top"
    lobe = [float(W.lift_brake(t)) for t in range(720)]
    assert sum(b > 0.01 >= a for a, b in zip(lobe[-1:] + lobe, lobe)) == 2, "twice a cycle"


@pytest.mark.parametrize("which", ["exhaust", "intake", "brake"])
def test_a_lobe_turns_clear_of_its_rockers_body(which):
    """The exhaust lobe's nose once ran 2.3 mm into the rocker as the valve stood open."""
    cv2 = pytest.importorskip("cv2")
    line = np.asarray(G._rocker_lines(which)[0], np.float32).reshape(-1, 1, 2)
    lobe = W.lobe(which)[::6]
    worst = -math.inf
    for theta in range(0, 720, 6):
        a, q = float(W.cam_turn(theta)), float(W.rocked(which, W.LIFTS[which](theta)))
        P = np.stack([math.cos(a) * lobe[:, 0] + math.sin(a) * lobe[:, 1], -math.sin(a) * lobe[:, 0] + math.cos(a) * lobe[:, 1]], 1) + W.CAM - W.SHAFT
        P = np.stack([math.cos(q) * P[:, 0] + math.sin(q) * P[:, 1], -math.sin(q) * P[:, 0] + math.cos(q) * P[:, 1]], 1)
        worst = max(worst, max(cv2.pointPolygonTest(line, (float(x), float(z)), True) for x, z in P))
    assert worst < -0.4, f"{which}: {worst:.2f} mm"


def test_the_rollers_ride_their_lobes():
    for which in W.LIFTS:
        L = W.lobe(which)
        for theta in range(0, 720, 24):
            a = float(W.cam_turn(theta))
            P = np.stack([math.cos(a) * L[:, 0] + math.sin(a) * L[:, 1], -math.sin(a) * L[:, 0] + math.cos(a) * L[:, 1]], 1) + W.CAM
            gap = np.linalg.norm(P - W.roller_at(which, theta), axis=1).min() - W.ROLLER_R
            assert abs(gap - DP.LIFT) < 0.02, (which, theta, gap)


@pytest.mark.parametrize("press", [0.0, 0.3, 0.7, 1.0])
def test_the_s_cam_holds_both_rollers(press):
    """It touches both shoes' rollers and cuts into neither, wherever the shoes stand."""
    outline = np.array(G.s_cam_outline(720))
    t, off = sim.cam_for(press), -G.shoe_off(G.SHOE_GAP * (1 - press))
    q = G.SHOE_TOP - G.ANCHOR
    top = G.ANCHOR + np.array([math.cos(off) * q[0] + math.sin(off) * q[1], -math.sin(off) * q[0] + math.cos(off) * q[1]]) - (0.0, G.CAM_TOP)
    P = np.stack([math.cos(t) * outline[:, 0] + math.sin(t) * outline[:, 1], -math.sin(t) * outline[:, 0] + math.cos(t) * outline[:, 1]], 1)
    gaps = [np.linalg.norm(P - (x, top[1]), axis=1).min() - G.FOLLOW_R for x in (top[0], -top[0])]
    assert min(gaps) > 0.05 and max(gaps) < 0.20, gaps


def test_the_rods_feet_stay_on_the_six_crank_pins():
    """The six's crank turns the way its rods lean: once it ran backward and the feet left their pins."""
    for theta in (0.0, 95.0, 260.0, 510.0):
        P = sim.engine_pose(dict(tl.REST_STATE, set="engine", theta=theta, fitted=1.0))
        for i, late in enumerate(G.FIRE):
            foot = (P[f"E rod {i + 1}"] @ np.array([0, 0, -W.ROD, 1.0]))[:3]
            a = math.radians(theta - late)
            pin = np.array([G.E_X[i], 0.0, W.CRANK_Z]) + (P["E crank"][:3, :3] @ (G.E_TURN @ (G.M.rot("y", -math.radians(late % 360.0)) @ np.array([0, 0, W.CRANK_R]))))
            assert np.linalg.norm(foot[1:] - pin[1:]) < 0.02 and abs(foot[0] - pin[0]) < 0.02, (theta, i, a, foot, pin)


@pytest.mark.parametrize("name", sorted(sim.SHAPES))
def test_meshes_are_usable(name):
    for key, (V, F) in sim.shape(name).items():
        V = np.asarray(V, float)
        if len(F):
            assert np.isfinite(V).all() and min(map(min, F)) >= 0 and max(map(max, F)) < len(V), (name, key)


def test_flat_faces_are_whole(monkeypatch):
    """The sawn faces once lost their corners and thin webs (black notches round the water rooms), and four water rooms their floor."""
    drawn, ears, floors, face, fill, pocket = [], [], [], M.face, M.fill, M.pocket
    size = lambda P, F: sum(abs(float(M.area(np.asarray(P)[list(f)]))) for f in F)  # noqa: E731

    def spy_fill(outer, holes=()):
        F = fill(outer, holes)
        ears.append((size(np.concatenate([np.asarray(outer, float), *(np.asarray(h, float) for h in holes)]), F), abs(M.area(np.asarray(outer, float))) - sum(abs(M.area(np.asarray(h, float))) for h in holes)))
        return F

    def spy_pocket(outline, a, depth, r=0.0, axis="y"):
        V, F = pocket(outline, a, depth, r, axis)
        last = [f for f in F if len(V) - 1 in f]
        floors.append(len({i for f in last for i in f}) >= 7 and all(sum((k in f) for f in last) == 2 for f in last for k in f if k != len(V) - 1))
        return V, F

    monkeypatch.setattr(M, "face", lambda *a, **k: drawn.append((a[0], a[1])) or face(*a, **k))
    monkeypatch.setattr(M, "fill", spy_fill)
    monkeypatch.setattr(M, "pocket", spy_pocket)
    for made in (G.head, G.block, G.engine_head, G.piston, G.rod, G.spider, G.dash_panel, G.oil_block):
        made()
    assert len(drawn) == 11 and len(floors) > 15 and all(floors), "each floor closed all round"
    assert ears and all(abs(got - want) < 1e-3 * want for got, want in ears)
    rng = np.random.default_rng(81)
    for outline, holes in drawn:
        P = np.asarray(outline, float)
        Q = rng.uniform(P.min(0), P.max(0), (1500, 2))
        open_ = np.minimum.reduce([M.within(h)(Q[:, 0], Q[:, 1]) for h in holes] + [np.full(len(Q), 9.0)]) < 0
        want, got = (M.within(P)(Q[:, 0], Q[:, 1]) < 0) & ~open_, np.zeros(len(Q), int)
        for x0, x1, a, b, c, d in M.pieces(outline, holes):
            u = (Q[:, 0] - x0) / (x1 - x0)
            got += (u >= 0) & (u < 1) & (Q[:, 1] > a + u * (b - a)) & (Q[:, 1] < c + u * (d - c))
        assert got.max() == 1 and (want != (got == 1)).mean() < 0.002


@pytest.mark.parametrize("lift", [0.0, 0.8, 3.0, 8.0, 14.0])
def test_the_valves_stand_clear_in_the_sawn_head(monkeypatch, lift):
    """A port's rim once stood 0.2 mm askew on its seat: a wedge of the sawn face lay across the valve."""
    for side in (1, -1):
        rim = G.ports()[side][1]
        assert abs(rim[0][1] - rim[-1][1]) < 1e-9, "the rim is level"
    drawn, face = [], M.face
    monkeypatch.setattr(M, "face", lambda *a, **k: drawn.append((a[0], a[1])) or face(*a, **k))
    G.head()
    x0, x1, a, b, c, d = np.array(M.pieces(*drawn[0])).T
    V = np.asarray(G.valve(G.TIP)["valve"][0])
    P = np.unique(np.round(np.stack([np.hypot(V[:, 0], V[:, 1]), V[:, 2]], 1), 6), axis=0)
    P = P[np.argsort(P[:, 1], kind="stable")]
    line = np.concatenate([p + (q - p) * np.linspace(0, 1, 30)[:, None] for p, q in zip(P, P[1:])])
    for x, z in np.concatenate([line * (s, 1) + (side * W.VALVE_X, -lift) for side in (1, -1) for s in (1, -1)]):
        u = (x - x0) / (x1 - x0)
        assert not ((u >= 0) & (u <= 1) & (z > a + u * (b - a) + 1e-6) & (z < c + u * (d - c) - 1e-6)).any(), (x, z)


def test_every_part_is_placed_named_and_seated():
    named = {part for _, part in sim.OBJECTS.values()}
    for pair in sim.SEATS:
        assert pair <= named | {"wheels", "truck", "dash cable"}, pair
    for label in ("A1-hook", "A2-brake", "C1-eng", "D1-drive", "D2-piston", "G1-timing", "G2-cam", "H4-switch"):
        st = state(label)
        assert set(sim.pose(st)) <= set(sim.NAMES[st["set"]]), label
    assert "free=" not in (PACKAGE / "render_jake_brake_film.py").read_text() and not hasattr(sim, "free")  # (no part is excused from the contact check)


def test_the_extra_lobe_is_never_in_the_air():
    """It rests, whole, on the shaft's own end from G2's first frame and slides home along it: from its first frame its back stands on the shaft, and it moves one way only."""
    V = G.brake_lobe()["brake lobe"][0]
    seen = []
    for f in range(tl.frame_count()):
        st = tl.frame_state(f)
        if st["segment"] != "G2-cam" or "Brake lobe" not in (P := sim.pose(st)):
            continue
        y = (sim.K * V @ P["Brake lobe"][:3, :3].T + P["Brake lobe"][:3, 3])[:, 1] / sim.K  # (the part's own millimetres)
        on_shaft = min(y.max(), G.SHAFT_ENDS[1]) - max(y.min(), G.SHAFT_ENDS[0])
        assert y.max() > G.SHAFT_ENDS[0] + 5.0 and on_shaft > 0.6, (f, y.min(), y.max())
        seen.append((f, float(y.min()), float(y.max())))
    assert len(seen) > 12 and all(b[2] >= a[2] - 1e-6 for a, b in zip(seen, seen[1:])), seen[:3]
    home = G.LANE["brake"]
    assert abs(seen[-1][1] + seen[-1][2] - 2 * home) < 1e-6 and seen[-1][2] - seen[0][2] > 15.0  # it starts well out (resting on the end) and ends in its lane


def test_the_brake_parts_slide_in_with_the_lobe():
    """G2-cam: the lobe and what it drives (its rocker, its roller, the small piston) rest at the shaft's end from the shot's first frame
    (f858, whole thickness, fitted = G2_WAIT) and slide home together on "gets an extra lobe", seating at f915. They once stood absent
    until f915 and appeared whole in one frame (5.40 % of the picture); every part is shown from the shot's first frame, and takes its way
    home a frame's step at a time."""
    frames = [f for f in range(tl.frame_count()) if tl.frame_state(f)["segment"] == "G2-cam"]
    shown = {}
    for f in frames:
        P = sim.pose(tl.frame_state(f))
        shown[f] = {n: (np.asarray(sim.points(n), float) @ P[n][:3, :3].T + P[n][:3, 3]).mean(0) / sim.K for n in sim.FITTED if n in P}
    first = min(f for f in frames if shown[f])
    assert first == frames[0] and abs(tl.frame_state(first)["fitted"] - tl.G2_WAIT) < 1e-9, "all four rest at the shaft's end from the shot's first frame"
    assert set(shown[first]) == set(sim.FITTED)
    assert all(set(shown[f]) == set(sim.FITTED) for f in frames if f >= first), "none arrives late or drops out"
    steps = {n: [float(np.linalg.norm(shown[b][n] - shown[a][n])) for a, b in zip(frames, frames[1:]) if a >= first] for n in sim.FITTED}
    assert max(max(v) for v in steps.values()) < 5.0, {n: round(max(v), 2) for n, v in steps.items()}
    last = shown[frames[-1]]
    assert abs(last["Brake lobe"][1] - G.LANE["brake"]) < 1.0 and abs(last["Brake rocker"][1] - G.LANE["brake"]) < 1.5
    assert tl.frame_state(frames[-1])["fitted"] == 1.0


def test_a_shot_shows_the_same_parts_from_its_first_frame_to_its_last():
    """Nothing appears or leaves in the middle of a shot: the parts on screen are the same at its first frame and its last.
    G2-cam once went without the brake's lobe, rocker, roller and small piston until f900 and showed all four in one frame (5.40 %
    of the picture in one step). Air, bursts, puffs, chevrons and the chart's bead are marks (graphics), not parts."""
    segs = tl.segments()
    marks = ("graphic", "scenery", "fx")
    shots = {}
    for f in range(tl.frame_count()):
        st = tl.frame_state(f, segs)
        P = sim.pose(st)
        parts = frozenset(n for n in P if n in sim.OBJECTS and sim.OBJECTS[n][1] not in marks)
        shots.setdefault(st["segment"], []).append((f, parts))
    for label, rows in shots.items():
        first = rows[0][1]
        for f, parts in rows[1:]:
            assert parts == first, (label, f, sorted(parts - first), sorted(first - parts))
    assert shots["G2-cam"][0][0] == 858 and set(sim.FITTED) <= shots["G2-cam"][0][1], "all four at the shaft's end on G2's first frame"


def test_every_air_arrow_keeps_to_its_own_cylinder():
    """In the six each cylinder's six arrows keep their own names from one frame to the next. A running count moved them on when a
    neighbour's arrows went, and the blur drew a bar across to another cylinder."""
    seen, frames = 0, 0
    for f in range(tl.frame_count()):
        st = tl.frame_state(f)
        if st["set"] not in ("engine", "line"):
            continue
        P = sim.engine_pose(st)
        used = [k for k in range(sim.ARROWS) if sim.AIR[k] in P]
        if not used:
            continue
        frames += 1
        for k in used:
            x = float(P[sim.AIR[k]][0, 3])
            assert min(range(G.SIX), key=lambda i: abs(x - G.E_X[i])) == k // 6, (f, st["segment"], sim.AIR[k], round(x, 1))
        seen += len(used)
    assert seen > 1000 and frames > 100, (seen, frames)


def test_the_air_is_a_spring_before_the_word():
    """E2-spring: the arrows are wound into the coil before "spring" is said (f501), the piston bounces on them by a fifth of the picture,
    and E3 picks up from the same picture (one frame out of step once read as a jump)."""
    rows = [tl.frame_state(f) for f in range(tl.frame_count())]
    e2 = [r for r in rows if r["segment"] == "E2-spring"]
    e3 = [r for r in rows if r["segment"] == "E3-return"]
    word, end = tl.word_at(5, "spring"), tl.word_end(5, "spring")
    before = [r for r in e2 if r["t"] < word - 1e-9]
    assert before and before[-1]["coil"] > 0.99, "the coil is wound before the word"
    assert all(r["coil"] == 1.0 for r in e2 if word <= r["t"] < end), "and stands whole on the word"
    crown = np.array([float(W.crown_z(r["theta"])) for r in e2])
    assert (crown.max() - crown.min()) * 540.0 / 158.0 > 120.0, "the bounce, at the shot's own scale (540 wide)"
    during = np.array([float(W.crown_z(r["theta"])) for r in e2 if word <= r["t"] < end])
    assert during.max() - during.min() > 15.0, "and the piston still moves while the word is said"
    a, b = e2[-1], e3[0]
    assert abs(a["theta"] - b["theta"]) < 1.0 and abs(a["coil"] - b["coil"]) < 0.01 and a["up"] == b["up"], "E3 picks up where E2 left"


def test_no_running_fit_is_declared_at_the_bench():
    """On the bench nothing needs a gap declared: the play drawn between the piston and its bore is inside what the check takes for touching
    (0.5 mm of the scene), and a wider one still fails it. The road shows the truck alone since the hook's fix: no engine stands over its hood."""
    assert sim.JOINTS == () and all(sim.joints(state(label)) == () for label in ("A1-hook", "C1-eng", "D1-drive", "I4-loop"))
    parts, near = ["engine liners", "engine piston"], {("engine liners", "engine piston"): 0.16 * sim.K}
    assert part_contact.judge(parts, near, (), ["engine liners"]) == []
    assert part_contact.judge(parts, {("engine liners", "engine piston"): 0.003}, (), ["engine liners"]), "and a wider one still fails"
    for label in ("A1-hook", "I4-loop"):
        P = sim.pose(state(label))
        assert P and set(P) <= set(sim.TRUCK) and not any(n in sim.OBJECTS or n == "Panel" for n in P), label  # (the truck alone on the road)
        assert 0 < sum(n.startswith("Truck wheel ") for n in P) < len(P)


# ---------------------------------------------------------------- the shared detail package


def test_the_detail_package_is_used_from_the_start():
    """Its materials, parts, garage and sizes; this film makes no metal of its own beside them."""
    made, geom, render = source("jake_brake_set"), source("jake_brake_geom"), source("render_jake_brake_film")
    for material in ("cast_iron", "turned_steel", "tempered_steel", "plated_steel", "sawn_steel", "aged_bronze", "aged_brass", "tool_chest_paint", "hose"):
        assert f"DL.{material}(" in made, material
    for part in ("hex_bolt", "socket_cap_screw", "washer", "snap_ring", "coil_spring", "circle"):
        assert f"DG.{part}(" in geom and callable(getattr(DG, part)), part
    assert "DD.build(" in made and sim.K == DP.UNIT == 0.0025 and "DP.UNIT" in source("jake_brake_sim") + made and G.LIFT == DP.LIFT
    for name in ("params", "geom", "look", "props", "gpu_guard"):
        assert f'"../detail/{name}"' in render, f"a change of detail/{name}.py has to change the film's own hash"
    assert not re.search(r"from benchmarks\.(hyperflash|open_diff|torque_converter)", made + geom + render)


def test_every_metal_is_held_on_one_side_of_the_mirrors_threshold():
    """look.steady() runs on every material of the file, after the realism layer's wear has touched their roughness and before a frame is drawn."""
    src = source("render_jake_brake_film")
    build = src[src.index("def build("):src.index("def film_light(")]
    held = 'ctx["steady"] = {mt.name: n for mt in bpy.data.materials for n in [DL.steady(mt)] if n}'
    assert build.index("TS.build(sets)") < build.index("RL.upgrade(") < build.index(held) < build.index("GG.guard_after_reset(sc)")
    assert 'world="keep"' in build and '"steadied": sorted(ctx["steady"])' in src, "and the run says which ones it was"


def test_the_air_in_the_port_is_arrows_not_a_stream():
    """Thirty-six arrows once went out through the port in 0.6 s, one on top of the other, and read as poured water. They go in two files, a
    whole arrow clear of one another, and move less than half of their distance a frame (or the stream would seem to run backward)."""
    segs, seen = tl.segments(), 0
    for f in range(0, tl.frame_count()):
        st = tl.frame_state(f, segs)
        if st["set"] != "cyl" or (st["gone"] in (None, 0.0) and st["stage"] != "fill"):
            continue
        P = np.array([p for _, p, _, s, _ in sim.arrows(st) if p[2] > 14.0])
        if len(P) > 1:
            gap = np.linalg.norm(P[:, None] - P[None], axis=-1) + 99.0 * np.eye(len(P))
            assert gap.min() > 14.0, (f, st["segment"], round(float(gap.min()), 1))
            seen += 1
    assert seen > 100
    assert 1 / (tl.FPS * sim.APART_S) < 0.36, "a third of their distance a frame"
    assert sorted(k for _, k, _ in sim._files()) == sorted(2 * list(range(sim.ARROWS // 2)))


def test_what_shines_is_declared():
    made = source("jake_brake_set")
    lists = {k: re.findall(r'"([^"]+)"', re.search(rf"^{k} = \((.*?)\)  #", made, re.M).group(1)) for k in ("GLOWS", "HAZED")}
    assert lists["GLOWS"] == ["Air arrows", "Hot drum iron", "Hot brake lining", "Brake lobe steel", "Oil way", "Dial band", "Work column"]
    assert "if n not in GLOWS + HAZED" in made and "if TS.stray_emitters() or TS.lit_text():\n        raise SystemExit(" in source("render_jake_brake_film"), "and the renderer stops at any other"
    for name in lists["GLOWS"]:
        assert f'"{name}"' in made.replace(re.search(r"^GLOWS.*$", made, re.M).group(0), ""), f"{name} is a material of the set"
    assert not re.search(r"mantaflow|fluid_type|FLUID|bpy\.ops\.fluid|particle_system", "".join(p.read_text() for p in PACKAGE.glob("*.py"))), "no fluid, no particles"


def test_nobody_is_in_the_picture():
    names = " ".join([*sim.OBJECTS, *(part for _, part in sim.OBJECTS.values()), *sim.GROUPS]).lower()
    assert not re.search(r"\b(hand|glove|finger|foot of|person|driver|pedal|boot|arm rest|water|liquid|smoke|spark|flame)\b", names)


# ---------------------------------------------------------------- the renderer and the graphics card


def test_renderer_reads_without_blender():
    from benchmarks.jake_brake import render_jake_brake_film as R

    assert len(R.sources_sha()) == 64 and R.tl is tl
    hashed = {Path(f).name for f in R.SOURCES}
    drawn = "".join(source(n) for n in ("render_jake_brake_film", "jake_brake_set", "jake_brake_geom", "jake_brake_sim", "jake_brake_road"))
    used = set(re.findall(r"^\s*from benchmarks(?:\.\w+)? import (\w+)", drawn, re.M)) | set(re.findall(r"^\s*from benchmarks\.\w+\.(\w+) import", drawn, re.M)) | set(re.findall(r"^from \. import (\w+)", drawn, re.M))
    assert {"door_real", "gpu_guard", "jake_brake_mesh", "jake_brake_motion"} <= used <= hashed | {"part_contact", "say_show", "hook_gate"}, used - hashed
    assert not hashed & {"jake_brake_overlay", "assemble_jake_brake_film", "jake_brake_sfx"}, "what is laid over a frame later is not in it"
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))


def test_look_is_the_quality_tier():
    from benchmarks.jake_brake.render_jake_brake_film import DAYLIGHT
    from benchmarks.realism.params import quality_report

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]


def test_the_renderer_keeps_the_cards_order():
    assert GG.check_renderer_gpu_order((PACKAGE / "render_jake_brake_film.py").read_text()) == []
    src = source("render_jake_brake_film")
    last = src[src.index("def build("):src.index("def film_light(")].rstrip().splitlines()
    assert last[-2].strip() == 'ctx["cards"] = GG.guard_after_reset(sc)' and last[-1].strip() == "return ctx", "the last thing build() does"
    assert "GG.device_record(ctx)" in src and "force_gpu(" not in re.sub(r"GG\.force_gpu\(", "", src), "nobody's copy: the shared guard"


@pytest.mark.parametrize("a,b", [('ctx["cards"] = GG.guard_after_reset(sc)', 'ctx["cards"] = []'), ("GG.require_gpu(ctx[\"cards\"])", "pass")])
def test_a_lost_guard_is_found(a, b):
    src = source("render_jake_brake_film")
    assert a in src and GG.check_renderer_gpu_order(src.replace(a, b)) != []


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
def test_a_graphics_card_is_taken_again_after_a_reset(kinds, want):
    cards, prefs, sc = scene(*kinds)
    assert GG.force_gpu(sc, prefs) == [f"{want} device"] and sc.cycles.device == "GPU" and [d.type for d in cards if d.use] == [want]
    sc.cycles.device, cards.compute_device_type = "CPU", "NONE"  # (what read_factory_settings and render_setup leave behind)
    assert GG.card_problems(sc, prefs), "forgotten"
    assert GG.guard_after_reset(sc, prefs) == [f"{want} device"] and GG.card_problems(sc, prefs) == []
    assert GG.require_gpu([f"{want} device"]) == [f"{want} device"]
    record = GG.device_record(dict(sc=sc, cards=[f"{want} device"], profile="film"))
    assert record["device"] == "GPU" and record["cards"] == [f"{want} device"] and {"denoiser", "noise_threshold", "adaptive_min_samples", "profile"} <= set(record)


def test_without_a_card_the_cpu_keeps_the_work_unless_one_was_asked_for():
    cards, prefs, sc = scene("CPU")
    assert GG.force_gpu(sc, prefs) == [] == GG.guard_after_reset(sc, prefs) and sc.cycles.device == "CPU"
    for none in ([], None):
        with pytest.raises(SystemExit):
            GG.require_gpu(none)


class Reached(Exception):
    """main() came to the first frame."""


@pytest.mark.parametrize("light", [False, True])
@pytest.mark.parametrize("cards", [[], ["RTX device"]])
@pytest.mark.parametrize("asked", [False, True])
def test_a_rented_card_that_is_not_there_ends_the_run(asked, cards, light, monkeypatch, tmp_path):
    from benchmarks.jake_brake import render_jake_brake_film as R

    def force(sc, preferences=None):
        sc.cycles.device = "GPU" if cards else "CPU"
        return list(cards)

    def first_frame(*args):
        raise Reached

    sc = NS(cycles=NS(device="CPU", samples=0), render=NS())
    monkeypatch.setattr(R, "build", lambda *a, **k: dict(sc=sc, cards=[], steady={}, emitters=[], realism=NS(R=None)))
    monkeypatch.setattr(R.GG, "force_gpu", force)
    monkeypatch.setattr(R, "render_one", first_frame)
    monkeypatch.setattr("sys.argv", ["blender", "-b", "--", "--out", str(tmp_path / "out"), *["--require-gpu"] * asked, *["--film-light"] * light])
    with pytest.raises(SystemExit if asked and not cards else Reached):
        R.main()
    assert not list((tmp_path / "out").iterdir()), "no frame, no record"


def test_a_film_off_the_wrong_device_fails(monkeypatch):
    from benchmarks.jake_brake import assemble_jake_brake_film as film

    def rows(*pairs):
        return [dict(frame=i, parts=[dict(realism=dict(device=d, cards=c))]) for i, (d, c) in enumerate(pairs)]

    assert film.devices(rows(("GPU", ["x"]), ("GPU", ["x"])), "GPU")["status"] == "PASS"
    for bad, planned in (([("GPU", ["x"]), ("CPU", [])], "GPU"), ([("CPU", []), ("CPU", [])], "GPU"), ([("GPU", [])], None), ([(None, [])], None), ([], "GPU")):
        assert film.devices(rows(*bad), planned)["status"] == "FAIL", bad
    for ci, want in (("true", "CPU"), ("", "GPU")):
        monkeypatch.setenv("GITHUB_ACTIONS", ci)
        assert film.planned_device() == want


# ---------------------------------------------------------------- words on the picture, and sound


@functools.lru_cache(maxsize=None)
def burned():
    from benchmarks.jake_brake import assemble_jake_brake_film as film

    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    return audio, film.captions_ass(audio, (tl.AUDIO_DIR / "film.ass").read_text())


def test_captions_fit_and_carry_no_dash():
    from benchmarks.identity import captions
    from benchmarks.jake_brake import jake_brake_overlay as ov

    audio, text = burned()
    r = ov.caption_check(audio, text)
    assert r["status"] == "PASS" and r["widest_px"] <= captions.MAX_LINE_PX == 900, r
    assert not any(c in " ".join(say.LINES) + text for c in "\u2014\u2013\u2012\u2015")
    rows = ov.caption_lines(text)
    assert rows and all(1 <= len(c) <= 2 for c in rows)
    assert not any(row.strip() in ("-", ",", ".") or row.startswith(("-", ",")) or row.rstrip().endswith("-") for c in rows for row in c), "no mark stands alone, none hangs at a row's end"


@pytest.mark.parametrize("spoil,problem", [(lambda t, w: t.replace(w, w + "\u2014", 1), "dash"), (lambda t, w: t.replace(w, w + " and a great many more words than one row can hold", 1), "px"),
                                           (lambda t, w: t.replace(w, w + r"\N\N" + w, 1), "row"), (lambda t, w: t.replace(w, "Jake", 1), "before the last line"), (lambda t, w: t.replace(w, "lorry", 1), "word for word")])
def test_a_broken_caption_fails(spoil, problem):
    from benchmarks.jake_brake import jake_brake_overlay as ov

    audio, text = burned()
    word = next(row for c in ov.caption_lines(text) for row in c).split()[-1]
    head, _, events = text.partition("[Events]")
    r = ov.caption_check(audio, head + "[Events]" + spoil(events, word))
    assert r["status"] == "FAIL" and any(problem in p for p in r["problems"]), r["problems"]


def test_only_cards_and_captions_are_written():
    from benchmarks.jake_brake import assemble_jake_brake_film as film
    from benchmarks.jake_brake import jake_brake_overlay as ov

    r = film.text_on_screen()
    assert r["status"] == "PASS", r["problems"]
    assert {c["text"] for c in tl.cards()} == {"600 BRAKING HP", "BRAKE FADE", "SPRING BACK", "EXHAUST VALVE", "NET LOSS", "DEDICATED CAM LOBE", "PRE-CHARGE", "3 BRAKING STAGES", "COMPRESSION-RELEASE ENGINE BRAKE", "JAKE BRAKE"}
    assert {c["sub"] for c in tl.cards()} == {None, "CUMMINS X15 \u00b7 2,100 RPM"}
    for words in ("JACOBS", "OFF", "600"):
        with pytest.raises(ValueError):
            ov.card_rows(words, None)
    for c in tl.cards():
        rows = ov.card_rows(c["text"], c["sub"])
        assert all(ov._font(px).getlength(w) <= ov.CARD_MAX_W + 1 for w, px, _ in rows) and 100 < min(y for *_, y in rows) and max(y for *_, y in rows) < 400


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.jake_brake import jake_brake_overlay as ov
    from benchmarks.jake_brake import silent_review as review

    im = Image.new("RGB", (270, 480), (90, 86, 80))
    for s in tl.segments():
        assert ov.frame(im, [], state(s["label"], 0.96), {}, im).size == im.size
    assert ov.adjacent_picture([], state("A1-hook")) is None and callable(review.picture)


def test_the_silent_review_writes_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.jake_brake import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("a card in the silent review"))
    review.picture(Image.new("RGB", review.SIZE, (80, 80, 80)), tl.frame_state(0))


def test_the_audio_is_the_frozen_take():
    audio = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    capture = json.loads((tl.AUDIO_DIR / "capture/capture.json").read_text())
    assert [b["text"] for b in capture["beats"]] == SCRIPT and {b["rate"] for b in capture["beats"]} == {"-8%"} and {b["voice"] for b in capture["beats"]} == {"en-US-AndrewNeural"}
    assert all(hashlib.sha256((tl.AUDIO_DIR / f"capture/beat_{i:02d}.mp3").read_bytes()).hexdigest() == b["audio_sha256"] for i, b in enumerate(capture["beats"], 1))
    assert [build_audio.spoken_text(line) for line in SCRIPT] == say.LINES == [b["narration_en"] for b in audio["beats"]]
    assert hashlib.sha256((tl.AUDIO_DIR / "narration.wav").read_bytes()).hexdigest() == audio["narration_sha256"]
    assert all((tl.AUDIO_DIR / f"voice_{i:02d}.wav").exists() for i in range(1, 10))
    assert build_audio.REST == {1: 0.13}, "a rest before the twist, and no word added"


def test_sound_cues_sit_on_the_picture():
    from benchmarks.jake_brake import jake_brake_sfx as sfx

    labels, plan = {s["label"] for s in tl.segments()}, PLAN.read_text()
    assert set(sfx.CUES) == labels and all(f"| {k} | {v} |" in plan for k, v in sfx.CUES.items())
    assert sfx.SCENE_DUCK_DB <= -8 and sfx.HIT_DUCK_DB <= -16
    assert not re.search(r"\.(wav|mp3|ogg|flac)[\"']", re.sub(r'"[\w-]*(mix|sfx|narration)[\w-]*\.wav"', "", source("jake_brake_sfx"))), "nothing downloaded: every sound is made"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_every_word_stands_over_the_sound(tmp_path):
    from benchmarks.jake_brake import jake_brake_sfx as sfx

    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.film_seconds())
    assert r["word_margins"]["under_6db_mean"] == [], r["word_margins"]
    assert r["speech_over_effects_db_min"] >= 8
    assert -16.5 <= r["mix_lufs"] <= -13.5 and r["mix_true_peak_dbfs"] <= -1.0


# ---------------------------------------------------------------- files, requests, workflow


def test_assets_are_pinned_listed_and_used():
    plan = PLAN.read_text()
    used = "".join(p.read_text() for p in (PACKAGE / "jake_brake_set.py", PACKAGE / "jake_brake_road.py", *(ROOT / "benchmarks" / p for p in (
        "synchronizer/sync_set.py", "turbocharger/turbo_set.py", "tanker_baffles/tanker_set.py", "tanker_baffles/tanker_road.py", "detail/look.py", "detail/props.py", "wheel_off/wheel_world.py"))))
    assert "CC0" in assets.LICENSE and f"{assets.SKY}_4k.exr" in assets.PINS
    for name, sha in assets.PINS.items():
        assert re.fullmatch(r"[0-9a-f]{64}", sha) and assets.url(name).startswith("https://dl.polyhaven.org/")
        assert sha in plan and Path(name).name in plan, name
        if name.endswith(".jpg"):
            assert re.fullmatch(r"(.+?)_(diff|nor_gl|rough)_2k", Path(name).stem).group(1) in used, f"{name} is fetched but never used"
    assert "Mozilla/5.0 (compatible; asset-fetch/1.0)" == assets.AGENT, "a generic client name: nothing about the owner goes out"


def test_the_still_check_asks_for_this_cut():
    request = json.loads((EXPERIMENTS / "still-check-request.json").read_text())
    if request["renderer"].endswith("render_jake_brake_film.py"):
        assert {f for f, _ in tl.still_frames()} <= set(request["frames"]) <= set(range(tl.frame_count()))
        assert request["prepare"] == ["benchmarks.jake_brake.jake_brake_assets"] and request["fx"] is True and request["trees"] is False
        assert request["samples"] == 8 and request["board_shards"] == 4 and not request.get("stills_only", False)


def test_the_review_stills_are_this_cuts():
    from benchmarks.jake_brake import review_request as rr

    assert set(rr.shots()) == {s["label"] for s in tl.segments()} and set(rr.boundary()) <= set(range(tl.frame_count()))
    jobs = rr.plan(rr.STILLS_PATH, dict(stills=sorted({f for f, _ in tl.still_frames()}), res_scale=0.5, samples=32))
    assert jobs["film"] is False and jobs["samples"] == 32 and jobs["res_scale"] == 0.5
    with pytest.raises(ValueError):
        rr.plan("examples/experiments/jake-brake-film-request.json", {})
    path = ROOT / rr.STILLS_PATH
    if path.exists():
        request = json.loads(path.read_text())
        frames = rr.stills(request)
        assert {tl.frame_state(f)["segment"] for f in frames} == set(rr.shots()) and request["samples"] == 32 and request["res_scale"] == 0.5
        assert set(range(tl.frame_count() - 3, tl.frame_count())) | {0, 1, 2} <= set(frames), "the loop can be measured"


def push_paths() -> list[str]:
    head = FLOW.read_text().split("\njobs:")[0]
    return re.findall(r"^      - (\S+)$", head[head.index("    paths:"):head.index("  workflow_dispatch:")], re.M)


def test_no_push_can_start_the_film():
    """EP.78 and EP.79: pushing the approval woke the film's workflow and ran hours of full-size frames on the CPU runners. Here a push knows
    only the three reviews, and the film opens by hand alone."""
    w = FLOW.read_text()
    assert w.startswith("name: EP81 jake brake (silent review or approved film)\n")
    assert push_paths() == [f"examples/experiments/jake-brake-{k}.json" for k in ("silent-review", "review-stills", "review-reel")]
    assert "film-request.json" not in " ".join(push_paths()) and "level-c" not in " ".join(push_paths())
    head = w.split("\njobs:")[0]
    asked = head[head.index("workflow_dispatch:"):]
    assert re.search(r"film_request:\n(?:\s+.*\n)*?\s+type: boolean\n(?:\s+.*\n)*?\s+default: false", asked)
    assert "FILM_REQUEST: ${{ github.event_name == 'workflow_dispatch' && inputs.film_request == true }}" in w
    final = w[w.index("\n  final:"):]
    gate_ = re.search(r"^    if: (.+)$", final, re.M).group(1)
    assert "github.event_name == 'workflow_dispatch'" in gate_ and "inputs.film_request == true" in gate_ and "needs.plan.outputs.film == 'true'" in gate_
    for job in ("review-reel", "review-stills", "silent-review"):
        assert "needs.plan.outputs.film == 'false'" in re.search(r"^    if: (.+)$", w[w.index(f"\n  {job}:"):], re.M).group(1)


class Git:
    """A push or a run by hand, as the plan step reads it from git and gh."""

    def __init__(self, event, changed, files=(), run=None, by_hand=False):
        self.event, self.changed, self.files, self.run, self.by_hand = event, list(changed), dict(files), run or {}, by_hand

    def __call__(self, args, text=True):
        if args[0] == "gh":
            return json.dumps({"artifacts": [dict(name="ep81-silent-review", expired=False), dict(name="still-check", expired=False)]} if "/artifacts" in args[2] else self.run)
        if args[1] == "rev-parse":
            return {"HEAD^": "v" * 40, "v" * 40 + "^": "a" * 40}[args[2]]
        if args[1] == "show":
            return json.dumps(self.files[args[2].partition(":")[2]])
        names = [c for c in self.changed if "--" not in args or c in args[args.index("--") + 1:]]
        if list(args[3:5]) == ["a" * 40, "v" * 40]:
            names = ["docs/episodes/ep81-level-c.json"]
        return "\n".join(names)


def run_plan(git, monkeypatch, tmp_path) -> str:
    """The workflow's own plan step, run here with a made-up git and gh: what it prints for the jobs behind it."""
    import contextlib
    import io
    import subprocess

    w = FLOW.read_text()
    code = w[w.index("python3 - <<'PY' >> \"$GITHUB_OUTPUT\"") :].split("\n", 1)[1].split("\n          PY\n")[0]
    code = "\n".join(line[10:] for line in code.splitlines())
    for name, data in git.files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(json.dumps(data))
    monkeypatch.chdir(tmp_path)
    for k, v in dict(EVENT=git.event, FILM_REQUEST=str(git.by_hand).lower(), BEFORE="b" * 40, GITHUB_REF="refs/heads/ep81-jake-brake", GITHUB_REPOSITORY="x/y", GH_TOKEN="").items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(subprocess, "check_output", git)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(code, "plan step", "exec"), {"__name__": "__main__"})  # noqa: S102  (the repository's own file)
    return out.getvalue()


FILM, VERDICT = "examples/experiments/jake-brake-film-request.json", "docs/episodes/ep81-level-c.json"
STILLS = "examples/experiments/jake-brake-review-stills.json"
TEXT = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
APPROVED = {FILM: dict(film=True, approved_review_run=42, approved_review_sha="a" * 40),
            VERDICT: dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=TEXT, review_sha256=hashlib.sha256(TEXT.encode()).hexdigest())}
REVIEW_RUN = dict(conclusion="success", head_branch="ep81-jake-brake", head_sha="a" * 40, path=".github/workflows/ep81-jake-brake-film.yml", id=42)


def test_the_plan_step_opens_the_film_by_hand_only(monkeypatch, tmp_path):
    films = run_plan(Git("workflow_dispatch", [FILM], APPROVED, REVIEW_RUN, by_hand=True), monkeypatch, tmp_path)
    assert "film=true" in films and "res_scale=1" in films and "review=false" in films


def test_the_plan_step_plans_a_review_on_a_push(monkeypatch, tmp_path):
    out = run_plan(Git("push", [STILLS], {STILLS: dict(stills=[0, 1, 1341], res_scale=0.5, samples=32)}), monkeypatch, tmp_path)
    assert "film=false" in out and "stills=true" in out and "res_scale=0.5" in out


@pytest.mark.parametrize("name,git", {
    "the film's request pushed": Git("push", [FILM], APPROVED, REVIEW_RUN),
    "the verdict pushed": Git("push", [VERDICT], APPROVED, REVIEW_RUN),
    "both pushed with a review's request": Git("push", [FILM, VERDICT, STILLS], {**APPROVED, STILLS: dict(stills=[0], res_scale=0.5, samples=32)}, REVIEW_RUN),
    "a push that says it was started by hand": Git("push", [FILM], APPROVED, REVIEW_RUN, by_hand=True),
    "by hand without the tick": Git("workflow_dispatch", [FILM], APPROVED, REVIEW_RUN),
    "by hand after a review that failed": Git("workflow_dispatch", [FILM], APPROVED, dict(REVIEW_RUN, conclusion="failure"), by_hand=True),
    "by hand on another commit's review": Git("workflow_dispatch", [FILM], APPROVED, dict(REVIEW_RUN, head_sha="c" * 40), by_hand=True),
    "by hand with other changes in the request's commit": Git("workflow_dispatch", [FILM, "benchmarks/jake_brake/jake_brake_set.py"], APPROVED, REVIEW_RUN, by_hand=True),
    "by hand on a rejection": Git("workflow_dispatch", [FILM], {**APPROVED, VERDICT: dict(APPROVED[VERDICT], verdict="반려")}, REVIEW_RUN, by_hand=True),
}.items(), ids=lambda v: v if isinstance(v, str) else "")
def test_the_plan_step_refuses(name, git, monkeypatch, tmp_path):
    with pytest.raises((ValueError, AssertionError)):
        run_plan(git, monkeypatch, tmp_path)


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.jake_brake.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == VERDICT
    args = ["a" * 40, FILM, REVIEW_RUN, [dict(name="ep81-silent-review", expired=False)], tl.frame_count(), APPROVED[VERDICT], VERDICT_PATH]
    assert delivery_request(APPROVED[FILM], *args)["film"] is True
    for bad in (dict(film=False), dict(samples=32), dict(res_scale=0.5), dict(approved_review_run=7), dict(approved=True)):
        with pytest.raises(ValueError):
            delivery_request({**APPROVED[FILM], **bad}, *args)
    with pytest.raises(ValueError):
        delivery_request(APPROVED[FILM], *args[:2], dict(REVIEW_RUN, head_branch="ep80-hyperflash"), *args[3:])
    monkeypatch.setattr(tl, "estimated", lambda: True)
    with pytest.raises(ValueError, match="recorded narration"):
        delivery_request(APPROVED[FILM], *args)


def test_stage_one_asks_for_no_film():
    """This round ends before the silent review: none of these is on disk unless the producer has asked for it after an approval."""
    for name in ("jake-brake-film-request",):
        if (EXPERIMENTS / f"{name}.json").exists():
            assert (ROOT / VERDICT).exists(), "a film's request without a verdict"
    w = FLOW.read_text()
    assert all(f"examples/experiments/{name}.json" in w for name in (*STAGE_2, "jake-brake-review-stills"))


def test_workflow_and_docs():
    w = FLOW.read_text()
    assert "branches: [ep81-jake-brake]" in w and "render_jake_brake_film.py" in w and "benchmarks/jake_brake/assemble_jake_brake_film.py" in w
    names = re.findall(r"name: ((?:ep81|jake)[\w-]*)", w)
    assert {"ep81-review-stills", "ep81-silent-review", "ep81-review", "ep81-film-final"} <= set(names)
    assert not re.search(r"synchronizer|sync_|ep79-|ep80|tanker|baffle", re.sub(r"\(EP\.78, EP\.79\)", "", w), re.I)
    for name in ("still-check", "andrew-narration"):
        assert "'ep81-jake-brake'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = PLAN.read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and all(f"## {h}" in plan for h in ("Decisions", "Assets", "Sound", "Review log", "Not done"))
    assert "First frame:" in plan and "steady()" in plan and "Not claimed." in plan
    for path in (PLAN, FACTS):
        for link in re.findall(r"\]\((\.\./[^)]+)\)", path.read_text()):
            assert (path.parent / link).exists(), link
