"""No floating parts (benchmarks/part_contact.py, owner 2026-12-19: "클로드가 가끔 부품을 떨어지게 붙여놔"): the judgement from measured
gaps, the gates (assembly, still check, still sheet), the rule that every renderer from EP.71 on has a contact check, and the
measurement itself in Blender when one is installed."""
from __future__ import annotations

import json
import os
import re
import subprocess
import types
from pathlib import Path

import pytest

from benchmarks import part_contact as PC
from benchmarks import still_sheet

ROOT = Path(__file__).resolve().parents[1]
MM = 0.001


# ---------------------------------------------------------------- judge()

def test_parts_that_touch_pass():
    gaps = {("bracket", "apron"): 0.0, ("bolt", "bracket"): 0.0002}
    assert PC.judge(["apron", "bracket", "bolt"], gaps, [PC.joint("bracket", "apron")], anchors=["apron"]) == []


def test_a_part_a_little_off_its_seat_fails():
    gaps = {("apron", "bracket"): 2.4 * MM}
    problems = PC.judge(["apron", "bracket"], gaps, [PC.joint("bracket", "apron")], anchors=["apron"])
    assert problems[0] == "bracket ~ apron: 2.4 mm apart (should touch)"
    assert problems[1] == "bracket floats: 2.4 mm from apron, the nearest part that holds"


def test_a_declared_moving_clearance_is_allowed_and_no_more():
    j = [PC.joint("hook", "pin", clearance=0.8 * MM, why="the hook turns on its pin")]
    assert PC.judge(["pin", "hook"], {("hook", "pin"): 0.7 * MM}, j, anchors=["pin"]) == []
    assert PC.judge(["pin", "hook"], {("hook", "pin"): 1.2 * MM}, j, anchors=["pin"]) == []    # within clearance + CONTACT_TOL
    problems = PC.judge(["pin", "hook"], {("hook", "pin"): 2.0 * MM}, j, anchors=["pin"])
    assert problems == ["hook ~ pin: 2.0 mm apart (allowed 0.8 mm: the hook turns on its pin)",
                        "hook floats: 2.0 mm from pin, the nearest part that holds"]
    with pytest.raises(ValueError):
        PC.joint("a", "b", clearance=-0.001)


def test_an_undeclared_gap_is_a_floating_part():
    """No joint declared: a part held by nothing (only a gap to its neighbour) floats; one touching a held part is held."""
    gaps = {("body", "hinge"): 0.0, ("hinge", "hood"): 0.0, ("body", "badge"): 1.5 * MM}
    assert PC.judge(["body", "hinge", "hood", "badge"], gaps, anchors=["body"]) == [
        "badge floats: 1.5 mm from body, the nearest part that holds"]
    assert PC.judge(["body", "nut"], {}, anchors=["body"]) == ["nut floats: nothing that holds it within 20 mm"]


def test_a_group_floats_together():
    """Two parts seated on each other but on nothing held: both float."""
    gaps = {("bolt", "plate"): 0.0, ("frame", "plate"): 3.0 * MM}
    problems = PC.judge(["frame", "plate", "bolt"], gaps, anchors=["frame"])
    assert problems == ["plate floats: 3.0 mm from frame, the nearest part that holds",
                        "bolt floats: nothing that holds it within 20 mm"]


def test_parts_declared_free_hold_what_touches_them():
    gaps = {("debris", "chip"): 0.0}
    assert PC.judge(["road", "debris", "chip"], gaps, anchors=["road"], free=["debris"]) == []
    assert PC.judge(["road", "debris", "chip"], gaps, anchors=["road"]) == [
        "debris floats: nothing that holds it within 20 mm", "chip floats: nothing that holds it within 20 mm"]


def test_with_no_anchor_shown_the_parts_must_hang_together():
    """A close-up of one mechanism: the biggest group holds; a part apart from it floats."""
    gaps = {("fork", "pawl"): 0.0, ("pawl", "spring"): 0.0, ("fork", "rivet"): 1.0 * MM}
    assert PC.judge(["fork", "pawl", "spring"], gaps, anchors=["car"]) == []
    assert PC.judge(["fork", "pawl", "spring", "rivet"], gaps, anchors=["car"]) == [
        "rivet floats: 1.0 mm from fork, the nearest part that holds"]


def test_a_joint_with_a_part_not_shown_is_not_judged():
    assert PC.judge(["apron"], {}, [PC.joint("bracket", "apron")], anchors=["apron"]) == []


