"""EP.48 film after the frozen opening: timeline gates, each shot's hit, the sound (the sting once, on the reveal)."""
import json
import shutil
from pathlib import Path

import pytest

from benchmarks.security_bollard import bollard_film_timeline as tl
from benchmarks.security_bollard import bollard_motion as m
from benchmarks.security_bollard import bollard_timeline as op
from benchmarks.security_bollard import truck_motion as fp

ROOT = Path(__file__).resolve().parents[1]


def test_pace_and_alignment():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert 16.5 <= tl.total_seconds() <= 21.5                       # the owner's 20-25 s Short with its teaser


def test_opening_untouched():
    segs = tl.segments()
    frozen = op.segments(opening_only=True)
    assert [s["label"] for s in segs[:len(frozen)]] == [s["label"] for s in frozen]
    assert tl.OPENING_FRAMES == op.FROZEN_FRAMES == 136
    for f in (0, 60, 135):
        assert tl.frame_state(f)["t"] == op.frame_state(f, op.segments())["t"]


def test_hits_and_story():
    segs = {s["label"]: s for s in tl.segments()}
    assert sum(1 for s in segs.values() if s.get("reveal")) == 1 and segs[tl.REVEAL]["scene"]["hit"] == "truck"
    c1 = segs["C1-truck"]
    sc = c1["scene"]
    assert sc["sim0"] < 0 < sc["sim0"] + sc["rate"] * (c1["t1"] - c1["t0"])
    assert sc["sim0"] + sc["rate"] * (c1["t1"] - c1["t0"]) >= fp.truck_pulse_s()    # the truck stopped before the reveal
    assert abs((m.POST_BELOW + 0.0) / 0.3048 - 4.0) < 0.2          # line 3: "almost four feet down"
    assert m.TRUCK_MPH == 50 and m.TRUCK_LB == 15000                # line 4
    end = tl.frame_state(tl.frame_count() - 1)
    assert end["segment"] == "E2-fine" and end["bumper"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_sound_has_the_sting_once_on_the_reveal(tmp_path):
    from benchmarks.security_bollard import bollard_sfx as sfx
    levels = sfx.build(ROOT / "examples/episodes/ep48-audio/narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    sting = [e for e in ev if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    assert -16.5 <= levels["mix_lufs"] <= -13.5 and levels["speech_over_effects_db_min"] >= 8.0


def test_reveal_starts_with_truck_fully_crushed():
    from benchmarks.security_bollard import bollard_film_timeline as tl2
    from benchmarks.security_bollard import truck_motion as tm
    sim0 = next(s[4]["sim0"] for s in tl2.SHOTS if s[0] == tl2.REVEAL)
    assert tm.truck_travel(sim0) >= 0.9 * tm.TRUCK_CRUSH_M
