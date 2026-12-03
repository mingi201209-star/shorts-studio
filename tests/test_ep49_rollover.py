"""EP.49 a car rolling over: the model behind the claims and the frozen opening (EP.48's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.rollover import render_times as rt
from benchmarks.rollover import rollover_motion as m
from benchmarks.rollover import rollover_timeline as tl


def test_gate_passes():
    r = m.rollover_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.phi_deg(m.ROLL_S) == 540.0 and m.x_at(m.ROLL_S + 1) == m.rest_x()       # at rest on its roof
    assert m.ROOF_GIVE_M < m.IIHS_PLATE_M and m.IIHS_GOOD_SWR == 4.0                  # "four times its weight"
    assert m.curtain(m.ROLL_S) == 1.0                                                 # the curtains still full when it stops
    kinds = [k for _, k in rt.impacts()]
    assert kinds[0] == "trip" and kinds.count("roof") == 2 and kinds[-1] == "roof"


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-trip", "A2-roof", "A3-rest"]
    assert tl.frame_count(opening_only=True) == 136 and abs(segs[-1]["t1"] - 136 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["t0"] < tl.hits_at() < segs[0]["t1"]
    assert json.loads(tl.LINE1.read_text())["beats"][0]["text"] == "What happens when a car rolls over?"
    assert all(s["t1"] - s["t0"] >= 0.9 for s in segs)
    a2 = tl.frame_state(int(segs[1]["t0"] * 24) + 1, segs)["t"]
    a2_end = tl.frame_state(int(segs[1]["t1"] * 24) - 1, segs)["t"]
    assert a2 < m.roof_landings()[0] < a2_end                                         # the replay shows the first roof landing
    assert tl.frame_state(135, segs)["t"] >= m.ROLL_S                                 # the opening ends with it at rest


def test_teaser_fits_the_frozen_frames():
    cta = json.loads((tl.LINE1.parents[2] / "ep48-audio/tail/cta.json").read_text())
    assert cta["next_episode"]["episode"] == "EP.49"
    assert cta["words"][-1]["end"] * 24 <= tl.FROZEN_FRAMES


def test_opening_sound():
    import numpy as np
    from benchmarks.rollover import rollover_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and len(ev) >= 5
