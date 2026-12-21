"""The shared rules of partial reviews and job splitting: benchmarks/review_ranges.py and benchmarks/shard_plan.py."""
import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks import review_ranges as RR  # noqa: E402
from benchmarks import shard_plan as SP  # noqa: E402

SHOTS = {"A": (0, 99), "B": (100, 149), "C": (150, 199), "D": (200, 999)}
N = 1000


def reel(partner=lambda f: None, **request):
    return RR.reel(request, SHOTS, N, partner)


@pytest.mark.parametrize("bad", [
    {}, {"shots": []}, {"shots": [], "ranges": []}, {"shots": ["Z"]}, {"shots": "B"}, {"shots": [["B"]]}, {"shots": ["B", "B"]},
    {"shots": ["B"], "film": True}, {"shots": ["B"], "margin": -1}, {"shots": ["B"], "margin": 25}, {"shots": ["B"], "margin": 1.0},
    {"shots": ["B"], "margin": True}, {"shots": ["B"], "samples": 64}, {"shots": ["B"], "samples": 32.0},
    {"shots": ["B"], "res_scale": 1}, {"shots": ["B"], "res_scale": "0.5"}, {"ranges": [{"frames": "20-10"}]},
    {"ranges": [{"frames": "990-1000"}]}, {"ranges": [{"frames": "-1-5"}]}, {"ranges": [{"frames": "5"}]}, {"ranges": ["1-5"]},
    {"ranges": [{"frames": "1-5", "shard": 2}]}, {"ranges": [{"frames": "1-5"}, {"frames": "5-9"}]}, {"shots": ["D"]},
    {"ranges": [{"frames": "0-480"}]}, {"shots": ["B"], "ranges": {"frames": "1-5"}}])
def test_a_reel_request_it_does_not_understand_is_refused(bad):
    with pytest.raises(ValueError):
        reel(**bad)
    with pytest.raises(ValueError):
        RR.reel([bad], SHOTS, N, lambda f: None)


def test_margins_widen_shots_only_and_merge():
    assert reel(shots=["B"])["ranges"] == [(88, 161)]
    assert reel(shots=["C", "B"], margin=0, samples=32, res_scale=0.5)["ranges"] == [(100, 199)]
    assert reel(shots=["A"], margin=24)["ranges"] == [(0, 123)]                                # not wrapped, not below 0
    assert reel(ranges=[{"frames": "300-310"}, {"frames": "20-20"}], margin=24)["ranges"] == [(20, 20), (300, 310)]
    assert reel(shots=["B"], ranges=[{"frames": "150-170"}])["ranges"] == [(88, 170)]           # the union
    assert len(RR.frames_of(reel(ranges=[{"frames": "0-479"}])["ranges"])) == 480


def test_partners_across_a_cut_are_context_only_when_not_shown():
    def partner(f):
        return 100 if f in (97, 98, 99) else 99 if f in (100, 101, 102) else None
    assert reel(partner, ranges=[{"frames": "90-98"}])["context_frames"] == [100]
    assert reel(partner, ranges=[{"frames": "101-120"}])["context_frames"] == [99]
    assert reel(partner, ranges=[{"frames": "90-120"}])["context_frames"] == []


@pytest.mark.parametrize("bad", [{}, {"stills": []}, {"stills": [1000]}, {"stills": [-1]}, {"stills": [1, 1]}, {"stills": [True]},
                                 {"stills": ["1"]}, {"stills": 5}, {"stills": [1], "samples": 64}, {"stills": [1], "res_scale": 1.0},
                                 {"stills": [1], "shots": ["A"]}, {"stills": list(range(481))}])
def test_a_stills_request_it_does_not_understand_is_refused(bad):
    with pytest.raises(ValueError):
        RR.stills(bad, N)


def test_boundary_frames_hold_what_the_opening_and_the_loop_need():
    b = RR.boundary_frames(SHOTS, N)
    assert not RR.missing_for_opening(b, 24) and not RR.missing_for_loop(b, N)
    assert {98, 99, 100, 101, 148, 149, 150, 151} <= set(b) and 97 not in b and 102 not in b
    assert RR.missing_for_opening(range(13), 24) == list(range(13, 24)) and len(RR.missing_for_loop([], N)) == 18


# ---------------------------------------------------------------- splitting by cost

COST_N = 1237


def table(tmp_path, seconds, res_scale=0.5, samples=32):
    p = tmp_path / "costs.json"
    p.write_text(json.dumps({"source": {"run": 1, "renderer_source_sha256": "a", "res_scale": res_scale, "samples": samples},
                             "render_seconds": seconds}))
    return p


def slow_close_ups():
    rng = random.Random(3)
    return [rng.uniform(30, 50) * (3 if 600 <= f < 800 else 1) for f in range(COST_N)]


@pytest.mark.parametrize("size,res_scale,samples", [(31, 0.5, 32), (12, 1, 64)])
def test_the_cost_split_covers_every_frame_once(tmp_path, size, res_scale, samples):
    rows, note = SP.shard_ranges(table(tmp_path, slow_close_ups()), COST_N, size, res_scale, samples)
    assert note["split"] == "cost" and note["cost_min"] < note["equal_min"] and note["longest_job_min"] <= 120
    assert 1 < len(rows) <= 256
    spans = [tuple(int(v) for v in r["frames"].split("-")) for r in rows]
    assert [f for a, b in spans for f in range(a, b + 1)] == list(range(COST_N))
    assert all(set(r) == {"frames", "shard"} and r["shard"] == b - a + 1 for r, (a, b) in zip(rows, spans))


