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


def test_film_timeline_paces_and_aligns():
    from benchmarks.small_overlap import overlap_film_timeline as ftl
    segs = ftl.segments()
    assert ftl.pace(segs)["status"] == "PASS"
    assert ftl.scene_alignment(segs)["status"] == "PASS"
    assert ftl.frame_count() == 398 and ftl.OPENING_FRAMES == 176
    assert sum(s.get("reveal", False) for s in segs) == 1
    st = ftl.frame_state(190, segs)                       # line 3: still driving at the barrier
    assert st["barrier"] and st["kind"] == "new" and st["t"] < 0


def test_film_physics_claims():
    from benchmarks.small_overlap.assemble_overlap_film import overlap_physics
    assert overlap_physics()["status"] == "PASS"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_film_sound_keeps_the_voice_clear(tmp_path):
    from benchmarks.small_overlap import overlap_film_timeline as ftl
    from benchmarks.small_overlap import overlap_sfx as sfx
    lv = sfx.build(ftl.AUDIO_DIR / "narration.wav", tmp_path, ftl.total_seconds())
    assert lv["speech_over_effects_db_min"] >= 8.0 and abs(lv["mix_lufs"] + 15.0) < 0.5
    ev = [e for e in __import__("json").loads((tmp_path / "sfx-events.json").read_text()) if e["sound"] == "signature reveal sting"]
    assert len(ev) == 1 and ev[0]["segment"] == ftl.REVEAL
