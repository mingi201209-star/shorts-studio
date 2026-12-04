import shutil

import pytest
"""EP.50 a car hitting a moose: the model's claims, the opening's timing, the narration's lead-in."""
from benchmarks.hook_gate import opening_rule
from benchmarks.moose import moose_motion as m
from benchmarks.moose import moose_timeline as tl


def test_half_a_ton_and_above_the_hood():
    assert 400 <= m.M_MOOSE <= 550                         # "half a ton" (1,000 lb)
    assert m.BELLY > 0.842 + 0.1                           # the belly well above the hood


def test_body_hits_the_windscreen_and_goes_over():
    s = m.summary()
    assert s["first_glass_t"] is not None and s["first_glass_t"] < 0.1
    st = m.state(s["first_glass_t"])
    assert m.WINDSCREEN[0] - 0.1 <= st["contact_y"] <= m.WINDSCREEN[1]
    assert s["over_roof_t"] is not None and s["behind_car_t"] is not None
    assert s["roof_give_m"] < 0.05                         # "they hold"


def test_opening_starts_at_impact_and_voice_after_lead_in():
    assert tl.SIM0 == 0.0
    starts = tl.line_starts()
    assert abs(starts[0] - 0.4) < 1e-6
    assert opening_rule(tl.segments(), starts[1]) == []
    assert tl.segments()[1]["t0"] < starts[1]
    assert abs(tl.opening_end() * tl.FPS - tl.FROZEN_FRAMES) < 1e-9 and tl.opening_end() <= starts[2] + 0.02


def test_narration_pace():
    import json
    a = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    words = sum(len(b["narration_en"].split()) for b in a["beats"])
    assert a["seconds"] <= 17.5
    assert 160 <= 60 * words / a["seconds"] <= 200


def test_film_cuts_on_the_words_and_reveal_has_the_landing():
    from benchmarks.moose import moose_film_timeline as ftl
    segs = ftl.segments()
    assert ftl.pace(segs)["status"] == "PASS"
    assert ftl.scene_alignment(segs)["status"] == "PASS"
    rv = next(s for s in segs if s["label"] == ftl.REVEAL)
    sc = rv["scene"]
    s = m.summary()
    assert sc["sim0"] <= s["over_roof_t"] and sc["sim0"] + sc["rate"] * (rv["t1"] - rv["t0"]) >= s["landed_t"]
    b2 = next(x for x in segs if x["label"] == "B2-windshield")["scene"]
    assert b2["sim0"] < s["first_glass_t"]
    assert ftl.frame_state(ftl.OPENING_FRAMES)["film"] and not ftl.frame_state(ftl.OPENING_FRAMES - 1)["film"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_sound_keeps_the_voice_clear(tmp_path):
    from benchmarks.moose import moose_film_timeline as ftl
    from benchmarks.moose import moose_sfx
    r = moose_sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, ftl.total_seconds())
    assert r["speech_over_effects_db_min"] >= 8.0
    import json
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    assert [e["segment"] for e in ev if e["sound"] == "signature reveal sting"] == [ftl.REVEAL]
