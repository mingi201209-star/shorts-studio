"""EP.51 a car clipping a tree with one corner: the model's claims and the opening's timing."""
import shutil

import pytest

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


def test_v2_timeline_paces_and_aligns():
    from benchmarks.small_overlap import overlap_v2_timeline as v2
    segs = v2.segments()
    assert v2.pace(segs)["status"] == "PASS"
    assert v2.scene_alignment(segs)["status"] == "PASS"
    assert sum(s["reveal"] for s in segs) == 1
    a = v2._audio()
    assert a["voice"] == "en-US-AndrewNeural" and a["lead_in_s"] == 0.4
    assert not any(w in b["narration_en"].lower() for b in a["beats"] for w in ("and me", "i'm fine", "next:"))   # no mascot, no teaser
    st0 = v2.frame_state(0, segs)
    assert st0["barrier"] == "corner" and st0["t"] > 0                    # frame 0: the corner already in the test barrier
    b1 = next(s for s in segs if s["label"] == "B1-old-test")
    assert v2.frame_state(int(b1["t1"] * v2.FPS) - 1, segs)["t"] < 0      # the older test: the car only runs at the barrier


def test_film_physics_claims():
    from benchmarks.small_overlap.assemble_overlap_film import overlap_physics
    assert overlap_physics()["status"] == "PASS"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_v2_sound_keeps_the_voice_clear(tmp_path):
    from benchmarks.small_overlap import overlap_sfx as sfx
    from benchmarks.small_overlap import overlap_v2_timeline as v2
    lv = sfx.build(v2.AUDIO_DIR / "narration.wav", tmp_path, v2.total_seconds())
    assert lv["speech_over_effects_db_min"] >= 8.0 and abs(lv["mix_lufs"] + 15.0) < 0.5
    ev = __import__("json").loads((tmp_path / "sfx-events.json").read_text())
    sting = [e for e in ev if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == v2.REVEAL
    assert ev[0]["film_s"] == 0.0 and "crunch" in ev[0]["sound"]                  # the first 0.4 s is the crash's own sound
