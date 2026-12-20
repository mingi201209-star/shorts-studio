"""The still check (benchmarks/still_check.py in Blender, benchmarks/still_sheet.py after it): its rules match the film gates'
own, EP.65's timeline names its contact frames, the request is valid, and the sheet's verdict fails on any failed check."""
from __future__ import annotations

import ast
import json
import math
import re
from pathlib import Path

from PIL import Image

from benchmarks import still_sheet
from benchmarks.hydrolock import assemble_hydro_film as hydro
from benchmarks.parking_pawl import pawl_sim as ps
from benchmarks.parking_pawl import pawl_timeline as tl

ROOT = Path(__file__).resolve().parents[1]


def _constants(path: Path) -> dict:
    """Module-level NAME = literal assignments of a file that imports bpy (so it cannot be imported here)."""
    out = {}
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign):
            try:
                value = ast.literal_eval(node.value)
            except ValueError:
                continue
            for t in node.targets:
                if isinstance(t, ast.Name):
                    out[t.id] = value
                elif isinstance(t, ast.Tuple) and isinstance(value, tuple):
                    out.update({n.id: v for n, v in zip(t.elts, value) if isinstance(n, ast.Name)})
    return out


def test_rules_match_the_film_gates():
    c = _constants(ROOT / "benchmarks/still_check.py")
    assert (c["VISIBLE_MIN"], c["VISIBLE_FLOOR"]) == (hydro.VISIBLE_MIN, hydro.VISIBLE_FLOOR)
    assert still_sheet.CAPTION_BAND == hydro.CAPTION_BAND and still_sheet.CAPTION_BAND_LOW == hydro.CAPTION_BAND_LOW
    assert still_sheet.FILM_H == hydro.H


def test_ep65_contact_frames():
    rows = tl.still_frames()
    frames = [f for f, _ in rows]
    assert frames == sorted(frames) and len(frames) == len(set(frames))
    assert all(0 < f < tl.frame_count() - 1 for f in frames)
    segs = tl.segments()
    by_label = {lab.split(":")[0]: f for f, lab in rows}
    assert {"B3-drop", "C2-lean", "D2-clunk", "J4-loop"} <= set(by_label)
    a, b = tl.frame_state(by_label["B3-drop"] - 1, segs)["mech"], tl.frame_state(by_label["B3-drop"], segs)["mech"]
    assert a["alpha"] >= tl.SEATED > b["alpha"]                                    # the tooth drops in on this frame
    a, b = tl.frame_state(by_label["C2-lean"] - 1, segs)["mech"], tl.frame_state(by_label["C2-lean"], segs)["mech"]
    assert a["load"] < 0.99 <= b["load"]                                           # the gear comes onto it on this frame
    a, b = tl.frame_state(by_label["J4-loop"] - 1, segs), tl.frame_state(by_label["J4-loop"], segs)
    assert a["clock"] < ps.first_contact() <= b["clock"]                           # the red nose reaches the pearl tail
    assert math.isclose(tl.SEATED, math.radians(0.5))


def test_request_names_a_renderer():
    r = json.loads((ROOT / "examples/experiments/still-check-request.json").read_text())
    assert (ROOT / r["renderer"]).is_file() and r["renderer"].startswith("benchmarks/")
    assert all(isinstance(f, int) for f in r.get("frames", [])) and int(r.get("clip_every", 24)) >= 0
    for m in r.get("prepare", []):        # modules run with python before Blender (the workflow allows benchmarks.<pkg>.<module>)
        assert re.fullmatch(r"benchmarks\.[a-z0-9_]+\.[a-z0-9_]+", m) and (ROOT / (m.replace(".", "/") + ".py")).is_file(), m


