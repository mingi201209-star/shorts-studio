"""EP.43 a spacecraft hitting the air: the model behind the claims and the frozen opening (EP.42's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.reentry_shield import reentry_motion as m
from benchmarks.reentry_shield import reentry_timeline as tl


def test_gate_passes():
    r = m.reentry_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.glow(0.0, 1.0) < m.glow(2.0, 1.0) <= 1.0


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-entry", "A2-shield", "A3-wake"]
    assert tl.frame_count(opening_only=True) == 128 and abs(segs[-1]["t1"] - 128 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] < tl.hits_at() < segs[0]["t1"]                  # the flare is in the held opening shot
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What happens when a spacecraft hits the air at twenty-five thousand miles an hour?"


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep42-audio/tail/cta.json").read_text())
    assert cta["next_episode"]["episode"] == "EP.43"
    span = cta["words"][-1]["end"]
    assert span * 24 <= tl.FROZEN_FRAMES and cta["next_episode"]["frames"] == [0, tl.FROZEN_FRAMES - 1]


def test_opening_sound():
    import numpy as np
    from benchmarks.reentry_shield import reentry_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and len(ev) >= 4
