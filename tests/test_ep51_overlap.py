"""EP.51 a car clipping a tree with one corner: the model's claims and the opening's timing."""
from benchmarks.hook_gate import opening_rule
from benchmarks.small_overlap import overlap_motion as m
from benchmarks.small_overlap import overlap_timeline as tl


def test_the_trunk_misses_the_rails():
    inner_edge = m.XT + m.R_TREE - m.start_x()                   # the trunk's inner edge, car frame
    assert inner_edge < -m.RAIL_X - m.RAIL_W / 2
    assert 0.15 <= m.OVERLAP / (2 * m.HW) <= 0.3                 # "one corner": about a quarter of the front


def test_old_car_wheel_shoved_back_and_stops():
    s = m.summary("old")
    assert s["wheel_back_m"] > 0.3 and s["stopped_t"] is not None and s["contact_ended"] is None
    assert abs(s["end_yaw_deg"]) < 30


def test_new_car_glances_off():
    s = m.summary("new")
    assert s["contact_ended"] is not None and s["exit_mph"] > 15 and s["wheel_back_m"] < 0.15
    assert s["end_yaw_deg"] < 0                                    # turned away from the tree


def test_opening_timing():
    starts = tl.line_starts()
    assert abs(starts[0] - 0.4) < 1e-6
    assert opening_rule(tl.segments(), starts[1]) == []
    assert abs(tl.opening_end() - starts[2]) < 0.05
    import json
    a = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    words = sum(len(b["narration_en"].split()) for b in a["beats"])
    assert a["seconds"] <= 17.5 and 160 <= 60 * words / a["seconds"] <= 200
