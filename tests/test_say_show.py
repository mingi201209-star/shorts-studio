"""Public EP.71 as a negative control and a moving, correctly framed positive control."""

import json
import math
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from benchmarks import say_show as ss
from benchmarks import say_show_overlay as overlay
from benchmarks.open_diff import diff_say_show as diff
from benchmarks.say_show import claim

WORDS = SimpleNamespace(word_at=lambda *_: 0.1, word_end=lambda *_: 0.65)
PAIR = ("left", "right")
CARD = "SPIN + ORBIT"
CLAIMS = [
    claim(1, "spin", "spin", ("left",), card=CARD),
    claim(1, "orbit", "orbit", ("left",), card=CARD),
    claim(1, "both", "mark", PAIR, mark="ring"),
    claim(1, "faster", "contrast", PAIR),
]


def scene(n=22):
    rows = []
    for f in range(n):
        t = f / 24
        x, y = 540 + 250 * math.cos(t * 2), 960 + 250 * math.sin(t * 2)
        objects = {}
        for name, rate in zip(PAIR, (180, 90)):
            a = math.radians(rate * t)
            objects[name] = {
                "centre": (x, y),
                "marker": (x + 50 * math.cos(a), y + 50 * math.sin(a)),
                "axis": (540, 960),
                "size": (200, 200),
                "inside": 0.9,
                "visible": 0.8,
                "face": 0.8,
                "drawn_rate": rate,
                "true_rate": rate,
            }
        rows.append(
            {
                "frame": f,
                "t": t,
                "segment": "shot",
                "objects": objects,
                "marks": [
                    {"on": name, "kind": "ring", "since": 0.125, "size": 115} for name in PAIR
                ]
                if f >= 3
                else [],
                "state": {"gap_m": int(f >= 3), "slip": 0.15, "body_px_s": 4},
                "trails": {"skid": {"px": 160}, "left": {"px": 10 * f}, "right": {"px": 8 * f}},
            }
        )
    return rows


def turn(rows, name, rates):
    """Give a part these rates and a marker that really moves at them."""
    angle = 0.0
    for r, rate in zip(rows, rates):
        o = r["objects"][name]
        angle += math.radians(rate) / 24
        x, y = o["centre"]
        o.update(
            drawn_rate=rate,
            true_rate=rate,
            marker=(x + 90 * math.cos(angle), y + 90 * math.sin(angle)),
        )


def judge(rows, claims=CLAIMS, level="B"):
    return ss.say_show(
        claims, rows, WORDS, ["Spin and orbit both faster."], [{"text": CARD}], level=level
    )


def check(kind, rows, pair=False, **kwargs):
    return ss.say_show(
        [claim(1, "here", kind, PAIR if pair else PAIR[:1], **kwargs)],
        rows,
        WORDS,
        ["Here."],
        [],
        level="B",
    )["status"]


def test_published_regression():
    result = diff.predict()
    json.dumps(result)
    assert result["visibility"] == "UNMEASURED"
    bad = {c["segment"]: c for c in result["claims"] if c["status"] == "FAIL"}
    assert set(bad) == {
        "G2-speeds",
        "H2-torque",
        "G1-pin",
        "E3-orbit",
        "C2-free",
        "F3-together",
        "H3-spin",
        "H4-stuck",
        "E2-teeth",
        "D1-split",
        "B3-arc",
        "B4-scrub",
    }
    assert any("growing" in n for n in bad["B3-arc"]["need"])
    assert any("truth" in n for n in bad["G2-speeds"]["need"])
    assert bad["G1-pin"]["measured"]["objects"]["spider"]["degrees"] == 0
    assert bad["B4-scrub"]["measured"]["skid_px"] == 0
    assert any(
        c["segment"] == "A1-hook" and c["kind"] == "contrast" and c["status"] == "PASS"
        for c in result["claims"]
    )
    assert {"D3-side", "E1-spider", "F1-carrier", "F2-sweep", "I1-reveal"} <= {
        c["segment"] for c in result["claims"] if c["status"] == "PASS"
    }
    for c in result["claims"]:
        if c["segment"] == "H2-torque" and c["kind"] == "truth":
            right = c["measured"]["objects"]["right gear"]
            assert right["true_rate"] == 0 < right["drawn_rate"]