def test_parts_named():
    assert PC.parts_named("hook ~ pin: 2.0 mm apart (should touch)") == ["hook", "pin"]
    assert PC.parts_named("badge floats: 1.5 mm from body, the nearest part that holds") == ["badge", "body"]
    assert PC.parts_named("nut floats: nothing that holds it within 20 mm") == ["nut"]
    assert PC.parts_named("something else") == []


# ---------------------------------------------------------------- the gates

def test_the_assembly_gate():
    ok = [{"frame": f, "segment": "A1", "parts": [{"clips": [], "gaps": []}]} for f in range(3)]
    assert PC.no_floating(ok)["status"] == "PASS"
    bad = ok + [{"frame": 3, "segment": "B1", "parts": [{"gaps": ["badge floats: 1.5 mm from body, the nearest part that holds"]}]},
                {"frame": 4, "segment": "B1", "parts": [{"clips": []}]}]
    g = PC.no_floating(bad)
    assert g["status"] == "FAIL" and g["frames_with_problems"] == 2
    assert g["problems"][1] == "frame 4: no contact check recorded"


def test_the_scan_gate():
    rows = {0: {"frame": 0, "segment": "A1", "gaps": []}, 9: {"frame": 9, "segment": "B1", "gaps": ["hook ~ pin: 2.0 mm apart"]}}
    g = PC.scan_gate(rows, True)
    assert g["status"] == "FAIL" and g["frames_checked"] == 2 and g["problems"] == ["frame 9 (B1): hook ~ pin: 2.0 mm apart"]
    assert PC.scan_gate({0: rows[0]}, True)["status"] == "PASS"
    assert PC.scan_gate({}, True)["status"] == "SKIP"                                   # nothing checked never reads PASS
    assert PC.scan_gate(rows, False).get("missing")


def test_the_rule_from_ep71_on():
    missing = PC.scan_gate({}, False)
    assert PC.contact_rule("benchmarks/hood_latch/render_latch_film.py", missing)["status"] == "SKIP"      # EP.70
    assert PC.contact_rule("benchmarks/parking_pawl/render_pawl_film.py", None)["status"] == "SKIP"       # EP.65
    new = PC.contact_rule("benchmarks/door_check/render_check_film.py", missing)
    assert new["status"] == "FAIL" and "no contact_check" in new["problems"][0]
    passed = {"status": "PASS", "problems": [], "frames_checked": 12}
    assert PC.contact_rule("benchmarks/door_check/render_check_film.py", passed) is passed
    assert PC.contact_rule("benchmarks/hood_latch/render_latch_film.py", {"status": "FAIL", "problems": ["x"]})["status"] == "FAIL"


def _sheet_run(tmp: Path, renderer: str, floating: dict | None) -> Path:
    from PIL import Image
    (tmp / "panels").mkdir(parents=True)
    panels = {}
    for key, _name in still_sheet.ORDER:
        Image.new("RGB", still_sheet.PANEL, (40, 90, 160)).save(tmp / "panels" / f"00000_{key}.png")
        panels[key] = f"panels/00000_{key}.png"
    row = {"frame": 0, "label": "frame 1: the peak", "segment": "A1", "set": "road", "card": None, "caption_low": False, "clips": [],
           "gaps": (floating or {}).get("problems", [])[:1], "subject_box": [0.1, 0.9, 0.6, 0.9], "subject_inside": 1.0,
           "subject_width": 0.8, "part": None, "part_box": None, "part_visible": None, "panels": panels}
    (tmp / "still-check.json").write_text(json.dumps({"renderer": renderer, "realism": {"on": True}, "size": [270, 480],
                                                      "say_show": {"status": "PASS", "level": "B", "problems": []},
                                                      "key_frames": [row], "seconds": {"total": 1.0}}))
    scan = {"no_clipping": {"status": "PASS", "problems": []}, "opening_hook": {"status": "PASS", "problems": []},
            "part_visible": {"status": "PASS", "problems": []}, "seconds": {"total": 1.0}}
    if floating is not None:
        scan["no_floating"] = floating
    (tmp / "still-scan.json").write_text(json.dumps(scan))
    return tmp


