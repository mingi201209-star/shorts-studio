import json
import shutil
from pathlib import Path

import pytest

from benchmarks.ignition import car_path as cp
from benchmarks.ignition import ignition_timeline as tl
from benchmarks.ignition import key_motion as km


def test_key_model_tells_the_story():
    g = km.gate()
    assert g["status"] == "PASS", g["problems"]
    assert cp.gate()["status"] == "PASS"
    # the heavy bunch alone, standing still, does not turn the weak switch: it takes the bump
    s = km.summary("weak", "heavy")
    assert s["ring_static_nm"] < km.SWITCHES["weak"] < s["peak_ring_torque_nm"]


def test_pace_voice_and_cards():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS"
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert [c["text"] for c in tl.cards()] == ["2.6 MILLION", "124"]
    assert tl.frame_count() == round(json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())["seconds"] * tl.FPS)


def test_every_part_line_has_a_close_up():
    """The owner's rule (2026-12-05): the lines that explain a part have a shot that names it (checked on the pictures in assembly)."""
    parts = {s["label"]: s["part"] for s in tl.segments() if s["part"]}
    assert {"spring", "plunger", "switch", "key ring", "airbag", "tach"} <= set(parts.values())
    for label in ("B2-spring", "B3-plunger", "C4-tug", "E2-new-spring", "F3-stays"):
        assert label in parts


def test_frame_zero_shows_the_key_in_run_with_the_heavy_bunch():
    st = tl.frame_state(0)
    assert st["set"] == "cockpit" and st["ring"] == "heavy" and st["key"]["position"] == "RUN"
    end = tl.frame_state(int(tl.at((1, "million")) * tl.FPS) - 1)
    assert end["key"]["position"] == "ACC"                                  # the key snaps back inside the opening shot


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_sound(tmp_path: Path):
    from benchmarks.ignition import ignition_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    assert r["speech_over_effects_db_min"] >= 8.0
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    assert [e["segment"] for e in ev if e["sound"] == "signature reveal sting"] == [tl.REVEAL]
