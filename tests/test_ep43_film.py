"""EP.43 film after the frozen opening: timeline gates, the shots' sets and cameras, the sound (the sting once, on the reveal)."""
import json
import shutil
from pathlib import Path

import pytest

from benchmarks.reentry_shield import reentry_film_timeline as tl
from benchmarks.reentry_shield import reentry_timeline as op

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


def test_every_shot_has_a_known_set_and_one_reveal():
    sets = {"entry", "cut", "cabin", "chutes", "ocean"}
    assert all(s[2] in sets for s in tl.SHOTS)
    assert sum(1 for s in tl.segments() if s.get("reveal")) == 1
    assert dict((s[0], s[2]) for s in tl.SHOTS)[tl.REVEAL] == "cut"
    assert tl.frame_state(tl.frame_count() - 1)["segment"] == "H2-bumper"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_sound_has_the_sting_once_on_the_reveal(tmp_path):
    from benchmarks.reentry_shield import reentry_sfx as sfx
    levels = sfx.build(ROOT / "examples/episodes/ep43-audio/narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    sting = [e for e in ev if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    assert -16.5 <= levels["mix_lufs"] <= -13.5 and levels["speech_over_effects_db_min"] >= 8.0


def test_request_renders_only_after_the_opening():
    req = json.loads((ROOT / "examples/experiments/reentry-film-request.json").read_text())
    assert req["opening_run"]
    assert req.get("film") is True or all(f >= tl.OPENING_FRAMES for f in req["stills"])
