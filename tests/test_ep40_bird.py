"""EP.40 bird strike: the model behind the claims and the frozen opening (EP.39's teaser)."""
import json
import math

from benchmarks import hook_gate
from benchmarks.bird_strike import bird_motion as m
from benchmarks.bird_strike import bird_timeline as tl


def test_gate_passes():
    r = m.bird_physics()
    assert r["status"] == "PASS", r["problems"]
    assert r["tip_mach"] > 1.0                                             # the fan's tips are supersonic at takeoff power
    assert abs(m.GOOSE_KG / 0.45359 - 8.0) < 0.1                           # the FAA's large bird: 3.65 kg, 8 lb


def test_goose_meets_the_blades_mid_span():
    g = m.goose(0.0)
    r = math.hypot(g["x"], g["z"])
    assert m.HUB_R < r < m.FAN_D / 2 and abs(g["y"]) < 1e-9
    assert m.goose(-0.1)["y"] > 9.0                                         # a tenth of a second earlier it was ten metres out


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-goose", "A2-fan"]
    assert tl.frame_count(opening_only=True) == 112 and abs(segs[-1]["t1"] - 112 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["sim1"] < segs[1]["sim0"] < segs[1]["sim1"] < 0.0        # the opening ends a hair before the hit
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What happens when a bird hits a jet engine at full power?"


def test_teaser_fits_the_frozen_frames():
    """EP.39's tail line runs inside the frames rendered for it, with the tail gate's margin."""
    cta = json.loads((tl.LINE1.parents[2] / "ep39-audio/tail/cta.json").read_text())
    span = cta["words"][-1]["end"] - cta["words"][0]["start"]
    assert 0.25 + span <= 111 / 24 - 0.2
    assert 111 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.bird_strike import bird_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and {e["segment"] for e in ev} == {"A1-goose", "A2-fan"}