@pytest.mark.parametrize(
    "change", ["orbit", "late", "rear", "swap", "delete", "occluded", "one mark"]
)
def test_mutations(change):
    rows = scene()
    assert judge(rows)["status"] == "PASS"
    claims = CLAIMS.copy()
    if change == "delete":
        claims.pop(1)
    for r in rows:
        a, b = (r["objects"][n] for n in PAIR)
        if change == "orbit":
            a["centre"] = (790, 960)
        elif change == "late":
            for m in r["marks"]:
                m["since"] += 0.5
        elif change == "rear":
            a["face"] = 0.1
        elif change == "swap":
            r["objects"] = {"left": b, "right": a}
        elif change == "one mark":
            r["marks"] = r["marks"][:1]
        elif change == "occluded":
            a["visible"] = None
    assert judge(rows, claims)["status"] == "FAIL"
    if change == "occluded":
        assert judge(rows, level="A")["status"] == "PASS"


def test_import_and_rule():
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, benchmarks.say_show, benchmarks.open_diff.diff_say_show; assert 'bpy' not in sys.modules",
        ],
        check=True,
    )
    for name in ("open_diff", "hood_latch", "brake_squeal"):
        assert ss.say_show_rule(f"benchmarks/{name}/render.py", None)["status"] == "SKIP"
    for r in (None, {}, {"status": "SKIP"}, judge(scene(), level="A")):
        assert ss.say_show_rule("benchmarks/new/render.py", r)["status"] == "FAIL"
    assert ss.say_show_rule("benchmarks/new/render.py", judge(scene()))["status"] == "PASS"


def test_coverage():
    for word in [
        "spin",
        "spins",
        "spinning",
        "turn",
        "travels",
        "scrub",
        "split",
        "lock",
        "mesh",
        "carry",
        "sweeps",
        "drive",
        "driving",
        "speed",
        "slows",
    ]:
        assert ss.coverage([claim(1, word, "visible", PAIR)], [word], [])
    assert ss.coverage([claim(1, "turn", "spin", PAIR)], ["Turn then turn."], [])
    assert ss.coverage([claim(1, "wheel", "visible", PAIR)], ["Wheel. Gear."], [])
    assert ss.coverage(CLAIMS[:1], ["Spin"], [{"text": CARD}])
    e = claim(1, "why", "exempt", (), why="question")
    assert not ss.coverage([e, e], ["Why?"], [])
    assert ss.coverage([e, e, e], ["Why?"], [])
    assert ss.coverage([dict(e, why="")], ["Why?"], [])


@pytest.mark.parametrize(
    ("key", "good", "bad"),
    [
        ("inside", 0.70, 0.699),
        ("visible", 0.50, 0.499),
        ("face", 0.35, 0.349),
        ("size", (108, 108), (108, 107)),
        ("size", (108, 108), (107, 108)),
        ("drawn_rate", 198, 199),
        ("drawn_rate", 162, -180),
    ],
)
def test_boundaries(key, good, bad):
    rows = scene(6)
    for r in rows:
        r["objects"]["left"][key] = good
    assert check("spin", rows) == "PASS"
    rows[3]["objects"]["left"][key] = bad
    assert check("spin", rows) == "FAIL"


def test_run_and_marker():
    rows = scene(6)
    for i, r in enumerate(rows):
        o = r["objects"]["left"]
        o.update(centre=(70 * i, 0), marker=(75 * i, 0))
    assert check("spin", rows) == "PASS"
    assert check("spin", rows[:5]) == "FAIL"
    assert check("spin", rows[:3] + scene(7)[4:]) == "FAIL"
    rows[-1]["segment"] = "cut"
    assert check("spin", rows) == "FAIL"
    rows[-1].update(segment="shot", t=0.91)
    assert check("spin", rows) == "FAIL"
    rows[-1]["t"] = 5 / 24
    rows[-1]["objects"]["left"]["marker"] = (374.9, 0)
    assert check("spin", rows) == "FAIL"


@pytest.mark.parametrize(
    ("kind", "a", "b", "result"),
    [
        ("together", 110, 100, "PASS"),
        ("together", 111, 100, "FAIL"),
        ("contrast", 140, 100, "PASS"),
        ("contrast", 139, 100, "FAIL"),
        ("contrast", 180, 5, "PASS"),
        ("contrast", 180, 6, "FAIL"),
    ],
)
def test_ratios(kind, a, b, result):
    rows = scene()
    for name, rate in zip(PAIR, (a, b)):
        turn(rows, name, [rate] * len(rows))
    assert check(kind, rows, True, stopped=b < 10) == result


