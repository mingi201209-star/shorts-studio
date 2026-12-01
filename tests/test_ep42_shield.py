"""EP.42 space junk: the model behind the claims and the frozen opening (EP.41's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.space_shield import shield_motion as m
from benchmarks.space_shield import shield_timeline as tl


def test_gate_passes():
    r = m.shield_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.cloud(1.0)["at_wall"] and not m.cloud(m.STANDOFF / m.CLOUD_V_AXIAL * 0.5)["at_wall"]


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-orbit", "A2-burst"]
    assert tl.frame_count(opening_only=True) == 124 and abs(segs[-1]["t1"] - 124 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["sim0"] < 0.0 < segs[0]["sim1"] and segs[1]["sim0"] < 0.0 < segs[1]["sim1"]   # the hit in both shots
    assert segs[1]["sim1"] > m.STANDOFF / m.CLOUD_V_AXIAL                                         # the cloud reaches the wall
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What happens when space junk hits the space station?"


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep41-audio/tail/cta.json").read_text())
    span = cta["words"][-1]["end"] - cta["words"][0]["start"]
    assert 0.25 + span <= 122 / 24 - 0.2 and 122 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.space_shield import shield_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all()
