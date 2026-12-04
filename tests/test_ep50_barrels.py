"""EP.50 a car hitting sand barrels: the model behind the claims and the frozen opening (EP.49's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.sand_barrels import barrels_motion as m
from benchmarks.sand_barrels import barrels_timeline as tl


def test_gate_passes():
    r = m.barrels_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.stop()["nose"] < m.ARRAY_END < m.PIER_Y                                  # stopped in the array, short of the pier
    bt = m.burst_times()
    assert bt == sorted(bt) and bt[0] > 0


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-hit", "A2-plough", "A3-stopped"]
    assert tl.frame_count(opening_only=True) == 136 and abs(segs[-1]["t1"] - 136 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] < tl.hits_at() < segs[0]["t1"]
    assert json.loads(tl.LINE1.read_text())["beats"][0]["text"] == "What happens when a car hits sand barrels?"
    assert all(s["t1"] - s["t0"] >= 0.9 for s in segs)
    assert tl.frame_state(int(segs[0]["t1"] * 24) - 1, segs)["t"] > m.burst_times()[3]   # the first shot shows rows bursting
    assert tl.frame_state(135, segs)["t"] >= m.stop()["t"]                            # the opening ends with it stopped


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep49-audio/tail/cta.json").read_text())
    assert cta["next_episode"]["episode"] == "EP.50"
    assert cta["words"][-1]["end"] * 24 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.sand_barrels import barrels_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and len(ev) >= 6