def test_change():
    rows = scene(6)
    turn(rows, "left", [100 + 5 * f for f in range(6)])
    turn(rows, "right", [100 - 4 * f for f in range(6)])
    assert check("rate_change", rows, True) == "PASS"
    rows[-1]["objects"]["right"].update(drawn_rate=81, true_rate=81)
    assert check("rate_change", rows, True) == "FAIL"


def test_event_trails_and_body():
    rows = scene()
    for kind in ("event", "slip", "stuck", "trail_compare"):
        assert check(kind, rows, kind == "trail_compare") == "PASS"
    for r in rows:
        r["state"].update(gap_m=1, body_px_s=-4.01, slip=0.149)
        r["trails"]["left"]["m"] = 2
    for kind in ("event", "slip", "stuck", "trail_compare"):
        assert check(kind, rows, kind == "trail_compare") == "FAIL"


def test_mark_duration():
    rows = scene(13)
    assert check("mark", rows, True) == "PASS"
    assert check("mark", rows[:-1], True) == "FAIL"


def test_project_and_draw():
    assert ss.project({"loc": (0, -2, 0), "target": (0, 0, 0), "lens": 36}, (1, 0, 1)) == (
        1080,
        420,
    )
    im = Image.new("RGB", (1080, 1920), "white")
    points = [(200, 100), (500, 100)]
    for fn in (
        overlay.growing_trail,
        overlay.orbit_path,
        overlay.torque_arrow,
        overlay.dim_except,
        overlay.contact_ring,
    ):
        p = points[0] if fn is overlay.contact_ring else points
        assert not fn(im, p, 0, on="left", since=0.1)
        before = im.tobytes()
        (mark,) = fn(im, p, 0.5, on="left", since=0.1)
        assert before != im.tobytes() and mark["on"] == "left" and mark["since"] == 0.1


def test_still_pilots():
    from benchmarks import say_show_pilot as pilot

    for shot in ("G2", "B4", "C2"):
        result = pilot.predict(shot)
        assert result["status"] == "PASS" and result["visibility"] == "UNMEASURED"
    assert pilot.show_state("B4", 7)["trails"]["skid"]["px"] == 0
    assert pilot.show_state("B4", 20)["trails"]["skid"]["px"] >= 160


def test_repeated_cards_and_partial_measurement():
    rows = scene()
    cards = [{"text": CARD, "t0": 0, "t1": 1}, {"text": CARD, "t0": 1, "t1": 2}]
    assert ss.say_show(CLAIMS, rows, WORDS, ["Spin and orbit both faster."], cards)["uncovered"]
    rows[0]["objects"]["left"]["visible"] = None
    assert judge(rows)["status"] == "FAIL"


def test_rate_spike_and_carrier_frame():
    rows = scene()
    rows[-1]["objects"]["left"].update(drawn_rate=230, true_rate=230)
    rows[-1]["objects"]["right"].update(drawn_rate=60, true_rate=60)
    assert check("rate_change", rows, True) == "FAIL"
    for r in rows:
        r["objects"]["left"].update(carrier_rate=50, true_rate=230, drawn_rate=180)
    assert check("spin", rows) == "FAIL"
    assert check("spin", rows, frame="carrier") == "PASS"


def test_orbit_limits_and_mark_onset():
    rows = scene(6)
    for i, r in enumerate(rows):
        a = math.radians(i * 6)
        r["objects"]["left"]["centre"] = (540 + 230 * math.cos(a), 960 + 230 * math.sin(a))
    assert check("orbit", rows) == "PASS"
    rows[-1]["objects"]["left"]["centre"] = rows[-2]["objects"]["left"]["centre"]
    assert check("orbit", rows) == "FAIL"
    for onset, expected in ((0.0, "PASS"), (0.3, "PASS"), (0.301, "FAIL"), (-0.001, "FAIL")):
        rows = scene()
        for r in rows:
            r["marks"] = (
                [{"on": "left", "since": onset, "kind": "ring", "size": 90}]
                if r["t"] >= onset
                else []
            )
        assert check("mark", rows) == expected


