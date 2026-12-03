"""EP.47 a car sliding sideways into a pole: the model behind the claims and the frozen opening (EP.46's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.side_pole import pole_motion as m
from benchmarks.side_pole import pole_timeline as tl


def test_gate_passes():
    r = m.pole_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.travel(-0.1) < 0 < m.travel(0.01) <= m.STOP_M
    assert abs(m.travel(1.0) - m.STOP_M) < 1e-9 and m.curtain(m.CURTAIN_FULL_S) == 1.0 and m.curtain(0.0) == 0.0
    assert m.FRONT_CRUMPLE_M / m.SIDE_SPACE_M > 2


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-hit", "A2-above", "A3-stopped"]
    assert tl.frame_count(opening_only=True) == 132 and abs(segs[-1]["t1"] - 5.5) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] < tl.hits_at() < segs[0]["t1"]
    assert json.loads(tl.LINE1.read_text())["beats"][0]["text"] == "What happens when a car hits a pole sideways?"
    assert all(s["t1"] - s["t0"] >= 0.9 for s in segs)


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep46-audio/tail/cta.json").read_text())
    assert cta["next_episode"]["episode"] == "EP.47"
    assert cta["words"][-1]["end"] * 24 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.side_pole import pole_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and len(ev) >= 4
