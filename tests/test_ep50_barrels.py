"""EP.50 a car hitting sand barrels: the model behind the claims and the frozen opening (EP.49's teaser)."""
import json

from benchmarks import hook_gate
from benchmarks.sand_barrels import barrels_motion as m
from benchmarks.sand_barrels import barrels_timeline as tl


def test_gate_passes():
    r = m.barrels_physics()
    assert r["status"] == "PASS", r["problems"]
    assert m.stop()["nose"] < m.ARRAY_END < m.PIER_Y                                  # stopped in the array, short of the pier
    bt = m.burst_times()
    assert bt == sorted(bt) and bt[0] > 0


def test_frozen_opening():
    segs = tl.segments(opening_only=True)
    assert [s["label"] for s in segs] == ["A1-hit", "A2-burst"]
    assert tl.frame_count(opening_only=True) == 138 and abs(segs[-1]["t1"] - 138 / 24) < 1e-9
    assert hook_gate.opening_rule(segs, tl.line1_seconds() + tl.GAP_S) == []
    assert abs(tl.FROZEN_FRAMES / tl.FPS - tl.line_starts()[2]) < 1 / tl.FPS          # the opening ends as line 3 starts
    assert all(s["t1"] - s["t0"] >= 0.9 for s in segs)
    st0 = tl.frame_state(0, segs)
    assert -0.02 <= st0["t"] <= 0.0 and m.burst_times()[0] < tl.frame_state(6, segs)["t"]   # v2: the impact from the first frame
    assert tl.frame_state(int(segs[0]["t1"] * 24) - 1, segs)["t"] > m.burst_times()[5]    # the held first shot shows six rows burst
    a2 = [tl.frame_state(f, segs)["t"] for f in range(int(segs[1]["t0"] * 24) + 1, 138)]
    assert min(a2) < m.burst_times()[5] and max(a2) > m.burst_times()[6]               # the replay shows the heavy back rows burst
    cap = json.loads((tl.AUDIO_DIR / "capture/capture.json").read_text())["beats"]
    assert cap[0]["text"] == "Fifty-six miles an hour, stopped by barrels of sand."   # a fact first, not a question
    assert abs(m.SPEED / m.MPH - 56) < 0.5


def test_opening_sound():
    import numpy as np
    from benchmarks.sand_barrels import barrels_sfx as sfx
    n = int(round(tl.opening_end() * sfx.SR))
    a, ev = sfx.render_opening(n)
    assert len(a) == n and np.isfinite(a).all() and len(ev) >= 6
