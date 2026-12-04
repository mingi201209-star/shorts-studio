"""EP.50 film after the frozen opening: timeline gates, each shot's story, the sound (the sting once, on the reveal)."""
import json
import shutil
from pathlib import Path

import pytest

from benchmarks.sand_barrels import barrels_film_timeline as tl
from benchmarks.sand_barrels import barrels_motion as m
from benchmarks.sand_barrels import barrels_timeline as op

ROOT = Path(__file__).resolve().parents[1]


def test_pace_and_alignment():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert 14.5 <= tl.total_seconds() <= 17.5                       # with the ~4 s teaser the Short stays around 20 s


def test_opening_untouched():
    frozen = op.segments(opening_only=True)
    assert [s["label"] for s in tl.segments()[:len(frozen)]] == [s["label"] for s in frozen]
    assert tl.OPENING_FRAMES == op.FROZEN_FRAMES == 138
    for f in (0, 60, 137):
        assert tl.frame_state(f)["t"] == op.frame_state(f, op.segments())["t"]


def test_shots_tell_the_story():
    segs = {s["label"]: s for s in tl.segments()}
    assert sum(1 for s in segs.values() if s.get("reveal")) == 1
    for lab in ("B1-light", "B2-heavy"):                             # line 3: the sand inside, before any car
        assert segs[lab]["scene"]["ghost"] and segs[lab]["scene"]["no_car"]
    kg = [k for _, k in m.ROWS]
    assert kg[0] < kg[-1] and abs(kg[0] / 0.4536 - 200) < 5 and abs(kg[-1] / 0.4536 - 1400) < 15     # light in front, heavy at the back
    rv = segs[tl.REVEAL]
    sc = rv["scene"]
    end = sc["sim0"] + sc["rate"] * (rv["t1"] - rv["t0"])
    assert sc["sim0"] < m.burst_times()[0] and end > m.burst_times()[4]          # the reveal: from contact through the rows
    c2 = segs["C2-stopped"]
    assert c2["scene"]["sim0"] + c2["scene"]["rate"] * (c2["t1"] - c2["t0"]) > m.stop()["t"]
    assert abs(m.stop()["nose"] / 0.3048 - 20) < 1.5                              # line 4: "stops in twenty feet"
    end = tl.frame_state(tl.frame_count() - 1)
    assert end["segment"] == "E2-fine" and end["thumb"] and end["seat"]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_sound_has_the_sting_once_on_the_reveal(tmp_path):
    from benchmarks.sand_barrels import barrels_sfx as sfx
    levels = sfx.build(ROOT / "examples/episodes/ep50-audio/narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    sting = [e for e in ev if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    assert -16.5 <= levels["mix_lufs"] <= -13.5 and levels["speech_over_effects_db_min"] >= 8.0
