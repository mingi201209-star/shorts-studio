"""EP.44 film after the frozen opening: timeline gates, the shots' simulated times, the sound (the sting once, on the reveal)."""
import json
import shutil
from pathlib import Path

import pytest

from benchmarks.launch_deluge import launch_film_timeline as tl
from benchmarks.launch_deluge import launch_motion as m
from benchmarks.launch_deluge import launch_timeline as op

ROOT = Path(__file__).resolve().parents[1]


def test_pace_and_alignment():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)
    assert tl.scene_alignment(segs)["status"] == "PASS"


def test_opening_untouched():
    segs = tl.segments()
    frozen = op.segments(opening_only=True)
    assert [s["label"] for s in segs[:len(frozen)]] == [s["label"] for s in frozen]
    assert tl.OPENING_FRAMES == op.FROZEN_FRAMES == 128
    assert abs(segs[len(frozen)]["t0"] - tl.OPENING_FRAMES / tl.FPS) < 1e-9
    for f in (0, 60, 127):
        assert tl.frame_state(f)["t"] == op.frame_state(f, op.segments())["t"]


def test_story_times():
    segs = {s["label"]: s for s in tl.segments()}
    assert segs["C1-before"]["sim0"] < -20.0 < segs["C2-floods"]["sim0"] and m.water_on(segs["C2-floods"]["sim0"])
    assert sum(1 for s in segs.values() if s.get("reveal")) == 1 and segs[tl.REVEAL]["sim0"] > 0
    end = tl.frame_state(tl.frame_count() - 1)
    assert end["segment"] == "H2-fine" and end["bumper"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_sound_has_the_sting_once_on_the_reveal(tmp_path):
    from benchmarks.launch_deluge import launch_sfx as sfx
    levels = sfx.build(ROOT / "examples/episodes/ep44-audio/narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    sting = [e for e in ev if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    assert -16.5 <= levels["mix_lufs"] <= -13.5 and levels["speech_over_effects_db_min"] >= 8.0
