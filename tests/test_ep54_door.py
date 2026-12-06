import json
import shutil
from pathlib import Path

import pytest

from benchmarks.doorhandle import door_model as dm
from benchmarks.doorhandle import door_timeline as tl


def test_door_model_tells_the_story():
    g = dm.gate()
    assert g["status"] == "PASS", g["problems"]
    assert dm.summary("healthy")["released_at_s"] is not None
    assert dm.summary("flat")["released_at_s"] is None            # the press does nothing on a flat 12-volt battery
    assert dm.summary("cable")["released_at_s"] is not None       # the cable opens it with no power at all
    assert not dm.warning_lamp(dm.SOC["flat"])                      # no warning, even when flat


def test_pace_voice_and_cards():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS"
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert [c["text"] for c in tl.cards()] == ["174,000", "2027"]
    assert tl.frame_count() == round(json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())["seconds"] * tl.FPS)


def test_every_part_line_has_a_close_up():
    """The owner's rule (2026-12-05): the lines that explain a part have a shot that names it (checked on the pictures in assembly)."""
    parts = {s["label"]: s["part"] for s in tl.segments() if s["part"]}
    assert {"handle", "switch", "motor", "latch", "battery", "window", "release", "cable"} <= set(parts.values())
    for label in ("B2-switch", "B3-motor", "C1-battery", "E2-pocket", "F3-cables", "G1-pull"):
        assert label in parts


def test_frame_zero_shows_the_handle_on_a_flat_battery():
    st = tl.frame_state(0)
    assert st["segment"] == "A1-handle" and st["set"] == "door" and st["door"]["case"] == "flat"
    assert st["overlay"] == "press"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_sound(tmp_path: Path):
    from benchmarks.doorhandle import door_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    assert r["speech_over_effects_db_min"] >= 8.0
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    assert [e["segment"] for e in ev if e["sound"] == "signature reveal sting"] == [tl.REVEAL]