def test_the_still_sheet_fails_a_floating_part(tmp_path):
    r = "benchmarks/door_check/render_check_film.py"
    assert still_sheet.main([str(_sheet_run(tmp_path / "ok", r, {"status": "PASS", "problems": [], "frames_checked": 9}))]) == 0
    bad = _sheet_run(tmp_path / "bad", r, {"status": "FAIL", "frames_checked": 9,
                                           "problems": ["frame 0 (A1): bracket ~ apron: 2.4 mm apart (should touch)"]})
    assert still_sheet.main([str(bad)]) == 1
    v = json.loads((bad / "still-check-report.json").read_text())
    assert v["failed"] == ["no_floating"] and "| no_floating | FAIL |" in (bad / "summary.md").read_text()
    none = _sheet_run(tmp_path / "none", r, PC.scan_gate({}, False))                 # a new renderer without a contact check
    assert still_sheet.main([str(none)]) == 1
    old = _sheet_run(tmp_path / "old", "benchmarks/hood_latch/render_latch_film.py", PC.scan_gate({}, False))
    assert still_sheet.main([str(old)]) == 0                                         # EP.70 and before: SKIP


def test_scan_shards_merge_the_floating_gate(tmp_path):
    run = _sheet_run(tmp_path / "shards", "benchmarks/door_check/render_check_film.py", None)
    (run / "still-scan.json").unlink()
    for i, (status, problems) in enumerate((("PASS", []), ("FAIL", ["frame 40 (C1): hook ~ pin: 2.0 mm apart (should touch)"]),
                                            ("FAIL", ["frame 8 (A2): badge floats: 1.5 mm from body, the nearest part that holds"]))):
        rep = {"shard": [i, 3], "no_clipping": {"status": "PASS", "frames_checked": 5, "problems": []},
               "no_floating": {"status": status, "frames_checked": 5, "left_out_for_time": 1, "problems": problems},
               "seconds": {"total": 1.0}}
        if i == 0:
            rep.update({"opening_hook": {"status": "PASS", "problems": []}, "part_visible": {"status": "PASS", "problems": []}})
        (run / f"still-scan-{i}.json").write_text(json.dumps(rep))
    nf = still_sheet.scan_report(run)["no_floating"]
    assert nf["status"] == "FAIL" and nf["frames_checked"] == 15 and nf["left_out_for_time"] == 3
    assert [p.split(" (")[0] for p in nf["problems"]] == ["frame 8", "frame 40"]                    # in frame order
    (run / "still-scan-2.json").unlink()
    (run / "still-scan-1.json").write_text((run / "still-scan-1.json").read_text().replace('"FAIL"', '"PASS"').replace(
        "frame 40 (C1): hook ~ pin: 2.0 mm apart (should touch)", ""))
    nf = still_sheet.scan_report(run)["no_floating"]
    assert nf["status"] == "FAIL" and "missing" in nf["problems"][0]


# ---------------------------------------------------------------- the still check calls it

def _still_check(monkeypatch):
    from tests.test_still_check import _still_check as load
    return load(monkeypatch)


def test_every_contact_check_of_the_renderer_counts(monkeypatch):
    m = _still_check(monkeypatch)
    R = types.ModuleType("renderer_with_two_contact_checks")
    R.clip_check = lambda ctx, st: []
    assert m.contacts_of(R, {}, {"frame": 5}) is None                                # made before EP.71: none
    R.contact_check = lambda ctx, st: ["badge floats: 1.5 mm from body, the nearest part that holds"] if st["frame"] == 5 else []
    R.contact_check_latch = lambda ctx: ["hook ~ pin: 2.0 mm apart (should touch)"]
    assert m.contacts_of(R, {}, {"frame": 5}) == ["badge floats: 1.5 mm from body, the nearest part that holds",
                                                  "hook ~ pin: 2.0 mm apart (should touch)"]
    assert m.contacts_of(R, {}, {"frame": 6}) == ["hook ~ pin: 2.0 mm apart (should touch)"]


def test_the_scan_runs_the_floating_gate(monkeypatch):
    from tests.test_still_check import _Renderer, _Timeline
    m, tl = _still_check(monkeypatch), _Timeline()
    R = _Renderer()
    out = m.scan(R, {}, tl, tl.SEGS, {0: "frame 1", 95: "last frame"}, 24, {}, (0, 1), 0.0)
    assert out["no_floating"].get("missing") and out["no_floating"]["status"] == "SKIP"
    R.contact_check = lambda ctx, st: ["bracket ~ apron: 2.4 mm apart (should touch)"] if st["frame"] == 72 else []
    out = m.scan(R, {}, tl, tl.SEGS, {0: "frame 1", 95: "last frame"}, 24, {}, (0, 1), 0.0)
    nf = out["no_floating"]
    assert nf["status"] == "FAIL" and nf["frames_checked"] == out["no_clipping"]["frames_checked"] == 9
    assert nf["problems"] == ["frame 72 (B1-pawl): bracket ~ apron: 2.4 mm apart (should touch)"]


