"""EP.48 a car hitting a security bollard: the model behind the claims and the frozen opening (EP.47's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.security_bollard import bollard_motion as m
from benchmarks.security_bollard import bollard_timeline as tl


def test_gate_passes():
    r = m.bollard_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.travel(-0.1) < 0 < m.travel(0.01) <= m.CRUSH_M and abs(m.speed(m.pulse_s())) < 1e-6
    assert 0.05 < m.energy_ratio() < 0.15                              # "about a tenth of the energy"
    assert m.POST_BELOW > m.POST_ABOVE                                 # "most of it is underground"


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-hit", "A2-replay", "A3-wrapped"]
    assert tl.frame_count(opening_only=True) == 136 and abs(segs[-1]["t1"] - 136 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] < tl.hits_at() < segs[0]["t1"]
    assert json.loads(tl.LINE1.read_text())["beats"][0]["text"] == "What happens when a car hits a security bollard?"
    assert all(s["t1"] - s["t0"] >= 0.9 for s in segs)


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep47-audio/tail/cta.json").read_text())
    assert cta["next_episode"]["episode"] == "EP.48"
    assert cta["words"][-1]["end"] * 24 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.security_bollard import bollard_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and len(ev) >= 4