def _fake_run(tmp: Path, clips: list[str], scan_status: str) -> Path:
    (tmp / "panels").mkdir(parents=True)
    panels = {}
    for key, _name in still_sheet.ORDER:
        Image.new("RGB", still_sheet.PANEL, (40, 90, 160)).save(tmp / "panels" / f"00000_{key}.png")
        panels[key] = f"panels/00000_{key}.png"
    row = {"frame": 0, "label": "frame 1: the peak", "segment": "A1-crash", "set": "street", "card": "IN PARK", "caption_low": False,
           "clips": clips, "gaps": [], "subject_box": [0.1, 0.9, 0.2, 0.6], "subject_inside": 1.0, "subject_width": 0.8, "part": None,
           "part_box": None, "part_visible": None, "panels": panels}
    (tmp / "still-check.json").write_text(json.dumps({"renderer": "benchmarks/x/render_x_film.py", "realism": {"on": True}, "size": [270, 480],
                                                      "say_show": {"status": "PASS", "level": "B", "problems": []},
                                                      "key_frames": [row], "seconds": {"total": 1.0}}))
    gate = {"status": scan_status, "problems": [] if scan_status == "PASS" else ["frame 9 (B1): a x b"]}
    (tmp / "still-scan.json").write_text(json.dumps({"no_clipping": gate, "no_floating": {"status": "PASS", "problems": [], "frames_checked": 9},
                                                     "opening_hook": {"status": "PASS", "problems": []},
                                                     "part_visible": {"status": "PASS", "problems": []}, "seconds": {"total": 1.0}}))
    return tmp


def test_sheet_and_verdict(tmp_path):
    ok = _fake_run(tmp_path / "ok", [], "PASS")
    assert still_sheet.main([str(ok)]) == 0
    im = Image.open(ok / "still-sheet.png")
    assert im.size == (4 * still_sheet.PANEL[0], still_sheet.HEAD + 2 * still_sheet.PANEL[1])
    assert json.loads((ok / "still-check-report.json").read_text())["status"] == "PASS"
    assert "Still check: PASS" in (ok / "summary.md").read_text()
    bad = _fake_run(tmp_path / "bad", ["Body x Bumper"], "FAIL")
    assert still_sheet.main([str(bad)]) == 1
    v = json.loads((bad / "still-check-report.json").read_text())
    assert v["status"] == "FAIL" and v["failed"] == ["no_clipping"]


def _shard(tmp: Path, i: int, n: int, status: str, problems: list[str], checked: int, gates: bool, left_out: int = 0) -> None:
    rep = {"shard": [i, n], "no_clipping": {"status": status, "frames_checked": checked, "every": 24, "problems": problems,
                                            "left_out_for_time": left_out, "budget": 45.0},
           "no_floating": {"status": "PASS", "frames_checked": checked, "left_out_for_time": left_out, "problems": []},
           "seconds": {"total": 10.0 + i}}
    if gates:
        rep.update({"opening_hook": {"status": "PASS", "problems": []}, "part_visible": {"status": "PASS", "problems": []}})
    (tmp / f"still-scan-{i}.json").write_text(json.dumps(rep))


def test_scan_shards_merge(tmp_path):
    run = _fake_run(tmp_path / "shards", [], "PASS")
    (run / "still-scan.json").unlink()
    _shard(run, 0, 3, "PASS", [], 40, True)
    _shard(run, 1, 3, "FAIL", ["frame 480 (C1): Pawl x Gear"], 41, False, left_out=5)
    _shard(run, 2, 3, "FAIL", ["frame 96 (A3): Body x Bumper"], 40, False, left_out=3)
    merged = still_sheet.scan_report(run)
    nc = merged["no_clipping"]
    assert nc["status"] == "FAIL" and nc["frames_checked"] == 121 and nc["left_out_for_time"] == 8
    assert nc["problems"] == ["frame 96 (A3): Body x Bumper", "frame 480 (C1): Pawl x Gear"]     # in frame order
    assert merged["opening_hook"]["status"] == "PASS" and merged["seconds"] == {"total": 12.0, "shards": [10.0, 11.0, 12.0]}
    assert still_sheet.main([str(run)]) == 1
    md = (run / "summary.md").read_text()
    assert "in 3 processes" in md and "Clipping checked on 121 of 129 frames" in md and "8 left out to keep within 45 s" in md


