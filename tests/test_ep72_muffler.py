"""EP.72 acceptance tests for the frozen recording and the scene, without Blender."""

import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from benchmarks import hook_gate, part_contact
from benchmarks.muffler_drain import muffler_geom as g
from benchmarks.muffler_drain import muffler_say_show as say
from benchmarks.muffler_drain import muffler_sim as sim
from benchmarks.muffler_drain import muffler_timeline as tl

ROOT = Path(__file__).resolve().parents[1]


def state(label, share=0.6):
    s = next(s for s in tl.segments() if s["label"] == label)
    return tl.frame_state(math.ceil((s["t0"] + share * (s["t1"] - s["t0"])) * tl.FPS))


def closed(mesh):
    edges = Counter(tuple(sorted(e)) for f in mesh[1] for e in zip(f, tuple(f[1:]) + tuple(f[:1])))
    return set(edges.values()) == {2}


# ---------------------------------------------------------------- geometry


def test_can_is_real_size_and_closed():
    for half in (False, True):
        for hole in (False, True):
            V, F = g.shell(half=half, hole=hole)
            assert closed((V, F))
            assert np.ptp(V[:, 0]) == pytest.approx(18 * g.IN) and np.ptp(V[:, 2]) == pytest.approx(5 * g.IN, abs=1e-4)
    for mesh in (g.cap(1), g.cap(-1, True), g.pool_mesh(0.009), g.putty(), g.stand(0.17)[0:2], g.baffle(0.088)):
        edges = Counter(tuple(sorted(e)) for f in mesh[1] for e in zip(f, tuple(f[1:]) + tuple(f[:1])))
        assert max(edges.values()) <= 2


def test_hole_is_an_eighth_at_the_lowest_point():
    whole, cut = g.shell(hole=True)[0], g.shell(hole=False)[0]
    near = whole[(np.hypot(whole[:, 0], whole[:, 1]) < 0.004) & (whole[:, 2] < 0)]
    r = np.hypot(near[:, 0], near[:, 1])
    assert r.min() == pytest.approx(g.IN / 16, abs=3e-5)
    assert np.hypot(cut[:, 0], cut[:, 1])[cut[:, 2] < 0].min() < 1e-4
    assert near[:, 2].min() == pytest.approx(-g.B, abs=5e-5)


def test_water_stays_in_the_can_and_under_the_tubes():
    for depth in np.linspace(0.001, g.POOL_MAX, 9):
        V = g.pool_points(depth)
        assert np.all((V[:, 1] / (g.A - g.WALL)) ** 2 + (V[:, 2] / (g.B - g.WALL)) ** 2 < 1)
        assert V[:, 2].max() < min(g.TUBES_Z) - g.TUBE_R
        assert V[:, 1].min() >= 0 and np.allclose(V.shape, g.pool_mesh(0.009)[0].shape)
    assert g.pool_litres(0.009) > g.pool_litres(0.004) > 0


def test_pail_grip_clears_the_wall_and_ripples_stay_off_the_rim():
    grip, _ = g.bail()[1]
    x, y, z = grip.T
    assert 0 < (np.hypot(x, y) - g.pail_radius(z) - 0.0012).min() < 0.0005
    for name in ("gas", "water"):
        key = f"{name} in the pail"
        p = sim.parts()[key]["mesh"][0]
        a, b = (sim.morph(state("B1-burn", u))[key] for u in (0.48, 0.58))
        assert np.array_equal(a[-72:], p[-72:])
        assert 0.0001 < np.abs(a[:, 2] - b[:, 2]).max() < 0.002


def test_physics():
    p = sim.muffler_physics()
    assert p["status"] == "PASS", p
    assert 200 < p["pipe_over_hole"] < 250
    assert g.pail_volume(g.pail_level(g.WATER_M3)) == pytest.approx(g.WATER_M3, rel=1e-3)


def test_the_whole_can_stays_on_or_over_the_road():
    V = np.concatenate([p["mesh"][0] for p in sim.parts().values() if p["part"] == "old_muffler"])
    low = {t: ((V @ sim.fall(t)[:3, :3].T)[:, 2].min() + sim.fall(t)[2, 3]) for t in (-0.4, -0.1, 0.0, 0.2, 0.34, 0.5, 0.8, 1.2)}
    assert min(low.values()) > 0 and low[0.0] < 3e-4 and low[1.2] < 3e-4
    assert low[-0.4] > low[-0.1] > low[0.0]


def test_chips_fly_clear_of_the_can():
    chips = [n for n in sim.parts() if n.startswith("Rust flake")]
    for t in np.arange(0, 4.3, 1 / 8):
        M = np.linalg.inv(sim.fall(t))
        for n, F in sim.flakes(t).items():
            assert n in chips
            x, y, z = (M @ F[:, 3])[:3]
            r = np.linalg.norm(F[:3, 0]) * 1.1
            in_can = abs(x) < g.HALF + 0.011 + r and (y / (g.A + 0.003 + r)) ** 2 + (z / (g.B + 0.003 + r)) ** 2 < 1
            in_stub = abs(x) < g.HALF + 0.034 + r and np.hypot(y, z) < g.PIPE_R + 0.004 + r
            assert not in_can and not in_stub, (n, t)