# ---------------------------------------------------------------- every episode from EP.71 on

def test_every_renderer_from_ep71_on_checks_its_contacts():
    """A renderer in an episode folder made after EP.70 defines contact_check, records each frame's gaps, and its assembly runs
    no_floating (docs/episode-production-guide.md step 6, docs/episode-playbook.md section 4)."""
    for d in sorted(p for p in (ROOT / "benchmarks").iterdir() if p.is_dir() and p.name not in PC.LEGACY):
        for r in d.glob("render_*.py"):
            src = r.read_text()
            assert re.search(r"^def contact_check(_\w+)?\(", src, re.MULTILINE), f"{r}: no contact_check"
            assert '["gaps"]' in src, f"{r}: main() does not record info['gaps']"
        for a in d.glob("assemble_*.py"):
            assert "no_floating" in a.read_text(), f"{a}: no no_floating gate"


def test_the_still_sheet_and_check_name_the_gate():
    assert PC.GATE in still_sheet.GATES
    assert "contacts_of(R, ctx, st)" in (ROOT / "benchmarks/still_check.py").read_text()


# ---------------------------------------------------------------- the measurement, in Blender

def _blender() -> str | None:
    for b in (os.environ.get("BLENDER"), "/opt/bl/blender-5.0.1-linux-x64/blender"):
        if b and Path(b).is_file():
            return b
    return None


MEASURE = r"""
import json, sys
sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])
import bpy
from benchmarks import part_contact as PC
bpy.ops.wm.read_factory_settings(use_empty=True)
def box(name, part, loc, size, rot=0.0):
    me = bpy.data.meshes.new(name)
    s = [x / 2 for x in size]
    v = [(sx * s[0], sy * s[1], sz * s[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new(name, me)
    o["part"] = part
    o.location = loc
    o.rotation_euler = (0, 0, rot)
    bpy.context.scene.collection.objects.link(o)
    return o
plate = box("Plate", "plate", (0, 0, 0), (0.2, 0.2, 0.01))                 # top face at z = 0.005
seated = box("Seated", "seated", (0, 0, 0.015), (0.02, 0.02, 0.02))        # bottom at 0.005: touching
off = box("Off", "off", (0.06, 0, 0.0175), (0.02, 0.02, 0.02))             # bottom at 0.0075: 2.5 mm up
pin = box("Pin", "pin", (-0.06, 0, 0.025), (0.004, 0.004, 0.04))           # stands on the plate
hook = box("Hook", "hook", (-0.06, 0.0028, 0.03), (0.001, 0.001, 0.01))    # 0.3 mm clear of the pin's face (0.0028-0.0005-0.002)
far = box("Far", "far", (0.5, 0, 0.5), (0.02, 0.02, 0.02))
bpy.context.view_layer.update()
objs = [plate, seated, off, pin, hook, far]
gaps = PC.measure(objs)
problems = PC.check(objs, [PC.joint("seated", "plate"), PC.joint("off", "plate"), PC.joint("pin", "plate"),
                           PC.joint("hook", "pin", clearance=0.0005, why="the hook turns on its pin")], anchors=["plate"])
print("PC_RESULT " + json.dumps({"gaps": {" ".join(k): v for k, v in gaps.items()}, "problems": problems}))
"""


@pytest.mark.skipif(_blender() is None, reason="no Blender (set BLENDER)")
def test_measure_in_blender(tmp_path):
    script = tmp_path / "measure.py"
    script.write_text(MEASURE)
    r = subprocess.run([_blender(), "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(script), "--", str(ROOT)],
                       capture_output=True, text=True, timeout=300, check=False)
    line = next((x for x in r.stdout.splitlines() if x.startswith("PC_RESULT ")), None)
    assert line, r.stdout[-2000:] + r.stderr[-2000:]
    res = json.loads(line[len("PC_RESULT "):])
    g = res["gaps"]
    assert g["plate seated"] < 1e-6 and g["pin plate"] < 1e-6
    assert abs(g["off plate"] - 0.0025) < 1e-5
    assert abs(g["hook pin"] - 0.0003) < 1e-5
    assert not any("far" in k for k in g)                                          # beyond SEARCH: not measured
    assert res["problems"] == ["off ~ plate: 2.5 mm apart (should touch)",
                               "far floats: nothing that holds it within 20 mm",
                               "off floats: 2.5 mm from plate, the nearest part that holds"]
