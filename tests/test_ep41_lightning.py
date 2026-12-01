"""EP.41 lightning strike: the model behind the claims and the frozen opening (EP.40's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.plane_lightning import lightning_motion as m
from benchmarks.plane_lightning import lightning_timeline as tl


def test_gate_passes():
    r = m.lightning_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.glow(0.0) == 1.0 and m.glow(m.FLASH_END + 0.01) == 0.0


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-storm", "A2-nose"]
    assert tl.frame_count(opening_only=True) == 108 and abs(segs[-1]["t1"] - 4.5) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["sim0"] < 0.0 < segs[0]["sim1"]                       # the bolt hits during line 1
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What happens when lightning hits a plane in flight?"


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep40-audio/tail/cta.json").read_text())
    span = cta["words"][-1]["end"] - cta["words"][0]["start"]
    assert 0.25 + span <= 104 / 24 - 0.2 and 104 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.plane_lightning import lightning_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all()
