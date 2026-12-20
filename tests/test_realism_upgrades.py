"""benchmarks/realism (EP.70+ realism upgrades; road_safety/realism's levels are tests/test_realism.py): the pure maths in
params.py, the before/after sheet, and the pin look.py shares with EP.59's set. look.py and ab.py import bpy; they are exercised by `blender -b -P benchmarks/realism/ab.py` (docs/realism-upgrades.md)."""
from __future__ import annotations

import ast
import itertools
import json
import math
from pathlib import Path

from PIL import Image

from benchmarks.realism import params as P
from benchmarks.realism import sheet

ROOT = Path(__file__).resolve().parents[1]


def _const(path: Path, name: str):
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def test_workshop_hdri_is_ep59s_pin():
    assert _const(ROOT / "benchmarks/realism/look.py", "WORKSHOP_HDRI") == _const(ROOT / "benchmarks/brake_vanes/vane_set.py", "HDRI")


def test_off_turns_every_upgrade_off():
    o = P.FAST.off()
    assert (o.bevel_mm, o.wear, o.rim_w, o.organic_deg, o.organic_pos, o.vignette, o.bloom[1]) == (0, 0, 0, 0, 0, 0, 0)
    assert not o.dof and not o.motion_blur and o.world_seen == o.world_light


def test_classify():
    assert P.classify(1.0, 0.3, (0.6, 0.6, 0.6)) == "metal"
    assert P.classify(0.0, 0.8, (0.02, 0.02, 0.02)) == "rubber"
    assert P.classify(0.0, 0.3, (0.02, 0.02, 0.02), name="Hose") == "rubber"
    assert P.classify(0.0, 0.4, (0.6, 0.05, 0.05)) == "paint"
    assert P.classify(0.0, 0.0, (1, 1, 1), transmission=1.0) is None           # glass
    assert P.classify(0.0, 0.5, (1, 1, 1), emission=5.0) is None               # lamps, hot parts
    assert P.classify(1.0, 0.3, (0.6, 0.6, 0.6), name="Section face steel") is None   # cut faces stay flat
    assert P.classify(0.0, 0.5, (0.5, 0.5, 0.5), name="Cut backdrop") is None


def test_bevel_only_convex_sharp_edges():
    assert P.bevel_edge(math.radians(90), True, 35)
    assert not P.bevel_edge(math.radians(90), False, 35)          # concave: would fill a corner another part may sit in
    assert not P.bevel_edge(math.radians(10), True, 35)           # smooth curvature (a lathe's facets)


def test_bevel_width():
    assert math.isclose(P.bevel_width_local(0.6, 1.0, 1.0), 0.0006)
    assert math.isclose(P.bevel_width_local(0.6, 2.0, 1.0), 0.0003)           # scaled object: local units
    assert math.isclose(P.bevel_width_local(0.6, 1.0, 0.01), 0.0002)          # a 1 cm part: at most 2 % of it


def test_rim_stands_behind_the_target():
    cam, tgt = (0.0, -3.0, 1.0), (0.0, 0.0, 1.0)
    loc, d = P.rim_pose(cam, tgt, distance=1.0)
    assert loc[1] > tgt[1] and loc[2] > tgt[2]                    # beyond the target, raised
    assert math.isclose(math.dist(loc, tgt), 1.0, rel_tol=1e-9)
    assert sum(a * b for a, b in zip(d, P._unit(P._sub(tgt, loc)))) > 0.999   # points at the target
    loc2, _ = P.rim_pose((0, 0, 5), (0, 0, 0))                    # straight down: still defined
    assert all(math.isfinite(v) for v in loc2)
    assert math.isclose(P.rim_energy(60, 2.0), 240)


def test_auto_fstop_keeps_the_hero_in_focus():
    n = P.auto_fstop(50, 3.0, 0.4)
    assert P.FSTOP_RANGE[0] <= n <= P.FSTOP_RANGE[1]
    assert math.isclose(P.depth_of_field_m(n, 50, 3.0), 0.4 * 1.6, rel_tol=0.02)
    assert P.auto_fstop(50, 0.2, 0.1) == P.FSTOP_RANGE[1]          # macro: clamped, as sharp as it gets
    assert P.auto_fstop(24, 20.0, 0.5) == P.FSTOP_RANGE[0]         # far: never wider than the range