def test_the_equal_split_stays_without_a_table_that_helps(tmp_path):
    def why(path, n=COST_N, size=31):
        rows, note = SP.shard_ranges(path, n, size, 0.5, 32)
        assert rows == [] and note["split"] == "equal"
        return note["why"]
    assert why(tmp_path / "none.json") == "no cost table"
    assert "1236 frames" in why(table(tmp_path, [40.0] * 1236))
    for bad in (0, -1, float("nan"), "40", None, True):
        assert "positive number" in why(table(tmp_path, [40.0] * 1236 + [bad]))
    broken = tmp_path / "broken.json"
    for text in ("", "[]", "{}", "null", '{"source": {}, "render_seconds": [1]}'):
        broken.write_text(text)
        why(broken, 1)
    assert "no faster" in why(table(tmp_path, [40.0] * 200), 200, 10)              # already even: twenty equal jobs
    assert "120 min" in why(table(tmp_path, [40.0] * 1236 + [7300.0]))             # one frame longer than a job may be


@pytest.mark.parametrize("size,res_scale,samples", [(31, 0.5, 32), (12, 1.0, 64)], ids=["silent review", "final render"])
def test_the_committed_cost_table_splits_ep72(size, res_scale, samples):
    from benchmarks.muffler_drain.review_request import COSTS
    rows, note = SP.shard_ranges(COSTS, COST_N, size, res_scale, samples)
    assert note["split"] == "cost" and note["cost_min"] < note["equal_min"] and note["source"]["run"] == 50751970794
    spans = [tuple(int(v) for v in r["frames"].split("-")) for r in rows]
    assert [f for a, b in spans for f in range(a, b + 1)] == list(range(COST_N))      # 0-1236, no gap and no overlap
    assert [r["shard"] for r in rows] == [b - a + 1 for a, b in spans]                # so the plan step cuts none of them again
    assert len(rows) == note["jobs"] <= 256
    costs, _ = SP.read_costs(COSTS, COST_N, res_scale, samples)
    assert max(SP.job_seconds(costs, spans)) <= 120 * 60


def test_a_run_of_frames_shares_a_job():
    assert SP.pack([(0, 23), (66, 69), (113, 113)], 31) == [(0, 23), (66, 69), (113, 113)]
    assert SP.pack([(0, 63)], 31) == [(0, 30), (31, 61), (62, 63)]
    with pytest.raises(ValueError):
        SP.pack([(2 * i, 2 * i) for i in range(257)], 31)
    runs = [(1041, 1149), (1170, 1217)]
    assert len(SP.pack(runs, SP.reel_size(runs))) == 20
    many = [(10 * i, 10 * i + 3) for i in range(30)]
    assert SP.pack(many, SP.reel_size(many)) == many


def _shards(tmp_path, frames=((0, 1), (2,)), shas=("a", "a")):
    for k, (fs, sha) in enumerate(zip(frames, shas)):
        (tmp_path / f"p{k}").mkdir(parents=True)
        (tmp_path / f"p{k}/muffler-film-frames-{fs[0]:05d}.json").write_text(json.dumps(
            {"renderer_source_sha256": sha, "frames": [{"frame": f, "render_seconds": 10.0 + f} for f in fs]}))
    return tmp_path


def test_the_cost_table_comes_from_one_whole_render(tmp_path):
    out = tmp_path / "costs.json"
    SP.main([str(_shards(tmp_path / "ok")), str(out), "--run", "42", "--res-scale", "0.5", "--samples", "32"])
    t = json.loads(out.read_text())
    assert t["source"] == {"run": 42, "renderer_source_sha256": "a", "res_scale": 0.5, "samples": 32}
    assert t["render_seconds"] == [10.0, 11.0, 12.0] and t["frame_count"] == 3
    for name, kw in (("mixed", {"shas": ("a", "b")}), ("twice", {"frames": ((0, 1), (1, 2))}), ("gap", {"frames": ((0, 1), (3,))})):
        with pytest.raises(ValueError):
            SP.cost_table(_shards(tmp_path / name, **kw), 1, 0.5, 32, "muffler-film-frames-*.json")
    (tmp_path / "empty").mkdir()
    with pytest.raises(ValueError):
        SP.cost_table(tmp_path / "empty", 1, 0.5, 32, "muffler-film-frames-*.json")


# ---------------------------------------------------------------- the still check's jobs


def test_the_still_check_is_one_job_unless_asked():
    one = {"stills_only": False, "sharded": False, "matrix": {"include": [{"role": "all", "index": 0, "shard": "0/1"}]}}
    assert SP.still_plan({"renderer": "x", "scan_budget": 10}) == one            # a small budget never means "do not judge"
    assert SP.still_plan({"stills_only": True}) == {**one, "stills_only": True}
    jobs = SP.still_plan({"board_shards": 3})["matrix"]["include"]
    assert [(j["role"], j["shard"]) for j in jobs] == [("board", "0/3"), ("board", "1/3"), ("board", "2/3"), ("scan", "0/1")]
    assert all(j["role"] == "board" for j in SP.still_plan({"board_shards": 3, "stills_only": True})["matrix"]["include"])
    for bad in ({"stills_only": "true"}, {"stills_only": 1}, {"stills_only": None}, {"board_shards": 0}, {"board_shards": 21},
                {"board_shards": True}, {"board_shards": "4"}):
        with pytest.raises(ValueError):
            SP.still_plan(bad)
