from benchmarks import hook_gate as hg


def test_box_metrics():
    inside, width = hg.box_metrics([0.2, 0.7, 0.3, 0.6])
    assert abs(inside - 1.0) < 1e-9 and abs(width - 0.5) < 1e-9
    inside, width = hg.box_metrics([-0.5, 0.5, 0.0, 1.0])            # half of the subject is off the left edge
    assert abs(inside - 0.5) < 1e-9 and abs(width - 0.5) < 1e-9


def _segs(first_cut):
    return [{"t0": 0.0}, {"t0": first_cut}]


def test_opening_rule():
    assert hg.opening_rule(_segs(1.3), 2.6)                             # cut away after 1.3 s: the EP.14-EP.19 pattern
    assert not hg.opening_rule(_segs(2.6), 2.6)
    assert not hg.opening_rule(_segs(1.9), 1.89)                        # a first line shorter than 2 s
    assert hg.opening_rule(_segs(4.0), 3.3)                             # held too long


def test_opening_hook_framing():
    frames = [{"frame": f, "parts": [{"subject_box": [0.1, 0.6, 0.3, 0.6]}]} for f in range(24)]
    assert hg.opening_hook(frames, _segs(2.5), 2.5, 24)["status"] == "PASS"
    frames[3]["parts"][0]["subject_box"] = [0.45, 0.55, 0.4, 0.5]       # too small
    assert hg.opening_hook(frames, _segs(2.5), 2.5, 24)["status"] == "FAIL"
    frames[3]["parts"][0]["subject_box"] = [-0.4, 1.05, 0.1, 0.7]       # a long machine filling the picture, ends cut: readable
    assert hg.opening_hook(frames, _segs(2.5), 2.5, 24)["status"] == "PASS"
    frames[3]["parts"][0]["subject_box"] = [-2.5, 1.6, -1.0, 1.4]       # one wheel filling the frame: most of the car outside
    assert hg.opening_hook(frames, _segs(2.5), 2.5, 24)["status"] == "FAIL"


def test_part_closeup():
    big = [0.25, 0.75, 0.3, 0.6]                                       # half the width
    small = [0.45, 0.55, 0.45, 0.5]                                    # a brake seen from across the road
    assert hg.part_closeup([{"label": "F2", "part": "brake", "boxes": [small, big, big, big]}])["status"] == "PASS"   # push-in
    assert hg.part_closeup([{"label": "F2", "part": "brake", "boxes": [small] * 4}])["status"] == "FAIL"
    assert hg.part_closeup([{"label": "F2", "part": "brake", "boxes": [[0.7, 1.6, 0.3, 0.6]] * 4}])["status"] == "FAIL"  # cut off
    assert hg.part_closeup([])["status"] == "FAIL"                     # an explainer with no part close-up at all


def test_first_second():
    from benchmarks.hook_gate import first_second
    ok = first_second([{"t0": 0.0, "t1": 1.4, "text": "WHY THESE DOTS?"}], 0.05)
    assert ok["status"] == "PASS", ok
    late_card = first_second([{"t0": 2.9, "t1": 4.0, "text": "3 JOBS"}], 0.05)
    assert late_card["status"] == "FAIL"
    short_card = first_second([{"t0": 0.0, "t1": 0.6, "text": "WHY?"}], 0.0)
    assert short_card["status"] == "FAIL"
    lead_in = first_second([{"t0": 0.0, "t1": 1.2, "text": "WHY?"}], 0.4)       # EP.56's 0.4 s of hum before the voice
    assert lead_in["status"] == "FAIL"


def test_length_rule():
    assert hg.length_rule(34.0) == []
    assert hg.length_rule(53.8) == []
    assert hg.length_rule(60.0) == []
    assert "at most 60 s" in hg.length_rule(61.0)[0]
