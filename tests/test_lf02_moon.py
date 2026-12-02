"""Long-form 2 (Artemis I's return): the claims model, the timeline (every line shown, eight minutes or more), the sound."""
from benchmarks.lf02_moon import model as m
from benchmarks.lf02_moon import shield_maps as sm
from benchmarks.lf02_moon import timeline as tl


def test_claims_model_passes():
    r = m.reentry_gate()
    assert r["status"] == "PASS", r["problems"]
    assert m.skip_altitude_ft(0.0) == m.EI_FT and m.skip_altitude_ft(0.45) > m.skip_altitude_ft(0.18)   # it dives, then climbs


def test_timeline():
    assert tl.check() == []
    assert tl.total_seconds() >= 480.0                         # mid-roll ads need eight minutes
    segs = tl.segments()
    assert segs[0]["t0"] == 0.0 and abs(segs[-1]["t1"] - tl.total_seconds()) < 1e-6
    assert all(a["t1"] == b["t0"] for a, b in zip(segs, segs[1:]))


def test_char_loss_counts():
    assert len(sm.spots(103, 103)) == 103 and len(sm.spots(9, 9)) == 9
    assert all(x * x + y * y <= sm.RIM ** 2 for x, y, _ in sm.spots(103, 103))


def test_sound_renders():
    import numpy as np
    from benchmarks.lf02_moon import sfx
    s = tl.segments()[0]
    x, ev = sfx.segment_sound(s, np.random.default_rng(0))
    assert len(x) == int(round((s["t1"] - s["t0"]) * sfx.SR)) and np.isfinite(x).all()
