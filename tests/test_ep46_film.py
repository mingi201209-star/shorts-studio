"""EP.46 film after the frozen opening: timeline gates, each shot's hit, the sound (the sting once, on the reveal)."""
import json
import shutil
from pathlib import Path

import pytest

from benchmarks.underride import under_film_timeline as tl
from benchmarks.underride import under_motion as m
from benchmarks.underride import under_timeline as op

ROOT = Path(__file__).resolve().parents[1]


def test_pace_and_alignment():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert 19.0 <= tl.total_seconds() <= 21.5                       # the owner's 20-25 s Short with its teaser


def test_opening_untouched():
    segs = tl.segments()
    frozen = op.segments(opening_only=True)
    assert [s["label"] for s in segs[:len(frozen)]] == [s["label"] for s in frozen]
    assert tl.OPENING_FRAMES == op.FROZEN_FRAMES == 120
    for f in (0, 60, 119):
        assert tl.frame_state(f)["t"] == op.frame_state(f, op.segments())["t"]


def test_hits_and_story():
    segs = {s["label"]: s for s in tl.segments()}
    assert sum(1 for s in segs.values() if s.get("reveal")) == 1 and segs[tl.REVEAL]["scene"]["hit"] == "guard"
    for lab in ("B1-under", "C2-catches", "D2-stop"):
        sc, s = segs[lab]["scene"], segs[lab]
        assert sc["sim0"] < 0 < sc["sim0"] + sc["rate"] * (s["t1"] - s["t0"])
    b2 = segs["B2-glass"]
    assert m.intrusion(b2["scene"]["sim0"] + b2["scene"]["rate"] * (b2["t1"] - b2["t0"])) > 0.4
    assert abs(m.stop_m(True) / 0.3048 - 2.0) < 0.3                  # line 4: "stops the car in two feet"
    end = tl.frame_state(tl.frame_count() - 1)
    assert end["segment"] == "E2-fine" and end["bumper"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_sound_has_the_sting_once_on_the_reveal(tmp_path):
    from benchmarks.underride import under_sfx as sfx
    levels = sfx.build(ROOT / "examples/episodes/ep46-audio/narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    sting = [e for e in ev if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    assert -16.5 <= levels["mix_lufs"] <= -13.5 and levels["speech_over_effects_db_min"] >= 8.0
