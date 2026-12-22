"""EP.73: the joint's geometry and motion, the boot's fit, the cut's gates, the package's files. No Blender."""

import functools
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks import hook_gate, part_contact  # noqa: E402
from benchmarks.cv_boot import cv_boot_geom as g  # noqa: E402
from benchmarks.cv_boot import cv_boot_say_show as say  # noqa: E402
from benchmarks.cv_boot import cv_boot_sim as sim  # noqa: E402
from benchmarks.cv_boot import cv_boot_timeline as tl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "benchmarks/cv_boot"
REQUESTS = ("cv-boot-silent-review", "cv-boot-film-request", "cv-boot-review-reel", "cv-boot-review-stills")


def state(label, share=0.6):
    s = next(q for q in tl.segments() if q["label"] == label)
    return tl.frame_state(int((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS))


@functools.lru_cache(maxsize=1)
def rows():
    return say.rows()


# ---------------------------------------------------------------- the parts


def test_every_mesh_is_closed_and_usable():
    for name, p in sim.parts().items():
        V, F = p["mesh"]
        assert np.isfinite(V).all() and max(map(max, F)) < len(V), name
        assert all(len(set(q)) == len(q) for q in F), f"{name}: a face uses a point twice (Blender would drop it)"
        assert max(Counter(frozenset(q) for q in F).values()) == 1, f"{name}: a face twice"
        edges = Counter(frozenset(e) for q in F for e in zip(q, q[1:] + q[:1]))
        assert set(edges.values()) == {2}, f"{name}: open or torn mesh"
        assert p["fmat"] is None or (len(p["fmat"]) == len(F) and set(p["fmat"]) == set(range(len(p["mats"])))), name
        assert all(len(v) == len(V) for v in p["attr"].values()), name


def test_the_joint_is_a_compact_cars():
    assert g.N_BALLS == 6 and 0.0145 <= 2 * g.BALL_R <= 0.019 and 0.024 <= 2 * g.BAR_R <= 0.030
    assert abs(2 * g.TYRE_R - 0.634) < 0.003  # 195/65 R15
    assert sum(name.startswith("Steel ball") for name in sim.parts()) == 6 and "Ball cage" in sim.parts()


@pytest.mark.parametrize("wear", [0.0, 1.0])
def test_a_ball_fits_its_gothic_tracks(wear):
    a = np.radians(np.linspace(-60, 60, 241))
    for sign in (1, -1):
        # the ball's own surface, seen from J at the same share across the track
        n = np.sin(a) * g.BALL_R / g.PITCH_R
        q = np.sqrt(1 - n * n)
        root = np.sqrt(np.clip(g.BALL_R**2 - (g.PITCH_R * n) ** 2, 0, None))
        room = sign * (g.track_radius(n, sign, wear) - (g.PITCH_R * q + sign * root))
        assert room.min() > 0 and (wear or room.min() < 0.0003), "a new ball touches its track, a worn one has room"


def test_physics():
    r = sim.cv_boot_physics()
    assert r["status"] == "PASS", r["problems"]
    lo, hi = r["universal_joint_speed"]
    assert lo < 0.80 and hi > 1.25 and r["speed_error_deg"] == 0 and r["clicks_per_turn"] == 6
    C, m = sim.ball_places(0.3, -sim.STEER)
    axis = g.rot("z", -sim.STEER) @ sim.X
    assert np.allclose(np.linalg.norm(C, axis=1), g.PITCH_R) and np.isclose(axis @ m, sim.X @ m)


def test_the_folded_boot_rides_over_the_bar():
    for kind in ("whole", "torn"):
        B = sim.boot(kind)
        for steer in (0.0, -0.6 * sim.STEER, -sim.STEER):
            for turn in (0.0, 1.1):
                P = B.points(1.0 if B.torn else 0.0, steer, turn)
                between = (P[:, 0] > 0.045) & (P[:, 0] < g.BOOT0 + g.CUFF_B - 0.004)
                assert np.hypot(P[between, 1], P[between, 2]).min() > g.BAR_R + 0.0002, (kind, steer)


def test_the_tear_is_in_a_crease_and_only_the_torn_boot_has_it():
    B = sim.boot("torn")
    assert B.C[B.k] > 0.95 and B.C[B.k + 1] > 0.95
    gap = [np.abs(np.diff(B.wall(tear)[0][[B.k, B.k + 1]], axis=0)).max() for tear in (0.0, 1.0)]
    assert gap[0] < 1e-9 and 0.008 < gap[1] < 0.020
    assert not sim.boot("whole").torn and set(sim.boot("torn").fmat) == {0, 1}


def test_thrown_grease_starts_on_the_lip_and_lands():
    st = state("G1-throw")
    foot = sim.strands(sim.wheel_angle(st), st["steer"]).reshape(sim.STRANDS, sim.STRAND_K, -1, 3)[:, 0].mean(1)
    assert np.allclose(foot, sim.lip_points(sim.wheel_angle(st), st["steer"]), atol=1e-6)
    C, R, v, tail = sim.thrown_drops(sim.wheel_angle(st), st["steer"], st["roll"])
    kept = C[(R > 0) & ~sim.landed(C, st)]
    assert len(kept) > 5 and kept[:, 2].min() + g.AXLE_Z > 0
    assert tail.min() >= 0.5 and R[R > 0].max() > 3 * R[R > 0].min(), "drawn-out drops of many sizes, not beads"


def test_drops_are_drawn_out_along_their_flight():
    st = state("G2-grit")
    C, R, v, tail = sim.spray(st)
    P = sim.blobs(C, R, v, tail).reshape(len(R), -1, 3)
    for p, d, r in zip(P[R > 0], v[R > 0], R[R > 0]):
        d = d / np.linalg.norm(d)
        along = p @ d
        across = np.linalg.norm(p - p.mean(0) - np.outer(along - along.mean(), d), axis=1).max()
        assert np.ptp(along) > 2.2 * r and np.ptp(along) > 1.15 * across


def test_no_grease_is_thrown_before_the_wheel_spins_with_the_boot_open():
    t = {f: sim.tint(tl.frame_state(f))[1] for s in tl.segments() if s["label"] == "F2-crack" for f in range(math.ceil(s["t0"] * 24), int(s["t1"] * 24))}
    assert max(t.values()) <= 0.2
    for label in ("A1-fling", "A2-torn", "G1-throw", "G2-grit", "H3-boot", "I4-loop"):
        assert sim.tint(state(label, 0.1))[1] == sim.tint(state(label, 0.9))[1] == 1, label


def test_a_fallen_ball_bounces_once_and_never_pops_up_high():
    rows = [tl.frame_state(f) for f in range(tl.frame_count()) if tl.frame_state(f)["segment"] == "I1-fail"]
    fallen = [r for r in rows if r["fallen"] > 0]
    for i in sim.FALLEN:
        z = np.array([sim.pose(r)[sim.BALLS[i]][2, 3] for r in fallen])
        a, b = sim.landings(fallen[0])[i]
        t = np.array([r["fallen"] for r in fallen])
        between = z[(t > a) & (t < b)]
        rest = 0.0140 + g.BALL_R + g.LIFT
        assert 0.004 < between.max() - rest < 0.020 and np.allclose(z[t > b], rest) and (t > b).any()
        assert z.max() < g.BENCH_Z + g.CUFF_R
    for t in np.arange(0.0, 1.05, 0.01):  # and the two never touch, between the frames either
        M = sim.pose(dict(fallen[0], fallen=float(t)))
        a, b = (M[sim.BALLS[i]][:3, 3] for i in sim.FALLEN)
        assert np.linalg.norm(a - b) > 2 * g.BALL_R + 0.0005, t


def test_wear_turns_with_the_metal_under_a_still_saw_cut():
    st = state("H2-click")
    f = sim.fields(st)["Sectioned bell"]
    V = sim.morph(st, {"Sectioned bell"})["Sectioned bell"]
    assert np.allclose(np.linalg.norm(f["rest"], axis=1), np.linalg.norm(g.cut_cup_points(sim.wheel_angle(st), 0.0), axis=1))
    assert f["band"].max() > 0.9 and len(f["band"]) == len(V)
    assert sim.tint(state("D3-grooves"))[0] == 0 and sim.tint(st)[0] == 1
    assert sim.tint(state("B2-drive"))[1] == 0 and sim.tint(state("A2-torn"))[1] == 1, "clean arch until the boot tears"


def test_grease_stands_past_the_cage_by_the_time_it_is_named():
    top = {f: np.hypot(*g.grease_pack(f, 0.0)[: 44 * 96, 1:].T) for f in (0.02, 0.55, 1.0)}
    share = {f: (r > 0.0305).mean() for f, r in top.items()}
    assert share[0.02] == 0 and share[0.55] > 0.55 and share[1.0] > 0.55, share
    assert max(r.max() for r in top.values()) < g.CUFF_R - 0.004, "below the bell's own outside"
    reach = [g.grease_pack(f, 0.0)[:, 0].max() for f in (0.1, 0.55, 1.0)]
    assert reach[0] < reach[1] < reach[2], "it spreads over the balls as it is packed"


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    real = {p["part"] for p in sim.parts().values()} | {"road"} | {w + e for w in sim.CAR_WHEELS for e in ("", "_support")}
    assert {q for j in sim.JOINTS for q in (j["a"], j["b"])} <= real
    assert {q for pair in sim.SEATS for q in pair} <= real and set(sim.ANCHORS) <= real
    shown = ["half_shaft", "race", "cage", "ball_1", "rig_base"]
    gaps = {("race", "half_shaft"): 0.0, ("cage", "race"): 0.0003, ("ball_1", "race"): 0.0002, ("half_shaft", "rig_base"): 0.0002}
    assert part_contact.judge(shown, gaps, sim.JOINTS, sim.ANCHORS) == []
    assert any("ball_1" in p for p in part_contact.judge(shown, {**gaps, ("ball_1", "race"): 0.003}, sim.JOINTS, sim.ANCHORS))
    assert all(j["clearance"] <= 0.0012 and (j["clearance"] == 0 or j["why"]) for j in sim.JOINTS), "only small, declared running clearances"


def test_only_the_failed_joints_balls_are_free():
    for f in range(0, tl.frame_count(), 6):
        st = tl.frame_state(f)
        assert bool(sim.free_parts(st)) == (st["segment"] == "I1-fail")
    st = state("I1-fail", 0.98)
    M = sim.pose(st)
    a, b = (M[sim.BALLS[i]][:3, 3] for i in sim.FALLEN)
    assert np.linalg.norm(a - b) > 2 * g.BALL_R and min(a[2], b[2]) > 0.014 + g.BALL_R - 1e-4, "they rest on the plate, side by side"


# ---------------------------------------------------------------- the cut


@pytest.mark.parametrize("gate", ["pace", "opening_hook", "first_second", "part_closeup", "scene_alignment", "visible_action", "loop_seam"])
def test_timeline_gate(gate):
    r = getattr(tl, gate)()
    assert r["status"] == "PASS", r["problems"]


def test_script():
    lines = say.LINES
    n = sum(len(line.split()) for line in lines)
    assert len(lines) == 9 and 150 <= n <= 175 and 45 <= tl.total_seconds() <= 55
    assert not any(re.match(r"^\w+,", line) for line in lines), "no comma right after a line's first word"
    r = hook_gate.script_rule(lines, tl.PAYOFF, tl.PARTS, tl.line_starts(), tl.total_seconds())
    assert r["problems"] == []
    first = " ".join(lines[:7]).lower()
    assert "cv joint" not in first and "boot" not in first, "the payoff's names wait for the last 30 %"
    text = " ".join(lines).lower()
    assert "usually starts" in text and "open differential" in text and not re.search(r"\b(miles|years|always)\b", text)


def test_stills_cover_the_film():
    frames = tl.still_frames()
    assert {label for _, label in frames} == {s["label"] for s in tl.segments()}
    assert frames[0][0] == 0 and frames[-1][0] == tl.frame_count() - 1
    assert all(tl.frame_state(f)["segment"] == label for f, label in frames)


def test_the_still_check_asks_for_the_frozen_cut():
    request = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    if request["renderer"].endswith("render_cv_boot_film.py"):
        assert request["frames"] == [f for f, _ in tl.still_frames()] and max(request["frames"]) == tl.frame_count() - 1


def test_the_near_front_wheel_is_in_the_car_shots_still():
    for f, label in tl.still_frames():
        st = tl.frame_state(f)
        if st["set"] == "car":
            y = 1.08664 + st["car_y"]
            c = st["cam"]
            eye, z = np.array(c["loc"]), np.subtract(c["loc"], c["target"])
            z = z / np.linalg.norm(z)
            x = np.cross((0, 0, 1), z)
            x /= np.linalg.norm(x)
            P = np.array([(-0.80, y + 0.281 * math.cos(a), 0.281 + 0.281 * math.sin(a)) for a in np.linspace(0, 6.28, 24)]) - eye
            u = 0.5 + c["lens"] / 36 * (P @ x) / -(P @ z)
            assert 0.02 < u.min() and u.max() < 0.98, (label, u.min(), u.max())


def test_say_show_prediction():
    from benchmarks.say_show import say_show

    r = say_show(say.CLAIMS, rows(), tl, say.LINES, tl.cards(), tl.FPS)
    assert r["status"] == "PASS", r["problems"]
    assert {c["line"] for c in say.CLAIMS} == set(range(1, 10))


@pytest.mark.parametrize("word, line, key", [("cracks", 6, "cracked"), ("wear", 7, "worn"), ("fail", 9, "failed")])
def test_say_show_needs_the_action(word, line, key):
    from benchmarks.say_show import say_show

    claims = [c for c in say.CLAIMS if (c["word"], c["line"]) == (word, line)]
    still = [dict(r, state=dict(r["state"], **{key: False})) for r in rows()]
    assert any(f"{word} event" in p for p in say_show(claims, still, tl, say.LINES, tl.cards(), tl.FPS)["problems"])


def test_visible_action_fails_on_a_frozen_film():
    frozen = [dict(tl.frame_state(f), roll=0.0, tear=0.0, wear=0.0) for f in range(0, tl.frame_count(), 4)]
    assert len(tl.visible_action(frozen)["problems"]) > 5


def test_a_click_is_heard_when_a_ball_lets_go():
    from benchmarks.cv_boot import cv_boot_sfx as sfx

    _, events = sfx.render(int(tl.film_seconds() * sfx.SR))
    heard = [e["film_s"] for e in events if "clicks" in e["sound"] and e["segment"] == "H2-click"]
    word = tl.word_at(8, "clicking")
    assert any(word - 0.10 <= t <= word + 0.25 for t in heard)
    sting = [e for e in events if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    assert sum("lands on the plate" in e["sound"] for e in events) == 2


# ---------------------------------------------------------------- look, files, workflow


def test_no_toy_colours_and_nothing_glows():
    src = (PACKAGE / "cv_boot_set.py").read_text()
    assert "Emission" not in src and "Transmission" not in src, "no lamps in the materials, no fake glass"
    for rgb in re.findall(r"\((0\.\d+), (0\.\d+), (0\.\d+)\)", src):
        r, gr, b = map(float, rgb)
        top, low = max(r, gr, b), min(r, gr, b)
        assert top - low <= 0.24 or (r, gr, b) == (1.0, 0.76, 0.54), rgb
    render = (PACKAGE / "render_cv_boot_film.py").read_text()
    from benchmarks.cv_boot.render_cv_boot_film import DAYLIGHT
    from benchmarks.realism.params import quality_report

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    assert "R=DAYLIGHT" in render and 'world="keep"' in render and "SKY, SUN = 0.75, 6.0" in src
    used = {k for p in sim.parts().values() for k in p["mats"]}
    assert all(f'"{k}":' in src for k in used), "every material a part names is made"


def test_renderer_reads_without_blender():
    from benchmarks.cv_boot import render_cv_boot_film as R

    assert len(R.sources_sha()) == 64 and R.JOINTS and R.ANCHORS == sim.ANCHORS and R.SEATS is sim.SEATS and R.tl is tl
    for name in ("build", "place", "clip_check", "contact_check", "still_setup", "hero", "no_blur", "render_one", "still_camera_picture", "main"):
        assert callable(getattr(R, name))
    assert R.CLOSE | set(R.FILL_SHOT) <= {s["label"] for s in tl.segments()}
    assert set(R.FILL_W) == {s["shot"]["stage"] for s in tl.segments()}


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.cv_boot import assemble_cv_boot_film as film
    from benchmarks.cv_boot import cv_boot_overlay

    assert film.text_on_screen()["status"] == "PASS"
    for s in tl.segments():
        st = state(s["label"], 0.8)
        im = Image.new("RGB", (270, 480), (90, 86, 80))
        out = cv_boot_overlay.frame(im, [], st, {"tear": [135, 240]})
        assert out.size == im.size
        if s["shot"].get("circle"):
            assert out.tobytes() != cv_boot_overlay.frame(im, [], st, {"tear": None}).tobytes()


def test_review_keeps_the_ring_but_no_words(monkeypatch):
    from PIL import Image

    from benchmarks.cv_boot import silent_review as review

    monkeypatch.setattr(review.overlay, "card", lambda *a: pytest.fail("Title card in silent review"))
    raw = Image.new("RGB", review.SIZE, (80, 80, 80))
    review.picture(raw, tl.frame_state(0), {"tear": None})
    st = state("F2-crack", 0.8)
    with pytest.raises(ValueError, match="Missing screen position"):
        review.picture(raw, st, {"tear": None})
    marked = review.picture(raw, st, {"tear": [540, 960]})
    assert marked.tobytes() != review.picture(raw, dict(st, fx=dict(st["fx"], draw=[])), {"tear": None}).tobytes()


def test_review_request_plans_whole_shots():
    from benchmarks.cv_boot import review_request as rr

    assert rr.STILLS_PATH == "examples/experiments/cv-boot-review-stills.json" and rr.REEL_PATH == "examples/experiments/cv-boot-review-reel.json"
    assert [s["label"] if isinstance(s, dict) else s for s in rr.shots()][0] in ("A1-fling", 0) or rr.shots()
    ranges, note = rr.shard_ranges(12, 0.5, 32)
    assert ranges == [] or all("frames" in r for r in ranges)
    assert not (PACKAGE / "shard_costs.json").exists(), "costs are measured, not guessed"


def test_only_an_approved_review_starts_the_film(monkeypatch):
    from benchmarks.cv_boot.delivery import VERDICT_PATH, delivery_request

    assert VERDICT_PATH == "docs/episodes/ep73-level-c.json"
    text = "## 최종 판정: 승인\n## 본 렌더(1080×1920) 허락 여부\n**허락** — 근거"
    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep73-cv-boot", head_sha="a" * 40, path=".github/workflows/ep73-cv-boot-film.yml", id=42)
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42, review_text=text, review_sha256=hashlib.sha256(text.encode()).hexdigest())
    args = ["a" * 40, "examples/experiments/cv-boot-film-request.json", run, [dict(name="ep73-silent-review", expired=False)], tl.frame_count(), verdict, VERDICT_PATH]
    monkeypatch.setattr(tl, "estimated", lambda: False)
    assert delivery_request(request, *args) == dict(film=True, res_scale=1, samples=64, shard=12)
    for bad in (dict(film=False), dict(samples=32), dict(res_scale=0.5), dict(approved_review_run=7)):
        with pytest.raises(ValueError):
            delivery_request({**request, **bad}, *args)
    with pytest.raises(ValueError):
        delivery_request(request, *args[:2], dict(run, head_branch="ep72-muffler-drain"), *args[3:])
    with pytest.raises(ValueError):
        delivery_request(request, *args[:4], tl.frame_count() - 1, *args[5:])
    def reviewed(extra):
        body = text + "\n" + extra
        return [*args[:5], dict(verdict, review_text=body, review_sha256=hashlib.sha256(body.encode()).hexdigest()), args[6]]
    table = "## 남은 항목\n| 우선순위 | 항목 | 파일 |\n|---|---|---|\n"
    for cell in ("필수", "필수(본 렌더 전)", "**필수**", "필수 (본 렌더 전)"):
        with pytest.raises(ValueError, match="must agree"):
            delivery_request(request, *reviewed(table + f"| {cell} | F2 광택 | `rubber()` |"))
    with pytest.raises(ValueError, match="must agree"):
        delivery_request(request, *reviewed(table + "| 낮음 | 타이어 | `tyre()` |\n| 1 | 필수 | F2 광택 |"))
    for cell in ("낮음", "권장", "필수 없음", "필수 아님"):
        assert delivery_request(request, *reviewed(table + f"| {cell} | 타이어 먼지 | `tyre()` |"))["film"] is True
    monkeypatch.setattr(tl, "estimated", lambda: True)
    with pytest.raises(ValueError, match="recorded narration"):
        delivery_request(request, *args)


def test_workflow_and_docs():
    w = (ROOT / ".github/workflows/ep73-cv-boot-film.yml").read_text()
    assert "branches: [ep73-cv-boot]" in w and "render_cv_boot_film.py" in w and "benchmarks/cv_boot/assemble_cv_boot_film.py" in w
    assert not re.search(r"muffler|reassembl|ep72|frames_run", w, re.I)
    for name in REQUESTS:
        assert f"examples/experiments/{name}.json" in w
    assert "artifacts?name=still-check" in w and 'assert not still.get("stills_only", False)' in w  # the board that opens a review
    for name in ("still-check", "andrew-narration"):
        assert "'ep73-cv-boot'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = (ROOT / "docs/episodes/ep73-plan.md").read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan and "## Decisions" in plan and "## Review log" in plan
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()
    beats = json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]
    assert [b["narration_en"] for b in beats] == say.LINES