def test_a_missing_scan_shard_fails(tmp_path):
    run = _fake_run(tmp_path / "gap", [], "PASS")
    (run / "still-scan.json").unlink()
    _shard(run, 0, 3, "PASS", [], 40, True)
    _shard(run, 2, 3, "PASS", [], 40, False)
    merged = still_sheet.scan_report(run)
    assert merged["no_clipping"]["status"] == "FAIL" and "missing" in merged["no_clipping"]["problems"][0]
    assert still_sheet.main([str(run)]) == 1


def test_caption_band_over_the_subject_or_part():
    row = {"subject_box": [0.1, 0.9, 0.2, 0.6], "part_box": None, "caption_low": False}
    assert still_sheet.under_captions(row) == ("subject", round(320 / 768, 3))     # film rows 768-1536 under the band 880-1200
    row["caption_low"] = True                                                          # the low band, 1160-1480
    assert still_sheet.under_captions(row) == ("subject", round(320 / 768, 3))
    row.update(part_box=[0.4, 0.6, 0.7, 0.9], caption_low=False)                       # a part shot: the part, rows 192-576
    assert still_sheet.under_captions(row) == ("part", 0.0)
    assert still_sheet.under_captions({"subject_box": None, "part_box": None}) is None


def test_the_summary_warns_of_words_over_the_subject(tmp_path):
    run = _fake_run(tmp_path / "words", [], "PASS")
    assert still_sheet.main([str(run)]) == 0                                           # a warning, not a failure
    v = json.loads((run / "still-check-report.json").read_text())
    assert any("caption band covers 42% of the subject's height" in w for w in v["warnings"])
    assert "| 42% of the subject |" in (run / "summary.md").read_text()