def test_organic_drift_is_deterministic_bounded_and_slow():
    a = [P.organic_offset(i / 30, seed=3) for i in range(30 * 20)]
    assert a == [P.organic_offset(i / 30, seed=3) for i in range(30 * 20)]           # every shard renders the same path
    assert P.organic_offset(1.0, seed=3) != P.organic_offset(1.0, seed=4)
    for k in ("pitch", "yaw"):
        assert max(abs(x[k]) for x in a) <= P.FAST.organic_deg + 1e-12
        assert max(abs(x[k]) for x in a) > 0.3 * P.FAST.organic_deg                 # it does move
    assert max(abs(x["dx"]) for x in a) <= P.FAST.organic_pos + 1e-12
    step = max(abs(a[i + 1]["yaw"] - a[i]["yaw"]) for i in range(len(a) - 1))
    assert step <= P.organic_peak_rate() / 30 + 1e-9 and P.organic_peak_rate() < 1.0   # under 1 deg/s: a drift, not a shake


def test_blur_never_reads_across_a_cut():
    seg = lambda f: "A" if f < 10 else "B"                         # noqa: E731
    assert P.blur_neighbour(5, seg) == (4, 6)
    assert P.blur_neighbour(9, seg) == (8, 9)
    assert P.blur_neighbour(10, seg) == (10, 11)
    assert P.blur_neighbour(0, seg) == (0, 1)
    assert P.blur_neighbour(20, seg, last=20) == (19, 20)


def test_vignette():
    assert P.vignette_gain(0.3, 0.22, 0.55) == 1.0
    assert math.isclose(P.vignette_gain(1.0, 0.22, 0.55), 0.78)
    g = [P.vignette_gain(r / 100, 0.22, 0.55) for r in range(101)]
    assert all(x >= y for x, y in itertools.pairwise(g))


def test_sheet(tmp_path):
    for side, c in (("before", (40, 40, 40)), ("after", (90, 90, 90))):
        (tmp_path / side).mkdir()
        for f in (0, 7):
            Image.new("RGB", (27, 48), c).save(tmp_path / side / f"{f:05d}.png")
    rows = [{"frame": 0, "before_seconds": 1.0, "after_seconds": 1.2}, {"frame": 7}, {"frame": 99}]
    (tmp_path / "realism-ab.json").write_text(json.dumps({"frames": rows}))
    p = sheet.sheet(tmp_path, rows)
    im = Image.open(p)
    assert im.size[0] > 4 * 27 and im.size[1] > 48


# ---------------------------------------------------------------- the EP.70+ rule (owner, 2026-12-19)

def test_fasteners_are_kept_sharp_by_name():
    for n in ("Corner hub stud 3", "Corner hub axle nut", "Lug nuts", "Section caliper slide pin -1", "M8 bolt", "Rivet 2"):
        assert P.is_sharp_name(n), n
    for n in ("Plug", "Donut", "Corner scored disc vane 03", "Caliper pad in tab", "Spindle"):
        assert not P.is_sharp_name(n), n


def test_a_flat_hero_still_gets_depth():
    assert P.focus_depth(0.0, 0.04) == 0.02                       # EP.69's tab, face-on: f/1.8 before this
    assert P.focus_depth(0.3, 0.1) == 0.3


def test_legacy_list_is_every_episode_before_ep70():
    dirs = {p.parent.name for p in (ROOT / "benchmarks").glob("*/render_*.py")}
    assert {"brake_squeal", "wide_turn", "mud_flaps", "parking_pawl"} <= P.LEGACY_DIRS
    assert "realism" not in P.LEGACY_DIRS
    new = sorted(dirs - P.LEGACY_DIRS)
    for d in new:                                                  # an EP.70+ renderer builds its scene with the module
        src = "\n".join(p.read_text() for p in (ROOT / "benchmarks" / d).glob("*.py"))
        assert "benchmarks.realism" in src and "upgrade(" in src, f"benchmarks/{d}: use benchmarks/realism (docs/realism-upgrades.md)"