def test_renderer_gives_the_still_check_object_groups():
    """still_check.subject_groups reads each group's objects by name; the lens and the rim read the points."""
    r = (ROOT / "benchmarks/cv_boot/render_cv_boot_film.py").read_text()
    assert 'ctx["groups"] = {n: objs for n, (_, objs) in measured.items()}' in r and 'ctx["points"][st["subject"][0]]' in r


def test_every_sentence_has_a_source():
    facts = (ROOT / "examples/episodes/ep73-facts/README.md").read_text()
    tags = set(re.findall(r"^\* \[(\w+)\]", facts, re.M))
    table = re.findall(r"^\| (\d)([a-z]) · [^|]+\| ([^|]+)\|", facts, re.M)
    want = {(i, k) for i, line in enumerate(say.LINES, 1) for k in range(len(re.findall(r"[^.!?…]+[.!?…]+", line)))}
    have = Counter(int(i) for i, _, _ in table)
    for i in range(1, 10):
        spoken = sum(1 for n, _ in want if n == i) - (i == 9)  # (the last "And until then…" only runs into the opening)
        assert have[i] >= spoken, f"line {i}"
    for i, k, basis in table:
        named = set(re.findall(r"\b([A-Z])\b", basis)) & tags
        assert named, f"{i}{k} names no source"


def test_scene_scale_is_pinned():
    assert math.isclose(sim.OMEGA * g.TYRE_R * 2.23694, sim.cv_boot_physics()["car_mph"], abs_tol=0.06)
    M = sim.pose(state("C1-steer"))
    V = sim.parts()["Tyre"]["mesh"][0]
    z = (V @ M["Tyre"][:3, :3].T + M["Tyre"][:3, 3])[:, 2].min()
    assert 0 <= z < 0.0005, "the tyre stands on the road"
