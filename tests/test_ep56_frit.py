import json
import shutil
from pathlib import Path

import pytest

from benchmarks.frit import frit_timeline as tl


def test_pace_voice_and_cards():
    segs = tl.segments()
    assert tl.pace(segs)["status"] == "PASS"
    assert tl.scene_alignment(segs)["status"] == "PASS"
    assert [c["text"] for c in tl.cards()] == ["3 JOBS", "FRIT", "GLUE", "UV", "OVEN", "LENS", "THIRD VISOR"]
    assert tl.frame_count() == round(json.loads((tl.AUDIO_DIR / "audio-validation.json").read_text())["seconds"] * tl.FPS)


def test_every_part_line_has_a_close_up():
    """The owner's rule (2026-12-05): the lines that explain a part have a shot that names it (checked on the pictures in assembly)."""
    parts = {s["part"]["name"] for s in tl.segments() if s["part"]}
    assert {"dots", "band", "bead", "sheet", "waves", "patch"} <= parts


def test_the_words_land_on_their_shots():
    """The owner's rule (2026-12-07): what is said is on screen. Key words fall inside the shot that shows them."""
    segs = {s["label"]: s for s in tl.segments()}
    for label, (line, word) in {"B2-frit": (2, "frit"), "B3-baked": (2, "baked"), "C2-lift": (3, "glued"), "C4-around": (3, "urethane"),
                                "D2-uv": (4, "uv"), "D3-age": (4, "break"), "E2-hides": (5, "hides"), "E3-grip": (5, "grip"),
                                "F2-oven": (6, "oven"), "G2-warp": (7, "warp"), "G3-lens": (7, "lens"), "I2-third": (9, "third"),
                                "I3-gap": (9, "gap")}.items():
        t = tl.word_at(line, word)
        assert segs[label]["t0"] <= t < segs[label]["t1"], (label, word, t)


def test_frame_zero_shows_the_dots():
    st = tl.frame_state(0)
    assert st["segment"] == "A0-hook" and st["set"] == "wind" and st["frit"] == 1 and st["dots"] == 1 and st["lift"] == 0


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")
def test_sound(tmp_path: Path):
    from benchmarks.frit import frit_sfx as sfx
    r = sfx.build(tl.AUDIO_DIR / "narration.wav", tmp_path, tl.frame_count() / tl.FPS)
    assert r["speech_over_effects_db_min"] >= 8.0
    ev = json.loads((tmp_path / "sfx-events.json").read_text())
    assert [e["segment"] for e in ev if e["sound"] == "signature reveal sting"] == [tl.REVEAL]
