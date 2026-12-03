"""EP.49 film after the frozen opening: timeline gates, each shot's story, the sound (the sting once, on the reveal)."""
import json
import math
import shutil
from pathlib import Path

import pytest

from benchmarks.rollover import rollover_film_timeline as tl
from benchmarks.rollover import rollover_motion as m
from benchmarks.rollover import rollover_timeline as op

ROOT = Path(__file__).resolve().parents[1]


def test_pace_and_alignment():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS", tl.pace(segs)
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert 16.5 <= tl.total_seconds() <= 17.5                       # with the ~3.5 s teaser the Short runs 21-24 s


def test_opening_untouched():
    frozen = op.segments(opening_only=True)
    assert [s["label"] for s in tl.segments()[:len(frozen)]] == [s["label"] for s in frozen]
    assert tl.OPENING_FRAMES == op.FROZEN_FRAMES == 136
    for f in (0, 60, 135):
        assert tl.frame_state(f)["t"] == op.frame_state(f, op.segments())["t"]


def test_shots_tell_the_story():
    segs = {s["label"]: s for s in tl.segments()}
    assert sum(1 for s in segs.values() if s.get("reveal")) == 1
    rv = segs[tl.REVEAL]
    sc = rv["scene"]
    first_roof = m.roof_landings()[0]
    assert sc["ghost"] and sc["sim0"] < first_roof < sc["sim0"] + sc["rate"] * (rv["t1"] - rv["t0"])     # the landing, in the shot
    c1 = segs["C1-curtain"]
    sim1 = c1["scene"]["sim0"] + c1["scene"]["rate"] * (c1["t1"] - c1["t0"])
    assert c1["scene"]["sim0"] < m.CURTAIN_FIRE_S and m.curtain(sim1) == 1.0
    assert 0 < m.phi_deg(sim1) < 175                                 # the ride camera's side stays up: it never meets the ground
    assert m.IIHS_GOOD_SWR == 4.0                                    # line 3: "four times the car's weight"
    assert m.curtain(tl.REST_T) == 1.0 and tl.REST_T < m.CURTAIN_HOLD_S      # line 4: still full seconds later
    end = tl.frame_state(tl.frame_count() - 1)
    assert end["segment"] == "E2-fine" and end["thumb"] and math.isclose(m.phi_deg(end["t"]), m.ROLL_DEG)


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="the loudness meter is ffmpeg's (the final job measures it)")
def test_sound_has_the_sting_once_on_the_reveal(tmp_path):
    from benchmarks.rollover import rollover_sfx as sfx
    levels = sfx.build(ROOT / "examples/episodes/ep49-audio/narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    sting = [e for e in ev if e["sound"] == "signature reveal sting"]
    assert len(sting) == 1 and sting[0]["segment"] == tl.REVEAL
    assert -16.5 <= levels["mix_lufs"] <= -13.5 and levels["speech_over_effects_db_min"] >= 8.0
