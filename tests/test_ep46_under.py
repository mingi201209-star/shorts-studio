"""EP.46 a car hitting the back of a truck (rear underride guard): the model behind the claims and the frozen opening (EP.45's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.underride import under_motion as m
from benchmarks.underride import under_timeline as tl


def test_gate_passes():
    r = m.under_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.stop_m(False) > m.stop_m(True)
    assert abs(m.speed(m.pulse_s(), True)) < 0.05 and m.speed(0.05, False) > 10
    assert m.intrusion(0.3) > 0.5 and m.intrusion(0.03) == 0.0


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-hit", "A2-replay", "A3-pinned"]
    assert tl.frame_count(opening_only=True) == 120 and abs(segs[-1]["t1"] - 5.0) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] < tl.hits_at() < segs[0]["t1"]
    assert json.loads(tl.LINE1.read_text())["beats"][0]["text"] == "What happens when a car hits the back of a truck?"
    assert all(s["t1"] - s["t0"] >= 0.9 for s in segs)


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep45-audio/tail/cta.json").read_text())
    assert cta["next_episode"]["episode"] == "EP.46"
    assert cta["words"][-1]["end"] * 24 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.underride import under_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and len(ev) >= 4
