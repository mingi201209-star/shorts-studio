"""The still check in several jobs, and without a verdict: still_check.py's --key-shard and still_sheet.py's merge."""
import json
import sys
import types
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks import appearance_guard, still_sheet  # noqa: E402
from tests.test_still_check import _fake_run, _shard, _still_check  # noqa: E402


def _board(tmp, clips=(), shards=3, frames=4):
    """A finished run as three render jobs and three scan processes leave it."""
    run = _fake_run(tmp, [], "PASS")
    rep = json.loads((run / "still-check.json").read_text())
    (run / "still-check.json").unlink()
    (run / "still-scan.json").unlink()
    for i in range(3):
        _shard(run, i, 3, "PASS", [], 40, i == 0)
    show = rep.pop("say_show")
    row = rep.pop("key_frames")[0]
    for i in range(shards):
        rows = []
        for f in range(frames)[i::shards]:
            panels = {}
            for key, _name in still_sheet.ORDER:
                panels[key] = f"panels/{f:05d}_{key}.png"
                Image.new("RGB", still_sheet.PANEL, (40, 90, 160)).save(run / panels[key])
            rows.append({**row, "frame": f, "clips": list(clips), "panels": panels})
        part = {**rep, "key_frames": rows, "key_shard": [i, shards], "key_all": list(range(frames)), "seconds": {"total": 5.0 + i}}
        (run / f"still-check-{i}.json").write_text(json.dumps({**part, "say_show": show} if i == 0 else part))
    return run


def _report(run):
    return json.loads((run / "still-check-report.json").read_text())


def test_shards_are_judged_once_as_one_board(tmp_path):
    run = _board(tmp_path / "ok")
    assert still_sheet.main([str(run)]) == 0
    v = _report(run)
    assert v["status"] == "PASS" and [r["frame"] for r in v["key_frames"]] == list(range(4)) and "board_shards" not in v["gates"]
    assert Image.open(run / "still-sheet.png").height == 4 * (still_sheet.HEAD + 2 * still_sheet.PANEL[1])
    assert "renders 7.0 s" in (run / "summary.md").read_text()


def _edit(run, i, **change):
    p = run / f"still-check-{i}.json"
    p.write_text(json.dumps({**json.loads(p.read_text()), **change}))


@pytest.mark.parametrize("args", [[], ["--stills-only"]])
def test_a_missing_repeated_or_odd_shard_fails(tmp_path, args):
    def fails(name, harm, word):
        run = _board(tmp_path / name)
        harm(run)
        assert still_sheet.main([str(run), *args]) == 1
        v = _report(run)
        assert v["status"] == "FAIL" and "board_shards" in v["failed"]
        assert word in " ".join(v["gates"]["board_shards"]["problems"])
    fails("missing", lambda r: (r / "still-check-1.json").unlink(), "missing or repeated")
    fails("last", lambda r: (r / "still-check-2.json").unlink(), "missing or repeated")
    fails("copied", lambda r: _edit(r, 1, key_shard=[0, 3]), "missing or repeated")
    fails("twice", lambda r: _edit(r, 1, key_frames=json.loads((r / "still-check-0.json").read_text())["key_frames"]), "twice")
    fails("empty", lambda r: _edit(r, 1, key_frames=[]), "key frames missing")
    fails("other", lambda r: _edit(r, 1, size=[540, 960]), "differ in size")
    fails("picture", lambda r: (r / "panels/00003_top_wire.png").unlink(), "without all their pictures")


def test_a_board_without_its_scan_does_not_pass(tmp_path):
    run = _board(tmp_path / "noscan")
    for p in run.glob("still-scan-*.json"):
        p.unlink()
    assert still_sheet.main([str(run)]) == 1 and "board_shards" in _report(run)["failed"]


def test_stills_only_is_not_a_verdict(tmp_path):
    for name, run in (("board", _board(tmp_path / "board", ["a x b"])), ("one", _fake_run(tmp_path / "one", ["a x b"], "PASS"))):
        for p in run.glob("still-scan*.json"):
            p.unlink()
        assert still_sheet.main([str(run), "--stills-only"]) == 0, name
        v, text = _report(run), (run / "summary.md").read_text()
        assert v["status"] == "판정 아님" and v["failed"] == [] and {g["status"] for g in v["gates"].values()} == {"판정 아님"}
        assert "PASS" not in text and "Still check: 판정 아님" in text and any("a x b" in w for w in v["warnings"])


def test_the_appearance_file_changes_no_verdict(tmp_path, monkeypatch):
    def outcome(name, clips, scan):
        run = _fake_run(tmp_path / name, clips, scan)
        code = still_sheet.main([str(run)])
        return code, (run / "still-check-report.json").read_bytes(), (run / "summary.md").read_bytes(), run
    good, bad = outcome("a", [], "PASS"), outcome("b", ["x x y"], "FAIL")
    assert (good[0], bad[0]) == (0, 1)
    looks = json.loads((good[3] / "appearance.json").read_text())
    assert looks["status"] == "MEASURED" and looks["frames"][0]["one_colour_share"] == 1.0
    monkeypatch.setattr(appearance_guard, "report", lambda items: 1 / 0)
    assert outcome("c", [], "PASS")[:3] == good[:3] and outcome("d", ["x x y"], "FAIL")[:3] == bad[:3]
    assert json.loads((tmp_path / "c/appearance.json").read_text())["status"] == "ERROR"
    monkeypatch.setattr(appearance_guard, "NAME", "no/such/folder.json")
    assert outcome("e", [], "PASS")[0] == 0


def test_key_shards_split_the_whole_list_once(monkeypatch):
    m = _still_check(monkeypatch)
    tl = types.SimpleNamespace(frame_count=lambda: 100, still_frames=lambda: [(0, "a"), (30, "b"), (60, "c")])
    keys, _hook = m.key_frames(tl, [5, 6, 30])
    parts = [m.key_share(keys, (i, 3)) for i in range(3)]
    assert sorted(f for p in parts for f in p) == sorted(keys) == [0, 5, 6, 30, 60, 99]
    assert m.key_share(keys, (0, 1)) == keys


def test_the_key_shard_option(monkeypatch):
    m = _still_check(monkeypatch)

    def args(*more):
        monkeypatch.setattr(sys, "argv", ["blender", "--", "--renderer", "r", "--out", "o", *more])
        return m.arguments()
    assert args().key_shard == (0, 1) and args("--part", "render", "--key-shard", "2/4").key_shard == (2, 4)
    for bad in (("--key-shard", "1/2"), ("--part", "scan", "--key-shard", "0/2"), ("--part", "render", "--key-shard", "2/2")):
        with pytest.raises(SystemExit):
            args(*bad)
