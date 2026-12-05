"""EP.52 the 1997 moose test: the model's claims, the frozen narration, the timeline's rules and the sound mix."""
import json
import shutil

import pytest

from benchmarks.elk_test import elk_motion as m
from benchmarks.elk_test import elk_timeline as tl


def test_the_tall_car_tips_and_the_fixed_car_does_not():
    old, new = m.summary("1997"), m.summary("fixed")
    assert round(m.V0 / m.MPH) == 37
    assert old["lift_t"] is not None and old["on_side"]
    assert new["lift_t"] is None and new["min_inside_load"] >= 0.1 and new["esp_peak_n"] > 0
    assert old["x_at_moose_max"] < -2.2 and new["x_at_moose_max"] < -2.2


def test_the_tip_comes_on_the_swerve_back():
    rows, lift = m.simulate("1997")
    at = next(r for r in rows if r["t"] >= lift)
    assert at["y"] > 0 and at["ay_g"] < -0.8          # past the moose, turning back to the right


def test_pace_alignment_and_voice():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS"
    assert tl.scene_alignment(segs)["status"] == "PASS"
    a = json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())
    assert a["voice"] == "en-US-AndrewNeural" and a["lead_in_s"] == 0.4
    text = " ".join(b["narration_en"] for b in a["beats"]).lower()
    assert "bumper" not in text and "next" not in text
    assert [k["text"] for k in tl.cards()] == ["1997", "37 MPH"]


def test_frame_zero_is_the_car_on_two_wheels():
    st = tl.frame_state(0)
    s = m.state(st["car"], st["t"])
    assert st["car"] == "1997" and s["theta"] != 0.0 and not s["on_side"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_sound_keeps_the_voice_clear(tmp_path):
    from benchmarks.elk_test import elk_sfx
    r = elk_sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    assert r["speech_over_effects_db_min"] >= 10 and abs(r["mix_lufs"] + 15) < 1
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    assert [e["segment"] for e in ev if e["sound"] == "signature reveal sting"] == [tl.REVEAL]
    assert any("lands on its side" in e["sound"] for e in ev)