def _still_check(monkeypatch):
    """benchmarks/still_check.py with stand-ins for Blender's modules (scan() uses none of Blender) and a clock that ticks one
    second each time it is read."""
    import importlib.util
    import itertools
    import sys
    import types

    mathutils = types.ModuleType("mathutils")
    mathutils.Euler = mathutils.Vector = object
    monkeypatch.setitem(sys.modules, "bpy", types.ModuleType("bpy"))
    monkeypatch.setitem(sys.modules, "mathutils", mathutils)
    monkeypatch.setattr(sys, "path", list(sys.path))
    spec = importlib.util.spec_from_file_location("still_check_under_test", ROOT / "benchmarks/still_check.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    ticks = itertools.count()
    monkeypatch.setattr(m, "time", types.SimpleNamespace(time=lambda: float(next(ticks))))
    return m


class _Timeline:
    """4 s at 24 fps: an opening shot (2.5 s), a part shot (1 s), a last shot."""
    FPS = 24
    SEGS = [{"label": "A1-open", "t0": 0.0, "t1": 2.5, "shot": {}},
            {"label": "B1-pawl", "t0": 2.5, "t1": 3.5, "shot": {"part": "pawl"}},
            {"label": "C1-loop", "t0": 3.5, "t1": 4.0, "shot": {}}]

    def frame_count(self):
        return 96

    def frame_state(self, f, segs):
        return {"frame": f, "segment": next(s["label"] for s in segs if f < s["t1"] * self.FPS)}

    def line_starts(self):
        return [0.0, 2.0]


class _Renderer:
    def __init__(self):
        self.placed = []

    def place(self, ctx, st):
        self.placed.append(st["frame"])
        part = st["segment"] == "B1-pawl"
        return {"subject_box": [0.1, 0.9, 0.2, 0.8], "part": "pawl" if part else None, "part_visible": 0.9 if part else None}

    def clip_check(self, ctx, st):
        return []


def _scan(monkeypatch, budget):
    m, tl, R = _still_check(monkeypatch), _Timeline(), _Renderer()
    out = m.scan(R, {}, tl, tl.SEGS, {0: "frame 1", 95: "last frame"}, 24, {}, (0, 1), budget)
    return out, R.placed


def test_the_scan_time_limit_never_reads_as_a_pass(monkeypatch):
    out, placed = _scan(monkeypatch, 0.5)           # the clock passes the limit at the first frame after the key frames
    assert placed == [0, 95]
    nc = out["no_clipping"]
    assert (nc["frames_checked"], nc["left_out_for_time"], nc["cuts_left_out"]) == (2, 7, 4)
    assert out["opening_hook"]["status"] == "PASS"      # frame 1 is a key frame: checked, and the note says on how little
    assert out["opening_hook"]["note"] == "on 1 of the first second's 24 frames: the time limit"
    assert out["part_visible"]["status"] == "SKIP" and "part shots" in out["part_visible"]["problems"][0]


def test_a_cut_short_opening_still_spans_the_first_second(monkeypatch):
    out, placed = _scan(monkeypatch, 6.5)           # six frames after the key frames
    assert placed[2:] == [16, 8, 4, 20, 12, 2]
    assert out["opening_hook"]["note"] == "on 7 of the first second's 24 frames: the time limit"
    out, placed = _scan(monkeypatch, 0.0)           # no limit: everything, no notes
    assert out["no_clipping"]["frames_checked"] == 9 and out["no_clipping"]["left_out_for_time"] == 0
    assert out["opening_hook"]["status"] == "PASS" and "note" not in out["opening_hook"]
    assert out["part_visible"]["status"] == "PASS" and "note" not in out["part_visible"]
    assert out["part_visible"]["shots"][0]["frames"] == [72, 78, 83]


def test_every_clip_check_of_the_renderer_counts(monkeypatch):
    """A renderer's main() may add more checks to a frame's clips (EP.68: clip_check + clip_check_brake + clip_check_cab)."""
    import types

    m = _still_check(monkeypatch)
    R = types.ModuleType("renderer_with_three_checks")
    R.clip_check = lambda ctx, st: ["Tyre x Road"] if st["frame"] == 5 else []
    R.clip_check_brake = lambda ctx: ["Pushrod x Chamber"]
    R.clip_check_cab = lambda ctx, st: []
    assert m.clips_of(R, {}, {"frame": 5}) == ["Tyre x Road", "Pushrod x Chamber"]
    assert m.clips_of(R, {}, {"frame": 6}) == ["Pushrod x Chamber"]


def test_say_show_requires_measured_poses(monkeypatch):
    from benchmarks.say_show import claim
    m = _still_check(monkeypatch)
    tl = _Timeline()
    tl.__name__ = "benchmarks.example_timeline"
    tl.CLAIMS = [claim(1, "wheel", "visible", ("wheel",))]
    tl.LINES = ["Wheel."]
    tl.cards = lambda: []
    tl.word_at = lambda *_: 1.
    tl.word_end = lambda *_: 1.25
    def pose(visibility):
        return {"objects": {"wheel": {"size": (110, 110), "inside": .9, "visible": visibility}}}

    tl.show_state = lambda f: dict(pose(None), frame=f, t=f/24, segment="A1-open")
    R = _Renderer()
    path = "benchmarks/example/render_example.py"
    assert m.check_show(path, R, {}, tl, tl.SEGS)["status"] == "FAIL"
    R.place = lambda *_: {"show": pose(None)}
    assert m.check_show(path, R, {}, tl, tl.SEGS)["status"] == "FAIL"
    R.place = lambda *_: {"show": pose(.51)}
    result = m.check_show(path, R, {}, tl, tl.SEGS)
    assert result["status"] == "PASS" and result["level"] == "B"
    assert result["prediction"]["visibility"] == "UNMEASURED"
    assert m.check_show("benchmarks/open_diff/render_diff_film.py", R, {}, tl, tl.SEGS)["status"] == "SKIP"
    assert still_sheet.verdict({"renderer": path, "key_frames": []})["gates"]["say_show"]["status"] == "FAIL"