def test_still_check_realism_gate():
    assert P.episode_dir("benchmarks/brake_squeal/render_squeal_film.py") == "brake_squeal"
    assert P.realism_rule("benchmarks/brake_squeal/render_squeal_film.py", None)["status"] == "SKIP"
    assert P.realism_rule("benchmarks/oil_pump/render_pump_film.py", {"on": False})["status"] == "FAIL"
    assert P.realism_rule("benchmarks/oil_pump/render_pump_film.py", None)["status"] == "FAIL"
    assert P.realism_rule("benchmarks/oil_pump/render_pump_film.py", {"on": True})["status"] == "PASS"


def test_still_sheet_verdict_carries_the_realism_gate():
    from benchmarks import still_sheet
    rep = {"renderer": "benchmarks/oil_pump/render_pump_film.py", "key_frames": [], "realism": {"on": False}}
    v = still_sheet.verdict(rep)
    assert v["gates"]["realism"]["status"] == "FAIL" and "realism" in v["failed"] and v["status"] == "FAIL"
    rep["realism"] = {"on": True}
    assert still_sheet.verdict(rep)["gates"]["realism"]["status"] == "PASS"


def test_quality_budget_and_report():
    from dataclasses import replace
    q, fast = P.QUALITY, P.FAST
    still, full = (270, 480), (1080, 1920)
    assert fast == P.Realism() and not fast.wear_bump and not fast.key_w
    assert P.sample_budget(fast, 8, still) == 8
    assert P.sample_budget(fast, 16, full) == 16
    assert P.sample_budget(q, 8, still) == 32
    assert P.sample_budget(q, 16, full) == 64
    assert P.sample_budget(q, 128, full) == 128
    assert q.bevel_segments > fast.bevel_segments and q.bevel_mm == fast.bevel_mm
    assert q.fine_detail > fast.fine_detail and q.wear_bump
    assert q.key_w > q.rim_w > fast.rim_w and q.world_seen < fast.world_seen
    assert q.dof_depth_k > fast.dof_depth_k and 0 < q.shutter < fast.shutter
    assert set(fast.sharp_names) < set(q.sharp_names) and P.is_sharp_name("Tyre marker", q.sharp_names)
    assert P.quality_report(q, 64, full, q.noise_threshold)["quality"]
    assert not P.quality_report(q, 32, still, q.noise_threshold)["delivery_size"]
    assert not P.quality_report(q, 32, full, q.noise_threshold)["quality"]
    assert not P.quality_report(q, 64, full, .03)["quality"]
    for weak in (q.off(), fast, replace(q, wear_bump=False), replace(q, bevel_segments=2),
                 replace(q, key_w=0), replace(q, motion_blur=False), replace(q, vignette=0)):
        assert P.quality_report(weak, 64, full, .005)["below_quality"]
    assert q.off().key_w == 0 and P.sample_budget(q.off(), 8, still) == 8


def test_upgrade_wires_quality_without_blender(monkeypatch):
    import importlib.util
    import sys
    from types import SimpleNamespace as NS

    monkeypatch.setitem(sys.modules, "mathutils", NS(Euler=object, Matrix=object, Vector=object))
    for name in ("bmesh", "bpy"):
        monkeypatch.setitem(sys.modules, name, NS())
    spec = importlib.util.spec_from_file_location("look_test", ROOT / "benchmarks/realism/look.py")
    look = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, look)
    spec.loader.exec_module(look)
    sc = NS(view_settings=NS(), world=None, cycles=NS(samples=8),
            render=NS(resolution_x=540, resolution_y=960, resolution_percentage=100))
    monkeypatch.setattr(look, "grade", lambda sc, R: None)
    monkeypatch.setattr(look.Rim, "new", lambda R, *args: R)
    monkeypatch.setattr(look, "wear_all", lambda parts, strength, bump, detail: (strength, bump, detail))
    s = look.upgrade(sc, None, [], P.QUALITY)
    assert s.report["wear"] == (1., True, 4.)
    assert sc.cycles.samples == 32 and sc.cycles.adaptive_threshold == .005
    assert sc.view_settings.look == P.QUALITY.look and sc.render.motion_blur_shutter == .375
    assert s.rim.rim_w == 75 and s.key.rim_w == 95