def test_nothing_digs_into_the_can():
    def depth(P):  # metres inside the can's skin (negative: outside), for points near its crown or its lowest line
        return np.sqrt(np.clip(1 - (P[:, 1] / g.A) ** 2, 0, 1)) * g.B - abs(P[:, 2])
    st = state("H2-eighth")
    M, V = sim.pose(st)["new shell"], sim.points(st)
    for n in ("Pencil body", "Pencil wood", "Pencil lead"):
        P = (V[n] - M[:3, 3]) @ M[:3, :3]
        assert P[:, 2].max() < 0 and depth(P).max() < 0, n
        if n == "Pencil body":
            assert depth(P).max() > -part_contact.CONTACT_TOL
    for share in (0.05, 0.4, 0.9):
        st = state("I2-seal", share)
        assert depth(sim.points(st)["Putty plug"] - np.array(g.CAR_AT)).max() < 0


def test_drop_swells_lets_go_and_splashes():
    at = (0, 0, 0.16)
    size = [np.linalg.norm(sim.drip(t, at)["Hanging drop 0"][:3, 0]) for t in (0.3, 0.5, 0.8)]
    assert size == sorted(size) and size[-1] <= sim.DROP_R + 1e-9
    z = [sim.drip(t, at)["Falling drop 0"][2, 3] for t in (0.02, 0.1, 0.2)]
    assert z == sorted(z, reverse=True)
    assert any(n.startswith("Splash") for n in sim.drip(sim.fall_seconds(0.16) + 0.06, at))
    assert not any(n.startswith("Falling") for n in sim.drip(-0.1, at))


# ---------------------------------------------------------------- seats, measured on the meshes


def _tris(F):
    return np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)])


def _nearest(C, P, k):
    """The k nearest of the centres C to each of P."""
    C, out = C.astype(np.float32), []
    for i in range(0, len(P), 250):
        q = P[i:i + 250].astype(np.float32)
        d = (q * q).sum(1)[:, None] + (C * C).sum(1)[None] - 2 * q @ C.T
        out.append(np.argpartition(d, k - 1, axis=1)[:, :k])
    return np.concatenate(out)


