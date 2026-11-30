"""EP.39 skyscraper tuned mass damper: the model behind the claims and the frozen opening (EP.38's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.tuned_damper import damper_motion as m
from benchmarks.tuned_damper import damper_timeline as tl


def test_gate_passes():
    r = m.damper_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.TMD_KG == 660e3                                              # Taipei 101's damper, 660 tonnes
    assert 0.3 <= r["sway_cut_broadband"] <= 0.5


def test_ball_swings_against_the_tower():
    """A quarter cycle behind: when the tower is at its furthest, the ball is crossing the middle, pulling it back."""
    ext = max((m.state(i * 0.01) for i in range(700)), key=lambda s: s["tower"])
    assert abs(ext["ball_rel"]) < 0.2 * m.BALL_SWING
    assert max(abs(m.state(i * 0.01)["ball_rel"]) for i in range(700)) <= m.BALL_SWING + 1e-6


def test_frozen_opening():
    segs = tl.segments()
    assert [s["label"] for s in segs] == ["A1-storm", "A2-ball"]
    assert tl.frame_count() == 114
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] <= tl.LIGHTNING[0] < tl.LIGHTNING[1] <= segs[0]["t1"]
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What stops a skyscraper from swaying in a typhoon?"
