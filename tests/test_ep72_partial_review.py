"""EP.72's partial reviews: the reel and the stills, which can never stand in for the full silent review."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks import appearance_guard  # noqa: E402
from benchmarks import review_ranges as RR  # noqa: E402
from benchmarks.muffler_drain import muffler_timeline as tl  # noqa: E402
from benchmarks.muffler_drain import review_request as rq  # noqa: E402
from benchmarks.muffler_drain import silent_review as review  # noqa: E402

needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="needs ffmpeg")
PASS = {"status": "PASS", "problems": []}


def _part(f, path):
    st = tl.frame_state(f)
    keys = ("t", "card", "cam", "car_y", "tau", "depth", "dirt", "rust", "grow", "run", "putty", "sun", "set", "can", "shell")
    return {**{k: st[k] for k in keys}, "points": {"hole": [540, 960]}, "clips": [], "gaps": [], "realism": {"samples": 32},
            "subject_box": [0.1, 0.9, 0.1, 0.9], "part_box": [0.1, 0.9, 0.1, 0.9], "part_visible": 1.0,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def panels(root, frames, sha=None):
    """What the render jobs leave: a picture and a record a frame (each frame its own grey)."""
    root.mkdir(parents=True)
    rows = []
    for f in frames:
        path = root / f"frame_{f:05d}.png"
        Image.new("RGB", review.SIZE, (f % 200 + 20,) * 3).save(path, compress_level=1)
        rows.append({"frame": f, "segment": tl.frame_state(f)["segment"], "parts": [_part(f, path)], "render_seconds": 1.0})
    (root / f"muffler-film-frames-{frames[0]:05d}.json").write_text(
        json.dumps({"renderer_source_sha256": sha or review.renderer.sources_sha(), "frames": rows}))
    return root


def test_shots_are_the_timelines_own():
    shots = rq.shots()
    assert RR.frames_of(shots.values()) == list(range(tl.frame_count()))
    assert all(tl.frame_state(f)["segment"] == s for s, span in shots.items() for f in span)


def test_the_approved_example_and_the_whip_partners():
    r = rq.reel({"shots": ["H3-pipe", "I2-seal"], "margin": 12, "samples": 32, "res_scale": 0.5})
    assert r == {"ranges": [(1041, 1149), (1170, 1217)], "context_frames": []} and len(RR.frames_of(r["ranges"])) == 157
    assert rq.reel({"shots": ["H3-pipe"], "margin": 0})["context_frames"] == [1138]
    assert rq.reel({"shots": ["I1-drips"], "margin": 0})["context_frames"] == [1137]
    whips = [f for f in range(tl.frame_count()) if rq.whip_partner(f) is not None]
    assert RR.runs(whips) == [(112, 117), (559, 564), (828, 833), (1135, 1140)]
    for a, b in RR.runs(whips):
        assert rq.reel({"ranges": [{"frames": f"{a}-{a + 2}"}]})["context_frames"] == [a + 3]
        assert rq.reel({"ranges": [{"frames": f"{a + 3}-{b}"}]})["context_frames"] == [a + 2]


def test_plans_render_each_frame_once_and_are_never_a_film():
    p = rq.plan(rq.REEL_PATH, {"shots": ["H3-pipe"], "margin": 0})
    assert RR.frames_of(p["jobs"]) == list(range(1053, 1139)) and (p["film"], p["samples"], p["res_scale"]) == (False, 32, 0.5)
    b = rq.boundary()
    p = rq.plan(rq.STILLS_PATH, {"stills": b})
    assert RR.frames_of(p["jobs"]) == b and (0, 23) in p["jobs"] and (1228, 1236) in p["jobs"] and len(p["jobs"]) < len(b) / 4
    assert set(p) == {"jobs", "samples", "res_scale", "film"}
    for path, bad in ((rq.REEL_PATH, {"stills": [1]}), (rq.STILLS_PATH, {"shots": ["H3-pipe"]}),
                      ("examples/experiments/muffler-silent-review.json", {"shots": ["H3-pipe"]})):
        with pytest.raises(ValueError):
            rq.plan(path, bad)


@needs_ffmpeg
def test_a_reel_shows_the_range_and_reads_across_the_cut(tmp_path):
    out = tmp_path / "out"
    review.build_reel(panels(tmp_path / "p", [1135, 1136, 1137, 1138]), out, {"ranges": [{"frames": "1135-1137"}]})
    assert sorted(p.name for p in out.iterdir()) == ["ep72-review-reel-report.json", "ep72-review-reel.mp4"]
    r = json.loads((out / "ep72-review-reel-report.json").read_text())
    assert r["level_c"] == "partial" and r["approval_eligible"] is False and r["stream"]["nb_read_frames"] == "3"
    assert r["ranges"] == [{"film_frames": "1135-1137", "reel_frames": "0-2"}] and r["context_frames"] == [1138]
    status = {k: v["status"] for k, v in r["checks"].items()}
    assert {k for k, s in status.items() if s == "PASS"} == {"timeline", "no_clipping", "no_floating", "realism"}
    assert {k for k, s in status.items() if s == "NOT_EVALUATED"} == {"opening_hook", "part_closeup", "part_visible", "visible_action",
                                                                     "say_show", "loop"}


def test_a_reel_refuses_wrong_missing_or_mixed_frames(tmp_path):
    request = {"ranges": [{"frames": "1135-1137"}]}

    def refused(name, frames, word, sha=None, spoil=False):
        p = panels(tmp_path / name, frames, sha)
        if spoil:                                      # the frame across the cut counts too
            Image.new("RGB", review.SIZE).save(p / "frame_01138.png")
        with pytest.raises(ValueError, match=word):
            review.build_reel(p, tmp_path / "out", request)
    refused("context", [1135, 1136, 1137], "Missing")
    refused("shown", [1135, 1137, 1138], "Missing")
    refused("more", [1134, 1135, 1136, 1137, 1138], "unexpected")
    refused("renderer", [1135, 1136, 1137, 1138], "renderer", sha="0" * 64)
    refused("picture", [1135, 1136, 1137, 1138], "hash mismatch at frame 1138", spoil=True)
    (tmp_path / "none").mkdir()
    with pytest.raises(ValueError):
        review.build_reel(tmp_path / "none", tmp_path / "out", request)
    assert not (tmp_path / "out").exists()


def test_gates_that_need_more_frames_are_not_evaluated():
    def rows(frames, **change):
        return [{"frame": f, "segment": tl.frame_state(f)["segment"], "parts": [{"subject_box": [0.1, 0.9, 0.1, 0.9], "clips": [], "gaps": [],
                 "part_box": [0.1, 0.9, 0.1, 0.9], "part_visible": 1.0, **change}]} for f in frames]
    assert {r["status"] for r in review.preflight([]).values()} == {"NOT_EVALUATED"}
    with pytest.raises(ValueError):
        review.reel_checks([])
    assert review.preflight(rows(range(23)))["opening_hook"]["status"] == "NOT_EVALUATED"
    assert review.preflight(rows(range(24)))["opening_hook"]["status"] == "PASS"
    assert review.preflight(rows(range(24), subject_box=[0.4, 0.5, 0.4, 0.5]))["opening_hook"]["status"] == "FAIL"
    a, b = rq.shots()["I2-seal"]
    whole = review.reel_checks(_timed(rows(range(a, b + 1))))
    assert whole["part_closeup"]["scope"] == whole["part_visible"]["scope"] == ["I2-seal"] and whole["part_visible"]["status"] == "PASS"
    assert review.reel_checks(_timed(rows(range(a, b + 1), part_visible=0.1)))["part_visible"]["status"] == "FAIL"
    assert review.reel_checks(_timed(rows(range(a, b))))["part_visible"]["status"] == "NOT_EVALUATED"


def _timed(rows):
    for r in rows:
        st = tl.frame_state(r["frame"])
        r["parts"][0] = {**{k: st[k] for k in ("t", "card", "cam", "car_y", "tau", "depth", "dirt", "rust", "grow", "run", "putty", "sun",
                                              "set", "can", "shell")}, **r["parts"][0]}
    return rows


def test_stills_bring_the_loop_and_opening_early_without_failing(tmp_path, monkeypatch):
    n = tl.frame_count()
    edge = [*range(9), *range(n - 9, n)]
    p = panels(tmp_path / "p", edge)
    review.build_stills(p, tmp_path / "out", {"stills": edge})
    names = {q.name for q in (tmp_path / "out").iterdir()}
    assert {"ep72-review-stills-sheet.jpg", "ep72-review-stills-report.json", "appearance.json", "frame_00000.png"} <= names
    r = json.loads((tmp_path / "out/ep72-review-stills-report.json").read_text())
    assert r["level_c"] == "partial" and r["approval_eligible"] is False and r["preflight"]["opening_hook"]["status"] == "NOT_EVALUATED"
    assert r["preflight"]["loop"]["status"] == "FAIL"                  # these greys jump at the seam; the job went on
    p = panels(tmp_path / "q", edge[:-1])
    review.build_stills(p, tmp_path / "out2", {"stills": edge[:-1]})
    assert json.loads((tmp_path / "out2/ep72-review-stills-report.json").read_text())["preflight"]["loop"]["status"] == "NOT_EVALUATED"
    with pytest.raises(ValueError, match="Missing"):
        review.build_stills(p, tmp_path / "out3", {"stills": edge})
    with pytest.raises(ValueError, match="renderer"):
        review.build_stills(panels(tmp_path / "s", [5], "0" * 64), tmp_path / "out3", {"stills": [5]})
    (tmp_path / "q/frame_00000.png").write_bytes((tmp_path / "q/frame_00001.png").read_bytes())
    with pytest.raises(ValueError, match="hash mismatch"):
        review.build_stills(p, tmp_path / "out3", {"stills": edge[:-1]})


@needs_ffmpeg
def test_the_full_review_is_the_same_whatever_the_appearance_says(tmp_path, monkeypatch):
    """A three-frame film with its gates stood in for: report, video and exit are the same with the guard working or broken."""
    src = panels(tmp_path / "p", [0, 1, 2])
    monkeypatch.setattr(tl, "frame_count", lambda: 3)
    for gate in ("telemetry_matches_timeline", "no_clipping", "part_closeup", "part_visible", "visible_action", "say_show", "quality", "loop"):
        monkeypatch.setattr(review.film, gate, lambda *a: dict(PASS))

    def run(name):
        out = tmp_path / name
        try:
            review.build(src, out)
            code = 0
        except SystemExit as e:
            code = e.code
        return code, (out / "ep72-review-report.json").read_bytes(), (out / "ep72-silent-review.mp4").read_bytes()
    real, still_frames = appearance_guard.report, tl.still_frames
    for status in ("PASS", "FAIL"):
        monkeypatch.setattr(review.film, "loop", lambda *a, s=status: {"status": s, "problems": [s]})
        monkeypatch.setattr(appearance_guard, "report", real)
        monkeypatch.setattr(tl, "still_frames", still_frames)
        good = run("good" + status)
        assert good[0] == (0 if status == "PASS" else {"loop": ["FAIL"]})
        assert json.loads((tmp_path / f"good{status}/appearance.json").read_text())["status"] == "MEASURED"
        assert sorted(q.name for q in (tmp_path / f"good{status}").iterdir()) == ["appearance.json", "ep72-review-report.json", "ep72-silent-review.mp4"]
        monkeypatch.setattr(tl, "still_frames", lambda: 1 / 0)
        assert run("frames" + status) == good
        assert json.loads((tmp_path / f"frames{status}/appearance.json").read_text())["status"] == "ERROR"
        monkeypatch.setattr(appearance_guard, "report", lambda items: 1 / 0)
        assert run("guard" + status) == good
    assert b"appearance" not in good[1] and json.loads(good[1])["level_c"] == "pending"