def test_rate_from_final_matrices():
    def rot(degrees):
        s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
        return np.array([[c, -s, 0, 81], [s, c, 0, 12], [0, 0, 1, 1], [0, 0, 0, 1]])

    assert ss.drawn_rate(rot(179), rot(-179), (0, 0, 1), 24) == pytest.approx(48)
    assert ss.drawn_rate(
        rot(0), rot(2), (0, 0, 1), 24, parent_previous=rot(0), parent_current=rot(3)
    ) == pytest.approx(-24)


def test_late_marks_cannot_reuse_an_old_timestamp():
    rows = scene()
    for r in rows[:11]:
        r["marks"] = []
    assert check("mark", rows, True) == "FAIL"


def test_trail_comparison_must_survive_the_final_frame():
    rows = scene()
    rows[-1]["trails"]["right"]["px"] = 205
    assert check("trail_compare", rows, True) == "FAIL"


def test_action_words_need_motion_not_a_mark_or_a_rate():
    for kind in ("mark", "truth"):
        assert ss.coverage([claim(1, "spins", kind, PAIR)], ["It spins."], [])
        shown = claim(1, "it", kind, PAIR, card="IT SPINS")
        assert ss.coverage([shown], ["It."], [{"text": "IT SPINS"}])
    assert not ss.coverage([claim(1, "mesh", "mark", PAIR)], ["They mesh."], [])
    for word in ("rolls", "rotated", "slides", "driven", "ran", "slipped", "scrubbed", "pushes"):
        assert ss.coverage([claim(1, word, "visible", PAIR)], [word], [])


def test_copied_sim_rate_or_turning_camera_is_caught():
    rows = scene()
    for r in rows:  # the picture turns at 90 deg/s, the renderer reports a parked part
        r["objects"]["right"].update(drawn_rate=0, true_rate=0)
    assert check("contrast", rows, True, stopped=True) == "FAIL"
    turn(rows, "right", [0] * len(rows))
    assert check("contrast", rows, True, stopped=True) == "PASS"
    for r in rows:  # the camera turns with the part, its world matrices still spin
        r["objects"]["left"]["marker"] = np.add(r["objects"]["left"]["centre"], (90, 0))
    assert check("truth", rows) == "FAIL"


def test_published_film_cannot_pass_by_copying_the_sim():
    rows = diff.rows()
    for r in rows:
        for o in r["objects"].values():
            if "true_rate" in o:
                o["drawn_rate"] = o["true_rate"]
    result = ss.say_show(diff.CLAIMS, rows, diff.tl, diff.LINES, diff.tl.cards(), diff.tl.FPS)
    truth = {c["word"]: c["status"] for c in result["claims"] if c["kind"] == "truth"}
    assert truth == {"speeds": "FAIL", "same": "FAIL"}


def test_slow_contrast_and_hidden_faces_do_not_read():
    rows = scene()
    turn(rows, "left", [10] * len(rows))
    turn(rows, "right", [0] * len(rows))
    assert check("contrast", rows, True) == "FAIL"
    rows = scene(6)
    turn(rows, "left", [100 + 5 * f for f in range(6)])
    turn(rows, "right", [100 - 4 * f for f in range(6)])
    for r in rows:
        r["objects"]["right"]["face"] = 0.2
    assert check("rate_change", rows, True) == "FAIL"


def test_parked_part_tolerates_matrix_noise():
    rows = scene()
    turn(rows, "right", [0] * len(rows))
    for r in rows:
        r["objects"]["right"]["drawn_rate"] = 0.002
    assert check("contrast", rows, True, stopped=True) == "PASS"
    for r in rows:
        r["objects"]["right"]["drawn_rate"] = 0.2
    assert check("contrast", rows, True, stopped=True) == "FAIL"


def test_mark_on_a_short_word_can_use_its_whole_onset_range():
    words = SimpleNamespace(word_at=lambda *_: 0.1, word_end=lambda *_: 0.25)
    rows = scene()
    for r in rows:
        r["marks"] = (
            [{"on": "left", "since": 0.29, "kind": "ring", "size": 90}] if r["t"] >= 0.29 else []
        )
    c = claim(1, "here", "mark", PAIR[:1])
    assert ss.say_show([c], rows, words, ["Here."], [], level="B")["status"] == "PASS"
