"""EP.45 a race car hitting the wall at full speed (SAFER barrier): the model behind the claims and the frozen opening (EP.44's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.safer_barrier import safer_motion as m
from benchmarks.safer_barrier import safer_timeline as tl


def test_gate_passes():
    r = m.safer_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.peak_g(True) < m.peak_g(False) and m.pulse_s(True) > m.pulse_s(False)
    assert m.into_wall(-0.1) < 0 < m.into_wall(0.03)
    assert abs(m.barrier_give(m.pulse_s()) - m.BARRIER_GIVE_M) < 1e-9 and m.barrier_give(1.0) < 0.2 * m.BARRIER_GIVE_M


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-hit", "A2-foam", "A3-slide"]
    assert tl.frame_count(opening_only=True) == 136 and abs(segs[-1]["t1"] - 136 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] < tl.hits_at() < segs[0]["t1"]                   # the hit lands in the held opening shot
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What happens when a race car hits a wall at full speed?"
    replay = tl.frame_state(int(segs[1]["t0"] * tl.FPS) + 1, segs)
    assert replay["t"] < 0.0 + 0.01                                         # the replay restarts at the hit


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep44-audio/tail/cta.json").read_text())
    assert cta["next_episode"]["episode"] == "EP.45"
    assert cta["words"][-1]["end"] * 24 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.safer_barrier import safer_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and len(ev) >= 4
