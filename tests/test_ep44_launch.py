"""EP.44 a rocket's fire hitting its own launch pad: the model behind the claims and the frozen opening (EP.43's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.launch_deluge import launch_motion as m
from benchmarks.launch_deluge import launch_timeline as tl


def test_gate_passes():
    r = m.launch_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.height(0.0) == 0.0 < m.height(2.0) < m.height(4.0)
    assert m.flame(-10.0) == 0.0 < m.flame(-3.0) < m.flame(0.5)


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-liftoff", "A2-deck", "A3-climb"]
    assert tl.frame_count(opening_only=True) == 128 and abs(segs[-1]["t1"] - 128 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] < tl.hits_at() < segs[0]["t1"]                  # the boosters light in the held opening shot
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What happens when a rocket's fire hits its own launch pad?"


def test_cameras_never_inside_the_steam():
    from benchmarks.launch_deluge import launch_timeline as t2
    segs = t2.segments()
    for f in range(0, t2.FROZEN_FRAMES, 4):
        st = t2.frame_state(f, segs)
        assert st["cam"]["loc"][2] > -15.2 + 2.0                      # above the pad's surface


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep43-audio/tail/cta.json").read_text())
    assert cta["next_episode"]["episode"] == "EP.44"
    span = cta["words"][-1]["end"]
    assert span * 24 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.launch_deluge import launch_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and len(ev) >= 4
