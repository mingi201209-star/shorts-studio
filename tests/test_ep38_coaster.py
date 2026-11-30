"""EP.38 roller coaster magnetic brakes: the model behind the claims and the frozen opening (EP.37's teaser)."""
import json
import math

from benchmarks import hook_gate
from benchmarks.coaster_brakes import coaster_motion as m
from benchmarks.coaster_brakes import coaster_timeline as tl


def test_gate_passes():
    r = m.coaster_physics()
    assert r["status"] == "PASS", r["problems"]
    assert r["v0_mph"] == 60.0                                         # "at sixty miles an hour"


def test_magnets_take_the_same_speed_off_every_metre():
    """F = C v: the train loses speed evenly with distance, fastest deceleration at the entry, and never reaches zero in the
    magnets alone."""
    prev = None
    for t in (0.0, 0.5, 1.0, 2.0, 4.0):
        st = m.state(t)
        assert math.isclose(st["speed"], m.V0 - m.K * st["s"], rel_tol=1e-9)
        if prev:
            assert st["decel_g"] < prev
        prev = st["decel_g"]
    assert m.state(0.0)["decel_g"] == m.PEAK_G
    assert m.state(m.brake_time() - 1e-6)["speed"] > 0


def test_track_path_is_continuous():
    ys = [m.at_s(s)[0] for s in range(-60, 70)]
    assert all(b > a for a, b in zip(ys, ys[1:]))
    assert m.at_s(0.0)[1] == m.TRACK_Z and m.at_s(-40)[1] > 15


def test_frozen_opening():
    segs = tl.segments()
    assert [s["label"] for s in segs] == ["A1-dive", "A2-fin"]
    assert tl.frame_count() == 108 and segs[-1]["t1"] == 4.5
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert segs[0]["sim0"] < tl.POWER_OFF_T < segs[0]["sim1"]            # the lamps go out on line 1
    assert segs[1]["sim0"] < 0 < segs[1]["sim1"]                        # the first fin meets the magnets in the close shot
    line = json.loads(tl.LINE1.read_text())["beats"][0]["text"]
    assert line == "What stops a roller coaster at sixty miles an hour when the power goes out?"