def _gap(A, B):
    """Least distance from a vertex or face centre of one mesh to the other's surface, both ways (part_contact.measure without Blender)."""
    best = np.inf
    for (V, T), (W, U) in ((A, B), (B, A)):
        P = np.concatenate([V, V[T].mean(1)])
        lo, hi = W.min(0) - 0.003, W.max(0) + 0.003
        P = P[((P >= lo) & (P <= hi)).all(1)]
        P = P[:: len(P) // 2500 + 1]
        if not len(P):
            continue
        tri = W[U]
        big = np.linalg.norm(tri - tri.mean(1)[:, None], axis=2).max(1) > 0.03
        pairs = []
        if (~big).any():
            idx = np.nonzero(~big)[0]
            k = min(10, len(idx))
            near = _nearest(tri[idx].mean(1), P, k)
            pairs.append((np.repeat(P, k, 0), tri[idx[near.ravel()]]))
        for i in np.nonzero(big)[0][:400]:
            pairs.append((P, np.broadcast_to(tri[i], (len(P), 3, 3))))
        for p, t in pairs:
            best = min(best, float(_point_triangle(p, t[:, 0], t[:, 1], t[:, 2]).min()))
    return best


def _point_triangle(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a
    n = np.cross(ab, ac)
    nn = (n * n).sum(1) + 1e-30
    w, v = (np.cross(ab, ap) * n).sum(1) / nn, (np.cross(ap, ac) * n).sum(1) / nn
    d = np.full(len(p), np.inf)
    ok = (v >= 0) & (w >= 0) & (v + w <= 1)
    d[ok] = (abs((ap * n).sum(1)) / np.sqrt(nn))[ok]
    for q, r in ((a, b), (b, c), (c, a)):
        e = r - q
        t = np.clip(((p - q) * e).sum(1) / ((e * e).sum(1) + 1e-30), 0, 1)
        d = np.minimum(d, np.linalg.norm(p - q - t[:, None] * e, axis=1))
    return d


BENCH_AND_PROPS = ("B2-water", "C4-cool", "D2-beads", "E2-strip", "F4-through", "G1-add", "G4-drops", "H2-eighth")


@pytest.mark.parametrize("label", BENCH_AND_PROPS + ("C2-muffler", "I2-seal", "H3-pipe"))
def test_every_part_sits_on_its_neighbour(label):
    st = state(label, 0.75)
    parts, V = sim.parts(), sim.points(st)
    meshes = {}
    for n, v in V.items():
        p = parts[n]["part"]
        if p in ("fx", "spray"):
            continue
        W, T = meshes.get(p, (np.zeros((0, 3)), np.zeros((0, 3), int)))
        meshes[p] = np.concatenate([W, v]), np.concatenate([T, _tris(parts[n]["mesh"][1]) + len(W)])
    meshes["road"] = np.array([[-3, -3, 0], [3, -3, 0], [3, 3, 0], [-3, 3, 0.0]]), np.array([[0, 1, 2], [0, 2, 3]])
    joints = [j for j in sim.JOINTS if j["a"] in meshes and j["b"] in meshes]
    gaps = {(j["a"], j["b"]): _gap(meshes[j["a"]], meshes[j["b"]]) for j in joints}
    if st["set"] == "flip":  # the loose can lies on its seams
        gaps["muffler", "road"] = _gap(meshes["muffler"], meshes["road"])
    anchors = sim.ANCHORS
    if st["set"] == "car":  # the CC0 body is not in the repo: its floor is measured, and what bolts to it must reach it
        for p in ("left_bracket", "right_bracket", "tail_bracket", "heat_shield"):
            assert meshes[p][0][:, 2].max() == pytest.approx(g.FLOOR_Z, abs=part_contact.CONTACT_TOL)
        anchors += ("left_bracket", "right_bracket", "tail_bracket", "heat_shield", "pipe_strap")
    assert part_contact.judge(list(meshes), gaps, joints, anchors, sim.free_parts(st)) == []


def test_joints_name_real_parts_and_the_gate_rejects_a_gap():
    from benchmarks.muffler_drain import render_muffler_film as film

    known = {p["part"] for p in sim.parts().values()} | {"road", "body"} | set(sim.WHEELS) | {k + "_support" for k in sim.WHEELS}
    assert {p for j in film.JOINTS for p in (j["a"], j["b"])} <= known
    assert set(film.ANCHORS) <= known and "fx" in film.NOT_PARTS
    assert part_contact.judge(["road", "stand_0"], {("road", "stand_0"): 0.002}, film.JOINTS, film.ANCHORS) != []
    assert part_contact.no_floating([dict(frame=0, segment="A1-fall", parts=[{}])])["status"] == "FAIL"
    assert len(film.sources_sha()) == 64


# ---------------------------------------------------------------- timeline and script


@pytest.mark.parametrize("gate", ["pace", "opening_hook", "first_second", "part_closeup", "scene_alignment", "visible_action", "loop_seam"])
def test_timeline_gate(gate):
    r = getattr(tl, gate)()
    assert r["status"] == "PASS", r["problems"]


def test_frozen_recording_drives_the_cut():
    assert not tl.estimated()
    audio = tl._audio()
    assert audio["status"] == "PASS" and audio["voice_onset_s"] <= 0.15
    assert hashlib.sha256((tl.AUDIO_DIR / "narration.wav").read_bytes()).hexdigest() == audio["narration_sha256"]
    beats = tl._capture()["beats"]
    assert len(beats) == len(audio["beats"]) == 9
    for i, (raw, built) in enumerate(zip(beats, audio["beats"]), 1):
        assert raw["text"] == built["narration_en"]
        assert raw["voice"] == audio["voice"] and raw["rate"] == audio["rate"]
        mp3 = tl.AUDIO_DIR / "capture" / f"beat_{i:02}.mp3"
        assert hashlib.sha256(mp3.read_bytes()).hexdigest() == raw["audio_sha256"]
        words = tl.words(i)
        assert len(words) == len(raw["text"].split())
        assert words[0]["start"] == pytest.approx(built["start"] + tl.LEAD_S, abs=1e-6)
        assert all(built["start"] <= w["start"] < w["end"] <= built["end"] for w in words)
        assert all(a["end"] <= b["start"] for a, b in zip(words, words[1:]))


def test_script():
    lines = say.LINES
    n = sum(len(x.split()) for x in lines)
    assert len(lines) == 9 and 150 <= n <= 175
    assert 45 <= tl.total_seconds() <= 55
    for x in lines:
        assert not x.split()[0].endswith(",")
    script = tl.pace()["script"]
    assert script["payoff_line"] == 8 and set(script["named_in_line"]) == {"muffler", "weep hole"}
    assert tl.line_starts()[7] / tl.total_seconds() >= 0.70
    assert "hole" not in " ".join(lines[:6]).lower()
    assert hook_gate.length_rule(tl.total_seconds()) == []


def test_visible_action_fails_on_a_frozen_film():
    rows = [tl.frame_state(f) for f in range(0, tl.frame_count(), 3)]
    for r in rows:
        r.update(depth=0.0, dirt=0.0, shell=0, drip_t=None)
    assert tl.visible_action(rows)["status"] == "FAIL"


def test_stills_cover_the_film():
    stills = tl.still_frames()
    assert stills[0] == (0, "A1-fall") and stills[-1][0] == tl.frame_count() - 1
    assert len(stills) == 30
    assert [label for _, label in stills] == [s["label"] for s in tl.segments()]
    assert [f for f, _ in stills] == sorted({f for f, _ in stills})
    assert all(tl.frame_state(f)["segment"] == label for f, label in stills)


def test_say_show_prediction():
    r = say.predict()
    assert r["status"] == "PASS", r["problems"]
    assert sum(c["kind"] == "exempt" for c in say.CLAIMS) == 0
    assert all(o["visible"] is None for f in (0, 400, 900) for o in say.show_state(f)["objects"].values())


def test_say_show_needs_the_action():
    from benchmarks.say_show import say_show

    lo, hi = (int(t * tl.FPS) for t in (tl.word_at(6, "through") - 0.3, tl.word_end(6, "through") + 0.4))
    rows = [say.show_state(f) for f in range(lo, hi)]
    for r in rows:
        r["state"] = dict(r["state"], through=False)
    claims = [c for c in say.CLAIMS if c["word"] == "through"]
    problems = say_show(claims, rows, tl, say.LINES, tl.cards(), tl.FPS)["problems"]
    assert any("through event" in p for p in problems)


# ---------------------------------------------------------------- look, files, workflow


def test_no_toy_colours_and_nothing_glows():
    src = (ROOT / "benchmarks/muffler_drain/muffler_set.py").read_text()
    assert "Emission" not in src and "ShaderNodeEmission" not in src
    for rgb in re.findall(r"\((0\.\d+), (0\.\d+), (0\.\d+)(?:, 1)?\)", src):
        r, gr, b = map(float, rgb)
        top, low = max(r, gr, b), min(r, gr, b)
        # a saturated colour may only be dark (rust, foul water, the turned pH paper), never bright
        assert top - low <= 0.38 and (top < 0.40 or low / top > 0.3), rgb
    render = (ROOT / "benchmarks/muffler_drain/render_muffler_film.py").read_text()
    from benchmarks.muffler_drain.render_muffler_film import DAYLIGHT
    from benchmarks.realism.params import quality_report

    assert quality_report(DAYLIGHT, DAYLIGHT.still_samples, (540, 960), DAYLIGHT.noise_threshold)["quality"]
    assert "R=DAYLIGHT" in render and 'world="keep"' in render and "WW.grade" not in src + render


def test_edit_layer_runs_on_every_shot():
    from PIL import Image

    from benchmarks.muffler_drain import assemble_muffler_film as film
    from benchmarks.muffler_drain import muffler_overlay

    assert film.text_on_screen()["status"] == "PASS"
    for s in tl.segments():
        st = state(s["label"])
        im = Image.new("RGB", (270, 480), (90, 86, 80))
        out = muffler_overlay.frame(im, [], st, {"hole": [135, 240]})
        assert out.size == im.size
        if s["shot"].get("circle"):
            assert out.tobytes() != muffler_overlay.frame(im, [], st, {"hole": None}).tobytes()


def test_workflow_and_docs():
    w = (ROOT / ".github/workflows/ep72-muffler-film.yml").read_text()
    assert "branches: [ep72-muffler-drain]" in w and "examples/experiments/muffler-film-request.json" in w
    assert "render_muffler_film.py" in w and "benchmarks/muffler_drain/assemble_muffler_film.py" in w and "open_diff" not in w
    for name in ("still-check", "andrew-narration"):
        assert "'ep72-muffler-drain'" in (ROOT / f".github/workflows/{name}.yml").read_text()
    plan = (ROOT / "docs/episodes/ep72-plan.md").read_text()
    assert "| Cut | Problem and response | Visible evidence |" in plan
    for link in re.findall(r"\]\((\.\./[^)]+)\)", plan):
        assert (ROOT / "docs/episodes" / link).exists()
    beats = json.loads((tl.AUDIO_DIR / "plan.json").read_text())["variants"][0]["beats"]
    assert [b["narration_en"] for b in beats] == say.LINES


def test_review_keeps_the_marker_but_removes_all_words(monkeypatch):
    from PIL import Image
    from benchmarks.muffler_drain import silent_review as review

    def no_cards(*args):
        pytest.fail("Title card in silent review")

    monkeypatch.setattr(review.overlay, "card", no_cards)
    raw = Image.new("RGB", review.SIZE, (80, 80, 80))
    review.picture(raw, tl.frame_state(0), {"hole": None})
    st = state("G2-lowest", 0.75)
    with pytest.raises(ValueError, match="Missing screen position"):
        review.picture(raw, st, {"hole": None})
    with pytest.raises(ValueError, match="size"):
        review.picture(raw.resize((270, 480)), st, {"hole": [540, 960]})
    marked = review.picture(raw, st, {"hole": [540, 960]})
    plain = review.picture(raw, dict(st, fx=dict(st["fx"], draw=[])), {"hole": None})
    assert marked.size == (540, 960) and marked.tobytes() != plain.tobytes()


def test_silent_review_requires_one_half_size_video_stream(monkeypatch):
    from benchmarks.muffler_drain import silent_review as review

    video = dict(codec_type="video", width=540, height=960, nb_read_frames=tl.frame_count(),
                 avg_frame_rate="24/1", duration=str(tl.film_seconds()), codec_name="h264")
    streams = [video]
    monkeypatch.setattr(review.subprocess, "check_output", lambda *args: json.dumps(dict(streams=streams)))
    assert review.check_video("review.mp4", tl.frame_count())["width"] == 540
    with pytest.raises(ValueError):
        review.check_video("review.mp4", tl.frame_count() - 1)
    streams.append(dict(codec_type="audio"))
    with pytest.raises(ValueError):
        review.check_video("review.mp4", tl.frame_count())


def test_silent_review_is_isolated_from_final_assembly():
    workflow = (ROOT / ".github/workflows/ep72-muffler-film.yml").read_text()
    request = json.loads((ROOT / "examples/experiments/muffler-silent-review.json").read_text())
    assert request["res_scale"] == 0.5 and request["still_run"] > 0
    assert 'run["conclusion"] == "success"' in workflow
    assert 'res_scale=0.5, film=False' in workflow
    silent, final = workflow.split("  silent-review:\n")[1].split("  final:\n")
    assert "needs.plan.outputs.review == 'true'" in silent and "needs.plan.outputs.film == 'false'" in silent
    assert "benchmarks.muffler_drain.silent_review" in silent
    assert "assemble_muffler_film" not in silent and "needs.plan.outputs.review == 'false'" in final


def test_slap_keeps_both_ends_continuous_and_off_the_road():
    poses = np.array([sim.fall(i / tl.FPS) for i in range(-12, 25)])
    tilt = np.degrees(np.arcsin(-poses[:, 2, 0]))
    assert tilt[12:22] == pytest.approx([15, 14.8, 14.1, 13, 11.4, 9.4, 6.9, 4, 0.6, -0.4], abs=0.06)
    assert np.max(np.abs(np.diff(tilt))) < 4
    for x in (-g.HALF, g.HALF):
        path = poses @ [x, 0, -g.B, 1]
        assert np.linalg.norm(np.diff(path, axis=0), axis=1).max() < 0.035
    old = np.concatenate([p["mesh"][0] for p in sim.parts().values() if p["part"] == "old_muffler"])
    assert min((old @ pose[2, :3]).min() + pose[2, 3] for pose in poses) >= 0


def test_loop_includes_organic_camera_motion(monkeypatch):
    assert tl.loop_seam()["drift_px"] < 1
    monkeypatch.setattr(tl, "drift_time", lambda f, segment: f / tl.FPS)
    assert tl.loop_seam()["status"] == "FAIL"


def test_wet_patch_follows_impact():
    assert tl.frame_state(946)["wet"] == 0 < tl.frame_state(948)["wet"]
    hit = sim.fall_seconds(tl.LOW)
    assert tl.wet_radius(hit - 0.001) == 0
    assert 0 < tl.wet_radius(hit + 0.1) < tl.wet_radius(hit + 0.2) < tl.wet_radius(hit + sim.DRIP_S + 0.1)


def test_only_approved_full_delivery():
    from benchmarks.muffler_drain.delivery import VERDICT_PATH, delivery_request

    request = dict(film=True, approved_review_run=42, approved_review_sha="a" * 40)
    run = dict(conclusion="success", head_branch="ep72-muffler-drain", head_sha="a" * 40,
               path=".github/workflows/ep72-muffler-film.yml", id=42)
    artifact = dict(name="ep72-silent-review", expired=False)
    original = "레벨 C 시험 판정\r\n## 최종 판정: 승인\r\n"
    permission = original + "## 본 렌더(1080×1920) 허락 여부\n"
    approved = permission + "**허락** — 근거"
    verdict = dict(verdict="승인", review_sha="a" * 40, review_run=42,
                   review_text=approved, review_sha256=hashlib.sha256(approved.encode()).hexdigest())
    args = ("a" * 40, "examples/experiments/muffler-film-request.json", run, [artifact], 1237, verdict, VERDICT_PATH)
    assert delivery_request(request, *args) == dict(film=True, res_scale=1, samples=64, shard=12)
    for bad in (dict(film=False), dict(level_c="approved"), dict(approved_review_run=99), dict(approved_review_sha="b" * 40),
                dict(patch={}), dict(frames_run=42), dict(samples=63), dict(res_scale=0.5)):
        with pytest.raises(ValueError):
            delivery_request({**request, **bad}, *args)
    for bad in (None, {}, dict(verdict, verdict="반려"), dict(verdict, review_sha="b" * 40), dict(verdict, review_run=99),
                dict(verdict, review_text=None), dict(verdict, review_sha256=None), dict(verdict, review_text=original.strip())):
        with pytest.raises(ValueError):
            delivery_request(request, *args[:-2], bad, VERDICT_PATH)
    for report in (original, original + "본 렌더는 불허한다", original + "## 1080×1920 본 렌더 판정\n불허",
                   permission + "허락. 단, 본 렌더를 시작하지 마세요",
                   "<!--\n" + original + "-->\n## 본 렌더 허락 여부\n허락",
                   approved + "\n## 체크리스트\n- 필수: H3", approved + "\n- [ ] (필수) H3",
                   approved + "\n## 별도 지시\n본 렌더는 불허한다",
                   "```md\n" + original + "```", "~~~\n" + original + "~~~", "    ## 최종 판정: 승인",
                   permission + "**조건부 허락.**", permission + "불허", permission + "허락. 지금은 시작할 수 없습니다."):
        record = dict(verdict, review_text=report, review_sha256=hashlib.sha256(report.encode()).hexdigest())
        with pytest.raises(ValueError, match="decision heading"):
            delivery_request(request, *args[:-2], record, VERDICT_PATH)
    report = permission + "**허락.**\n```\n## 최종 판정: 반려\n```"
    record = dict(verdict, review_text=report, review_sha256=hashlib.sha256(report.encode()).hexdigest())
    assert delivery_request(request, *args[:-2], record, VERDICT_PATH)["samples"] == 64
    with pytest.raises(ValueError):
        delivery_request(request, *args[:-1], VERDICT_PATH + "\nother.py")
    for report in ("승인", "## 최종 판정: 반려", "## 최종 판정: 조건부 승인", "## 최종 판정: 승인 보류", original + "## 최종 판정: 반려"):
        signed = dict(verdict, review_text=report, review_sha256=hashlib.sha256(report.encode()).hexdigest())
        with pytest.raises(ValueError, match="decision heading"):
            delivery_request(request, *args[:-2], signed, VERDICT_PATH)
    run["conclusion"] = "failure"
    with pytest.raises(ValueError):
        delivery_request(request, *args)


def test_whip_uses_the_other_shot_without_wrap_or_banding():
    from PIL import Image
    from benchmarks.muffler_drain import muffler_overlay as overlay

    black = Image.new("RGB", (540, 24), "black")
    white = Image.new("RGB", black.size, "white")
    for cut in (115, 562, 831, 1138):
        means = []
        for f in range(cut - 3, cut + 3):
            tr = tl.frame_state(f)["fx"]["trans"]
            assert tr["kind"] == "whip" and tr["adjacent"] == (cut if f < cut else cut - 1)
            left, right = (black, white) if f < cut else (white, black)
            row = np.asarray(overlay.whip(left, right, tr), dtype=int)[0, :, 0]
            assert np.all((0 <= np.diff(row)) & (np.diff(row) <= 3))
            means.append(row.mean())
        assert min(np.diff(means)) > 0
    with pytest.raises(ValueError):
        overlay.whip(black, None, tr)


def test_pool_builds_over_twenty_frames():
    frames = [tl.frame_state(f) for f in range(519, 541)]
    depths = np.array([st["depth"] for st in frames])
    assert depths[0] == pytest.approx(0.003, abs=0.00005)
    assert (np.diff(depths) > 0).sum() == 20
    assert depths[-1] == tl.POOL
    assert frames[11]["events"]["pooling"] and not frames[11]["events"]["pooled"]
    assert frames[-1]["events"]["pooled"]


def test_breach_follows_continuous_lip_and_leaks_at_low_edge():
    states = [tl.frame_state(f) for f in range(789, 831)]
    stages = [st["shell"] for st in states]
    assert len(sim.EATEN) >= 6 and max(np.diff(stages)) == 1
    assert sorted(set(stages)) == list(range(len(sim.EATEN) + 1))
    for i, (x, y) in enumerate(sim.LEAKS, 1):
        mesh = sim.parts()[f"cut shell {i}"]["mesh"]
        assert closed(mesh)
        assert y < g.BREACH[1]
        V = mesh[0]
        lip = V[V[:, 2] < -0.050]
        assert np.min(np.hypot(lip[:, 0] - x, lip[:, 1] - y)) < g.WALL
    for st in states:
        at = sim.pose(st).get("Hanging drop 0")
        if at is not None:
            assert tuple(at[:2, 3]) == pytest.approx(sim.LEAKS[st["shell"] - 1])
        if st["leak_t"] is not None and st["leak_t"] >= 0:
            assert st["shell"] == len(sim.EATEN)


def test_square_steel_comparison_and_pressed_plug_have_closed_surfaces():
    assert closed(g.putty()) and closed(g.gauge())
    verts, _ = g.gauge()
    radius = np.hypot(verts[:, 0], verts[:, 2])
    assert radius.min() == pytest.approx(g.HOLE_R)
    assert radius.max() > 0.017
    # A 30 by 24 mm blank. Only the four clipped corners may leave the straight cuts.
    x, z = np.abs(verts.reshape(7, -1, 3)[2][:, (0, 2)]).T
    assert np.allclose(np.maximum.reduce((x / 0.015, z / 0.012, (x + z) / 0.0262)), 1)


def test_leak_starts_below_the_opening_and_clears_it_after_release():
    for f in range(797, 825):
        st = tl.frame_state(f)
        cam, meshes = st["cam"], sim.points(st)
        centre = (*g.BREACH, tl.LOW + 0.001)
        (_, mid), = say.project(cam, [centre])[0]
        if "Hanging drop 0" in meshes:
            drop, _ = say.project(cam, meshes["Hanging drop 0"])
            assert drop[:, 1].mean() > mid
        if 812 <= f <= 814:
            falling, _ = say.project(cam, meshes["Falling drop 0"])
            assert falling[:, 1].min() > 1920


def test_spatula_smears_the_patch_over_the_hole_then_leaves():
    for mesh in g.spatula():
        assert closed(mesh)
    early, pressed, away = [sim.points(tl.frame_state(f)) for f in (1182, 1194, 1203)]
    patch = "Putty plug"
    assert early[patch][:, 0].min() > g.HOLE_R
    assert pressed[patch][:, 0].min() < -g.HOLE_R < g.HOLE_R < pressed[patch][:, 0].max()
    assert np.ptp(pressed[patch][:, 0]) > 1.6 * np.ptp(early[patch][:, 0])
    assert np.ptp(pressed[patch][:, 2]) < np.ptp(early[patch][:, 2])
    for f in range(1182, 1195):
        meshes = sim.points(tl.frame_state(f))
        tip = meshes["Blade"][:, 0].min()
        assert meshes[patch][:, 0].min() < tip < meshes[patch][:, 0].max()
        assert abs(meshes["Blade"][:, 2].max() - meshes[patch][:, 2].min()) < 0.0005
        assert meshes["Blade"][:, 2].max() < sim.HUNG
    assert away["Blade"][:, 0].min() > away[patch][:, 0].max()
    np.testing.assert_allclose(away[patch], sim.points(tl.frame_state(1196))[patch])


def test_i1_falling_bead_is_resolved_in_the_half_size_review():
    for f in (1149, 1154, 1173):
        st = tl.frame_state(f)
        xy, _ = say.project(st["cam"], sim.points(st)["Falling drop 0"])
        assert np.ptp(xy[:, 0]) / 2 >= 20
        assert 0 < xy[:, 1].min() < xy[:, 1].max() < 1920



def test_rays_cover_the_whole_patch_when_the_blade_hides_one_side():
    from benchmarks.muffler_drain.render_muffler_film import visibility_points

    pts = sim.points(tl.frame_state(1189))["Putty plug"]
    assert len(pts) == 3072
    np.testing.assert_array_equal(visibility_points(pts), pts)
    assert len(visibility_points(np.zeros((12000, 3)))) >= 48


def test_epoxy_thins_to_a_film_and_retains_blade_tracks():
    seat, face = np.split(g.putty()[0], 2)
    thickness = (seat[:, 2] - face[:, 2]).reshape(24, 64)
    assert 0.0006 < thickness.max() < 0.0008
    assert thickness[-1].max() < 0.00001
    assert np.ptp(thickness[9]) > 0.00015


def test_coupon_is_gripped_and_inside_the_frame_through_the_push():
    for f in range(1053, 1138, 4):
        st = tl.frame_state(f)
        poses = sim.pose(st)
        np.testing.assert_array_equal(poses["Sample grip"], poses["Comparison tab"])
        xy, _ = say.project(st["cam"], sim.points(st)["Comparison tab"])
        assert xy[:, 0].min() > 60 and xy[:, 0].max() < 1020
        assert xy[:, 1].min() > 0 and xy[:, 1].max() < 1920


def test_gauge_hole_sees_the_open_pipe_and_jaws_clear_the_lip():
    for f in range(1053, 1135, 3):
        st = tl.frame_state(f)
        poses = sim.pose(st)
        centre = poses["Comparison tab"][:3, 3]
        # Intersect the centre ray with the mouth. The whole bore must clear the lip.
        ray = centre - np.asarray(st["cam"]["loc"])
        at = centre + ray * ((-2.085 - centre[1]) / ray[1])
        assert np.hypot(at[0] - 0.345, at[2] - g.CAR_AT[2]) + g.HOLE_R < g.PIPE_BORE
        grip = sim.parts()["Sample grip"]["mesh"][0] + centre
        assert grip[:, 0].max() < 0.345 - g.PIPE_R
def test_sound_only_reassembly_reuses_the_approved_frames_run():
    from benchmarks.muffler_drain.reassembly import expected_shards, reassembly_request

    frames, shard = tl.frame_count(), 12
    ranges = expected_shards(frames, shard)
    assert len(ranges) == 104 and ranges[0] == (0, 11) and ranges[-1] == (1236, 1236)
    film_commit, verdict_commit, reviewed = "d" * 40, "b" * 40, "c" * 40
    film_request = dict(film=True, approved_review_run=42, approved_review_sha=reviewed, res_scale=1, samples=64, shard=shard)
    approved = dict(film=True, res_scale=1, samples=64, shard=shard)
    verdict = dict(verdict="승인", review_sha=reviewed, review_run=42)
    run = dict(id=77, path=".github/workflows/ep72-muffler-film.yml", head_branch="ep72-muffler-drain", event="push",
               status="completed", run_attempt=1, head_sha=film_commit)
    jobs = [dict(name=f"frames ({a}, {b}, render_muffler_film.py)", conclusion="success") for a, b in ranges]
    jobs += [dict(name="plan", conclusion="success"), dict(name="final", conclusion="failure")]
    job_pages = [dict(total_count=len(jobs), jobs=jobs[:100]), dict(total_count=len(jobs), jobs=jobs[100:])]
    artifacts = [dict(name=f"muffler-film-panels-{a}", expired=False) for a, _ in ranges]
    artifact_pages = [dict(total_count=len(artifacts), artifacts=artifacts[:100]),
                      dict(total_count=len(artifacts), artifacts=artifacts[100:])]

    def call(request=None, **over):
        kw = dict(film_request=film_request, approved=approved, film_commit=film_commit, film_parent=verdict_commit,
                  verdict=verdict, verdict_commit=verdict_commit, verdict_parent=reviewed, reviewed=reviewed,
                  changed_in_push=["examples/experiments/muffler-reassembly.json"],
                  changed_since_film=["benchmarks/muffler_drain/muffler_sfx.py", "benchmarks/muffler_drain/reassembly.py",
                                      ".github/workflows/ep72-muffler-film.yml", "tests/test_ep72_muffler.py",
                                      "examples/experiments/muffler-reassembly.json"],
                  run=run, job_pages=job_pages, artifact_pages=artifact_pages, frames=frames)
        kw.update(over)
        return reassembly_request(request if request is not None else dict(reassemble_from_run=77), **kw)

    assert call() == 77
    for bad in (dict(reassemble_from_run=77, extra=1), dict(reassemble_from_run=True), dict(reassemble_from_run=False),
                dict(reassemble_from_run=0), dict(reassemble_from_run=-5), dict(reassemble_from_run="77"), {}):
        with pytest.raises(ValueError):
            call(request=bad)
    for over in (dict(approved=dict(approved, samples=63)), dict(run=dict(run, path=".github/workflows/other.yml")),
                 dict(run=dict(run, head_branch="main")), dict(run=dict(run, head_sha="e" * 40)),
                 dict(run=dict(run, event="workflow_dispatch")), dict(run=dict(run, status="in_progress")),
                 dict(run=dict(run, run_attempt=2)), dict(run=dict(run, id=78)),
                 dict(film_parent="e" * 40), dict(verdict_parent="e" * 40), dict(verdict=dict(verdict, review_sha="e" * 40)),
                 dict(changed_in_push=["examples/experiments/muffler-reassembly.json", "benchmarks/muffler_drain/muffler_sfx.py"]),
                 dict(changed_since_film=["benchmarks/muffler_drain/muffler_sfx.py", "benchmarks/muffler_drain/assemble_muffler_film.py"]),
                 dict(changed_since_film=["benchmarks/muffler_drain/muffler_sfx.py"]),
                 dict(job_pages=[dict(total_count=len(jobs), jobs=jobs[:100])]),
                 dict(job_pages=[dict(total_count=len(jobs), jobs=[dict(jobs[0], conclusion="failure")] + jobs[1:])]),
                 dict(job_pages=[dict(total_count=len(jobs), jobs=jobs[1:])]),
                 dict(artifact_pages=[dict(total_count=len(artifacts), artifacts=artifacts[1:])]),
                 dict(artifact_pages=[dict(total_count=len(artifacts), artifacts=[dict(artifacts[0], expired=True)] + artifacts[1:])]),
                 dict(artifact_pages=[dict(total_count=len(artifacts), artifacts=[dict(artifacts[0], name=artifacts[1]["name"])] + artifacts[1:])]),
                 dict(artifact_pages=[dict(total_count=len(artifacts), artifacts=[dict(artifacts[0], name="muffler-film-panels-999")] + artifacts[1:])]),
                 dict(job_pages=[]), dict(artifact_pages=[])):
        with pytest.raises(ValueError):
            call(**over)


def test_ep72_reassembly_request_path_and_frames_reuse():
    w = (ROOT / ".github/workflows/ep72-muffler-film.yml").read_text()
    assert "examples/experiments/muffler-reassembly.json" in w and "reassembly_request(" in w
    assert "changed == reassembly_path" in w and "fetch-depth: 8" in w
    assert 'print("frames_run=" + str(req.get("frames_run", "")))' in w
    assert "needs.plan.outputs.frames_run == ''" in w
    assert 'fetch "${{ needs.plan.outputs.frames_run || github.run_id }}"' in w


def test_ep72_scene_sounds_duck_under_the_voice():
    from benchmarks.muffler_drain import muffler_sfx
    assert muffler_sfx.SCENE_DUCK_DB == -8.0
